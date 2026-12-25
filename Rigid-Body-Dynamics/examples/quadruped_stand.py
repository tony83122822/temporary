"""Capstone: a quadruped torso follows a moving pose on frictional ground.

Control:  SE(3) error -> desired torso wrench -> foot forces in cones -> joint torques.
Physics:  rnea + crba + projected Gauss-Seidel contacts + exp-map integration.
"""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).parents[1]))
import numpy as np
from rbd import control, dynamics as dyn, lie, robots
from rbd.contact import Plane, contact_jacobian
from rbd.simulate import step

model, feet = robots.quadruped()
bend, h = 0.7, 0.002
q = [lie.trans(0, 0, 0.5 * np.cos(bend))] + [0.0, bend, -2 * bend] * 4
v = np.zeros(model.nv)
plane = Plane(np.array([0, 0, 1.0]), 0.0, mu=0.6)
MU_CONTROL = 0.4                                  # plan inside the true cone
total = sum(b.G[5, 5] for b in model.bodies)


def target(t):
    """Sway sideways, bob and yaw."""
    s = np.sin(2 * np.pi * 0.5 * t) * min(1, t)
    T = lie.trans(0, 0.04 * s, 0.36 + 0.02 * s)
    T[:3, :3] = lie.exp3(np.array([0, 0.10 * s, 0.15 * s]))
    return T


def controller(q, v, Td):
    R, p = q[0][:3, :3], q[0][:3, 3]
    w, u = R @ v[:3], R @ v[3:6]                  # world-frame velocities
    I = R @ np.diag([.35, .55, .75]) @ R.T        # rough inertia, legs included
    force = total * (150 * (Td[:3, 3] - p) - 20 * u + [0, 0, 9.81])
    moment = I @ (200 * lie.log3(Td[:3, :3] @ R.T) - 25 * w)
    poses = dyn.fk(model, q)
    com = sum(b.G[5, 5] * (T[:3, :3] @ np.array([b.G[2, 4], b.G[0, 5], b.G[1, 3]])
              / b.G[5, 5] + T[:3, 3]) for b, T in zip(model.bodies, poses)) / total
    arms = [poses[i][:3, :3] @ r + poses[i][:3, 3] - com for i, r in feet]
    f = control.distribute(arms, np.r_[moment, force], MU_CONTROL, 1e-4, 60)
    tau = -sum(contact_jacobian(model, q, i, r, np.eye(3), poses[i]).T @ fk
               for (i, r), fk in zip(feet, f))
    leg_gravity = dyn.bias(model, q, 0 * v)
    tau = tau + leg_gravity
    tau[:6] = 0                                   # nobody pushes the torso directly
    return tau


if __name__ == "__main__":
    foot0 = [T[:3, :3] @ r + T[:3, 3] for (i, r) in feet for T in [dyn.fk(model, q)[i]]]
    worst = 0
    for k in range(2000):
        Td = target(k * h)
        q, v, f = step(model, q, v, controller(q, v, Td), h, feet, plane, iters=50)
        err = lie.log6(lie.inv(Td) @ q[0])
        if k * h > 1:
            worst = np.maximum(worst, [np.linalg.norm(err[:3]), np.linalg.norm(err[3:])])
        if k % 250 == 0:
            print(f"t={k*h:4.1f}  height {q[0][2,3]:.3f}  contacts {len(f)//3}  "
                  f"error {np.linalg.norm(err[:3]):.3f} rad {np.linalg.norm(err[3:]):.3f} m")
    foot1 = [T[:3, :3] @ r + T[:3, 3] for (i, r) in feet for T in [dyn.fk(model, q)[i]]]
    print("largest error after 1 s:", worst.round(4), "rad, m")
    print("largest foot drift:", max(np.linalg.norm(a - b) for a, b in zip(foot0, foot1)).round(5), "m")
