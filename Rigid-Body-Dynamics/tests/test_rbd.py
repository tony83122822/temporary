import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).parents[1]))
import numpy as np
from rbd import contact, control, dynamics as dyn, lie, robots, simulate
from rbd.model import FREE, Body, Model, spatial_inertia
rng = np.random.default_rng(0)
close = lambda a, b, tol=1e-9: np.testing.assert_allclose(a, b, atol=tol, rtol=tol)


def series(X, n=40):
    out = term = np.eye(len(X))
    for k in range(1, n):
        term = term @ X / k
        out = out + term
    return out


def random_state(model):
    q = [lie.exp6(rng.normal(size=6)) if b.free else rng.normal() for b in model.bodies]
    return q, rng.normal(size=model.nv)


MODELS = [robots.chain(4), robots.arm3(), robots.free_box()[0], robots.quadruped()[0]]


def test_exp_matches_series_and_log_inverts():
    for scale in (1e-9, 1e-4, 1e-2, 1.0):
        xi = rng.normal(size=6) * scale
        X = np.zeros((4, 4)); X[:3, :3] = lie.hat(xi[:3]); X[:3, 3] = xi[3:]
        close(lie.exp6(xi), series(X))
        close(lie.log6(lie.exp6(xi)), xi)
    for eps in (0, 1e-8, 1e-5, 1e-3, 1e-2):
        w = np.array([1, -2, .5]); w *= (np.pi - eps) / np.linalg.norm(w)
        close(lie.exp3(lie.log3(lie.exp3(w))), lie.exp3(w), 1e-7)


def test_adjoint_identities():
    a, b = rng.normal(size=6), rng.normal(size=6)
    close(lie.Ad(lie.exp6(a)), series(lie.ad(a)))
    close(lie.ad(a) @ b, -lie.ad(b) @ a)
    T = lie.exp6(a)
    close(T @ lie.exp6(b) @ lie.inv(T), lie.exp6(lie.Ad(T) @ b))


def test_two_link_matches_textbook_lagrangian():
    l, m, g = 1.0, 1.0, 9.81
    model = robots.chain(2, l, m)
    q1, q2, v1, v2 = .4, -1.1, .7, 1.3
    c, Ic = l / 2, m * l**2 / 12
    M = np.array([[2*Ic + m*c*c + m*(l*l + c*c + 2*l*c*np.cos(q2)), Ic + m*(c*c + l*c*np.cos(q2))],
                  [Ic + m*(c*c + l*c*np.cos(q2)), Ic + m*c*c]])
    s = m*l*c*np.sin(q2)
    h = np.array([-s*(2*v1*v2 + v2*v2) + m*g*c*np.sin(q1) + m*g*(l*np.sin(q1) + c*np.sin(q1+q2)),
                  s*v1*v1 + m*g*c*np.sin(q1+q2)])
    close(dyn.crba(model, [q1, q2]), M)
    close(dyn.bias(model, [q1, q2], np.array([v1, v2])), h)


def test_algorithms_agree():
    for model in MODELS:
        q, v = random_state(model); a = rng.normal(size=model.nv)
        fx = [rng.normal(size=6) for _ in model.bodies]
        tau = dyn.rnea(model, q, v, a, fx)
        close(dyn.aba(model, q, v, tau, fx), a, 1e-8)
        close(dyn.crba(model, q) @ a + dyn.bias(model, q, v, fx), tau, 1e-8)
        cols = [dyn.rnea(model, q, 0*v, e, gravity=False) for e in np.eye(model.nv)]
        close(np.array(cols).T, dyn.crba(model, q), 1e-9)


def test_rates_match_a_pendulum():
    # one rod: tau = I a + w sin q
    q, v, a, j, s = .7, 1.3, -2.1, 3.4, -5.2; I, w = 1/3, 9.81/2
    close(dyn.rnea_rates(robots.chain(1), [q], [[v], [a], [j], [s]])[:, 0],
          [I*a + w*np.sin(q), I*j + w*np.cos(q)*v, I*s + w*(np.cos(q)*a - np.sin(q)*v*v)])


def test_rates_are_time_derivatives():
    # v(t) is a cubic; q(t) follows it by many small midpoint steps
    h, small = 1e-3, 50
    for model in MODELS:
        q, _ = random_state(model); R = rng.normal(size=(4, model.nv))
        at = lambda t: [sum(R[m] * t**(m-k) / np.prod(np.arange(1., m-k+1)) for m in range(k, 4)) for k in range(4)]
        def torque(t):
            x = q
            for i in range(small):
                x = model.integrate(x, t/small * at((i + .5) * t/small)[0])
            return dyn.rnea_rates(model, x, at(t))
        tau, up, down = torque(0), torque(h), torque(-h)
        close(tau[0], dyn.rnea(model, q, R[0], R[1]))
        for k in range(2):
            close((up[k] - down[k]) / (2*h), tau[k+1], 1e-3 * max(1, np.abs(tau[k+1]).max()))
        close(dyn.aba_rates(model, q, R[0], tau), R[1:], 1e-7)


def test_jacobian_is_derivative_of_fk():
    for model in MODELS:
        q, v = random_state(model); i = len(model.bodies) - 1; e = 1e-6
        a, b = [dyn.fk(model, model.integrate(q, s*e*v))[i] for s in (-1, 1)]
        close(lie.log6(lie.inv(a) @ b) / (2*e), dyn.body_jacobian(model, q, i) @ v, 1e-6)


def test_power_balance():
    for model in MODELS:
        q, v = random_state(model); tau = rng.normal(size=model.nv)
        a, e = dyn.aba(model, q, v, tau), 1e-5
        E = [dyn.energy(model, model.integrate(q, s*e*v), v + s*e*a) for s in (-1, 1)]
        close((E[1] - E[0]) / (2*e), tau @ v, 1e-5)


def rkmk_error(model, q, v, n, T=1.0):
    for _ in range(n):
        q, v = simulate.rkmk4(model, q, v, lambda q, v: np.zeros(model.nv), T/n)
    return q, v


def test_rkmk4_is_fourth_order():
    G = spatial_inertia(1, np.diag([1, 2, 3.]), (.1, .2, 0))
    model = Model([Body(-1, np.eye(4), FREE, G)])
    v = np.array([1, 2, .5, .3, 0, -.2]); ref = rkmk_error(model, [np.eye(4)], v, 640)
    err = [np.linalg.norm(lie.log6(lie.inv(ref[0][0]) @ rkmk_error(model, [np.eye(4)], v, n)[0][0]))
           for n in (20, 40)]
    assert 3.7 < np.log2(err[0]/err[1]) < 4.4, err


def test_free_flight_conserves_momentum():
    model = Model([Body(-1, np.eye(4), FREE, spatial_inertia(1, np.diag([1, 2, 3.]), (.1, .2, 0)))], np.zeros(3))
    v = np.array([1, 2, .5, .3, 0, -.2]); G = model.bodies[0].G
    p = lambda q, v: lie.Ad(lie.inv(q[0])).T @ G @ v
    q1, v1 = rkmk_error(model, [np.eye(4)], v, 400, 4.0)
    close(p(q1, v1), p([np.eye(4)], v), 1e-7)


def slope(theta, mu, law, T=1.0, h=.005):
    model, pts = robots.free_box()
    R = lie.exp3(np.array([0, theta, 0]))      # tilts so that +x points downhill
    q = [np.eye(4)]; q[0][:3, :3] = R; q[0][:3, 3] = R @ [0, 0, .1]
    plane = contact.Plane(R[:, 2], 0., mu); v = np.zeros(6)
    for _ in range(int(T/h)):
        q, v, f = simulate.step(model, q, v, np.zeros(6), h, pts, plane, law, 500)
    return v, R.T @ q[0][:3, 3], f.reshape(-1, 3)


def test_box_sticks_and_slides_on_slope():
    g = 9.81
    for law in ("coulomb", "convex"):
        v, p, _ = slope(.4, .6, law)            # tan(.4) = .423 < .6 sticks
        assert np.abs(v).max() < 1e-6 and abs(p[0]) < 1e-6
    v, p, _ = slope(.6, .3, "coulomb")
    close(v[3], g*(np.sin(.6) - .3*np.cos(.6)), 1e-4)
    assert abs(p[2] - .1) < 1e-4


def test_convex_law_lifts_a_sliding_contact():
    # one particle-like contact: A = I, sliding at 1 m/s, pressed by a gravity impulse
    b = np.array([1., 0, -.05])
    f = contact.solve_contacts(np.eye(3), b, .5, "convex"); u = f + b
    close(u[2], .5*np.linalg.norm(u[:2]), 1e-6)
    f = contact.solve_contacts(np.eye(3), b, .5, "coulomb"); u = f + b
    close(u[2], 0); close(np.linalg.norm(f[:2]), .5*f[2])


def test_controllers():
    model = robots.arm3(); q, v = [.1, .2, .3], np.zeros(3)
    qd = np.array([.8, .9, -1.2]); h = .002
    for _ in range(1500):
        tau = control.computed_torque(model, q, v, qd, 0*v, 0*v, 100., 20.)
        q, v, _ = simulate.step(model, q, v, tau, h)
    close(np.array(q), qd, 1e-4)
    I = np.diag([1, 2, 3.]); Rd = np.eye(3); R = lie.exp3(np.array([3., .2, 0])); w = np.array([1., -1, 2])
    for _ in range(6000):
        w = w + h*np.linalg.solve(I, control.attitude(R, w, Rd, I, 6, 6) - np.cross(w, I @ w))
        R = R @ lie.exp3(h*w)
    assert np.linalg.norm(lie.log3(R)) < 1e-3


def elastic_error(law, payload=0., K=100., B=.1, T=3., h=1/480):
    """Joint error in degrees, rms over the last second, of arm3 with springs, started 0.1 rad off."""
    model, real = robots.arm3(), robots.arm3()
    real.bodies[2].G = real.bodies[2].G + spatial_inertia(payload, np.zeros((3, 3)), (.4, 0, 0))
    c, A, ph, w = np.array([0, .8, -1]), np.array([.8, .4, .6]), np.array([0, 1., 2]), 2.4
    ref = lambda t: [c*(k == 0) + A * w**k * np.sin(w*t + ph + k*np.pi/2) for k in range(5)]
    def torque(t, q, v, th, om):
        r = ref(t)
        if law == "snap":
            return control.snap_feedback(model, q, v, th, om, r, K, B, 20.)
        thd, omd, u = (control.elastic_feedforward(model, r, K, B) if law == "elastic" else
                       (r[0], r[1], dyn.rnea(model, *r[:3]) + B*r[2]))
        return u + 100*(thd - th) + 10*(omd - om)
    def rate(x, u):
        q, v, th, om = x; tau = K*(th - q)
        return np.array([v, dyn.aba(real, q, v, tau), om, (u - tau)/B])
    q = ref(0)[0] + .1; x = np.array([q, 0*q, q + dyn.bias(model, q, 0*q)/K, 0*q]); err = []
    for i in range(round(T/h)):
        if i*h >= T - 1:
            err.append(np.linalg.norm(ref(i*h)[0] - x[0]))
        u = torque(i*h, *x)
        k1 = rate(x, u); k2 = rate(x + h/2*k1, u); k3 = rate(x + h/2*k2, u); k4 = rate(x + h*k3, u)
        x = x + h/6*(k1 + 2*k2 + 2*k3 + k4)
    return np.degrees(np.sqrt(np.mean(np.square(err))))


def test_elastic_joints_need_the_second_derivative():
    assert elastic_error("rigid") > 3
    assert elastic_error("elastic") < .05
    assert elastic_error("snap") < .05
    assert elastic_error("snap", .1) > 2 * elastic_error("elastic", .1)   # leans harder on the model


def test_unknown_payload_gives_predicted_offset():
    model, real = robots.arm3(), robots.arm3(); Kp, Kd, h = 60., 6., .002
    real.bodies[2].G = real.bodies[2].G + spatial_inertia(1., np.zeros((3, 3)), (.4, 0, 0))
    q, v, qd = [0., .5, -.4], np.zeros(3), np.array([0., .5, -.4])
    for _ in range(3000):
        q, v, _ = simulate.step(real, q, v, control.gravity_pd(model, q, v, qd, Kp, Kd), h)
    missing = dyn.bias(real, q, 0*v) - dyn.bias(model, q, 0*v)
    close(qd - np.array(q), missing / Kp, 1e-5)


def test_force_distribution():
    P = [np.array([x, y, -.3]) for x in (.2, -.2) for y in (.15, -.15)]
    W = np.array([1., 2, .5, 15, 0, 100])
    f = control.distribute(P, W, .5)
    close(sum(np.cross(p, k) for p, k in zip(P, f)), W[:3], 1e-3); close(f.sum(0), W[3:], 1e-3)
    assert (np.linalg.norm(f[:, :2], axis=1) <= .5*f[:, 2] + 1e-9).all()


def test_acrobot_lqr():
    model = robots.chain(2); up = [np.pi, 0.]; h = .005
    A, B = control.linearise(model, up, np.zeros(2), np.zeros(2), np.array([[0], [1.]]))
    K = control.dlqr(A, B, np.diag([10, 10, 1, 1.]), np.eye(1), h)
    q, v = [np.pi + .03, -.03], np.zeros(2)
    for _ in range(3000):
        x = np.r_[np.array(q) - up, v]
        q, v, _ = simulate.step(model, q, v, np.r_[0, -K @ x], h)
    assert np.abs(np.array(q) - up).max() < 1e-3


if __name__ == "__main__":
    import time
    for name, f in list(globals().items()):
        if name.startswith("test_"):
            t = time.time(); f(); print("ok  ", name, f"{time.time()-t:.1f}s")
