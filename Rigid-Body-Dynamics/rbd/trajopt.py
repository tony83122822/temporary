"""Iterative LQR with control limits, and model predictive control on top of it, in the air and on the ground."""
from dataclasses import dataclass
import numpy as np
from .derivatives import right_jacobian, step_derivatives
from .held import held_step, held_step_derivatives, outside_cone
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
    schedule: object = None  # a held.Schedule: the step is then held_step instead of rkmk4

    def torque(self, model, u):
        tau = np.zeros(model.nv)
        tau[self.motors] = u
        return tau

    def step(self, model, q, v, u, i):
        """The state after step i, and the cost of contact forces outside their cones."""
        tau, s = self.torque(model, u), self.schedule
        if s is None:
            return *rkmk4(model, q, v, lambda *_: tau, self.h), 0.0
        q, v, f = held_step(model, q, v, tau, self.h, s, i)
        return q, v, self.h * s.weight / 2 * sum(outside_cone(fk, s.plane.normal, s.plane.mu)[0]**2 for fk in f)

    def linearised(self, model, q, v, u, i):
        """A and B of step i, and the cone cost as a residual: r, dr/dx, dr/du, one row per point."""
        tau, s, n = self.torque(model, u), self.schedule, 2 * model.nv
        if s is None:
            A, B = step_derivatives(model, q, v, tau, self.h)
            return A, B[:, self.motors], np.zeros(0), np.zeros((0, n)), np.zeros((0, len(u)))
        A, B, C, f = held_step_derivatives(model, q, v, tau, self.h, s, i)
        cones = [outside_cone(fk, s.plane.normal, s.plane.mu) for fk in f]
        scale = np.sqrt(self.h * s.weight)
        slope = scale * np.array([g @ C[3 * k:3 * k + 3] for k, (_, g) in enumerate(cones)])
        return A, B[:, self.motors], scale * np.array([c for c, _ in cones]), slope[:, :n], slope[:, n:][:, self.motors]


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


def rollout(model, task, old, k=None, K=None, t=0.0, start=None):
    """Simulates the controls u + t k + K dx around the old motion. Returns (qs, vs, us) and the cost.

    It begins where the old motion began, or at start = (q, v).
    """
    q, v = (old[0][0], old[1][0]) if start is None else start
    qs, vs, us, cost = [q], [v], [], 0.0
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
        q, v, outside = task.step(model, qs[i], vs[i], us[i], i)
        cost += outside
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
        A, B, r, rx, ru = matrices[i]
        q_goal, v_goal, u_goal = task.goal(i)
        e, J = state_error(model, qs[i], vs[i], q_goal, v_goal)
        Qx = h * J.T @ (task.running * e) + A.T @ p + rx.T @ r
        Qu = h * task.effort * (us[i] - u_goal) + B.T @ p + ru.T @ r
        Qxx = h * J.T * task.running @ J + A.T @ P @ A + rx.T @ rx
        Qux = B.T @ P @ A + ru.T @ rx
        Quu = h * np.diag(task.effort) + B.T @ P @ B + ru.T @ ru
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

    u may also be a plan ((qs, vs, us), K): the first guess then follows it with its feedback.
    The best feedback around the result is us[i] + K[i] @ state_error(x, x[i]).
    want_gains=False saves one backward pass: K is then that of the last improvement, nearly right.
    """
    def linearised(now):
        return [task.linearised(model, *x, i) for i, x in enumerate(zip(*now))]

    used = u[1] if isinstance(u, tuple) else None
    if isinstance(u, tuple):
        now, cost = rollout(model, task, u[0], np.zeros_like(u[0][2]), u[1], start=(q, v))
    else:
        now, cost = rollout(model, task, ([q], [v], np.asarray(u, float)))
    if now is None:
        raise ArithmeticError("the first guess blows up")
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
        now, used = new, K
        history.append(cost)
        if history[-2] - cost < 1e-7 * history[-2]:
            break
    # The last gains belong to the motion before the last one, and may be damped: compute them again.
    K = backward(model, task, now, linearised(now), 0.0)[1] if want_gains else used
    return now, K, history


def mpc(model, task, q, v, plan, iters=1):
    """Improves the plan from the state now. Returns the control to apply and the plan for the next tick."""
    (_, _, u), _, _ = ilqr(model, task, q, v, plan, iters, want_gains=False)
    return u[0], np.vstack([u[1:], u[-1:]])


def mpc_on_ground(model, task, q, v, plan, iters=1):
    """mpc for a robot on its feet, which falls if it repeats old controls: the plan keeps its feedback.

    Start with an array of controls. Call it with a task whose goal and schedule begin now.
    """
    now, K, _ = ilqr(model, task, q, v, plan, iters, want_gains=False)
    qs, vs, us = now
    extra = np.clip(task.goal(len(us))[2], task.low, task.high)     # the new last step: the goal's controls
    later = [*qs[1:], qs[-1]], [*vs[1:], vs[-1]], np.vstack([us[1:], extra])
    return us[0], (later, np.concatenate([K[1:], 0 * K[:1]]))
