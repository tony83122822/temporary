"""Contact points against planes, and one solver for two friction laws."""
from dataclasses import dataclass
import numpy as np
from .dynamics import body_jacobian, fk
from .lie import hat


@dataclass
class Plane:
    """The solid is where normal . x < offset."""
    normal: np.ndarray
    offset: float = 0.0
    mu: float = 0.6

    def frame(self):
        """Columns: tangent 1, tangent 2, normal."""
        n = self.normal / np.linalg.norm(self.normal)
        t = np.cross(n, [0, 1, 0] if abs(n[1]) < 0.9 else [1, 0, 0])
        t /= np.linalg.norm(t)
        return np.column_stack([t, np.cross(n, t), n])


def contact_jacobian(model, q, i, point, C, T=None):
    """3 x nv: velocity of `point` (fixed in body i) in the contact frame C."""
    T = fk(model, q)[i] if T is None else T
    return C.T @ T[:3, :3] @ np.c_[-hat(point), np.eye(3)] @ body_jacobian(model, q, i)


def detect(model, q, points, plane, margin=0.01):
    """points: list of (body index, point in body frame). Returns J, gaps."""
    poses, C, rows, gaps = fk(model, q), plane.frame(), [], []
    for i, r in points:
        x = poses[i][:3, :3] @ r + poses[i][:3, 3]
        gap = C[:, 2] @ x - plane.offset
        if gap < margin:
            rows.append(contact_jacobian(model, q, i, r, C, poses[i]))
            gaps.append(gap)
    return (np.vstack(rows) if rows else np.zeros((0, model.nv))), np.array(gaps)


def project_cone(f, mu):
    """Closest point to f = (t1, t2, n) in the cone |f_t| <= mu * f_n."""
    t, n = np.linalg.norm(f[:2]), f[2]
    if t <= mu * n:
        return f
    if mu * t <= -n:
        return np.zeros(3)
    n_new = (n + mu * t) / (1 + mu**2)
    return np.r_[f[:2] * (mu * n_new / t), n_new]


def solve_contacts(A, b, mu, law="coulomb", iters=200, tol=1e-10, f0=None):
    """Projected Gauss-Seidel. A f + b is the contact velocity after the impulse f.

    law="coulomb": non-convex Coulomb friction (NCP), normal then tangent.
    law="convex":  min 1/2 f'Af + b'f over the cones (CCP), a convex problem.
    """
    f = np.zeros(len(b)) if f0 is None else f0.copy()
    for _ in range(iters):
        change = 0.0
        for k in range(0, len(b), 3):
            s, old = slice(k, k + 3), f[k:k + 3].copy()
            Akk = A[s, s]
            if law == "convex":
                g = A[s] @ f + b[s]
                f[s] = project_cone(old - g / np.linalg.eigvalsh(Akk)[-1], mu)
            else:
                f[k + 2] = max(0.0, old[2] - (A[k + 2] @ f + b[k + 2]) / Akk[2, 2])
                g = A[k:k + 2] @ f + b[k:k + 2]
                t = f[k:k + 2] - g / np.linalg.eigvalsh(Akk[:2, :2])[-1]
                size, limit = np.linalg.norm(t), mu * f[k + 2]
                f[k:k + 2] = t if size <= limit else t * (limit / size)
            change = max(change, np.abs(f[s] - old).max())
        if change < tol:
            break
    return f
