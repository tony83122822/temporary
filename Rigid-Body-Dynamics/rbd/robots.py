"""Ready-made models used in the lectures."""
import numpy as np
from .lie import trans
from .model import FREE, Body, Model, box_inertia, revolute, spatial_inertia


def chain(n=2, l=1.0, m=1.0, axis=(0, 1, 0)):
    """n uniform rods hanging along -z, hinged about y."""
    G = spatial_inertia(m, m * l**2 / 12 * np.diag([1, 1, 0]), (0, 0, -l / 2))
    return Model([Body(i - 1, trans(0, 0, 0 if i == 0 else -l), revolute(axis), G)
                  for i in range(n)])


def arm3():
    """Yaw, shoulder, elbow. Links 0.5 m and 0.4 m along x at q = 0."""
    return Model([
        Body(-1, np.eye(4), revolute((0, 0, 1)),
             spatial_inertia(2.0, np.diag([.02, .02, .01]), (0, 0, .2))),
        Body(0, trans(0, 0, 0.4), revolute((0, -1, 0)),
             spatial_inertia(1.5, box_inertia(1.5, .5, .06, .06), (.25, 0, 0))),
        Body(1, trans(0.5, 0, 0), revolute((0, -1, 0)),
             spatial_inertia(1.0, box_inertia(1.0, .4, .05, .05), (.2, 0, 0)))])


def free_box(m=1.0, size=(0.4, 0.3, 0.2)):
    model = Model([Body(-1, np.eye(4), FREE,
                        spatial_inertia(m, box_inertia(m, *size)))])
    s = np.array(size) / 2
    corners = [(0, s * [x, y, z]) for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)]
    return model, corners


def quadruped():
    """Floating torso with four 3-joint legs and point feet. 18 degrees of freedom."""
    bodies = [Body(-1, np.eye(4), FREE,
                   spatial_inertia(8.0, box_inertia(8.0, .5, .25, .12)))]
    feet, thigh, shank = [], 0.25, 0.25
    for sx in (1, -1):
        for sy in (1, -1):
            k = len(bodies)
            bodies += [
                Body(0, trans(sx * .22, sy * .14, 0), revolute((1, 0, 0)),
                     spatial_inertia(.4, np.eye(3) * 4e-4)),
                Body(k, trans(0, sy * .05, 0), revolute((0, 1, 0)),
                     spatial_inertia(.6, box_inertia(.6, .04, .04, thigh), (0, 0, -thigh / 2))),
                Body(k + 1, trans(0, 0, -thigh), revolute((0, 1, 0)),
                     spatial_inertia(.2, box_inertia(.2, .03, .03, shank), (0, 0, -shank / 2)))]
            feet.append((k + 2, np.array([0, 0, -shank])))
    return Model(bodies), feet
