import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).parents[1]))
import numpy as np
from rbd import contact, control, derivatives, dynamics as dyn, flexible, held, lie, robots, simulate, trajopt, variational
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


def test_variational_step_is_second_order_and_runs_backwards():
    for model in MODELS:
        q0, tau = model.neutral(), .02 * np.sin(3. * np.arange(model.nv)); v0 = .5 * np.cos(2. * np.arange(model.nv) + 1)
        def after(n, step):
            q, v = q0, v0
            for _ in range(n): q, v = step(q, v, .2 / n)
            return q, v
        ref = after(100, lambda q, v, h: simulate.rkmk4(model, q, v, lambda *_: tau, h))
        run = lambda q, v, h: variational.variational_step(model, q, v, tau, h)
        err = [np.abs(after(n, run)[1] - ref[1]).max() for n in (20, 40)]
        assert 1.85 < np.log2(err[0] / err[1]) < 2.15, err
        q, v = after(10, run)
        for _ in range(10): q, v = variational.variational_step(model, q, -v, tau, .02); v = -v
        close(v, v0, 1e-8)
        for a, b in zip(q, q0): close(a, b, 1e-8)


def test_variational_step_keeps_momentum():
    model = robots.quadruped()[0]; rng_v = np.cos(2. * np.arange(18) + 1)
    q, v, tau = model.neutral(), rng_v, np.r_[np.zeros(6), .05 * np.sin(3. * np.arange(12))]
    p = lambda: lie.Ad(lie.inv(q[0])).T @ (dyn.crba(model, q) @ v)[:6]      # about the world origin
    before, weight = p(), 9.81 * sum(b.G[5, 5] for b in model.bodies)
    for _ in range(25): q, v = variational.variational_step(model, q, v, tau, .02)
    close(p()[2:], before[2:] - np.array([0, 0, 0, .5 * weight]), 1e-10)    # vertical turning, sideways, up


def test_variational_step_has_no_energy_drift():
    model, late = robots.arm3(), []
    for step in (lambda q, v: simulate.rkmk4(model, q, v, lambda *_: np.zeros(3), 1/64),
                 lambda q, v: variational.variational_step(model, q, v, np.zeros(3), 1/64)):
        q, v = [0., .5, .5], np.array([3., 0, 0]); start, off = dyn.energy(model, q, v), 0
        for k in range(2560):
            q, v = step(q, v)
            if k >= 2048: off = max(off, abs(dyn.energy(model, q, v) - start))
        late.append(off)
    assert late[1] < .5 and late[0] > late[1], late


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


def test_held_arm_sags_under_an_unknown_load():
    """The table of errors at rest in lecture 11."""
    model, real = robots.arm3(), robots.arm3(); h, rest = 1/480, np.zeros(3)
    real.bodies[2].G = real.bodies[2].G + spatial_inertia(1., np.zeros((3, 3)), (.4, 0, 0))
    qd = np.array([0, .8, -1.]) + np.array([.8, .4, .6]) * np.sin([0., 1, 2])
    model_law = lambda wn: lambda q, v: control.computed_torque(model, q, v, qd, rest, rest, wn*wn, 2*wn)
    laws = [(14.2, lambda q, v: 60*(qd - q) - 6*v), (6.5, lambda q, v: control.gravity_pd(model, q, v, qd, 60., 6.)),
            (43.5, model_law(10.)), (13.5, model_law(20.)), (3.4, model_law(40.))]
    for degrees, law in laws:
        q, v = qd.copy(), rest
        for _ in range(8*480):
            v = v + h * dyn.aba(real, q, v, law(q, v)); q = q + h * v
        close(np.degrees(np.linalg.norm(qd - q)), degrees, .05)


def test_what_bounds_the_gains():
    """Delay, sampling and elasticity in lecture 11."""
    x = np.sqrt(2 + np.sqrt(5)); L = lambda s, wn: (2*wn*s + wn*wn) / s**2
    close(abs(L(40j*x, 40.)), 1.); close(np.angle(-L(40j*x, 40.)), np.arctan(2*x)); close(np.arctan(2*x)/x, .65, 5e-3)
    close(np.degrees([np.arctan(2*x), np.arctan(2*x) - .4*x]), [76, 29], .5)
    close((np.arctan(2*x) - np.radians(60))/.01/x, 13.9, .05)
    for wn_T, stable in ((.99, True), (1.01, False)):        # held torque, from measured angle and speed
        A, B = np.array([[1, 1], [0, 1.]]), np.array([[.5], [1]])
        assert (abs(np.linalg.eigvals(A - B @ [[wn_T**2, 2*wn_T]])).max() < 1) == stable
    for _ in range(50):
        M, B, K, Kp, Kd = np.exp(rng.normal(size=5))
        motor, link = [B*M, Kd*M, K*(B+M) + Kp*M, K*Kd, K*Kp], [B*M, 0, K*(B+M), K*Kd, K*Kp]
        assert np.roots(motor).real.max() < 0 < np.roots(link).real.max()


def flexible_link(count, L=.5, hub=.002, EI=7e10*.03*.003**3/12, m=2700*.03*.003):
    """Modes of the strip in lecture 11, torque at the hub, and the two angles."""
    K, M = flexible.beam_matrices(np.linspace(0, L, 21), EI, m)
    M[1, 1] += hub
    at_hub, at_tip = np.eye(len(K))[1], np.eye(len(K))[-2] / L
    return (*flexible.modes(K, M, [0], count), at_hub, at_tip)


def test_beam_elements():
    for elements, error in ((1, 5e-3), (4, 5e-5), (20, 1e-6)):
        K, M = flexible.beam_matrices(np.linspace(0, 1, elements + 1), 1., 1.)
        close(flexible.modes(K, M, [0, 1], 1)[0][0] / 1.8751040687**2, 1, error)
    u = np.linalg.solve(K[2:, 2:], np.eye(len(K))[-2][2:])      # force 1 at the tip
    close(u[-2:], [1/3, 1/2], 1e-7)
    close(flexible.beam_matrices([0, .3, 1], 2., 1.)[0] @ [0, 1, .3, 1, 1, 1], 0)   # a rigid turn costs nothing


def test_which_angle_of_a_bending_link():
    w, S, hub, tip = flexible_link(4)
    assert w[0] < 1e-3; close(w[1:], [141.5, 414.4, 1097.1], 1e-3)
    to_hub, to_tip = (hub @ S)**2, (tip @ S) * (hub @ S)
    close(to_hub, [82, 341, 65, 8], .05); close(to_tip, [82, -148, 88, -33], .01)
    close(w[1] * np.sqrt(to_tip[0] / -(to_tip[0] + to_tip[1])), 159, 5e-3)
    def poles(y, Kp, Kd, damping=.01):
        A, B, C = flexible.modal_system(w, S, hub, y, damping)
        return np.linalg.eigvals(A - np.outer(B, np.r_[Kp * (y @ S), Kd * (y @ S)]))
    for Kp, Kd in np.exp(rng.uniform(-3, 3, (50, 2))):
        assert poles(hub, Kp, Kd).real.max() < 0 < poles(tip, Kp, Kd).real.max()
        assert poles(tip, Kp, Kd * 1e-3, 0).real.max() > 0        # without damping no gain is small enough
    for Kd, ratio in ((.1, .18), (.5, .73), (1, .33), (5, .07)):
        p = poles(hub, 5, Kd); p = p[p.imag > 1]; slow = p[abs(p).argmin()]
        close(-slow.real / abs(slow), ratio, .02)
    A, B, C = flexible.modal_system(w, S, hub, tip, .01)
    h, E, x, y = 1e-4, np.eye(8), np.zeros(8), []
    for _ in range(300):
        x = np.linalg.solve(E - h/2*A, (E + h/2*A) @ x + h*B); y.append(C @ x)
    close(np.degrees(min(y)), -.12, .02); close(h * (1 + np.flatnonzero(np.array(y) < 0)[-1]), .018, .03)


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


def differences(f, n, e=1e-6):
    return np.array([(f(e * d) - f(-e * d)) / (2 * e) for d in np.eye(n)]).T


def test_derivatives_match_differences():
    for model in MODELS:
        q, v = random_state(model); a, tau = rng.normal(size=(2, model.nv)); n = model.nv; h = .02
        dq, dv = derivatives.rnea_derivatives(model, q, v, a)
        close(dq, differences(lambda d: dyn.rnea(model, model.integrate(q, d), v, a), n), 1e-6)
        close(dv, differences(lambda d: dyn.rnea(model, q, v + d, a), n), 1e-6)
        _, aq, av, at = derivatives.aba_derivatives(model, q, v, tau)
        close(aq, differences(lambda d: dyn.aba(model, model.integrate(q, d), v, tau), n), 1e-5)
        close(av, differences(lambda d: dyn.aba(model, q, v + d, tau), n), 1e-5)
        close(at, differences(lambda d: dyn.aba(model, q, v, tau + d), n), 1e-5)

        def after(d):
            return simulate.rkmk4(model, model.integrate(q, d[:n]), v + d[n:2*n], lambda *_: tau + d[2*n:], h)
        q1, v1 = after(np.zeros(3*n))
        close(np.hstack(derivatives.step_derivatives(model, q, v, tau, h)),
              differences(lambda d: trajopt.state_error(model, *after(d), q1, v1)[0], 3*n), 1e-6)


def test_box_qp_meets_the_optimality_conditions():
    for _ in range(50):
        X = rng.normal(size=(4, 4)); H, g = X @ X.T + .1*np.eye(4), 3*rng.normal(size=4)
        x, _ = trajopt.box_qp(H, g, -np.ones(4), np.ones(4)); slope = H @ x + g
        # zero slope inside; at a bound the slope pushes outward
        close(np.clip(x - slope, -1, 1), x, 1e-7)


def test_ilqr_swings_up_within_the_limit_and_its_gains_help():
    model, h, N = robots.chain(1), .05, 60          # holding this rod level takes 4.9 N m
    task = trajopt.Task([0], lambda i: ([np.pi], np.zeros(1), np.zeros(1)), np.array([.1, .1]),
                        np.array([500., 50]), np.array([.1]), np.array([-2.]), np.array([2.]), h)
    (qs, vs, us), K, cost = trajopt.ilqr(model, task, [0.], np.zeros(1), np.zeros((N, 1)), 60)
    assert np.abs(us).max() <= 2 and abs(qs[-1][0] - np.pi) < .02, qs[-1]
    assert (np.diff(cost) < 0).all()

    def miss(feedback):
        q, v = [.05], np.zeros(1)
        for i in range(N):
            u = us[i] + feedback * K[i] @ trajopt.state_error(model, q, v, qs[i], vs[i])[0]
            q, v = simulate.rkmk4(model, q, v, lambda *_: np.clip(u, -3, 3), h)
        return abs(q[0] - np.pi)
    assert miss(1) < .1 * miss(0), (miss(1), miss(0))


def test_mpc_rights_a_flying_robot():
    G = spatial_inertia(1, np.diag([.0139, .0139, .0267])); model = Model([Body(-1, np.eye(4), FREE, G)])
    hover = np.array([0, 0, 0, 9.81]); goal = np.eye(4)
    task = trajopt.Task([0, 1, 2, 5], lambda i: ([goal], np.zeros(6), hover),
                        np.r_[1, 1, .3, 10, 10, 10, .1, .1, .1, 1, 1, 1],
                        np.r_[5, 5, 1.5, 25, 25, 25, .5, .5, .5, 2.5, 2.5, 2.5], np.array([1, 1, 1, .02]),
                        np.array([-.5, -.5, -.1, 0]), np.array([.5, .5, .1, 25]), 1/30)
    q, v, plan = [lie.exp6(np.array([3., 0, 0, 0, 0, 0]))], np.zeros(6), np.tile(hover, (8, 1))
    for _ in range(75):
        u, plan = trajopt.mpc(model, task, q, v, plan)
        assert (u >= task.low).all() and (u <= task.high).all()
        tau = task.torque(model, u); q, v = simulate.rkmk4(model, q, v, lambda *_: tau, task.h)
    assert np.abs(lie.log6(q[0])).max() < .05, lie.log6(q[0])


def standing_quadruped():
    """A quadruped in motion with its feet near the ground, and two of them held."""
    model, feet = robots.quadruped()
    q = [lie.trans(0, 0, .5*np.cos(.7)) @ lie.exp6(.05*rng.normal(size=6))]
    q += [a + .1*rng.normal() for a in [0, .7, -1.4]*4]
    s = held.Schedule(feet, contact.Plane(np.array([0, 0, 1.]), 0., .4), lambda i: [True, False, False, True])
    return model, q, .3*rng.normal(size=18), np.r_[np.zeros(6), 5*rng.normal(size=12)], s


def test_held_aba_solves_the_big_linear_system():
    model, q, v, tau, s = standing_quadruped(); T = dyn.fk(model, q)
    for points in (s.points[:1], s.points, []):
        a, f = held.held_aba(model, q, v, tau, points)
        J = np.vstack([np.zeros((0, 18))] + [contact.contact_jacobian(model, q, i, r, np.eye(3), T[i]) for i, r in points])
        close(dyn.crba(model, q) @ a + dyn.bias(model, q, v) - J.T @ f.ravel(), tau, 1e-7)
        close(held.point_accelerations(model, q, v, a, points), np.zeros((len(points), 3)), 1e-9)
    # the same point three times: the forces are not unique, the motion is
    once, thrice = (held.held_aba(model, q, v, tau, k*s.points[:1]) for k in (1, 3))
    close(once[0], thrice[0], 1e-8); close(once[1][0], thrice[1].sum(0), 1e-6)


def test_held_step_is_the_simulator_while_feet_stick():
    model, feet = robots.quadruped(); plane = contact.Plane(np.array([0, 0, 1.]), 0., .9)
    q, v = [lie.trans(0, 0, .5*np.cos(.7))] + [0, .7, -1.4]*4, np.zeros(18)
    tau = np.r_[np.zeros(6), dyn.bias(model, q, v)[6:]]; T = dyn.fk(model, q)
    weight = 9.81*sum(b.G[5, 5] for b in model.bodies)
    for i, r in feet:
        tau[6:] -= (contact.contact_jacobian(model, q, i, r, np.eye(3), T[i]).T @ [0, 0, weight/4])[6:]
    s = held.Schedule(feet, plane, lambda i: [True]*4)
    q1, v1, f = held.held_step(model, q, v, tau, .01, s, 0)
    q2, v2, impulse = simulate.step(model, q, v, tau, .01, feet, plane, iters=3000)
    close(v1, v2, 1e-5); close(q1[0], q2[0], 1e-7); close(.01*f.sum(0)[2], impulse[2::3].sum(), 1e-4)


def test_held_step_derivatives():
    model, q, v, tau, s = standing_quadruped(); h, n = .02, 18
    A, B, C, f = held.held_step_derivatives(model, q, v, tau, h, s, 0)

    def after(d):
        return held.held_step(model, model.integrate(q, d[:n]), v + d[n:2*n], tau + d[2*n:], h, s, 0)
    q1, v1, _ = after(np.zeros(3*n))
    close(np.hstack([A, B]), differences(lambda d: trajopt.state_error(model, *after(d)[:2], q1, v1)[0], 3*n), 1e-4)
    close(C, differences(lambda d: after(d)[2].ravel(), 3*n), 3e-2)


def rk4(f, s, h, steps):
    for _ in range(steps):
        k1 = f(s); k2 = f(s + h/2*k1); k3 = f(s + h/2*k2); k4 = f(s + h*k3)
        s = s + h/6*(k1 + 2*k2 + 2*k3 + k4)
    return s


def test_stiff_motor_limits_the_explicit_step():
    """Time constants and step limits of the motor in lecture 8."""
    R, L, K, J, C, Rth = .5, 5e-4, .05, 2e-4, 400., 2.5
    fast, slow = np.sort(-1/np.linalg.eigvals([[-R/L, -K/L], [K/J, 0]]).real)
    close([1e3*fast, 1e3*slow, C*Rth], [1.03, 39, 1000], 5e-3); close([L/R, J*R/K**2], [1e-3, .04])
    close([2*fast*1e3, 2.785*fast*1e3], [2.05, 2.86], 2e-3)

    def rate(s):
        return np.array([(24 - R*s[0] - K*s[1])/L, (K*s[0] - .2)/J, (R*s[0]**2 - (s[2] - 25)/Rth)/C])
    close(rk4(rate, np.array([0, 0, 25.]), .98*2.785*fast, 800)[:2], [4, 440], 1e-3)
    assert abs(rk4(rate, np.array([0, 0, 25.]), 1.02*2.785*fast, 800)[0]) > 1e3
    z = -np.logspace(-3, 6, 200)                             # Radau: the order, and never above 1
    radau = (1 + .4*z + z**2/20)/(1 - .6*z + .15*z**2 - z**3/60)
    assert abs(radau).max() < 1 and abs(radau[-1]) < 1e-5; close(radau[:60], np.exp(z[:60]), 1e-6)


def test_rod_as_a_condition_drifts_unless_led_back():
    """The table of rod lengths in lecture 8."""
    def length_error(a, h):
        def rate(s):
            x, y, u, w = s
            F = (u*u + w*w - 9.81*y + 2*a*(x*u + y*w) + a*a/2*(x*x + y*y - 1))/(x*x + y*y)
            return np.array([u, w, -F*x, -F*y - 9.81])
        return 1e3*abs(np.hypot(*rk4(rate, np.array([1., 0, 0, 0]), h, round(100/h))[:2]) - 1)
    close(length_error(0, 1/64), 22, .01); close(length_error(0, 1/128), 1.3, .05)
    assert length_error(10, 1/64) < .0025 and length_error(10, 1/128) < .00015


if __name__ == "__main__":
    import time
    for name, f in list(globals().items()):
        if name.startswith("test_"):
            t = time.time(); f(); print("ok  ", name, f"{time.time()-t:.1f}s")
