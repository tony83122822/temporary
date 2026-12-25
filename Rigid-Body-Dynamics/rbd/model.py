"""A robot is a list of bodies. Each body hangs from a parent by one joint."""
from dataclasses import dataclass, field
import numpy as np
from .lie import exp6, hat


def spatial_inertia(m, Ic, c=(0, 0, 0)):
    """6x6 inertia about the body frame. Ic is about the centre of mass c."""
    C = hat(np.asarray(c, float))
    G = np.zeros((6, 6))
    G[:3, :3] = np.asarray(Ic) - m * C @ C
    G[:3, 3:] = m * C
    G[3:, :3] = -m * C
    G[3:, 3:] = m * np.eye(3)
    return G


def box_inertia(m, lx, ly, lz):
    return m / 12 * np.diag([ly**2 + lz**2, lx**2 + lz**2, lx**2 + ly**2])


@dataclass
class Body:
    parent: int          # index of the parent body, -1 for the world
    M: np.ndarray        # pose of this body in its parent when q = 0
    S: np.ndarray        # 6 x n joint screws, written in THIS body's frame
    G: np.ndarray        # 6 x 6 spatial inertia in this body's frame

    @property
    def free(self):
        return self.S.shape[1] == 6


@dataclass
class Model:
    bodies: list
    gravity: np.ndarray = field(default_factory=lambda: np.array([0, 0, -9.81]))

    def __post_init__(self):
        self.idx, k = [], 0
        for b in self.bodies:
            self.idx.append(slice(k, k + b.S.shape[1]))
            k += b.S.shape[1]
        self.nv = k

    def neutral(self):
        return [np.eye(4) if b.free else 0.0 for b in self.bodies]

    def integrate(self, q, dv):
        """q 'plus' dv: ordinary addition for angles, q @ exp(dv) for free bodies."""
        return [qi @ exp6(dv[s]) if b.free else qi + dv[s][0]
                for b, qi, s in zip(self.bodies, q, self.idx)]


def revolute(axis, point=(0, 0, 0)):
    """Screw of a hinge through `point` along `axis`."""
    w = np.asarray(axis, float)
    return np.r_[w, -np.cross(w, point)].reshape(6, 1)


def prismatic(axis):
    return np.r_[np.zeros(3), np.asarray(axis, float)].reshape(6, 1)


FREE = np.eye(6)
