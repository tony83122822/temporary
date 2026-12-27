"""Controllers written on top of the dynamics functions."""
import numpy as np
from .contact import solve_contacts
from .dynamics import aba, aba_rates, bias, rnea, rnea_rates
from .lie import exp3, hat, log3


def computed_torque(model, q, v, qd, vd, ad_, Kp, Kd):
    """Feedback linearisation: rnea evaluated at a corrected acceleration."""
    e = np.array(qd) - np.array(q)
    return rnea(model, q, v, ad_ + Kd * (vd - v) + Kp * e)


def gravity_pd(model, q, v, qd, Kp, Kd):
    e = np.array(qd) - np.array(q)
    return Kp * e - Kd * v + bias(model, q, np.zeros(model.nv))


def elastic_feedforward(model, ref, K, B):
    """Motor angle, speed and torque that carry springy joints along ref = (q, v, a, jerk, snap)."""
    tau, dtau, ddtau = rnea_rates(model, ref[0], ref[1:])
    return ref[0] + tau / K, ref[1] + dtau / K, tau + B * (ref[2] + ddtau / K)


def snap_feedback(model, q, v, theta, omega, ref, K, B, pole):
    """Feedback linearisation through springs: joint errors decay like exp(-pole t)."""
    a, j = aba_rates(model, q, v, [K * (theta - q), K * (omega - v)])
    snap = (ref[4] + 4 * pole * (ref[3] - j) + 6 * pole**2 * (ref[2] - a)
            + 4 * pole**3 * (ref[1] - v) + pole**4 * (ref[0] - q))
    tau, _, ddtau = rnea_rates(model, q, [v, a, j, snap])
    return tau + B * (a + ddtau / K)


def attitude(R, w, Rd, I, kp, kw):
    """Geometric PD on SO(3) for a set-point Rd. Body-frame torque."""
    e = log3(Rd.T @ R)
    return -kp * e - kw * w + np.cross(w, I @ w)


def distribute(points, wrench, mu, eps=1e-6, iters=2000):
    """Contact forces in friction cones whose total (moment, force) is `wrench`.

    points are relative to the moment centre, on flat ground (normal = z).
    Least squares over cones: the same convex problem as the contact solver.
    """
    W = np.vstack([np.hstack([hat(p) for p in points]),
                   np.hstack([np.eye(3)] * len(points))])
    A = W.T @ W + eps * np.eye(W.shape[1])
    return solve_contacts(A, -W.T @ wrench, mu, "convex", iters).reshape(-1, 3)


def linearise(model, q, v, tau, B, eps=1e-5):
    """xdot = A x + B u around an equilibrium; x = (tangent offset, dv)."""
    n = model.nv
    A = np.zeros((2 * n, 2 * n))
    A[:n, n:] = np.eye(n)
    for k in range(n):
        d = np.zeros(n)
        d[k] = eps
        A[n:, k] = (aba(model, model.integrate(q, d), v, tau)
                    - aba(model, model.integrate(q, -d), v, tau)) / (2 * eps)
        A[n:, n + k] = (aba(model, q, v + d, tau) - aba(model, q, v - d, tau)) / (2 * eps)
    base = aba(model, q, v, tau)
    Bx = np.vstack([np.zeros_like(B),
                    np.column_stack([aba(model, q, v, tau + b) - base for b in B.T])])
    return A, Bx


def dlqr(A, B, Q, R, h, iters=20000):
    """Discrete LQR by Riccati iteration after a simple Euler discretisation."""
    Ad_, Bd = np.eye(len(A)) + h * A, h * B
    P = Q.copy()
    for _ in range(iters):
        K = np.linalg.solve(R + Bd.T @ P @ Bd, Bd.T @ P @ Ad_)
        Pn = Q + Ad_.T @ P @ (Ad_ - Bd @ K)
        if np.abs(Pn - P).max() < 1e-9 * np.abs(Pn).max():
            break
        P = Pn
    return K
