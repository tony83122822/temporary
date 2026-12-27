"""Partial derivatives of the dynamics, exact and without finite differences.

Everything is written in the world frame, where a joint screw s_k moves only with its own body.
A change of q is a tangent vector: dq adds to an angle, and a free body's pose becomes T exp(dq).
"""
import numpy as np
from .dynamics import aba, crba, fk
from .lie import Ad, ad, exp6, hat, inv


def dual_bracket(h):
    """The matrix with dual_bracket(h) @ x == -ad(x).T @ h: how a wrench h turns with a twist x."""
    m, f = hat(h[:3]), hat(h[3:])
    return -np.block([[m, f], [f, np.zeros((3, 3))]])


def rnea_derivatives(model, q, v, a):
    """d tau/dq and d tau/dv of tau = rnea(q, v, a). d tau/da is the mass matrix."""
    n, nv = len(model.bodies), model.nv
    T = fk(model, q)
    S, dS, ddS, C = (np.zeros((6, nv)) for _ in range(4))
    V, A, I, B, F = [None] * n, [None] * n, [None] * n, [None] * n, [None] * n
    A0 = np.r_[np.zeros(3), -model.gravity]
    for i, b in enumerate(model.bodies):                     # outward
        k = model.idx[i]
        Vp, Ap = (V[b.parent], A[b.parent]) if b.parent >= 0 else (np.zeros(6), A0)
        S[:, k] = Ad(T[i]) @ b.S
        vJ = S[:, k] @ v[k]
        V[i] = Vp + vJ
        A[i] = Ap + S[:, k] @ a[k] + ad(V[i]) @ vJ
        dS[:, k] = ad(Vp) @ S[:, k]                          # the screw's rate, moved by the parent
        ddS[:, k] = ad(Ap) @ S[:, k] + ad(Vp) @ dS[:, k]
        C[:, k] = dS[:, k] + ad(V[i]) @ S[:, k]
        X = Ad(inv(T[i]))
        I[i] = X.T @ b.G @ X
        h = I[i] @ V[i]
        F[i] = I[i] @ A[i] - ad(V[i]).T @ h
        B[i] = dual_bracket(h) - ad(V[i]).T @ I[i] - I[i] @ ad(V[i])
    dq, dv = np.zeros((nv, nv)), np.zeros((nv, nv))
    for i in reversed(range(n)):                             # inward: I, B, F of whole subtrees
        k = model.idx[i]
        Fq = I[i] @ ddS[:, k] + B[i] @ dS[:, k]              # wrench change when joint i moves
        Fv = I[i] @ C[:, k] + B[i] @ S[:, k]
        Fq_above = Fq + dual_bracket(F[i]) @ S[:, k]         # ancestors also see F[i] turn
        dq[k, k], dv[k, k] = S[:, k].T @ Fq, S[:, k].T @ Fv
        SI, SB = S[:, k].T @ I[i], S[:, k].T @ B[i]
        p = model.bodies[i].parent
        while p >= 0:
            j = model.idx[p]
            dq[j, k], dv[j, k] = S[:, j].T @ Fq_above, S[:, j].T @ Fv
            dq[k, j] = SI @ ddS[:, j] + SB @ dS[:, j]
            dv[k, j] = SI @ C[:, j] + SB @ S[:, j]
            p = model.bodies[p].parent
        p = model.bodies[i].parent
        if p >= 0:
            I[p], B[p], F[p] = I[p] + I[i], B[p] + B[i], F[p] + F[i]
    return dq, dv


def aba_derivatives(model, q, v, tau):
    """a = aba(q, v, tau) with da/dq, da/dv and da/dtau."""
    a = aba(model, q, v, tau)
    dq, dv = rnea_derivatives(model, q, v, a)
    Minv = np.linalg.inv(crba(model, q))
    return a, -Minv @ dq, -Minv @ dv, Minv


def right_jacobian(xi):
    """exp(xi + d) = exp(xi) exp(right_jacobian(xi) @ d) to first order; the series of lecture 3."""
    out, term = np.eye(6), np.eye(6)
    for k in range(2, 40):
        term = -term @ ad(xi) / k
        out = out + term
        if np.abs(term).max() < 1e-16:
            break
    return out


def step_derivatives(model, q, v, tau, h):
    """The matrices of one simulate.rkmk4 step under constant tau: dx' = A dx + B dtau.

    The step, differentiated line by line. Each table has columns for (dq, dv, dtau).
    """
    n = model.nv
    dq0, dv0 = np.eye(n, 3 * n), np.eye(n, 3 * n, n)
    free = [s for b, s in zip(model.bodies, model.idx) if b.free]

    def shifted(theta, dtheta):
        """Tangent change of integrate(q, theta) when q and theta change."""
        out = dq0 + dtheta
        for s in free:
            out[s] = Ad(exp6(-theta[s])) @ dq0[s] + right_jacobian(theta[s]) @ dtheta[s]
        return out

    def rate(theta, dtheta, w, dw):
        """The function `rate` of rkmk4, with its derivatives."""
        a, aq, av, at = aba_derivatives(model, model.integrate(q, theta), w, tau)
        da = aq @ shifted(theta, dtheta) + av @ dw
        da[:, 2 * n:] += at
        d, dd = w.copy(), dw.copy()
        for s in free:
            K, X = ad(theta[s]), ad(w[s])
            d[s] = w[s] + K @ w[s] / 2 + K @ K @ w[s] / 12
            dd[s] = ((np.eye(6) + K / 2 + K @ K / 12) @ dw[s]
                     - (X / 2 + (ad(K @ w[s]) + K @ X) / 12) @ dtheta[s])
        return d, dd, a, da

    theta, dtheta, w, dw = np.zeros(n), np.zeros((n, 3 * n)), v, dv0
    move, dmove, dv1 = np.zeros(n), np.zeros((n, 3 * n)), dv0.copy()
    for ahead, share in ((h / 2, h / 6), (h / 2, h / 3), (h, h / 3), (0, h / 6)):
        d, dd, a, da = rate(theta, dtheta, w, dw)
        move, dmove, dv1 = move + share * d, dmove + share * dd, dv1 + share * da
        theta, dtheta, w, dw = ahead * d, ahead * dd, v + ahead * a, dv0 + ahead * da
    both = np.vstack([shifted(move, dmove), dv1])
    return both[:, :2 * n], both[:, 2 * n:]
