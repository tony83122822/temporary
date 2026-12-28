"""Iterative LQR with control limits, and model predictive control on top of it."""
from dataclasses import dataclass
import numpy as np
from .derivatives import right_jacobian, step_derivatives
from .lie import inv, log6
from .simulate import rkmk4


@dataclass
class Task:
    """Least-squares cost over a horizon of steps of h seconds.

    State weights are 2 nv numbers: position part, then velocity.
    """
    motors: list             # the velocity indices that the controls drive
    goal: object             # goal(i) gives the wanted (q, v, u) of step i
    running: np.ndarray      # state weights, per second
    final: np.ndarray        # state weights at the last step
    effort: np.ndarray       # control weights, per second
    low: np.ndarray
    high: np.ndarray
    h: float

    def torque(self, model, u):
        tau = np.zeros(model.nv)
        tau[self.motors] = u
        return tau


def state_error(model, q, v, q_goal, v_goal):
    """x minus goal in the tangent space, and its derivative in x."""
    n = model.nv
    e, J = np.r_[np.zeros(n), v - v_goal], np.eye(2 * n)
    for b, s, qi, gi in zip(model.bodies, model.idx, q, q_goal):
        if b.free:
            e[s] = log6(inv(gi) @ qi)
            J[s, s] = np.linalg.inv(right_jacobian(e[s]))
        else:
            e[s] = qi - gi
    return e, J


def box_qp(H, g, low, high):
    """min x'Hx/2 + g'x with low <= x <= high, by projected Newton. Returns x and which entries are free."""
    x = np.clip(np.zeros(len(g)), low, high)
    value = lambda x: x @ H @ x / 2 + g @ x
    for _ in range(50):
        slope = H @ x + g
        free = ~(((x <= low) & (slope > 0)) | ((x >= high) & (slope < 0)))
        if not free.any() or np.abs(slope[free]).max() < 1e-10 * max(1, np.abs(g).max()):
            break
        d = np.zeros(len(g))
        d[free] = -np.linalg.solve(H[np.ix_(free, free)], slope[free])
        for t in 0.5 ** np.arange(27):
            y = np.clip(x + t * d, low, high)
            if value(y) <= value(x) + 0.1 * slope @ (y - x):
                break
        else:
            break
        x = y
    return x, free


def rollout(model, task, old, k=None, K=None, t=0.0):
    """Simulates the controls u + t k + K dx around the old motion. Returns (qs, vs, us) and the cost."""
    qs, vs, us, cost = [old[0][0]], [old[1][0]], [], 0.0
    for i in range(len(old[2]) + 1):
        q_goal, v_goal, u_goal = task.goal(i)
        e, _ = state_error(model, qs[i], vs[i], q_goal, v_goal)
        if i == len(old[2]):
            return (qs, vs, np.array(us)), cost + task.final @ e**2 / 2
        u = old[2][i]
        if k is not None:
            u = u + t * k[i] + K[i] @ state_error(model, qs[i], vs[i], old[0][i], old[1][i])[0]
        us.append(np.clip(u, task.low, task.high))
        cost += task.h / 2 * (task.running @ e**2 + task.effort @ (us[i] - u_goal)**2)
        tau = task.torque(model, us[i])
        q, v = rkmk4(model, qs[i], vs[i], lambda *_: tau, task.h)
        if not np.abs(v).max() < 1e9:                        # it blew up: refused by its cost
            return None, np.inf
        qs.append(q)
        vs.append(v)


def backward(model, task, now, matrices, damping):
    """Riccati along the motion `now`: the best change k and feedback K of every control."""
    qs, vs, us = now
    N, m, h = len(us), len(task.motors), task.h
    k, K = np.zeros((N, m)), np.zeros((N, m, 2 * model.nv))
    e, J = state_error(model, qs[N], vs[N], *task.goal(N)[:2])
    P, p = J.T * task.final @ J, J.T @ (task.final * e)      # cost to go: dx'P dx/2 + p'dx
    for i in reversed(range(N)):
        A, B = matrices[i]
        q_goal, v_goal, u_goal = task.goal(i)
        e, J = state_error(model, qs[i], vs[i], q_goal, v_goal)
        Qx = h * J.T @ (task.running * e) + A.T @ p
        Qu = h * task.effort * (us[i] - u_goal) + B.T @ p
        Qxx = h * J.T * task.running @ J + A.T @ P @ A
        Qux = B.T @ P @ A
        Quu = h * np.diag(task.effort) + B.T @ P @ B
        H = Quu + damping * np.eye(m)
        k[i], free = box_qp(H, Qu, task.low - us[i], task.high - us[i])
        if free.any():                                       # a motor at its limit gets no feedback
            K[i][free] = -np.linalg.solve(H[np.ix_(free, free)], Qux[free])
        p = Qx + K[i].T @ (Quu @ k[i] + Qu) + Qux.T @ k[i]
        P = Qxx + K[i].T @ Quu @ K[i] + K[i].T @ Qux + Qux.T @ K[i]
        P = (P + P.T) / 2
    return k, K


def ilqr(model, task, q, v, u, iters=100, want_gains=True):
    """Improves the controls u (steps x motors). Returns (qs, vs, us), the gains K and the costs.

    The best feedback around the result is us[i] + K[i] @ state_error(x, x[i]).
    """
    def linearised(now):
        pairs = [step_derivatives(model, qi, vi, task.torque(model, ui), task.h)
                 for qi, vi, ui in zip(*now)]
        return [(A, B[:, task.motors]) for A, B in pairs]

    now, cost = rollout(model, task, ([q], [v], np.asarray(u, float)))
    history, damping = [cost], 0.0
    for _ in range(iters):
        matrices, better = linearised(now), False
        while not better and damping < 1e6:
            k, K = backward(model, task, now, matrices, damping)
            for t in 0.5 ** np.arange(14):                   # the first step that helps
                new, cost = rollout(model, task, now, k, K, t)
                better = cost < history[-1]
                if better:
                    break
            if better:
                damping = damping / 10 if damping > 1e-6 else 0.0
            else:
                damping = max(10 * damping, 1e-6)
        if not better:                                       # nothing helps: this is the minimum
            break
        now = new
        history.append(cost)
        if history[-2] - cost < 1e-7 * history[-2]:
            break
    # The last gains belong to the motion before the last one, and may be damped: compute them again.
    K = backward(model, task, now, linearised(now), 0.0)[1] if want_gains else None
    return now, K, history


def mpc(model, task, q, v, plan, iters=1):
    """Improves the plan from the state now. Returns the control to apply and the plan for the next tick."""
    (_, _, u), _, _ = ilqr(model, task, q, v, plan, iters, want_gains=False)
    return u[0], np.vstack([u[1:], u[-1:]])
