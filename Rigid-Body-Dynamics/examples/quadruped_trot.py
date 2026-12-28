"""Lecture 12: a quadruped trots by planning its foot forces again 50 times per second.

Decided in advance: which feet stand when. Left to the planner: forces, footholds, balance.
"""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).parents[1]))
import numpy as np
from rbd import dynamics as dyn, lie, robots
from rbd.contact import Plane, contact_jacobian
from rbd.held import Schedule
from rbd.simulate import step
from rbd.trajopt import Task, mpc_on_ground

SPEED, H, HORIZON = 0.4, 1 / 50, 16
SWING, STAND = 9, 1                      # ticks that two legs swing, then that all four stand
BEND = 0.4                               # rad that a swinging thigh bends; its knee bends twice as much
UP = np.array([0, 0, 1.0])
floor, careful = Plane(UP, 0.0, 0.6), Plane(UP, 0.0, 0.4)      # plan inside the true cone

model, feet = robots.quadruped()         # front left, front right, rear left, rear right
stand = [lie.trans(0, 0, 0.5 * np.cos(0.7))] + [0.0, 0.7, -1.4] * 4
rest = dyn.bias(model, stand, np.zeros(model.nv))
own, weight = rest[6:], rest[5]
per_newton = [-contact_jacobian(model, stand, i, r, np.eye(3))[2, 6:] for i, r in feet]


def swing(tick, leg):
    """How far a leg is through its swing, 0 to 1; -1 while it stands. Diagonal legs move together."""
    at, second = tick % (SWING + STAND), tick // (SWING + STAND) % 2 == 1
    return at / SWING if at < SWING and second == (leg in (1, 2)) else -1


def standing(tick):
    return [swing(tick, leg) < 0 for leg in range(4)]


def wanted(tick):
    """Torso ahead at constant speed, swinging legs bent, torques that carry the weight."""
    q, v, on = list(stand), np.zeros(model.nv), standing(tick)
    q[0], v[3] = lie.trans(SPEED * tick * H, 0, 0) @ stand[0], SPEED
    for leg in range(4):
        bend = BEND * np.sin(np.pi * max(0, swing(tick, leg)))
        q[3 * leg + 2] += bend
        q[3 * leg + 3] -= 2 * bend
    return q, v, own + weight / sum(on) * sum(per_newton[leg] for leg in range(4) if on[leg])


# weights on the torso's pose, the joints, the torso's twist and the joint speeds
weights = np.r_[20, 20, 20, 5, 20, 200, [4, 2, 2] * 4, .5, .5, .5, 5, 5, 1, [.02] * 12]


def task(tick):
    """The problem seen from this tick on."""
    return Task(list(range(6, 18)), lambda i: wanted(tick + i), weights, 0.3 * weights, np.full(12, 0.002),
                np.full(12, -40.0), np.full(12, 40.0), H,
                Schedule(feet, careful, lambda i: standing(tick + i), 0.2))


def run(ticks, push=80.0, push_at=150):
    """Trots, with a sideways push of 0.1 s. Yields the state after every tick."""
    q, v = stand, np.zeros(model.nv)
    plan = np.array([wanted(i)[2] for i in range(HORIZON)])
    for tick in range(ticks):
        u, plan = mpc_on_ground(model, task(tick), q, v, plan, 20 if tick == 0 else 1)
        tau = np.r_[np.zeros(6), u]
        if push_at <= tick < push_at + 5:
            tau[3:6] = q[0][:3, :3].T @ [0, push, 0]
        for _ in range(5):               # the simulator knows nothing of the schedule
            q, v, _ = step(model, q, v, tau, H / 5, feet, floor, iters=60)
        yield q, v


if __name__ == "__main__":
    tilt = 0
    for tick, (q, v) in enumerate(run(300)):
        tilt = max(tilt, np.linalg.norm(lie.log3(q[0][:3, :3])))
        if tick % 50 == 49:
            print(f"t={(tick + 1) * H:3.1f}  x {q[0][0, 3]:.2f} m  y {q[0][1, 3]:+.3f} m  height {q[0][2, 3]:.3f} m")
    print(f"largest tilt {tilt:.3f} rad")
