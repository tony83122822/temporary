"""A variational time step. It works with the momentum each body carries from one pose to the next."""
import numpy as np
from .dynamics import aba, bias, crba, fk
from .lie import Ad, hat


def mass_of(body):
    """Mass, centre of mass and inertia about it, out of the 6 x 6 matrix."""
    G = body.G
    m = G[5, 5]
    c = np.array([G[2, 4], G[0, 5], G[1, 3]]) / m            # from m*hat(c)
    return m, c, G[:3, :3] + m * hat(c) @ hat(c)


def carried(body, A, B, h):
    """World momentum (about the origin, linear) of a body going from pose A to B in
    time h, and the 6 x 6 matrix that says how it changes when B moves by a world twist."""
    m, c, I = mass_of(body)
    R, ca, cb = A[:3, :3], A[:3, :3] @ c + A[:3, 3], B[:3, :3] @ c + B[:3, 3]
    F = R.T @ B[:3, :3]                                      # the turn, seen from A
    x = 2 * np.array([F[2, 1] - F[1, 2], F[0, 2] - F[2, 0], F[1, 0] - F[0, 1]]) / (1 + np.trace(F))
    mu, one = I @ x / h, np.eye(3)                           # x: axis * 2 tan(angle/2)
    W = one + hat(x) / 2 + np.outer(x, x) / 4
    P = m * (cb - ca) / h
    dP = m / h * np.hstack([-hat(cb), one])
    dmu = (W @ I / h - hat(mu) / 2 + (x @ mu * one + np.outer(x, mu)) / 4) @ W.T @ R.T
    turning = np.hstack([R @ dmu, np.zeros((3, 3))])
    return np.r_[R @ W @ mu + np.cross(ca, P), P], np.vstack([turning + hat(ca) @ dP, dP])


def variational_step(model, q, v, tau, h, iters=20):
    """One step of the discrete Euler-Lagrange equations, with half of the forces at each end."""
    still = np.zeros(model.nv)
    chain = []                                               # every body with its ancestors
    for i, b in enumerate(model.bodies):
        chain.append((chain[b.parent] if b.parent >= 0 else []) + [i])
    screws = lambda T: [Ad(Tb) @ b.S for Tb, b in zip(T, model.bodies)]    # in the world
    T0 = fk(model, q)
    J0, M = screws(T0), crba(model, q)
    start = M @ v + h / 2 * (tau - bias(model, q, still))    # momentum after the first half push
    new = model.integrate(q, h * np.linalg.solve(M, start))  # first guess
    for _ in range(iters):
        T1 = fk(model, new)
        J1 = screws(T1)
        p, slope = np.zeros(model.nv), np.zeros((model.nv, model.nv))
        for i, b in enumerate(model.bodies):
            H, K = carried(b, T0[i], T1[i], h)
            for j in chain[i]:
                p[model.idx[j]] += J0[j].T @ H
                for k in chain[i]:
                    slope[model.idx[j], model.idx[k]] += J0[j].T @ K @ J1[k]
        dq = np.linalg.solve(slope, start - p)               # Newton's method
        new = model.integrate(new, dq)
        if np.abs(dq).max() < 1e-9:
            break
    else:
        raise RuntimeError("no solution: the step is too long for this motion")
    T1, end, hold = fk(model, new), np.zeros(model.nv), bias(model, new, still)
    J1 = screws(T1)
    for i, b in enumerate(model.bodies):
        H, _K = carried(b, T0[i], T1[i], h)
        for j in chain[i]:
            end[model.idx[j]] += J1[j].T @ H                 # the same momenta, felt at the new pose
    return new, aba(model, new, still, end + h / 2 * (tau - hold) + hold)  # M(new)^-1 momentum
