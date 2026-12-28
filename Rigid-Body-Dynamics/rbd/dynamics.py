"""Kinematics and dynamics of a tree of rigid bodies."""
from math import comb
import numpy as np
from .lie import Ad, ad, exp6, inv


def joint_transforms(model, q):
    """T_parent_child for every body: the local product of exponentials."""
    return [b.M @ (qi if b.free else exp6(b.S[:, 0] * qi))
            for b, qi in zip(model.bodies, q)]


def fk(model, q):
    """World pose of every body."""
    out = []
    for b, Tj in zip(model.bodies, joint_transforms(model, q)):
        out.append(Tj if b.parent < 0 else out[b.parent] @ Tj)
    return out


def body_jacobian(model, q, i):
    """6 x nv matrix with V_i = J @ v, the twist in body i's own frame."""
    J, T = np.zeros((6, model.nv)), joint_transforms(model, q)
    X, k = np.eye(6), i                       # X carries twists from k to i
    while k >= 0:
        b = model.bodies[k]
        J[:, model.idx[k]] = X @ b.S
        X = X @ Ad(inv(T[k]))
        k = b.parent
    return J


def rnea(model, q, v, a, f_ext=None, gravity=True):
    """Inverse dynamics: joint forces that produce acceleration a. O(n)."""
    n = len(model.bodies)
    X = [Ad(inv(T)) for T in joint_transforms(model, q)]
    V, A, F = [None] * n, [None] * n, [None] * n
    A0 = np.r_[np.zeros(3), -model.gravity] if gravity else np.zeros(6)
    for i, b in enumerate(model.bodies):                     # outward
        Vp, Ap = (V[b.parent], A[b.parent]) if b.parent >= 0 else (np.zeros(6), A0)
        vJ = b.S @ v[model.idx[i]]
        V[i] = X[i] @ Vp + vJ
        A[i] = X[i] @ Ap + b.S @ a[model.idx[i]] + ad(V[i]) @ vJ
        F[i] = b.G @ A[i] - ad(V[i]).T @ (b.G @ V[i])
        if f_ext is not None:
            F[i] = F[i] - f_ext[i]
    tau = np.zeros(model.nv)
    for i in reversed(range(n)):                             # inward
        b = model.bodies[i]
        tau[model.idx[i]] = b.S.T @ F[i]
        if b.parent >= 0:
            F[b.parent] = F[b.parent] + X[i].T @ F[i]
    return tau


def bias(model, q, v, f_ext=None):
    """Coriolis, centrifugal and gravity terms: rnea with zero acceleration."""
    return rnea(model, q, v, np.zeros(model.nv), f_ext)


def crba(model, q):
    """Joint-space mass matrix by composite rigid bodies."""
    X = [Ad(inv(T)) for T in joint_transforms(model, q)]
    Gc = [b.G.copy() for b in model.bodies]
    M = np.zeros((model.nv, model.nv))
    for i in reversed(range(len(model.bodies))):
        b = model.bodies[i]
        if b.parent >= 0:
            Gc[b.parent] += X[i].T @ Gc[i] @ X[i]
        F, k = Gc[i] @ b.S, i
        M[model.idx[i], model.idx[i]] = b.S.T @ F
        while model.bodies[k].parent >= 0:
            F, k = X[k].T @ F, model.bodies[k].parent
            H = F.T @ model.bodies[k].S
            M[model.idx[i], model.idx[k]] = H
            M[model.idx[k], model.idx[i]] = H.T
    return M


def aba(model, q, v, tau, f_ext=None):
    """Forward dynamics by articulated bodies. O(n), never forms M."""
    n = len(model.bodies)
    X = [Ad(inv(T)) for T in joint_transforms(model, q)]
    V, c, GA, pA = [None] * n, [None] * n, [None] * n, [None] * n
    for i, b in enumerate(model.bodies):                     # 1. velocities out
        vJ = b.S @ v[model.idx[i]]
        V[i] = vJ if b.parent < 0 else X[i] @ V[b.parent] + vJ
        c[i] = ad(V[i]) @ vJ
        GA[i] = b.G.copy()
        pA[i] = -ad(V[i]).T @ (b.G @ V[i])
        if f_ext is not None:
            pA[i] = pA[i] - f_ext[i]
    U, Dinv, u = [None] * n, [None] * n, [None] * n
    for i in reversed(range(n)):                             # 2. inertias in
        b = model.bodies[i]
        U[i] = GA[i] @ b.S
        Dinv[i] = np.linalg.inv(b.S.T @ U[i])
        u[i] = tau[model.idx[i]] - b.S.T @ pA[i]
        if b.parent >= 0:
            Ga = GA[i] - U[i] @ Dinv[i] @ U[i].T
            pa = pA[i] + Ga @ c[i] + U[i] @ Dinv[i] @ u[i]
            GA[b.parent] = GA[b.parent] + X[i].T @ Ga @ X[i]
            pA[b.parent] = pA[b.parent] + X[i].T @ pa
    acc, A = np.zeros(model.nv), [None] * n
    A0 = np.r_[np.zeros(3), -model.gravity]
    for i, b in enumerate(model.bodies):                     # 3. accelerations out
        Ai = X[i] @ (A0 if b.parent < 0 else A[b.parent]) + c[i]
        qdd = Dinv[i] @ (u[i] - U[i].T @ Ai)
        acc[model.idx[i]] = qdd
        A[i] = Ai + b.S @ qdd
    return acc


def leibniz(k, f):
    """k-th derivative of a product: f(j, m) multiplies derivative j of one factor by m of the other."""
    return sum(comb(k, j) * f(j, k - j) for j in range(k + 1))


def rnea_rates(model, q, rates):
    """rnea with time derivatives: rows v, a, da/dt, ... give rows tau, dtau/dt, ..."""
    n, rows = len(model.bodies), len(rates)
    X0 = [Ad(inv(T)) for T in joint_transforms(model, q)]
    A0 = np.r_[np.zeros(3), -model.gravity]
    X, V, A, F = [], [], [], []                              # each entry: a list of derivatives
    for i, b in enumerate(model.bodies):                     # outward
        p, vJ = b.parent, [b.S @ np.asarray(r)[model.idx[i]] for r in rates]
        Xi = [X0[i]]
        for k in range(rows - 1):                            # dX/dt = -ad(vJ) X
            Xi.append(-leibniz(k, lambda j, m: ad(vJ[j]) @ Xi[m]))
        Vi = [vJ[k] + (leibniz(k, lambda j, m: Xi[j] @ V[p][m]) if p >= 0 else 0)
              for k in range(rows)]
        Ai = [leibniz(k, lambda j, m: Xi[j] @ A[p][m]) if p >= 0 else Xi[k] @ A0
              for k in range(rows - 1)]                      # gravity only, seen from body i
        F.append([b.G @ (Vi[k + 1] + Ai[k]) - leibniz(k, lambda j, m: ad(Vi[j]).T @ (b.G @ Vi[m]))
                  for k in range(rows - 1)])
        X.append(Xi), V.append(Vi), A.append(Ai)
    tau = np.zeros((rows - 1, model.nv))
    for i in reversed(range(n)):                             # inward
        b = model.bodies[i]
        for k in range(rows - 1):
            tau[k, model.idx[i]] = b.S.T @ F[i][k]
            if b.parent >= 0:
                F[b.parent][k] = F[b.parent][k] + leibniz(k, lambda j, m: X[i][j].T @ F[i][m])
    return tau


def aba_rates(model, q, v, taus):
    """aba with time derivatives: rows tau, dtau/dt, ... give rows a, da/dt, ..."""
    rates, still = [np.asarray(v, float)], np.zeros(model.nv)
    hold = bias(model, q, still)                             # aba subtracts gravity; add it back
    for k, tau in enumerate(taus):
        rest = rnea_rates(model, q, rates + [still])[k]      # everything but M times the unknown
        rates.append(aba(model, q, still, tau - rest + hold))
    return np.array(rates[1:])


def energy(model, q, v):
    """Kinetic plus potential energy."""
    T, E = fk(model, q), 0.0
    for i, b in enumerate(model.bodies):
        Vi = body_jacobian(model, q, i) @ v
        m = b.G[5, 5]
        com = np.array([b.G[2, 4], b.G[0, 5], b.G[1, 3]]) / m   # from m*hat(c)
        E += 0.5 * Vi @ b.G @ Vi
        E -= m * model.gravity @ (T[i][:3, :3] @ com + T[i][:3, 3])
    return E
