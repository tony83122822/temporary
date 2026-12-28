// Lectures 9 and 12 in plain JavaScript: rbd/derivatives.py, rbd/held.py and rbd/trajopt.py.
{
  const { zeros, eye, T: tr, mul, mv, tmv, add, dot, hat, exp6, log3, inv, Ad, adV, scale, rot, pos, fk, crba, bias, accel, integrate, rk4, cholSolve, act, pointJac, cross, moves } = RBD;
  const ad = V => { const w = hat(V.slice(0, 3)), v = hat(V.slice(3)), o = [0, 0, 0]; return [...w.map(r => [...r, ...o]), ...v.map((r, i) => [...r, ...w[i]])]; };
  const dual = h => { const m = hat(h.slice(0, 3)), f = hat(h.slice(3)); return [...m.map((r, i) => [...r, ...f[i]].map(x => -x)), ...f.map(r => [...r.map(x => -x), 0, 0, 0])]; };
  const sum = (A, B, s = 1) => A.map((r, i) => r.map((x, j) => x + s * B[i][j]));

  function rneaDerivatives(m, q, v, a) {
    const n = m.bodies.length, T = fk(m, q), V = [], A = [], I = [], B = [], F = [], S = [], dS = [], ddS = [], C = [], z = [0, 0, 0, 0, 0, 0], A0 = [0, 0, 0, ...scale(m.g, -1)];
    m.bodies.forEach((b, i) => { const X = Ad(T[i]), Vp = b.parent < 0 ? z : V[b.parent], Ap = b.parent < 0 ? A0 : A[b.parent]; let vJ = z, aJ = Ap;
      b.S.forEach((s, k) => { const c = b.at + k; S[c] = mv(X, s); vJ = add(vJ, S[c], v[c]); aJ = add(aJ, S[c], a[c]); });
      V[i] = add(Vp, vJ); A[i] = add(aJ, adV(V[i], vJ));
      b.S.forEach((_, k) => { const c = b.at + k; dS[c] = adV(Vp, S[c]); ddS[c] = add(adV(Ap, S[c]), adV(Vp, dS[c])); C[c] = add(dS[c], adV(V[i], S[c])); });
      const Y = Ad(inv(T[i])), K = ad(V[i]); I[i] = mul(tr(Y), mul(b.G, Y)); const h = mv(I[i], V[i]), IK = mul(I[i], K);
      F[i] = add(mv(I[i], A[i]), tmv(K, h), -1); B[i] = sum(sum(dual(h), tr(IK), -1), IK, -1); }); // ad(V)' I is the transpose of I ad(V)
    const dq = zeros(m.nv, m.nv), dv = zeros(m.nv, m.nv);
    for (let i = n - 1; i >= 0; i--) { const b = m.bodies[i];
      const own = b.S.map((_, k) => { const c = b.at + k, Fq = add(mv(I[i], ddS[c]), mv(B[i], dS[c])), Fv = add(mv(I[i], C[c]), mv(B[i], S[c]));
        return { c, Fq, Fv, up: add(Fq, mv(dual(F[i]), S[c])), SI: tmv(I[i], S[c]), SB: tmv(B[i], S[c]) }; });
      for (const { c } of own) for (const o of own) { dq[c][o.c] = dot(S[c], o.Fq); dv[c][o.c] = dot(S[c], o.Fv); }
      for (let p = b.parent; p >= 0; p = m.bodies[p].parent) for (let j = m.bodies[p].at; j < m.bodies[p].at + m.bodies[p].n; j++) for (const o of own) {
        dq[j][o.c] = dot(S[j], o.up); dv[j][o.c] = dot(S[j], o.Fv); dq[o.c][j] = dot(o.SI, ddS[j]) + dot(o.SB, dS[j]); dv[o.c][j] = dot(o.SI, C[j]) + dot(o.SB, S[j]); }
      const p = b.parent; if (p >= 0) { I[p] = sum(I[p], I[i]); B[p] = sum(B[p], B[i]); F[p] = add(F[p], F[i]); } }
    return [dq, dv];
  }
  const rightJacobian = x => { const K = ad(x); let out = eye(6), term = out; for (let k = 2; k < 40; k++) { term = mul(term, K).map(r => scale(r, -1 / k)); out = sum(out, term); if (Math.max(...term.flat().map(Math.abs)) < 1e-16) break; } return out; };
  const inverse = A => { const n = A.length, M = A.map((r, i) => [...r, ...eye(n)[i]]); // Gauss-Jordan
    for (let c = 0; c < n; c++) { let p = c; for (let r = c + 1; r < n; r++) if (Math.abs(M[r][c]) > Math.abs(M[p][c])) p = r; [M[c], M[p]] = [M[p], M[c]]; M[c] = scale(M[c], 1 / M[c][c]);
      for (let r = 0; r < n; r++) if (r !== c && M[r][c]) M[r] = add(M[r], M[c], -M[r][c]); } return M.map(r => r.slice(n)); };
  const log6 = T => { const p = log3(rot(T)), K = hat(p), t = Math.hypot(...p), c = t < 1e-3 ? 1 / 12 + t * t / 720 : (1 - t / 2 / Math.tan(t / 2)) / (t * t), x = pos(T), Kx = mv(K, x); return [...p, ...add(add(x, Kx, -.5), mv(K, Kx), c)]; };

  // One rk4 step: dx' = A dx + B du, for the controls `motors`.
  function stepDerivatives(m, q, v, tau, h, motors) {
    const n = m.nv, cols = 2 * n + motors.length, row = k => { const r = new Array(cols).fill(0); r[k] = 1; return r; }, none = () => zeros(n, cols);
    const dq0 = v.map((_, i) => row(i)), dv0 = v.map((_, i) => row(n + i)), free = m.bodies.filter(b => b.free).map(b => b.at);
    const put = (D, at, M) => M.forEach((r, i) => { D[at + i] = r; });
    const shifted = (th, dth) => { const out = sum(dq0, dth); for (const k of free) { const t = th.slice(k, k + 6); put(out, k, sum(mul(Ad(exp6(scale(t, -1))), dq0.slice(k, k + 6)), mul(rightJacobian(t), dth.slice(k, k + 6)))); } return out; };
    let th = v.map(() => 0), dth = none(), w = v, dw = dv0, move = th, dmove = none(), dv1 = dv0;
    for (const [ahead, share] of [[h / 2, h / 6], [h / 2, h / 3], [h, h / 3], [0, h / 6]]) {
      const at = integrate(m, q, th), a = accel(m, at, w, tau), [rq, rv] = rneaDerivatives(m, at, w, a), rhs = sum(mul(rq, shifted(th, dth)), mul(rv, dw)).map(r => scale(r, -1));
      motors.forEach((k, j) => { rhs[k][2 * n + j] += 1; });
      const da = tr(cholSolve(crba(m, at), tr(rhs))), d = w.slice(), dd = dw.slice();
      for (const k of free) { const K = ad(th.slice(k, k + 6)), x = w.slice(k, k + 6), X = ad(x), Kx = mv(K, x), KK = mul(K, K);
        const rate = eye(6).map((r, i) => r.map((e, j) => e + K[i][j] / 2 + KK[i][j] / 12)), KX = mul(K, X), aK = ad(Kx), turn = X.map((r, i) => r.map((e, j) => -e / 2 - (aK[i][j] + KX[i][j]) / 12));
        mv(rate, x).forEach((y, i) => { d[k + i] = y; }); put(dd, k, sum(mul(rate, dw.slice(k, k + 6)), mul(turn, dth.slice(k, k + 6)))); }
      move = add(move, d, share); dmove = sum(dmove, dd, share); dv1 = sum(dv1, da, share);
      th = scale(d, ahead); dth = dd.map(r => scale(r, ahead)); w = add(v, a, ahead); dw = sum(dv0, da, ahead);
    }
    const both = [...shifted(move, dmove), ...dv1]; return [both.map(r => r.slice(0, 2 * n)), both.map(r => r.slice(2 * n))];
  }

  // ---- points that are held. Python's held_aba sweeps over the bodies; here the small linear system gives the same forces.
  const pointAccel = (m, q, v, pts, T = fk(m, q)) => { // world acceleration of points when every joint acceleration is 0
    const V = [], A = [], z = [0, 0, 0, 0, 0, 0]; m.bodies.forEach((b, i) => { const X = Ad(inv(b.parent < 0 ? T[i] : mul(inv(T[b.parent]), T[i]))); let vJ = z; b.S.forEach((s, k) => { vJ = add(vJ, s, v[b.at + k]); });
      V[i] = b.parent < 0 ? vJ : add(mv(X, V[b.parent]), vJ); A[i] = add(b.parent < 0 ? z : mv(X, A[b.parent]), adV(V[i], vJ)); });
    return pts.map(([i, r]) => { const w = V[i].slice(0, 3), u = V[i].slice(3); return mv(rot(T[i]), add(add(A[i].slice(3), cross(A[i].slice(0, 3), r)), cross(w, add(u, cross(w, r))))); }); };
  const regular = S => { const e = 1e-10 * S.reduce((t, r, i) => t + r[i], 0); return S.map((r, i) => r.map((x, j) => x + (i === j ? e : 0))); };
  // forward dynamics with points held: [acceleration, forces]. want = accelerations of the points
  function heldAccel(m, q, v, tau, pts, want = pts.map(() => [0, 0, 0])) {
    const M = crba(m, q), a = cholSolve(M, [add(tau, bias(m, q, v), -1)])[0]; if (!pts.length) return [a, []];
    const T = fk(m, q), J = pts.flatMap(([i, r]) => pointJac(m, q, i, r, eye(3), T[i])), Mi = cholSolve(M, J), S = J.map(r => Mi.map(c => dot(r, c)));
    const f = cholSolve(regular(S), [add(add(want.flat(), pointAccel(m, q, v, pts, T).flat(), -1), mv(J, a), -1)])[0];
    return [Mi.reduce((x, c, k) => add(x, c, f[k]), a), pts.map((_, k) => f.slice(3 * k, 3 * k + 3))];
  }
  // s = {pts, n, d, mu, standing(i), weight, beta}
  const closing = (s, gap, h) => { const rate = -(gap > 0 ? 1 : s.beta) / h; return [rate * gap, rate]; };
  function heldStep(m, q, v, tau, h, s, i, more) { // semi-implicit step in which the standing points stick; `more` adds its matrices
    const n = m.nv, on = [...s.pts.keys()].filter(k => s.standing(i)[k]), T = fk(m, q), X = moves(m, q), M = crba(m, q, X), free = add(v, cholSolve(M, [add(tau, bias(m, q, v, X), -1)])[0], h);
    const J = on.flatMap(k => pointJac(m, q, s.pts[k][0], s.pts[k][1], eye(3), T[s.pts[k][0]])), Mi = J.length ? cholSolve(M, J).map(c => scale(c, h)) : [], S = regular(J.map(r => Mi.map(c => dot(r, c))));
    const gap = on.map(k => dot(s.n, act(T[s.pts[k][0]], s.pts[k][1])) - s.d), aim = gap.flatMap(g => scale(s.n, closing(s, g, h)[0]));
    const F = J.length ? cholSolve(S, [add(aim, mv(J, free), -1)])[0] : [], v1 = Mi.reduce((x, c, k) => add(x, c, F[k]), free), f = s.pts.map(() => [0, 0, 0]); on.forEach((k, r) => { f[k] = F.slice(3 * r, 3 * r + 3); });
    const out = { q: integrate(m, q, scale(v1, h)), v: v1, f }; if (!more) return out;
    const motors = more, cols = 2 * n + motors.length, [dq, dv] = rneaDerivatives(m, q, v, scale(add(v1, v, -1), 1 / h)), rhs = dq.map((r, a) => [...scale(r, -1), ...M[a].map((x, c) => x / h - dv[a][c]), ...motors.map(k => k === a ? 1 : 0)]), closes = [];
    const axis = m.bodies.map((b, i) => b.S.map(x => mv(rot(T[i]), x.slice(0, 3))));
    on.forEach((k, r) => { const j = J.slice(3 * r, 3 * r + 3), slope = closing(s, gap[r], h)[1], change = s.n.map(x => tmv(j, s.n).map(y => slope * x * y)), col = c => [j[0][c], j[1][c], j[2][c]], chain = []; for (let b = s.pts[k][0]; b >= 0; b = m.bodies[b].parent) chain.push(b);
      for (const A of chain) for (const B of chain) for (let x = 0; x < m.bodies[A].n; x++) for (let y = 0; y < m.bodies[B].n; y++) { // column a of the Jacobian, when joint b moves
        const a = m.bodies[A].at + x, b = m.bodies[B].at + y, H = B <= A ? cross(axis[B][y], col(a)) : cross(axis[A][x], col(b)); rhs[a][b] += dot(f[k], H); for (let e = 0; e < 3; e++) change[e][b] -= H[e] * v1[a]; }
      change.forEach(c => closes.push([...c, ...new Array(cols - n).fill(0)])); });
    const loose = tr(cholSolve(M, tr(rhs))).map(r => scale(r, h)), dF = J.length ? tr(cholSolve(S, tr(sum(closes, mul(J, loose), -1)))) : [], dv1 = J.length ? sum(loose, mul(tr(Mi), dF)) : loose, dq1 = dv1.map((r, a) => { const o = scale(r, h); o[a] += 1; return o; });
    for (const b of m.bodies) if (b.free) { const t = scale(v1.slice(b.at, b.at + 6), h), e = Ad(exp6(scale(t, -1))); mul(rightJacobian(t), dv1.slice(b.at, b.at + 6)).forEach((r, a) => { const o = scale(r, h); for (let c = 0; c < 6; c++) o[b.at + c] += e[a][c]; dq1[b.at + a] = o; }); }
    const both = [...dq1, ...dv1]; out.A = both.map(r => r.slice(0, 2 * n)); out.B = both.map(r => r.slice(2 * n)); out.C = zeros(3 * s.pts.length, cols); on.forEach((k, r) => { for (let e = 0; e < 3; e++) out.C[3 * k + e] = dF[3 * r + e]; }); return out;
  }
  const outside = (f, n, mu) => { const along = dot(f, n), t = add(f, n, -along), size = Math.hypot(...t); return size <= mu * along ? [0, [0, 0, 0]] : [size - mu * along, add(scale(t, size ? 1 / size : 0), n, -mu)]; };

  function stateError(m, q, v, g) { // with its derivative
    const e = [], J = eye(2 * m.nv);
    m.bodies.forEach((b, i) => { if (b.free) { const x = log6(mul(inv(g.q[i]), q[i])); e.push(...x); inverse(rightJacobian(x)).forEach((r, a) => r.forEach((y, c) => { J[b.at + a][b.at + c] = y; })); } else e.push(q[i] - g.q[i]); });
    return [[...e, ...add(v, g.v, -1)], J];
  }
  const errorOnly = (m, q, v, g) => [...m.bodies.flatMap((b, i) => b.free ? log6(mul(inv(g.q[i]), q[i])) : [q[i] - g.q[i]]), ...add(v, g.v, -1)];
  const clip = (x, lo, hi) => x.map((y, i) => Math.max(lo[i], Math.min(hi[i], y)));
  const pick = (H, f) => f.map(i => f.map(j => H[i][j]));

  function boxQp(H, g, lo, hi) {
    let x = clip(g.map(() => 0), lo, hi), free = []; const value = y => dot(y, mv(H, y)) / 2 + dot(g, y), small = 1e-10 * Math.max(1, ...g.map(Math.abs));
    for (let it = 0; it < 50; it++) { const s = add(mv(H, x), g); free = [...g.keys()].filter(i => !((x[i] <= lo[i] && s[i] > 0) || (x[i] >= hi[i] && s[i] < 0)));
      if (!free.length || Math.max(...free.map(i => Math.abs(s[i]))) < small) break;
      const d = g.map(() => 0); cholSolve(pick(H, free), [free.map(i => -s[i])])[0].forEach((y, k) => { d[free[k]] = y; });
      let next; for (let t = 1; t > 1e-8; t /= 2) { const y = clip(add(x, d, t), lo, hi); if (value(y) <= value(x) + .1 * dot(s, add(y, x, -1))) { next = y; break; } } if (!next) break; x = next; }
    return [x, free];
  }

  // task = {m, motors, goal(i) -> {q, v, u}, running, final, effort, low, high, h}, and `schedule` for a robot on the ground; a motion is {q, v, u, cost}
  const torque = (task, u) => { const tau = new Array(task.m.nv).fill(0); task.motors.forEach((k, i) => { tau[k] = u[i]; }); return tau; };
  const weigh = (w, e) => { let s = 0; for (let i = 0; i < e.length; i++) s += w[i] * e[i] * e[i]; return s; };
  const advance = (task, q, v, u, i) => { const s = task.schedule; if (!s) return [...rk4(task.m, q, v, task.h, torque(task, u)), 0];
    const o = heldStep(task.m, q, v, torque(task, u), task.h, s, i); return [o.q, o.v, task.h * s.weight / 2 * o.f.reduce((c, f) => c + outside(f, s.n, s.mu)[0] ** 2, 0)]; };
  function rollout(task, old, k, K, t = 0, from = old) {
    const { m, h } = task, N = old.u.length, o = { q: [from.q[0]], v: [from.v[0]], u: [], cost: 0 };
    for (let i = 0; ; i++) { const g = task.goal(i), e = errorOnly(m, o.q[i], o.v[i], g); if (i === N) { o.cost += weigh(task.final, e) / 2; return o; }
      let u = old.u[i]; if (k) u = add(add(u, k[i], t), mv(K[i], errorOnly(m, o.q[i], o.v[i], { q: old.q[i], v: old.v[i] }))); u = clip(u, task.low, task.high); o.u.push(u);
      o.cost += h / 2 * (weigh(task.running, e) + weigh(task.effort, add(u, g.u, -1))); const [q, v, more] = advance(task, o.q[i], o.v[i], u, i); o.cost += more;
      if (!v.every(x => Math.abs(x) < 1e9)) { o.cost = Infinity; return o; } o.q.push(q); o.v.push(v); }
  }
  const linearised = (task, now) => now.u.map((u, i) => { const s = task.schedule, tau = torque(task, u); if (!s) return stepDerivatives(task.m, now.q[i], now.v[i], tau, task.h, task.motors);
    const o = heldStep(task.m, now.q[i], now.v[i], tau, task.h, s, i, task.motors), r = [], D = [], c = Math.sqrt(task.h * s.weight); // cone cost as rows of a residual
    o.f.forEach((f, k) => { const [x, g] = outside(f, s.n, s.mu); if (x) { r.push(c * x); D.push(tmv(o.C.slice(3 * k, 3 * k + 3), g).map(y => c * y)); } }); return [o.A, o.B, r, D]; });
  function backward(task, now, mats, damping) {
    const N = now.u.length, nx = 2 * task.m.nv, k = [], K = [], h = task.h, state = (i, w) => { const [e, J] = stateError(task.m, now.q[i], now.v[i], task.goal(i)), WJ = J.map((r, a) => scale(r, w[a])); return [mul(tr(J), WJ), tmv(WJ, e)]; };
    let [P, p] = state(N, task.final);
    for (let i = N - 1; i >= 0; i--) { const [A, B] = mats[i], g = task.goal(i), At = tr(A), Bt = tr(B), PA = mul(P, A); let [Qxx, Qx] = state(i, scale(task.running, h));
      Qx = add(Qx, mv(At, p)); Qxx = sum(Qxx, mul(At, PA)); const Qux = mul(Bt, PA), Quu = mul(Bt, mul(P, B)), Qu = add(mv(Bt, p), add(now.u[i], g.u, -1).map((x, c) => h * task.effort[c] * x)); Quu.forEach((r, c) => { r[c] += h * task.effort[c]; });
      const [, , res = [], D = []] = mats[i]; D.forEach((d, e) => { Qx = add(Qx, d, res[e]); for (let a = 0; a < nx; a++) for (let c = 0; c < nx; c++) Qxx[a][c] += d[a] * d[c]; Qu.forEach((_, a) => { const y = d[nx + a]; Qu[a] += y * res[e]; for (let c = 0; c < nx; c++) Qux[a][c] += y * d[c]; for (let c = 0; c < Qu.length; c++) Quu[a][c] += y * d[nx + c]; }); });
      const H = Quu.map((r, a) => r.map((x, c) => x + (a === c ? damping : 0))), [ki, free] = boxQp(H, Qu, add(task.low, now.u[i], -1), add(task.high, now.u[i], -1)), G = zeros(ki.length, nx);
      if (free.length) cholSolve(pick(H, free), tr(free.map(f => scale(Qux[f], -1)))).forEach((c, j) => c.forEach((x, a) => { G[free[a]][j] = x; }));
      k[i] = ki; K[i] = G; const Gt = tr(G), GQ = mul(Gt, Qux); p = add(add(Qx, mv(Gt, add(mv(Quu, ki), Qu))), tmv(Qux, ki)); P = sum(sum(Qxx, mul(Gt, mul(Quu, G))), sum(GQ, tr(GQ))); P = P.map((r, a) => r.map((x, c) => (x + P[c][a]) / 2)); }
    return [k, K];
  }
  // One iteration of iLQR. memory = {damping} lives between calls. Returns the better motion, or the same one when nothing helps.
  function ilqrStep(task, now, memory) { const mats = linearised(task, now);
    while (memory.damping < 1e6) { const [k, K] = backward(task, now, mats, memory.damping);
      for (let t = 1; t > 1e-4; t /= 2) { const next = rollout(task, now, k, K, t); if (next.cost < now.cost) { memory.damping = memory.damping > 1e-6 ? memory.damping / 10 : 0; memory.K = K; return next; } }
      memory.damping = Math.max(10 * memory.damping, 1e-6); }
    return now; }
  const gains = (task, now) => backward(task, now, linearised(task, now), 0)[1];
  function ilqr(task, q, v, u, iters) { let now = rollout(task, { q: [q], v: [v], u }); const memory = { damping: 0 };
    for (let i = 0; i < iters; i++) { const next = ilqrStep(task, now, memory), done = now.cost - next.cost < 1e-7 * now.cost; now = next; if (done) break; } return now; }
  // One tick: [control to apply, plan for the next tick, the motion it expects]
  function mpc(task, q, v, plan, iters) { const now = ilqr(task, q, v, plan, iters); return [now.u[0], [...now.u.slice(1), now.u.at(-1)], now]; }

  // The same for a robot on its feet. The plan is controls at first, then {q, v, u, K} so that it keeps its feedback.
  function mpcOnGround(task, q, v, plan, iters) {
    let now = plan.K ? rollout(task, plan, plan.u.map(u => u.map(() => 0)), plan.K, 0, { q: [q], v: [v] }) : rollout(task, { q: [q], v: [v], u: plan }); const memory = { damping: 0, K: plan.K };
    if (!(now.cost < Infinity)) return null; for (let i = 0; i < iters; i++) { const next = ilqrStep(task, now, memory), done = now.cost - next.cost < 1e-7 * now.cost; now = next; if (done) break; }
    const later = x => [...x.slice(1), x.at(-1)], K = memory.K; return [now.u[0], { q: later(now.q), v: later(now.v), u: [...now.u.slice(1), clip(task.goal(now.u.length).u, task.low, task.high)], K: [...K.slice(1), K[0].map(r => r.map(() => 0))] }, now];
  }

  Object.assign(RBD, { heldAccel, heldStep, mpcOnGround, log6, rneaDerivatives, stepDerivatives, boxQp, rollout, ilqrStep, gains, ilqr, mpc });
}
