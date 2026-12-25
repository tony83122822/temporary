"""SO(3) and SE(3) by hand. Twists are V = (omega, v), wrenches F = (moment, force)."""
import numpy as np


def hat(w):
    """R^3 -> so(3): hat(w) @ x == cross(w, x)."""
    return np.array([[0, -w[2], w[1]], [w[2], 0, -w[0]], [-w[1], w[0], 0.0]])


def vee(W):
    return np.array([W[2, 1], W[0, 2], W[1, 0]])


def _abc(th):
    """sin(t)/t, (1-cos t)/t^2, (t-sin t)/t^3, using series near zero."""
    if th < 1e-3:
        t2 = th * th
        return 1 - t2 / 6, 0.5 - t2 / 24, 1 / 6 - t2 / 120
    return np.sin(th) / th, (1 - np.cos(th)) / th**2, (th - np.sin(th)) / th**3


def exp3(phi):
    """Rodrigues' formula."""
    a, b, _ = _abc(np.linalg.norm(phi))
    P = hat(phi)
    return np.eye(3) + a * P + b * P @ P


def log3(R):
    """Inverse of exp3, with angle in [0, pi]."""
    s = 0.5 * vee(R - R.T)                       # axis * sin(theta)
    c = 0.5 * (np.trace(R) - 1)                  # cos(theta)
    th = np.arctan2(np.linalg.norm(s), c)
    if th < 1e-3:
        return s * (1 + th**2 / 6)
    if np.pi - th > 1e-3:
        return s * th / np.sin(th)
    B = 0.5 * (R + R.T) - c * np.eye(3)          # (1 - cos) * axis axis^T
    k = np.argmax(np.diag(B))
    axis = B[:, k] / np.linalg.norm(B[:, k])
    return th * axis * (-1 if s @ axis < 0 else 1)


def left_jac3(phi):
    """V(phi) = integral_0^1 exp(s*hat(phi)) ds, the left Jacobian of SO(3)."""
    _, b, c = _abc(np.linalg.norm(phi))
    P = hat(phi)
    return np.eye(3) + b * P + c * P @ P


def exp6(xi):
    """se(3) -> SE(3). xi = (phi, rho)."""
    T = np.eye(4)
    T[:3, :3] = exp3(xi[:3])
    T[:3, 3] = left_jac3(xi[:3]) @ xi[3:]
    return T


def log6(T):
    phi = log3(T[:3, :3])
    return np.r_[phi, np.linalg.solve(left_jac3(phi), T[:3, 3])]


def inv(T):
    R, p = T[:3, :3], T[:3, 3]
    out = np.eye(4)
    out[:3, :3], out[:3, 3] = R.T, -R.T @ p
    return out


def Ad(T):
    """6x6 matrix that moves a twist from the frame b to the frame a, T = T_ab."""
    R, p = T[:3, :3], T[:3, 3]
    out = np.zeros((6, 6))
    out[:3, :3] = out[3:, 3:] = R
    out[3:, :3] = hat(p) @ R
    return out


def ad(V):
    """Lie bracket as a matrix: ad(V) @ W == [V, W]."""
    out = np.zeros((6, 6))
    out[:3, :3] = out[3:, 3:] = hat(V[:3])
    out[3:, :3] = hat(V[3:])
    return out


def trans(x, y, z):
    T = np.eye(4)
    T[:3, 3] = x, y, z
    return T
