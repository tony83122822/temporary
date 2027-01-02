"""A link that bends: beam elements, their modes, and the modes as a linear system."""
import numpy as np


def beam_matrices(x, EI, m):
    """Stiffness and mass of a beam with nodes x. Unknowns: deflection and slope, node by node."""
    n = 2 * len(x)
    K, M = np.zeros((n, n)), np.zeros((n, n))
    for e, h in enumerate(np.diff(x)):
        s = np.ix_(range(2 * e, 2 * e + 4), range(2 * e, 2 * e + 4))
        size = np.diag([1, h, 1, h])          # a slope acts over the element's length
        K[s] += EI / h**3 * size @ [[12, 6, -12, 6], [6, 4, -6, 2], [-12, -6, 12, -6], [6, 2, -6, 4]] @ size
        M[s] += m * h / 420 * size @ [[156, 22, 54, -13], [22, 4, 13, -3], [54, 13, 156, -22], [-13, -3, -22, 4]] @ size
    return K, M


def modes(K, M, held, count):
    """Lowest frequencies w and shapes S of K s = w^2 M s, with S.T @ M @ S = 1 and the held unknowns at 0."""
    free = np.setdiff1d(np.arange(len(K)), held)
    L = np.linalg.inv(np.linalg.cholesky(M[np.ix_(free, free)]))
    lam, Y = np.linalg.eigh(L @ K[np.ix_(free, free)] @ L.T)
    S = np.zeros((len(K), count))
    S[free] = (L.T @ Y)[:, :count]
    return np.sqrt(np.maximum(lam[:count], 0)), S


def modal_system(w, S, force, measure, damping):
    """x' = A x + B u, y = C x: each mode an oscillator, pushed by force @ S and seen by measure @ S."""
    n = len(w)
    A = np.block([[np.zeros((n, n)), np.eye(n)], [-np.diag(w**2), -np.diag(2 * damping * w)]])
    return A, np.r_[np.zeros(n), force @ S], np.r_[measure @ S, np.zeros(n)]
