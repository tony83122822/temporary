// Lecture 12 in plain JavaScript: the algorithms of rbd/derivatives.py and rbd/trajopt.py.
{
  const { zeros, eye, T: tr, mul, mv, tmv, add, dot, hat, exp6, log3, inv, Ad, adV, scale, rot, pos, fk, crba, accel, integrate, rk4, cholSolve } = RBD;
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

  // task = {m, motors, goal(i) -> {q, v, u}, running, final, effort, low, high, h}; a motion is {q, v, u, cost}
  const torque = (task, u) => { const tau = new Array(task.m.nv).fill(0); task.motors.forEach((k, i) => { tau[k] = u[i]; }); return tau; };
  const weigh = (w, e) => { let s = 0; for (let i = 0; i < e.length; i++) s += w[i] * e[i] * e[i]; return s; };
  function rollout(task, old, k, K, t = 0) {
    const { m, h } = task, N = old.u.length, o = { q: [old.q[0]], v: [old.v[0]], u: [], cost: 0 };
    for (let i = 0; ; i++) { const g = task.goal(i), e = errorOnly(m, o.q[i], o.v[i], g); if (i === N) { o.cost += weigh(task.final, e) / 2; return o; }
      let u = old.u[i]; if (k) u = add(add(u, k[i], t), mv(K[i], errorOnly(m, o.q[i], o.v[i], { q: old.q[i], v: old.v[i] }))); u = clip(u, task.low, task.high); o.u.push(u);
      o.cost += h / 2 * (weigh(task.running, e) + weigh(task.effort, add(u, g.u, -1))); const [q, v] = rk4(m, o.q[i], o.v[i], h, torque(task, u));
      if (!v.every(x => Math.abs(x) < 1e9)) { o.cost = Infinity; return o; } o.q.push(q); o.v.push(v); }
  }
  const linearised = (task, now) => now.u.map((u, i) => stepDerivatives(task.m, now.q[i], now.v[i], torque(task, u), task.h, task.motors));
  function backward(task, now, mats, damping) {
    const N = now.u.length, nx = 2 * task.m.nv, k = [], K = [], h = task.h, state = (i, w) => { const [e, J] = stateError(task.m, now.q[i], now.v[i], task.goal(i)), WJ = J.map((r, a) => scale(r, w[a])); return [mul(tr(J), WJ), tmv(WJ, e)]; };
    let [P, p] = state(N, task.final);
    for (let i = N - 1; i >= 0; i--) { const [A, B] = mats[i], g = task.goal(i), At = tr(A), Bt = tr(B), PA = mul(P, A); let [Qxx, Qx] = state(i, scale(task.running, h));
      Qx = add(Qx, mv(At, p)); Qxx = sum(Qxx, mul(At, PA)); const Qux = mul(Bt, PA), Quu = mul(Bt, mul(P, B)), Qu = add(mv(Bt, p), add(now.u[i], g.u, -1).map((x, c) => h * task.effort[c] * x)); Quu.forEach((r, c) => { r[c] += h * task.effort[c]; });
      const H = Quu.map((r, a) => r.map((x, c) => x + (a === c ? damping : 0))), [ki, free] = boxQp(H, Qu, add(task.low, now.u[i], -1), add(task.high, now.u[i], -1)), G = zeros(ki.length, nx);
      if (free.length) cholSolve(pick(H, free), tr(free.map(f => scale(Qux[f], -1)))).forEach((c, j) => c.forEach((x, a) => { G[free[a]][j] = x; }));
      k[i] = ki; K[i] = G; const Gt = tr(G), GQ = mul(Gt, Qux); p = add(add(Qx, mv(Gt, add(mv(Quu, ki), Qu))), tmv(Qux, ki)); P = sum(sum(Qxx, mul(Gt, mul(Quu, G))), sum(GQ, tr(GQ))); P = P.map((r, a) => r.map((x, c) => (x + P[c][a]) / 2)); }
    return [k, K];
  }
  // One iteration of iLQR. memory = {damping} lives between calls. Returns the better motion, or the same one when nothing helps.
  function ilqrStep(task, now, memory) { const mats = linearised(task, now);
    while (memory.damping < 1e6) { const [k, K] = backward(task, now, mats, memory.damping);
      for (let t = 1; t > 1e-4; t /= 2) { const next = rollout(task, now, k, K, t); if (next.cost < now.cost) { memory.damping = memory.damping > 1e-6 ? memory.damping / 10 : 0; return next; } }
      memory.damping = Math.max(10 * memory.damping, 1e-6); }
    return now; }
  const gains = (task, now) => backward(task, now, linearised(task, now), 0)[1];
  function ilqr(task, q, v, u, iters) { let now = rollout(task, { q: [q], v: [v], u }); const memory = { damping: 0 };
    for (let i = 0; i < iters; i++) { const next = ilqrStep(task, now, memory), done = now.cost - next.cost < 1e-7 * now.cost; now = next; if (done) break; } return now; }
  // One tick: [control to apply, plan for the next tick, the motion it expects]
  function mpc(task, q, v, plan, iters) { const now = ilqr(task, q, v, plan, iters); return [now.u[0], [...now.u.slice(1), now.u.at(-1)], now]; }

  Object.assign(RBD, { log6, rneaDerivatives, stepDerivatives, boxQp, rollout, ilqrStep, gains, ilqr, mpc });
}
