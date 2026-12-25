"""Time stepping."""
import numpy as np
from .contact import detect, solve_contacts
from .dynamics import aba, bias, crba
from .lie import ad


def step(model, q, v, tau, h, points=(), plane=None, law="coulomb",
         iters=100, beta=0.2, restitution=0.0):
    """One semi-implicit step with contact impulses. Returns q, v, impulses."""
    if plane is None:
        v = v + h * aba(model, q, v, tau)
        return model.integrate(q, h * v), v, None
    M = crba(model, q)
    v_free = v + h * np.linalg.solve(M, tau - bias(model, q, v))
    J, gap = detect(model, q, points, plane)
    f = np.zeros(len(J))
    if len(J):
        MiJt = np.linalg.solve(M, J.T)
        b = J @ v_free
        # allowed approach speed: gap/h when apart, gentle push-out when inside
        b[2::3] += np.where(gap > 0, gap / h, beta * gap / h)
        vn = (J @ v)[2::3]
        b[2::3] += np.where((gap <= 0) & (vn < -0.05), restitution * vn, 0.0)
        f = solve_contacts(J @ MiJt, b, plane.mu, law, iters)
        v_free = v_free + MiJt @ f
    return model.integrate(q, h * v_free), v_free, f


def rkmk4(model, q, v, tau_fn, h):
    """Runge-Kutta-Munthe-Kaas: RK4 in the Lie algebra, one exp at the end."""
    def rate(theta, v):
        qk, d = model.integrate(q, theta), v.copy()
        for b, s in zip(model.bodies, model.idx):
            if b.free:                                   # dexp^-1, to 2nd order
                K = ad(theta[s])
                d[s] = v[s] + K @ v[s] / 2 + K @ K @ v[s] / 12
        return d, aba(model, qk, v, tau_fn(qk, v))

    z = np.zeros(model.nv)
    k1, a1 = rate(z, v)
    k2, a2 = rate(h / 2 * k1, v + h / 2 * a1)
    k3, a3 = rate(h / 2 * k2, v + h / 2 * a2)
    k4, a4 = rate(h * k3, v + h * a3)
    return (model.integrate(q, h / 6 * (k1 + 2 * k2 + 2 * k3 + k4)),
            v + h / 6 * (a1 + 2 * a2 + 2 * a3 + a4))
