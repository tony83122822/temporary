// The same algorithms as the Python package rbd/, in plain JavaScript.
// Vectors are arrays, matrices are arrays of rows. Twists are (omega, v).
const RBD = (() => {
  const zeros = (r, c) => { const A = []; for (let i = 0; i < r; i++) { const a = []; for (let j = 0; j < c; j++) a.push(0); A.push(a); } return A; };
  const eye = n => { const A = zeros(n, n); for (let i = 0; i < n; i++) A[i][i] = 1; return A; };
  const T_ = A => A[0].map((_, j) => A.map(r => r[j]));
  const mul = (A, B) => {
    const n = B[0].length, out = zeros(A.length, n);
    for (let i = 0; i < A.length; i++) { const Ai = A[i], o = out[i];
      for (let k = 0; k < B.length; k++) { const a = Ai[k], Bk = B[k]; if (a) for (let j = 0; j < n; j++) o[j] += a * Bk[j]; } }
    return out;
  };
  const mv = (A, x) => A.map(r => { let s = 0; for (let j = 0; j < x.length; j++) s += r[j] * x[j]; return s; });
  const tmv = (A, x) => { const o = new Array(A[0].length).fill(0); A.forEach((r, i) => { for (let j = 0; j < o.length; j++) o[j] += r[j] * x[i]; }); return o; };
  const add = (a, b, s = 1) => a.map((x, i) => x + s * b[i]);
  const scale = (a, s) => a.map(x => x * s);
  const dot = (a, b) => { let s = 0; for (let i = 0; i < a.length; i++) s += a[i] * b[i]; return s; };
  const norm = a => Math.sqrt(dot(a, a));
  const cross = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]];
  const madd = (A, B, s = 1) => A.map((r, i) => r.map((x, j) => x + s * B[i][j]));

  // Solve A X = B for symmetric positive definite A (B is a list of columns).
  function cholSolve(A, cols) {
    const n = A.length, L = zeros(n, n);
    for (let i = 0; i < n; i++) for (let j = 0; j <= i; j++) {
      const Li = L[i], Lj = L[j]; let s = A[i][j]; for (let k = 0; k < j; k++) s -= Li[k] * Lj[k];
      Li[j] = i === j ? Math.sqrt(s) : s / L[j][j];
    }
    return cols.map(b => {
      const y = b.slice();
      for (let i = 0; i < n; i++) { for (let k = 0; k < i; k++) y[i] -= L[i][k] * y[k]; y[i] /= L[i][i]; }
      for (let i = n - 1; i >= 0; i--) { for (let k = i + 1; k < n; k++) y[i] -= L[k][i] * y[k]; y[i] /= L[i][i]; }
      return y;
    });
  }

  // ---- Lie groups
  const hat = w => [[0, -w[2], w[1]], [w[2], 0, -w[0]], [-w[1], w[0], 0]];
  const abc = t => t < 1e-3 ? [1 - t * t / 6, .5 - t * t / 24, 1 / 6 - t * t / 120]
    : [Math.sin(t) / t, (1 - Math.cos(t)) / t ** 2, (t - Math.sin(t)) / t ** 3];
  const poly = (P, a, b) => madd(madd(eye(3), P, a), mul(P, P), b);
  const exp3 = p => { const [a, b] = abc(norm(p)); return poly(hat(p), a, b); };
  const leftJac3 = p => { const [, b, c] = abc(norm(p)); return poly(hat(p), b, c); };
  function log3(R) {
    const s = [(R[2][1] - R[1][2]) / 2, (R[0][2] - R[2][0]) / 2, (R[1][0] - R[0][1]) / 2];
    const c = (R[0][0] + R[1][1] + R[2][2] - 1) / 2, th = Math.atan2(norm(s), c);
    if (th < 1e-3) return scale(s, 1 + th * th / 6);
    if (Math.PI - th > 1e-3) return scale(s, th / Math.sin(th));
    const B = R.map((r, i) => r.map((x, j) => (x + R[j][i]) / 2 - (i === j ? c : 0)));
    let k = 0; for (let i = 1; i < 3; i++) if (B[i][i] > B[k][k]) k = i;
    let ax = B.map(r => r[k]); ax = scale(ax, 1 / norm(ax));
    return scale(ax, dot(s, ax) < 0 ? -th : th);
  }
  const pose = (R, p) => [[...R[0], p[0]], [...R[1], p[1]], [...R[2], p[2]], [0, 0, 0, 1]];
  const rot = T => T.slice(0, 3).map(r => r.slice(0, 3));
  const pos = T => [T[0][3], T[1][3], T[2][3]];
  const trans = (x, y, z) => pose(eye(3), [x, y, z]);
  const exp6 = x => { const p = x.slice(0, 3); return pose(exp3(p), mv(leftJac3(p), x.slice(3))); };
  const inv = T => { const Rt = T_(rot(T)); return pose(Rt, scale(mv(Rt, pos(T)), -1)); };
  const act = (T, x) => add(mv(rot(T), x), pos(T));
  function Ad(T) {
    const R = rot(T), pR = mul(hat(pos(T)), R), A = zeros(6, 6);
    for (let i = 0; i < 3; i++) for (let j = 0; j < 3; j++) { A[i][j] = A[i + 3][j + 3] = R[i][j]; A[i + 3][j] = pR[i][j]; }
    return A;
  }
  // ad(V) W and ad(V)^T F without building the matrix
  const adV = (V, W) => { const w = V.slice(0, 3), v = V.slice(3), a = W.slice(0, 3), b = W.slice(3);
    return [...cross(w, a), ...add(cross(v, a), cross(w, b))]; };
  const adT = (V, F) => { const w = V.slice(0, 3), v = V.slice(3), m = F.slice(0, 3), f = F.slice(3);
    return scale([...add(cross(w, m), cross(v, f)), ...cross(w, f)], -1); };

  // ---- models. body = {parent, M, S: list of 6-vectors (columns), G}
  function inertia(m, I, c = [0, 0, 0]) {
    const C = hat(c), CC = mul(C, C), G = zeros(6, 6);
    for (let i = 0; i < 3; i++) for (let j = 0; j < 3; j++) {
      G[i][j] = (i === j ? I[i] : 0) - m * CC[i][j]; G[i][j + 3] = m * C[i][j]; G[i + 3][j] = -m * C[i][j]; G[i + 3][j + 3] = i === j ? m : 0;
    }
    return G;
  }
  const boxI = (m, x, y, z) => [m / 12 * (y * y + z * z), m / 12 * (x * x + z * z), m / 12 * (x * x + y * y)];
  const hinge = (w, p = [0, 0, 0]) => [[...w, ...scale(cross(w, p), -1)]];
  function model(bodies, g = [0, 0, -9.81]) {
    let nv = 0; for (const b of bodies) { b.at = nv; b.n = b.S.length; b.free = b.n === 6; nv += b.n; }
    return { bodies, nv, g };
  }
  const integrate = (m, q, dv) => m.bodies.map((b, i) => b.free ? mul(q[i], exp6(dv.slice(b.at, b.at + 6))) : q[i] + dv[b.at]);
  const jointT1 = (b, qi) => mul(b.M, b.free ? qi : exp6(scale(b.S[0], qi))), jointT = (m, q) => m.bodies.map((b, i) => jointT1(b, q[i]));
  function fk(m, q) { const out = []; jointT(m, q).forEach((T, i) => { const p = m.bodies[i].parent; out.push(p < 0 ? T : mul(out[p], T)); }); return out; }
  const sv = (b, v) => { const o = [0, 0, 0, 0, 0, 0]; b.S.forEach((s, k) => { for (let i = 0; i < 6; i++) o[i] += s[i] * v[b.at + k]; }); return o; };

  function jacCols(m, q, i) { // columns of the body Jacobian of body i
    const J = Array.from({ length: m.nv }, () => [0, 0, 0, 0, 0, 0]); let X = eye(6);
    for (let k = i; k >= 0; k = m.bodies[k].parent) { const b = m.bodies[k]; b.S.forEach((s, j) => { J[b.at + j] = mv(X, s); }); if (b.parent >= 0) X = mul(X, Ad(inv(jointT1(b, q[k])))); }
    return J;
  }
  const moves = (m, q) => jointT(m, q).map(T => Ad(inv(T)));
  function rnea(m, q, v, a, X = moves(m, q)) {
    const V = [], A = [], F = [], A0 = [0, 0, 0, ...scale(m.g, -1)], z = [0, 0, 0, 0, 0, 0];
    m.bodies.forEach((b, i) => {
      const vJ = sv(b, v), p = b.parent;
      V[i] = add(mv(X[i], p < 0 ? z : V[p]), vJ);
      A[i] = add(add(mv(X[i], p < 0 ? A0 : A[p]), sv(b, a)), adV(V[i], vJ));
      F[i] = add(mv(b.G, A[i]), adT(V[i], mv(b.G, V[i])), -1);
    });
    const tau = new Array(m.nv).fill(0);
    for (let i = m.bodies.length - 1; i >= 0; i--) { const b = m.bodies[i]; b.S.forEach((s, k) => { tau[b.at + k] = dot(s, F[i]); }); if (b.parent >= 0) F[b.parent] = add(F[b.parent], tmv(X[i], F[i])); }
    return tau;
  }
  const bias = (m, q, v, X) => rnea(m, q, v, new Array(m.nv).fill(0), X);
  function crba(m, q, X = moves(m, q)) {
    const G = m.bodies.map(b => b.G), M = zeros(m.nv, m.nv);
    for (let i = m.bodies.length - 1; i >= 0; i--) {
      const b = m.bodies[i]; if (b.parent >= 0) G[b.parent] = madd(G[b.parent], mul(T_(X[i]), mul(G[i], X[i])));
      b.S.forEach((s, c) => { let F = mv(G[i], s); b.S.forEach((r, k) => { M[b.at + k][b.at + c] = dot(r, F); });
        for (let k = i; m.bodies[k].parent >= 0;) { F = tmv(X[k], F); k = m.bodies[k].parent; const p = m.bodies[k]; p.S.forEach((r, j) => { M[p.at + j][b.at + c] = M[b.at + c][p.at + j] = dot(r, F); }); } });
    }
    return M;
  }
  const accel = (m, q, v, tau) => { const X = moves(m, q); return cholSolve(crba(m, q, X), [add(tau, bias(m, q, v, X), -1)])[0]; };
  // rows v, a, jerk, ... to rows tau, dtau/dt, ... and back
  function rneaRates(m, q, rates) {
    const N = rates.length, X0 = jointT(m, q).map(T => Ad(inv(T))), X = [], V = [], A = [], F = [], A0 = [0, 0, 0, ...scale(m.g, -1)];
    const C = (k, j) => { let c = 1; for (let i = 1; i <= j; i++) c = c * (k - j + i) / i; return c; };
    const leibniz = (k, f, out = [0, 0, 0, 0, 0, 0]) => { for (let j = 0; j <= k; j++) out = add(out, f(j, k - j), C(k, j)); return out; };
    m.bodies.forEach((b, i) => {
      const p = b.parent, vJ = rates.map(r => sv(b, r)), Xc = [T_(X0[i])]; // columns of X and its derivatives
      for (let k = 0; k + 1 < N; k++) Xc.push(Xc[0].map((_, c) => scale(leibniz(k, (j, l) => adV(vJ[j], Xc[l][c])), -1)));
      X[i] = Xc.map(T_);
      V[i] = vJ.map((s, k) => p < 0 ? s : leibniz(k, (j, l) => mv(X[i][j], V[p][l]), s));
      A[i] = []; F[i] = [];
      for (let k = 0; k + 1 < N; k++) {
        A[i].push(p < 0 ? mv(X[i][k], A0) : leibniz(k, (j, l) => mv(X[i][j], A[p][l])));
        F[i].push(add(mv(b.G, add(V[i][k + 1], A[i][k])), leibniz(k, (j, l) => adT(V[i][j], mv(b.G, V[i][l]))), -1));
      }
    });
    const tau = zeros(N - 1, m.nv);
    for (let i = m.bodies.length - 1; i >= 0; i--) { const b = m.bodies[i];
      for (let k = 0; k + 1 < N; k++) { b.S.forEach((s, c) => { tau[k][b.at + c] = dot(s, F[i][k]); }); if (b.parent >= 0) F[b.parent][k] = leibniz(k, (j, l) => tmv(X[i][j], F[i][l]), F[b.parent][k]); } }
    return tau;
  }
  function abaRates(m, q, v, taus) { // solves with M, as accel does
    const M = crba(m, q), rates = [v], still = new Array(m.nv).fill(0);
    taus.forEach((tau, k) => { rates.push(cholSolve(M, [add(tau, rneaRates(m, q, [...rates, still])[k], -1)])[0]); });
    return rates.slice(1);
  }
  function energy(m, q, v) {
    const T = fk(m, q); let E = .5 * dot(v, mv(crba(m, q), v));
    m.bodies.forEach((b, i) => { const M = b.G[5][5], c = [b.G[2][4] / M, b.G[0][5] / M, b.G[1][3] / M]; E -= M * dot(m.g, act(T[i], c)); });
    return E;
  }
  function rk4(m, q, v, h, tau) {
    const rate = (th, w) => { const d = w.slice();
      for (const b of m.bodies) if (b.free) { const t = th.slice(b.at, b.at + 6), s = w.slice(b.at, b.at + 6), k = adV(t, s), kk = adV(t, k); for (let i = 0; i < 6; i++) d[b.at + i] += k[i] / 2 + kk[i] / 12; }
      return [d, accel(m, integrate(m, q, th), w, tau)]; };
    const z = v.map(() => 0), [k1, a1] = rate(z, v), [k2, a2] = rate(scale(k1, h / 2), add(v, a1, h / 2)),
      [k3, a3] = rate(scale(k2, h / 2), add(v, a2, h / 2)), [k4, a4] = rate(scale(k3, h), add(v, a3, h));
    const mix = (a, b, c, d) => a.map((x, i) => h / 6 * (x + 2 * b[i] + 2 * c[i] + d[i]));
    return [integrate(m, q, mix(k1, k2, k3, k4)), add(v, mix(a1, a2, a3, a4))];
  }

  // ---- variational step: the world momentum a body carries from pose A to B, and its slope when B moves
  function carried(b, A, B, h) {
    const m = b.G[5][5], c = [b.G[2][4] / m, b.G[0][5] / m, b.G[1][3] / m], C = hat(c), I = madd(b.G.slice(0, 3).map(r => r.slice(0, 3)), mul(C, C), m);
    const Q = rot(A), ca = act(A, c), cb = act(B, c), F = mul(T_(Q), rot(B)), out = (a, b) => a.map(x => b.map(y => x * y));
    const x = scale([F[2][1] - F[1][2], F[0][2] - F[2][0], F[1][0] - F[0][1]], 2 / (1 + F[0][0] + F[1][1] + F[2][2])), mu = scale(mv(I, x), 1 / h);
    const W = madd(madd(eye(3), hat(x), .5), out(x, x), .25), P = scale(add(cb, ca, -1), m / h);
    const d = madd(madd(madd(mul(W, I).map(r => scale(r, 1 / h)), hat(mu), -.5), eye(3), dot(x, mu) / 4), out(x, mu), .25);
    const turn = mul(mul(Q, d), mul(T_(W), T_(Q))), low = hat(cb).map((r, i) => [...scale(r, -m / h), ...eye(3)[i].map(e => e * m / h)]), up = mul(hat(ca), low);
    return { H: [...add(mv(Q, mv(W, mu)), cross(ca, P)), ...P], K: [...up.map((r, i) => r.map((e, j) => e + (j < 3 ? turn[i][j] : 0))), ...low] };
  }
  function luSolve(A, b) { // the slope matrix is not symmetric
    const n = b.length, M = A.map((r, i) => [...r, b[i]]);
    for (let k = 0; k < n; k++) { let p = k; for (let i = k + 1; i < n; i++) if (Math.abs(M[i][k]) > Math.abs(M[p][k])) p = i; [M[k], M[p]] = [M[p], M[k]];
      for (let i = k + 1; i < n; i++) { const f = M[i][k] / M[k][k]; if (f) for (let j = k; j <= n; j++) M[i][j] -= f * M[k][j]; } }
    const x = new Array(n); for (let i = n - 1; i >= 0; i--) { let s = M[i][n]; for (let j = i + 1; j < n; j++) s -= M[i][j] * x[j]; x[i] = s / M[i][i]; } return x;
  }
  function variational(m, q, v, h, tau) {
    const still = v.map(() => 0), screws = T => m.bodies.map((b, i) => { const X = Ad(T[i]); return b.S.map(s => mv(X, s)); });
    const up = []; m.bodies.forEach((b, i) => up.push(b.parent < 0 ? [i] : [...up[b.parent], i]));
    const T0 = fk(m, q), J0 = screws(T0), M = crba(m, q), start = add(mv(M, v), add(tau, bias(m, q, still), -1), h / 2);
    const felt = (J, c) => { const p = still.slice(); c.forEach(({ H }, i) => { for (const j of up[i]) J[j].forEach((s, a) => { p[m.bodies[j].at + a] += dot(s, H); }); }); return p; };
    let next = integrate(m, q, scale(cholSolve(M, [start])[0], h));
    for (let n = 0; ; n++) {
      if (n === 20) throw Error('the step is too long for this motion');
      const T1 = fk(m, next), J1 = screws(T1), c = m.bodies.map((b, i) => carried(b, T0[i], T1[i], h)), D = zeros(m.nv, m.nv);
      c.forEach(({ K }, i) => { for (const k of up[i]) J1[k].forEach((s, b) => { const F = mv(K, s); for (const j of up[i]) J0[j].forEach((r, a) => { D[m.bodies[j].at + a][m.bodies[k].at + b] += dot(r, F); }); }); });
      const dq = luSolve(D, add(start, felt(J0, c), -1)); next = integrate(m, next, dq); if (Math.max(...dq.map(Math.abs)) < 1e-9) break;
    }
    const T1 = fk(m, next), end = add(felt(screws(T1), m.bodies.map((b, i) => carried(b, T0[i], T1[i], h))), add(tau, bias(m, next, still), -1), h / 2);
    return [next, cholSolve(crba(m, next), [end])[0]];
  }

  // ---- contact
  function planeFrame(n) { // rows: t1, t2, n
    let t = cross(n, Math.abs(n[1]) < .9 ? [0, 1, 0] : [1, 0, 0]); t = scale(t, 1 / norm(t)); return [t, cross(n, t), n];
  }
  function pointJac(m, q, i, r, C, T) { // 3 rows of length nv
    const cols = jacCols(m, q, i), CR = mul(C, rot(T));
    return T_(cols.map(c => mv(CR, add(c.slice(3), cross(c.slice(0, 3), r)))));
  }
  const maxEig = (A, k, n) => { let x = [1, .7, .4].slice(0, n), l = 0; for (let it = 0; it < 12; it++) { const y = x.map((_, i) => { let s = 0; for (let j = 0; j < n; j++) s += A[k + i][k + j] * x[j]; return s; }); l = norm(y); if (!l) return 1e-9; x = scale(y, 1 / l); } return l * 1.0001; };
  function projectCone(f, mu) {
    const t = Math.hypot(f[0], f[1]), n = f[2];
    if (t <= mu * n) return f; if (mu * t <= -n) return [0, 0, 0];
    const nn = (n + mu * t) / (1 + mu * mu); return [f[0] * mu * nn / t, f[1] * mu * nn / t, nn];
  }
  function solveContacts(A, b, mu, law = 'coulomb', iters = 60, f0) {
    const f = f0 ? f0.slice() : b.map(() => 0), hist = [], L = [];
    for (let k = 0; k < b.length; k += 3) L.push(maxEig(A, k, law === 'convex' ? 3 : 2));
    for (let it = 0; it < iters; it++) { let ch = 0;
      for (let k = 0; k < b.length; k += 3) { const old = f.slice(k, k + 3), l = L[k / 3]; let x;
        if (law === 'convex') x = projectCone(old.map((o, i) => o - (dot(A[k + i], f) + b[k + i]) / l), mu);
        else { f[k + 2] = Math.max(0, old[2] - (dot(A[k + 2], f) + b[k + 2]) / A[k + 2][k + 2]);
          x = [0, 1].map(i => f[k + i] - (dot(A[k + i], f) + b[k + i]) / l); const s = Math.hypot(...x), lim = mu * f[k + 2];
          if (s > lim) x = scale(x, lim / s); x.push(f[k + 2]); }
        for (let i = 0; i < 3; i++) { ch = Math.max(ch, Math.abs(x[i] - old[i])); f[k + i] = x[i]; } }
      hist.push(ch); if (ch < 1e-10) break; }
    f.hist = hist; return f;
  }
  // plane = {n, d, mu}; opt = {law, iters, beta, e}
  function step(m, q, v, tau, h, pts, plane, opt = {}) {
    const { law = 'coulomb', iters = 60, beta = .2, e = 0, push } = opt, M = crba(m, q);
    let rhs = add(tau, bias(m, q, v), -1); if (push) rhs = add(rhs, push);
    let vf = add(v, cholSolve(M, [rhs])[0], h), f = [], hit = [];
    if (plane) { const T = fk(m, q), C = planeFrame(plane.n), J = [], gap = [];
      pts.forEach(([i, r], id) => { const x = act(T[i], r), g = dot(plane.n, x) - plane.d; if (g < .01) { J.push(...pointJac(m, q, i, r, C, T[i])); gap.push(g); hit.push({ id, x }); } });
      if (J.length) { const Mi = cholSolve(M, J), A = J.map(r => Mi.map(c => dot(r, c))), b = mv(J, vf), v0 = mv(J, v);
        gap.forEach((g, k) => { b[3 * k + 2] += (g > 0 ? 1 : beta) * g / h; if (g <= 0 && v0[3 * k + 2] < -.05) b[3 * k + 2] += e * v0[3 * k + 2]; });
        f = solveContacts(A, b, plane.mu, law, iters); Mi.forEach((c, k) => { vf = add(vf, c, f[k]); });
        hit.forEach((c, k) => { c.f = mv(T_(C), f.slice(3 * k, 3 * k + 3)); }); } }
    return { q: integrate(m, q, scale(vf, h)), v: vf, f, hit };
  }
  // foot forces in cones with a given total (moment, force): the convex contact problem again
  function distribute(arms, W, mu, eps = 1e-4, iters = 40, f0) {
    const cols = []; for (const p of arms) { const H = hat(p); for (let j = 0; j < 3; j++) cols.push([H[0][j], H[1][j], H[2][j], j === 0 ? 1 : 0, j === 1 ? 1 : 0, j === 2 ? 1 : 0]); }
    const A = cols.map((c, i) => cols.map((d, j) => dot(c, d) + (i === j ? eps : 0)));
    return solveContacts(A, cols.map(c => -dot(c, W)), mu, 'convex', iters, f0);
  }

  // ---- robots
  const FREE = eye(6);
  const chain = (n, l = 1, m = 1) => { const G = inertia(m, [m * l * l / 12, m * l * l / 12, 0], [0, 0, -l / 2]);
    return model(Array.from({ length: n }, (_, i) => ({ parent: i - 1, M: trans(0, 0, i ? -l : 0), S: hinge([0, 1, 0]), G }))); };
  const arm3 = () => model([
    { parent: -1, M: eye(4), S: hinge([0, 0, 1]), G: inertia(2, [.02, .02, .01], [0, 0, .2]) },
    { parent: 0, M: trans(0, 0, .4), S: hinge([0, -1, 0]), G: inertia(1.5, boxI(1.5, .5, .06, .06), [.25, 0, 0]) },
    { parent: 1, M: trans(.5, 0, 0), S: hinge([0, -1, 0]), G: inertia(1, boxI(1, .4, .05, .05), [.2, 0, 0]) }]);
  const freeBox = (m = 1, s = [.4, .3, .2]) => { const pts = []; for (const x of [-1, 1]) for (const y of [-1, 1]) for (const z of [-1, 1]) pts.push([0, [x * s[0] / 2, y * s[1] / 2, z * s[2] / 2]]);
    return { m: model([{ parent: -1, M: eye(4), S: FREE, G: inertia(m, boxI(m, ...s)) }]), pts, size: s }; };
  const quadruped = () => { const bodies = [{ parent: -1, M: eye(4), S: FREE, G: inertia(8, boxI(8, .5, .25, .12)) }], feet = [], L = .25;
    for (const x of [1, -1]) for (const y of [1, -1]) { const k = bodies.length;
      bodies.push({ parent: 0, M: trans(x * .22, y * .14, 0), S: hinge([1, 0, 0]), G: inertia(.4, [4e-4, 4e-4, 4e-4]) },
        { parent: k, M: trans(0, y * .05, 0), S: hinge([0, 1, 0]), G: inertia(.6, boxI(.6, .04, .04, L), [0, 0, -L / 2]) },
        { parent: k + 1, M: trans(0, 0, -L), S: hinge([0, 1, 0]), G: inertia(.2, boxI(.2, .03, .03, L), [0, 0, -L / 2]) });
      feet.push([k + 2, [0, 0, -L]]); }
    return { m: model(bodies), feet }; };

  return { zeros, eye, T: T_, mul, mv, tmv, add, scale, dot, norm, cross, hat, exp3, log3, exp6, inv, act, Ad, adV, pose, rot, pos, trans, inertia, boxI, hinge, model, integrate, fk, jacCols, rnea, bias, crba, accel, rneaRates, abaRates, energy, rk4, variational, moves, planeFrame, pointJac, projectCone, solveContacts, step, distribute, FREE, chain, arm3, freeBox, quadruped, cholSolve };
})();
