"""Points that are held: forward dynamics, one time step, and its derivatives when it is known what sticks."""
from dataclasses import dataclass, replace
import numpy as np
from .contact import Plane, contact_jacobian
from .derivatives import right_jacobian, rnea_derivatives
from .dynamics import aba, crba, fk, joint_transforms
from .lie import Ad, ad, exp6, inv
from .model import Model, spatial_inertia


def point_accelerations(model, q, v, a, points):
    """World acceleration of points given as (body, position in the body frame)."""
    V, A = [], []
    for i, (b, T) in enumerate(zip(model.bodies, joint_transforms(model, q))):
        X, vJ = Ad(inv(T)), b.S @ v[model.idx[i]]
        V.append(vJ if b.parent < 0 else X @ V[b.parent] + vJ)
        A.append((0 if b.parent < 0 else X @ A[b.parent]) + b.S @ a[model.idx[i]] + ad(V[i]) @ vJ)
    T, out = fk(model, q), []
    for i, r in points:
        w, u = V[i][:3], V[i][3:]
        out.append(T[i][:3, :3] @ (A[i][3:] + np.cross(A[i][:3], r) + np.cross(w, u + np.cross(w, r))))
    return np.array(out).reshape(-1, 3)


def held_aba(model, q, v, tau, points, want=None, rounds=30):
    """Forward dynamics with points held in place, by whatever force that takes. O(bodies + points).

    Returns the acceleration and the world force on every point. `want` asks for other
    accelerations of the points than zero.
    """
    want = np.zeros((len(points), 3)) if want is None else want
    ballast = 100 * sum(b.G[5, 5] for b in model.bodies)
    T, bodies = fk(model, q), list(model.bodies)
    for i, r in points:                                      # bolt a heavy mass to every point
        bodies[i] = replace(bodies[i], G=bodies[i].G + spatial_inertia(ballast, np.zeros((3, 3)), r))
    heavy, f, last = Model(bodies, model.gravity), np.zeros((len(points), 3)), np.inf
    for _ in range(rounds):
        wrench = [np.zeros(6) for _ in bodies]
        for (i, r), push in zip(points, f + ballast * (want - model.gravity)):
            push = T[i][:3, :3].T @ push                     # carry the mass, and f on top
            wrench[i] += np.r_[np.cross(r, push), push]
        a = aba(heavy, q, v, tau, wrench)
        miss = point_accelerations(model, q, v, a, points) - want
        f = f - ballast * miss                               # what the mass still did becomes force
        size = np.abs(miss).max(initial=0)
        if size < 1e-12 * (1 + np.abs(want).max(initial=0)) or size > .9 * last:
            break
        last = size
    return a, f


@dataclass
class Schedule:
    """Which points stand on the plane at which step, decided in advance."""
    points: list
    plane: Plane             # its mu is what the planner may use
    standing: object         # standing(i) gives one bool per point for step i
    weight: float = 0.2      # cost per second and N^2 of a force outside its cone
    beta: float = 0.2


def closing(schedule, gap, h):
    """The normal velocity that a standing point gets, and its derivative by the gap."""
    rate = -(1 if gap > 0 else schedule.beta) / h
    return rate * gap, rate


def held_step(model, q, v, tau, h, schedule, i):
    """simulate.step when it is known that the points standing at step i stick. Returns q, v, world forces."""
    on = np.flatnonzero(schedule.standing(i))
    points, T, n = [schedule.points[k] for k in on], fk(model, q), schedule.plane.normal
    want = []
    for b, r in points:                                      # J a = (new velocity - J v) / h
        gap = n @ (T[b][:3, :3] @ r + T[b][:3, 3]) - schedule.plane.offset
        want.append((n * closing(schedule, gap, h)[0] - contact_jacobian(model, q, b, r, np.eye(3), T[b]) @ v) / h)
    want = np.array(want).reshape(-1, 3) + point_accelerations(model, q, v, np.zeros(model.nv), points)
    a, held = held_aba(model, q, v, tau, points, want)
    f = np.zeros((len(schedule.points), 3))
    f[on] = held
    v = v + h * a
    return model.integrate(q, h * v), v, f


def jacobian_changes(model, q, i, J, T):
    """H[:, k, j]: how column k of a point's Jacobian changes when joint j moves. The point is on body i."""
    H, chain = np.zeros((3, model.nv, model.nv)), []
    while i >= 0:                                            # from the point to the base
        chain, i = chain + [i], model.bodies[i].parent
    for a in chain:
        for b in chain:
            for k in range(model.nv)[model.idx[a]]:
                for j in range(model.nv)[model.idx[b]]:
                    low, high = (b, j), (a, k)               # the joint nearer the base turns the other
                    (body, s), (_, t) = (low, high) if b <= a else (high, low)
                    axis = T[body][:3, :3] @ model.bodies[body].S[:3, s - model.idx[body].start]
                    H[:, k, j] = np.cross(axis, J[:, t])
    return H


def held_step_derivatives(model, q, v, tau, h, schedule, i):
    """held_step with its matrices: dx' = A dx + B dtau, and df = C (dq, dv, dtau) for the forces."""
    n, (q1, v1, f) = model.nv, held_step(model, q, v, tau, h, schedule, i)
    on, T, M, normal = np.flatnonzero(schedule.standing(i)), fk(model, q), crba(model, q), schedule.plane.normal
    dq, dv = rnea_derivatives(model, q, v, (v1 - v) / h)
    rhs = np.hstack([-dq, M / h - dv, np.eye(n)])            # M dv1 / h - J' df = rhs
    J, closes = np.zeros((0, n)), np.zeros((0, 3 * n))       # J dv1 = closes
    for k in on:
        b, r = schedule.points[k]
        Jk = contact_jacobian(model, q, b, r, np.eye(3), T[b])
        H = jacobian_changes(model, q, b, Jk, T)
        gap = normal @ (T[b][:3, :3] @ r + T[b][:3, 3]) - schedule.plane.offset
        rhs[:, :n] += np.einsum("a,akj->kj", f[k], H)
        change = closing(schedule, gap, h)[1] * np.outer(normal, normal @ Jk) - np.einsum("akj,k->aj", H, v1)
        J, closes = np.vstack([J, Jk]), np.vstack([closes, np.hstack([change, np.zeros((3, 2 * n))])])
    free, MiJt = h * np.linalg.solve(M, rhs), h * np.linalg.solve(M, J.T)
    S = J @ MiJt
    df = np.linalg.solve(S + 1e-10 * np.trace(S) * np.eye(len(S)), closes - J @ free) if len(on) else closes
    dv1 = free + MiJt @ df
    dq1 = h * dv1 + np.eye(n, 3 * n)
    for b, s in zip(model.bodies, model.idx):
        if b.free:
            dq1[s] = Ad(exp6(-h * v1[s])) @ np.eye(n, 3 * n)[s] + right_jacobian(h * v1[s]) @ (h * dv1[s])
    C = np.zeros((3 * len(f), 3 * n))
    for row, k in enumerate(on):
        C[3 * k:3 * k + 3] = df[3 * row:3 * row + 3]
    both = np.vstack([dq1, dv1])
    return both[:, :2 * n], both[:, 2 * n:], C, f


def outside_cone(f, normal, mu):
    """How far a force is outside its friction cone, |tangent| - mu * normal part, or 0; and the slope by f."""
    along = normal @ f
    tangent = f - along * normal
    size = np.linalg.norm(tangent)
    if size <= mu * along:
        return 0.0, np.zeros(3)
    return size - mu * along, (tangent / size if size else 0 * f) - mu * normal
