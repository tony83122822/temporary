// Interactive figures. Every one runs the functions in physics.js.
{
  const R = RBD, { add, scale, mv, mul, norm, cross, dot, exp3, exp6, log3, act, pose, rot, pos, trans, eye, inv, T: tr } = R;
  const calm = matchMedia('(prefers-reduced-motion: reduce)').matches;
  const f = (x, d = 2) => (Object.is(+x.toFixed(d), -0) ? 0 : x).toFixed(d);
  const vec = (a, d = 2) => '(' + Array.from(a, x => f(x, d)).join(', ') + ')';
  const rows = M => M.map(r => r.map(x => f(x).padStart(6)).join(' ')).join('\n');
  let ink = {};
  const readInk = () => { const s = getComputedStyle(document.documentElement);
    const probe = document.createElement('i'); document.body.append(probe);
    for (const k of ['ink', 'mute', 'line', 'stage', 'steel', 'x', 'y', 'z', 'force', 'mark', 's1', 's2', 's3', 's4']) { probe.style.color = `var(--${k})`; ink[k] = getComputedStyle(probe).color; } probe.remove(); };
  const shade = (c, k) => { const m = c.match(/[\d.]+/g).map(Number), s = c.startsWith('color') ? 255 : 1; return `rgb(${m.slice(0, 3).map(x => Math.round(Math.min(255, x * s * k))).join()})`; };

  class View {
    constructor(cv, cam = {}) { this.cv = cv; this.g = cv.getContext('2d'); Object.assign(this, { yaw: .7, pitch: .35, dist: 6, zoom: 1.6, at: [0, 0, 0], pan: [0, 0], flat: false }, cam);
      cv.addEventListener('pointerdown', e => { if (this.flat) return; const move = m => { this.yaw -= (m.clientX - e.clientX) * .008; if (m.pointerType === 'mouse') this.pitch = Math.max(-1.4, Math.min(1.5, this.pitch + (m.clientY - e.clientY) * .008)); e = m; this.dirty = true; };
        const up = () => { removeEventListener('pointermove', move); removeEventListener('pointerup', up); removeEventListener('pointercancel', up); };
        addEventListener('pointermove', move); addEventListener('pointerup', up); addEventListener('pointercancel', up); }); }
    begin() { const r = Math.min(2, devicePixelRatio || 1), w = this.cv.clientWidth, h = this.cv.clientHeight; if (this.cv.width !== Math.round(w * r) || this.cv.height !== Math.round(h * r)) { this.cv.width = Math.round(w * r); this.cv.height = Math.round(h * r); }
      this.w = w; this.h = h; this.g.setTransform(r, 0, 0, r, 0, 0); this.g.clearRect(0, 0, w, h); this.g.lineCap = this.g.lineJoin = 'round';
      const a = this.yaw, b = this.pitch; this.e1 = [-Math.sin(a), Math.cos(a), 0]; this.e3 = [Math.cos(a) * Math.cos(b), Math.sin(a) * Math.cos(b), Math.sin(b)]; this.e2 = cross(this.e3, this.e1);
      this.k = Math.min(w, h * 1.5) * this.zoom / 2; }
    p(x) { const d = add(x, this.at, -1), z = this.dist - dot(d, this.e3), s = this.k / z; return [this.w / 2 + this.pan[0] * this.w + s * dot(d, this.e1), this.h / 2 + this.pan[1] * this.h - s * dot(d, this.e2), z]; }
    line(pts, c, w = 2, dash = []) { const g = this.g; g.strokeStyle = c; g.lineWidth = w; g.setLineDash(dash); g.beginPath(); pts.forEach((x, i) => { const [a, b] = this.p(x); i ? g.lineTo(a, b) : g.moveTo(a, b); }); g.stroke(); g.setLineDash([]); }
    dot(x, c, r = 4) { const [a, b] = this.p(x), g = this.g; g.fillStyle = c; g.beginPath(); g.arc(a, b, r, 0, 7); g.fill(); }
    text(x, s, c = ink.ink, dx = 6, dy = -6) { const [a, b] = this.p(x), g = this.g; g.font = '600 14px Barlow, sans-serif'; g.lineWidth = 4; g.strokeStyle = ink.stage; g.strokeText(s, a + dx, b + dy); g.fillStyle = c; g.fillText(s, a + dx, b + dy); }
    arrow(a, d, c, w = 3, label) { const b = add(a, d), p = this.p(a), q = this.p(b), L = Math.hypot(q[0] - p[0], q[1] - p[1]); if (L < 2) return; this.line([a, b], c, w); const t = Math.atan2(q[1] - p[1], q[0] - p[0]), s = Math.min(11, L * .5), g = this.g; g.fillStyle = c; g.beginPath(); g.moveTo(q[0] + 3 * Math.cos(t), q[1] + 3 * Math.sin(t)); g.lineTo(q[0] - s * Math.cos(t - .45), q[1] - s * Math.sin(t - .45)); g.lineTo(q[0] - s * Math.cos(t + .45), q[1] - s * Math.sin(t + .45)); g.fill(); if (label) this.text(b, label); }
    frame(T, l = 1, w = 3, labels = true, alpha = 1) { this.g.globalAlpha = alpha; ['x', 'y', 'z'].forEach((n, i) => this.arrow(pos(T), rot(T).map(r => r[i] * l), ink[n], w, labels ? n : '')); this.g.globalAlpha = 1; }
    boxes(list) { // [{T, s:[x,y,z], c:[centre], col}], painter's order over all faces
      const F = []; for (const { T, s, c = [0, 0, 0], col } of list) for (let a = 0; a < 3; a++) for (const sg of [-1, 1]) {
        const u = (a + 1) % 3, v = (a + 2) % 3, P = [[-1, -1], [1, -1], [1, 1], [-1, 1]].map(([i, j]) => { const x = c.slice(); x[a] += sg * s[a] / 2; x[u] += i * s[u] / 2; x[v] += j * s[v] / 2; return act(T, x); });
        const n = rot(T).map(r => r[a] * sg), eye_ = add(this.at, this.e3, this.dist); if (dot(n, add(eye_, P[0], -1)) <= 0) continue;
        F.push({ P, z: P.reduce((m, x) => m + this.p(x)[2], 0), k: this.flat ? 1 : .72 + .28 * dot(n, [.35, .2, .91]), col }); }
      F.sort((a, b) => b.z - a.z); const g = this.g; for (const { P, k, col } of F) { g.beginPath(); P.forEach((x, i) => { const [a, b] = this.p(x); i ? g.lineTo(a, b) : g.moveTo(a, b); }); g.closePath(); g.fillStyle = shade(col, k); g.fill(); g.strokeStyle = shade(col, k * .72); g.lineWidth = 1; g.stroke(); } }
    grid(T = eye(4), n = 4, d = .25) { for (let i = -n; i <= n; i++) { this.line([act(T, [i * d, -n * d, 0]), act(T, [i * d, n * d, 0])], ink.line, 1); this.line([act(T, [-n * d, i * d, 0]), act(T, [n * d, i * d, 0])], ink.line, 1); } }
  }
  const rodBox = (T, L, w, col) => ({ T, s: [w, w, L], c: [0, 0, -L / 2], col });

  // Each entry: controls, start(state) and either draw(view, state) or tick(dt, state)+draw.
  const slider = (id, label, min, max, value, step, unit = '') => ({ id, label, min, max, value, step, unit });
  const pick = (id, label, options, value = 0) => ({ id, label, options, value });
  const D = {
    rotation: { cam: { dist: 7, zoom: 3.9 }, controls: [slider('az', 'Axis heading', -180, 180, 35, 1, '°'), slider('el', 'Axis elevation', -90, 90, 50, 1, '°'), slider('th', 'Angle θ', 0, 360, 110, 1, '°')],
      draw(V, s) { const r = Math.PI / 180, w = [Math.cos(s.el * r) * Math.cos(s.az * r), Math.cos(s.el * r) * Math.sin(s.az * r), Math.sin(s.el * r)], Q = exp3(scale(w, s.th * r)), T = pose(Q, [0, 0, 0]);
        V.line([scale(w, -1.5), scale(w, 1.5)], ink.ink, 2, [6, 5]); V.text(scale(w, 1.5), 'axis ω'); V.frame(eye(4), 1.1, 2, false, .3);
        for (const k of [0, 1, 2]) { const e = [0, 0, 0]; e[k] = 1.1; V.line(Array.from({ length: 61 }, (_, i) => mv(exp3(scale(w, s.th * r * i / 60)), e)), ink[['x', 'y', 'z'][k]], 1.5, [3, 4]); }
        V.boxes([{ T, s: [1, .6, .3], col: ink.steel }]); V.frame(T, 1.1);
        return `R = exp(θ ω̂) =\n${rows(Q)}\nφ = θω = ${vec(scale(w, s.th * r))}\nlog R  = ${vec(log3(Q))}`; } },

    screw: { cam: { dist: 9, zoom: 4.1, at: [-.4, 0, .9] }, controls: [slider('th', 'Rotation θ', 0, 720, 300, 1, '°'), slider('h', 'Pitch', 0, 1.5, .8, .05, ' m/turn'), slider('d', 'Axis distance', 0, 1.2, .8, .05, ' m')],
      draw(V, s) { const p = [-s.d, 0, 0], w = [0, 0, 1], xi = [...w, ...add(scale(cross(w, p), -1), w, s.h / (2 * Math.PI))], th = s.th * Math.PI / 180, T = exp6(scale(xi, th));
        V.grid(eye(4), 4, .4); V.line([[p[0], 0, 0], [p[0], 0, 2.4]], ink.ink, 2, [6, 5]); V.text([p[0], 0, 2.4], 'screw axis');
        V.line(Array.from({ length: 121 }, (_, i) => pos(exp6(scale(xi, th * i / 120)))), ink.force, 3); V.frame(eye(4), .5, 2, false, .4); V.boxes([{ T, s: [.4, .28, .16], col: ink.steel }]); V.frame(T, .6);
        return `S: ω = ${vec(w, 0)}  v = ${vec(xi.slice(3))}\nθ = ${f(th)} rad\nposition = ${vec(pos(T))}`; } },

    bracket: { cam: { dist: 7, zoom: 4.6, at: [0, 0, .3] }, controls: [pick('k', 'Two motions A and B', ['turn x, turn y', 'turn z, move x', 'move x, move y']), slider('e', 'Size ε', .05, 1, .6, .05)],
      draw(V, s) { const [A, B] = [[[1, 0, 0, 0, 0, 0], [0, 1, 0, 0, 0, 0]], [[0, 0, 1, 0, 0, 0], [0, 0, 0, 1, 0, 0]], [[0, 0, 0, 1, 0, 0], [0, 0, 0, 0, 1, 0]]][s.k], e = +s.e;
        let T = eye(4); const tip = [0, .0, .0], legs = [A, B, scale(A, -1), scale(B, -1)], names = ['A', 'B', '−A', '−B'], path = [];
        V.frame(eye(4), 1.1, 2, false, .3); const arm = s.k == 0 ? [0, 0, 1.1] : s.k == 1 ? tip : tip;
        legs.forEach((L, j) => { const pts = Array.from({ length: 21 }, (_, i) => act(mul(T, exp6(scale(L, e * i / 20))), arm)); V.line(pts, ink.force, 3); path.push([pts[10], names[j]]); T = mul(T, exp6(scale(L, e))); });
        V.frame(T, 1.1); path.forEach(([x, n]) => V.text(x, n)); const c = R.adV(A, B), t = scale(c, e * e), Q = [...log3(rot(T))], got = s.k == 0 ? [...Q, 0, 0, 0] : [...Q, ...pos(T)];
        return (k => `${k ? 'linear part' : 'angular part'}\n[A, B]     = ${vec(c.slice(k, k + 3), 0)}\nε² [A, B]  = ${vec(t.slice(k, k + 3), 3)}\nleft over  = ${vec(got.slice(k, k + 3), 3)}`)(s.k == 0 ? 0 : 3); } },

    arm: { cam: { dist: 5, zoom: 5, yaw: -.95, at: [.15, .1, .4] }, controls: [slider('a', 'θ₁ base', -170, 170, 30, 1, '°'), slider('b', 'θ₂ shoulder', -30, 120, 50, 1, '°'), slider('c', 'θ₃ elbow', -150, 150, -70, 1, '°')],
      start(s) { s.m = R.arm3(); }, draw(V, s) { const q = [s.a, s.b, s.c].map(x => x * Math.PI / 180), T = R.fk(s.m, q), tip = act(T[2], [.4, 0, 0]);
        V.grid(eye(4), 4, .2); V.boxes([{ T: T[0], s: [.1, .1, .4], c: [0, 0, .2], col: ink.steel }, { T: T[1], s: [.5, .07, .07], c: [.25, 0, 0], col: ink.mark }, { T: T[2], s: [.4, .055, .055], c: [.2, 0, 0], col: ink.steel }]);
        T.forEach((t, i) => { const w = mv(rot(t), s.m.bodies[i].S[0].slice(0, 3)); V.line([add(pos(t), w, -.18), add(pos(t), w, .18)], ink.ink, 2, [5, 4]); V.text(add(pos(t), w, .18), 'S' + '₁₂₃'[i]); });
        const J = R.pointJac(s.m, q, 2, [.4, 0, 0], eye(3), T[2]), cols = tr(J); cols.forEach((c, i) => V.arrow(tip, scale(c, .35), ink['s' + (i + 1)], 3, '∂θ' + '₁₂₃'[i])); const det = dot(cols[0], cross(cols[1], cols[2]));
        return `tip position = ${vec(tip, 3)} m\ndet J_v = ${f(det, 3)}${Math.abs(det) < .01 ? '   near-singular: a direction is lost' : ''}`; } },

    spin: { cam: { dist: 7, zoom: 3.8 }, play: 1, controls: [pick('k', 'Spin about', ['longest side', 'middle side', 'shortest side'], 1), slider('e', 'Disturbance', 0, 10, 2, 1, ' %')],
      start(s) { const d = [1.5, .8, .2]; s.d = d; s.m = R.model([{ parent: -1, M: eye(4), S: R.FREE, G: R.inertia(1, R.boxI(1, ...d)) }], [0, 0, 0]); const w = [0, 0, 0].map(() => 4 * s.e / 100); w[s.k] = 4; s.v = [...w, 0, 0, 0]; const I = R.boxI(1, ...d), L = w.map((x, i) => x * I[i]), l = scale(L, 1 / norm(L)), ax = cross(l, [0, 0, 1]), n = norm(ax); s.q = [pose(exp3(n < 1e-9 ? [l[2] < 0 ? Math.PI : 0, 0, 0] : scale(ax, Math.atan2(n, l[2]) / n)), [0, 0, 0])]; s.t = 0; s.I = I; },
      tick(dt, s) { for (let i = 0; i < 4; i++) [s.q, s.v] = R.rk4(s.m, s.q, s.v, dt / 4, [0, 0, 0, 0, 0, 0]); s.t += dt; },
      draw(V, s) { const Q = rot(s.q[0]), w = s.v.slice(0, 3), L = w.map((x, i) => x * s.I[i]); V.boxes([{ T: s.q[0], s: s.d, col: ink.steel }]); V.arrow([0, 0, 0], scale(mv(Q, L), 1.5 / norm(L)), ink.ink, 3, 'momentum L'); V.arrow([0, 0, 0], scale(mv(Q, w), 1.35 / norm(w)), ink.force, 3, 'ω');
        return `inertia I = ${vec(s.I, 3)}\nbody ω    = ${vec(w)} rad/s\nenergy    = ${f(dot(w, L) / 2, 4)}   |L| = ${f(norm(L), 4)}`; } },

    torque: { cam: { flat: true, yaw: -Math.PI / 2, pitch: 0, dist: 20, zoom: 9.2, at: [0, 0, 0] }, controls: [slider('a', 'θ₁', -180, 180, 60, 1, '°'), slider('b', 'θ₂', -180, 180, 45, 1, '°'), slider('va', 'θ₁ speed', -6, 6, 0, .1, ' rad/s'), slider('vb', 'θ₂ speed', -6, 6, 0, .1, ' rad/s')],
      start(s) { s.m = R.chain(2); }, draw(V, s) { const r = Math.PI / 180, q = [s.a * r, s.b * r], v = [+s.va, +s.vb], T = R.fk(s.m, q), g = R.bias(s.m, q, [0, 0]), all = R.bias(s.m, q, v), c = add(all, g, -1);
        V.boxes([rodBox(T[0], 1, .09, ink.mark), rodBox(T[1], 1, .09, ink.steel)]); T.forEach((t, i) => { V.dot(pos(t), ink.ink, 6); V.text(pos(t), 'τ' + '₁₂'[i] + ' = ' + f(all[i], 1), ink.ink, 10, -10); const c = act(t, [0, 0, -.5]); V.arrow(c, [0, 0, -.35], ink.force, 3); });
        return `              joint 1   joint 2\ngravity     ${g.map(x => f(x).padStart(9)).join(' ')}  N·m\nvelocity    ${c.map(x => f(x).padStart(9)).join(' ')}  N·m\ntotal       ${all.map(x => f(x).padStart(9)).join(' ')}  N·m`; } },

    chain: { cam: { flat: true, yaw: -Math.PI / 2, pitch: 0, dist: 20, zoom: 8.2, at: [0, 0, -.5] }, play: 1, controls: [slider('n', 'Rods', 1, 8, 4, 1), slider('a', 'Start angle', 10, 170, 100, 5, '°')],
      start(s) { const n = +s.n, l = 2 / n; s.l = l; s.m = R.chain(n, l, 1 / n); s.q = Array.from({ length: n }, (_, i) => i ? 0 : s.a * Math.PI / 180); s.v = s.q.map(() => 0); s.E = R.energy(s.m, s.q, s.v); s.z = s.v.slice(); s.t = 0; s.tip = []; },
      tick(dt, s) { const k = 6; for (let i = 0; i < k; i++) [s.q, s.v] = R.rk4(s.m, s.q, s.v, dt / k, s.z); s.t += dt; },
      draw(V, s) { const T = R.fk(s.m, s.q); s.tip.push(act(T.at(-1), [0, 0, -s.l])); if (s.tip.length > 90) s.tip.shift(); if (s.tip.length > 1) V.line(s.tip, ink.force, 2); V.boxes(T.map((t, i) => rodBox(t, s.l, .07, i % 2 ? ink.steel : ink.mark))); T.forEach(t => V.dot(pos(t), ink.ink, 4));
        const E = R.energy(s.m, s.q, s.v); return `time ${f(s.t, 1)} s\nenergy now   ${f(E, 5)} J\nenergy start ${f(s.E, 5)} J`; } },

    integrators: { chart: 1, controls: [pick('k', 'Show the error in', ['energy', 'momentum', 'RᵀR = 1']), slider('h', 'Time step', 5, 40, 20, 5, ' ms')],
      start(s) { const h = s.h / 1000, I = [1, 2, 3], w0 = [.05, 2, .05], N = Math.round(20 / h), L0 = w0.map((x, i) => x * I[i]), E0 = dot(w0, L0) / 2, fd = w => cross(w.map((x, i) => x * I[i]), w).map((x, i) => x / I[i]);
        const run = stepf => { let Q = eye(3), w = w0, out = []; for (let i = 0; i <= N; i++) { if (i % Math.ceil(N / 200) === 0) { const L = w.map((x, j) => x * I[j]), QQ = mul(tr(Q), Q); out.push([i * h, [Math.abs(dot(w, L) / 2 / E0 - 1), norm(add(mv(Q, L), L0, -1)) / norm(L0), Math.max(...QQ.flatMap((r, a) => r.map((x, b) => Math.abs(x - (a === b)))))]]); } [Q, w] = stepf(Q, w); } return out; };
        const m = R.model([{ parent: -1, M: eye(4), S: R.FREE, G: R.inertia(1, I) }], [0, 0, 0]);
        s.series = [['Euler on R', 's1', run((Q, w) => [R.T(R.T(Q)).map((r, i) => add(r, mul(Q, R.hat(w))[i], h)), add(w, fd(w), h)])],
          ['exp + Euler', 's2', run((Q, w) => { const n = add(w, fd(w), h); return [mul(Q, exp3(scale(n, h))), n]; })],
          ['RKMK4', 's3', run((Q, w) => { const [q, v] = R.rk4(m, [pose(Q, [0, 0, 0])], [...w, 0, 0, 0], h, [0, 0, 0, 0, 0, 0]); return [rot(q[0]), v.slice(0, 3)]; })],
          ['midpoint', 's4', run((Q, w) => { let n = add(w, fd(w), h); for (let i = 0; i < 10; i++) n = add(w, fd(scale(add(w, n), .5)), h); const a = scale(add(w, n), h / 4), k = 2 / (1 + dot(a, a)), H = R.hat(a), C = mul(H, H).map((r, i) => r.map((x, j) => (i === j) + k * (x + H[i][j]))); return [mul(Q, C), n]; })]]; },
      plot(s) { return { series: s.series.map(([n, c, d]) => ({ name: n, col: c, pts: d.map(([t, e]) => [t, Math.max(1e-16, e[s.k])]) })), x: [0, 20], y: [-16, 1], unit: ' s' }; } },

    longrun: { cam: { dist: 9, zoom: 4.6, yaw: -1.2, pitch: .25, at: [0, 0, -.1] }, play: 1, controls: [pick('k', 'Start', ['wild', 'calm']), pick('d', 'Time step', ['1/64 s', '1/128 s']), slider('x', 'Playing speed', 1, 20, 8, 1, '×')],
      start(s) { s.m = R.arm3(); s.h = s.d == 1 ? 1 / 128 : 1 / 64; s.t = s.acc = 0; s.run = ['rk4', 'variational'].map(step => ({ step, q: [0, s.k == 1 ? 0 : .5, .5], v: [3, 0, 0], off: [0] })); s.E = R.energy(s.m, s.run[0].q, s.run[0].v); s.L = this.spin(s, s.run[0]); },
      spin: (s, r) => dot(R.crba(s.m, r.q)[0], r.v), // the momentum about the vertical
      tick(dt, s) { s.acc += dt * s.x; while (s.acc >= .25) { s.acc -= .25; for (const r of s.run) { for (let i = 0; i < .25 / s.h; i++) [r.q, r.v] = R[r.step](s.m, r.q, r.v, s.h, [0, 0, 0]); r.off.push(R.energy(s.m, r.q, r.v) - s.E); } s.t += .25; }
        for (const r of s.run) { r.now = r.q; if (s.acc > 0) { let q = r.q, v = r.v; for (let i = Math.round(s.acc / s.h); i > 0; i--) [q, v] = R[r.step](s.m, q, v, s.h, [0, 0, 0]); r.now = q; } } if (s.t >= 300) this.start(s); },
      draw(V, s) { const cols = [ink.s3, ink.s4], names = ['RKMK4', 'variational'], list = [];
        s.run.forEach((r, i) => { const T = R.fk(s.m, r.now || r.q).map(x => mul(trans(i ? 1.1 : -1.1, 0, .35), x)), col = cols[i]; list.push({ T: T[0], s: [.1, .1, .4], c: [0, 0, .2], col: ink.steel }, { T: T[1], s: [.5, .07, .07], c: [.25, 0, 0], col }, { T: T[2], s: [.4, .055, .055], c: [.2, 0, 0], col: ink.steel }); });
        V.boxes(list); const g = V.g, l = 14, w = V.w - 28, top = V.h * .74, h = V.h * .22, all = s.run.flatMap(r => r.off), hi = Math.max(1e-9, ...all), lo = Math.min(-1e-9, ...all), n = Math.max(80, s.run[0].off.length - 1), Y = e => top + h * (hi - e) / (hi - lo);
        g.lineWidth = 1; g.strokeStyle = ink.mute; g.beginPath(); g.moveTo(l, Y(0)); g.lineTo(l + w, Y(0)); g.stroke(); g.font = '600 14px Barlow, sans-serif'; g.fillStyle = ink.mute; g.fillText('energy change since the start', l, top - 8);
        s.run.forEach((r, i) => { g.strokeStyle = cols[i]; g.lineWidth = 2; g.beginPath(); r.off.forEach((e, k) => { const x = l + w * k / n; k ? g.lineTo(x, Y(e)) : g.moveTo(x, Y(e)); }); g.stroke(); V.text([i ? 1.1 : -1.1, 0, 1.35], names[i], cols[i], -30, 0); });
        return `after ${f(s.t, 0)} s      energy change  momentum\n` + s.run.map((r, i) => `${names[i].padEnd(15)}${f(r.off.at(-1), 4).padStart(9)} J   ${Math.abs(this.spin(s, r) / s.L - 1).toExponential(0)}`).join('\n'); } },

    drop: { cam: { dist: 6, zoom: 5.4, at: [.25, 0, .35] }, play: 1, controls: [slider('e', 'Bounciness e', 0, .9, .4, .1), slider('b', 'Push-out β', 0, 1, .2, .1), slider('h', 'Time step', 1, 10, 4, 1, ' ms')],
      start(s) { s.B = R.freeBox(); s.q = [pose(exp3([.5, .7, .2]), [0, 0, .9])]; s.v = [1, 0, 2, 0, 0, 0]; s.t = 0; s.hit = []; s.f = []; s.acc = 0; },
      tick(dt, s) { const h = s.h / 1000; s.acc += dt; while (s.acc > h) { s.acc -= h; const r = R.step(s.B.m, s.q, s.v, [0, 0, 0, 0, 0, 0], h, s.B.pts, { n: [0, 0, 1], d: 0, mu: .5 }, { e: +s.e, beta: +s.b, iters: 40 }); Object.assign(s, { q: r.q, v: r.v, hit: r.hit }); } s.t += dt; if (s.t > 6) this.start(s); },
      draw(V, s) { V.grid(eye(4), 5, .2); V.boxes([{ T: s.q[0], s: s.B.size, col: ink.mark }]); let tot = 0; for (const c of s.hit) { const F = scale(c.f, 1000 / s.h); tot += F[2]; const n = norm(F); if (n > .05) V.arrow(c.x, scale(F, Math.min(.05, .5 / n)), ink.force, 3); } const low = Math.min(...s.B.pts.map(([, r]) => act(s.q[0], r)[2]));
        return `corners near floor ${s.hit.length}\nupward force  ${f(tot, 1)} N (weight 9.8 N)\nlowest corner ${f(low * 1000, 2)} mm`; } },

    slope: { cam: { dist: 7, zoom: 4.3, yaw: -1.25, pitch: .2, at: [.3, 0, -.05] }, play: 1, controls: [pick('law', 'Friction model', ['Coulomb', 'convex']), slider('a', 'Slope', 0, 45, 28, 1, '°'), slider('mu', 'Friction μ', 0, 1, .4, .05), slider('it', 'Solver sweeps', 1, 60, 40, 1)],
      start(s) { const a = s.a * Math.PI / 180; s.Q = exp3([0, a, 0]); s.B = R.freeBox(); s.q = [pose(s.Q, mv(s.Q, [-.7, 0, .1]))]; s.v = [0, 0, 0, 0, 0, 0]; s.hit = []; s.t = 0; s.acc = 0; },
      tick(dt, s) { const h = .005; s.acc += dt; while (s.acc > h) { s.acc -= h; const r = R.step(s.B.m, s.q, s.v, [0, 0, 0, 0, 0, 0], h, s.B.pts, { n: s.Q.map(r => r[2]), d: 0, mu: +s.mu }, { law: s.law == 1 ? 'convex' : 'coulomb', iters: +s.it }); Object.assign(s, { q: r.q, v: r.v, hit: r.hit }); } s.t += dt; if (mv(tr(s.Q), pos(s.q[0]))[0] > 1.5 || s.t > 8) this.start(s); },
      draw(V, s) { const P = pose(s.Q, mv(s.Q, [.3, 0, 0])); V.grid(P, 5, .25); V.boxes([{ T: s.q[0], s: s.B.size, col: ink.mark }]); for (const c of s.hit) V.arrow(c.x, scale(c.f, 200 * .1), ink.force, 3);
        const x = mv(tr(s.Q), pos(s.q[0])), sp = norm(mv(rot(s.q[0]), s.v.slice(3))); return `tan(slope) = ${f(Math.tan(s.a * Math.PI / 180))}   μ = ${f(+s.mu)}\nspeed = ${f(sp, 3)} m/s   ${sp < .005 ? 'sticking' : 'sliding'}\ngap under the box = ${f((x[2] - .1) * 1000, 2)} mm`; } },

    track: { cam: { dist: 5, zoom: 4.6, yaw: -.95, at: [.2, .15, .4] }, play: 1, controls: [pick('c', 'Controller', ['PD', 'PD + gravity', 'computed torque']), slider('pay', 'Unknown payload', 0, 2, 0, .1, ' kg')],
      start(s) { s.m = R.arm3(); s.real = R.arm3(); const b = s.real.bodies[2]; b.G = b.G.map((r, i) => r.map((x, j) => x + R.inertia(+s.pay || 0, [0, 0, 0], [.4, 0, 0])[i][j])); const [q, v] = this.ref(0); s.q = q; s.v = v; s.t = 0; s.err = []; },
      ref(t) { const w = 2.4, A = [.8, .4, .6], c = [0, .8, -1], ph = [0, 1, 2]; return [0, 1, 2].map(k => A.map((a, i) => { const x = w * t + ph[i]; return k === 0 ? c[i] + a * Math.sin(x) : k === 1 ? a * w * Math.cos(x) : -a * w * w * Math.sin(x); })); },
      tick(dt, s) { const n = 8, h = dt / n; for (let i = 0; i < n; i++) { const [qd, vd, ad] = this.ref(s.t), e = add(qd, s.q, -1), de = add(vd, s.v, -1); let tau; if (s.c == 2) tau = R.rnea(s.m, s.q, s.v, ad.map((a, k) => a + 100 * e[k] + 20 * de[k])); else { tau = e.map((x, k) => 60 * x + 6 * de[k]); if (s.c == 1) tau = add(tau, R.bias(s.m, s.q, [0, 0, 0])); } const r = R.step(s.real, s.q, s.v, tau, h); s.q = r.q; s.v = r.v; s.t += h; s.tau = tau; } s.err.push(norm(add(this.ref(s.t)[0], s.q, -1))); if (s.err.length > 240) s.err.shift(); },
      draw(V, s) { V.grid(eye(4), 4, .2); const T = R.fk(s.m, s.q), G = R.fk(s.m, this.ref(s.t)[0]); V.boxes([{ T: T[0], s: [.1, .1, .4], c: [0, 0, .2], col: ink.steel }, { T: T[1], s: [.5, .07, .07], c: [.25, 0, 0], col: ink.mark }, { T: T[2], s: [.4, .055, .055], c: [.2, 0, 0], col: ink.steel }]);
        V.line([pos(G[1]), pos(G[2]), act(G[2], [.4, 0, 0])], ink.force, 3, [7, 5]); V.dot(act(T[2], [.4, 0, 0]), ink.ink, 4 + 4 * s.pay); V.text(act(G[2], [.4, 0, 0]), 'target'); const r = s.err.length ? Math.sqrt(s.err.reduce((a, x) => a + x * x, 0) / s.err.length) : 0;
        return `joint error now       ${f((s.err.at(-1) || 0) * 57.2958, 2)}°\nrms over last seconds ${f(r * 57.2958, 2)}°\ntorques ${vec(s.tau || [0, 0, 0], 1)} N·m`; } },

    elastic: { cam: { dist: 5, zoom: 4.6, yaw: -.95, at: [.2, .15, .4] }, play: 1, controls: [pick('c', 'Controller', ['rigid model', 'elastic feedforward', 'snap feedback'], 1), slider('K', 'Spring stiffness', 50, 400, 100, 10, ' N·m/rad'), slider('pay', 'Unknown payload', 0, .3, 0, .05, ' kg')],
      ref(t) { const w = 2.4, A = [.8, .4, .6], c = [0, .8, -1]; return [0, 1, 2, 3, 4].map(k => A.map((a, i) => (k ? 0 : c[i]) + a * w ** k * Math.sin(w * t + i + k * Math.PI / 2))); },
      start(s) { s.m = R.arm3(); s.real = R.arm3(); const b = s.real.bodies[2], P = R.inertia(+s.pay || 0, [0, 0, 0], [.4, 0, 0]); b.G = b.G.map((r, i) => add(r, P[i])); const q = this.ref(0)[0].map(x => x + .1), z = [0, 0, 0]; s.x = [q, z, add(q, R.bias(s.m, q, z), 1 / s.K), z]; s.t = 0; s.err = []; },
      motor(s) { const K = +s.K, B = .1, [q, v, th, om] = s.x, r = this.ref(s.t), pd = (a, w, u) => u.map((x, i) => x + 100 * (a[i] - th[i]) + 10 * (w[i] - om[i]));
        if (s.c == 0) return pd(r[0], r[1], add(R.rnea(s.m, r[0], r[1], r[2]), r[2], B));
        if (s.c == 1) { const [T, dT, ddT] = R.rneaRates(s.m, r[0], r.slice(1)); return pd(add(r[0], T, 1 / K), add(r[1], dT, 1 / K), add(add(T, r[2], B), ddT, B / K)); }
        const [a, j] = R.abaRates(s.m, q, v, [scale(add(th, q, -1), K), scale(add(om, v, -1), K)]), p = 20;
        const snap = r[4].map((x, i) => x + 4 * p * (r[3][i] - j[i]) + 6 * p * p * (r[2][i] - a[i]) + 4 * p ** 3 * (r[1][i] - v[i]) + p ** 4 * (r[0][i] - q[i])), [T, , ddT] = R.rneaRates(s.m, q, [v, a, j, snap]);
        return add(add(T, a, B), ddT, B / K); },
      tick(dt, s) { const n = 8, h = dt / n, rate = (x, u) => { const T = scale(add(x[2], x[0], -1), +s.K); return [x[1], R.accel(s.real, x[0], x[1], T), x[3], scale(add(u, T, -1), 10)]; }, go = (x, k, e) => x.map((y, i) => add(y, k[i], e));
        for (let i = 0; i < n; i++) { const u = this.motor(s), k1 = rate(s.x, u), k2 = rate(go(s.x, k1, h / 2), u), k3 = rate(go(s.x, k2, h / 2), u), k4 = rate(go(s.x, k3, h), u); s.x = go(go(go(go(s.x, k1, h / 6), k2, h / 3), k3, h / 3), k4, h / 6); s.t += h; s.u = u; }
        s.err.push(norm(add(this.ref(s.t)[0], s.x[0], -1))); if (s.err.length > 120) s.err.shift(); if (!(s.err.at(-1) < 4)) this.start(s); },
      draw(V, s) { V.grid(eye(4), 4, .2); const T = R.fk(s.m, s.x[0]), G = R.fk(s.m, this.ref(s.t)[0]); V.boxes([{ T: T[0], s: [.1, .1, .4], c: [0, 0, .2], col: ink.steel }, { T: T[1], s: [.5, .07, .07], c: [.25, 0, 0], col: ink.mark }, { T: T[2], s: [.4, .055, .055], c: [.2, 0, 0], col: ink.steel }]);
        V.line([pos(G[1]), pos(G[2]), act(G[2], [.4, 0, 0])], ink.force, 3, [7, 5]); V.dot(act(T[2], [.4, 0, 0]), ink.ink, 4 + 12 * s.pay); V.text(act(G[2], [.4, 0, 0]), 'target'); const r = s.err.length ? Math.sqrt(s.err.reduce((a, x) => a + x * x, 0) / s.err.length) : 0;
        return `joint error now       ${f((s.err.at(-1) || 0) * 57.2958, 3)}°\nrms over last 2 s     ${f(r * 57.2958, 3)}°\nspring wind-up ${vec(add(s.x[2], s.x[0], -1).map(x => x * 57.2958), 1)}°`; } },

    acrobot: { cam: { flat: true, yaw: -Math.PI / 2, pitch: 0, dist: 20, zoom: 9, at: [0, 0, .7] }, play: 1, controls: [slider('d', 'Starting tilt', 0, 5, 1.5, .1, '°'), slider('lim', 'Torque limit', 1, 60, 30, 1, ' N·m')],
      start(s) { s.m = R.chain(2); const d = s.d * Math.PI / 180; s.q = [Math.PI + d, -d]; s.v = [0, 0]; s.t = 0; s.u = 0; s.fell = 0; },
      tick(dt, s) { const K = [-294.928, -74.6564, -108.275, -31.9593], n = 4, h = dt / n; for (let i = 0; i < n; i++) { const x = [s.q[0] - Math.PI, s.q[1], ...s.v]; if (Math.abs(x[0]) > .8) s.fell = 1; s.u = s.fell ? 0 : Math.max(-s.lim, Math.min(+s.lim, -dot(K, x))); const r = R.rk4(s.m, s.q, s.v, h, [-.05 * s.fell * s.v[0], s.u - .05 * s.fell * s.v[1]]); [s.q, s.v] = r; } s.t += dt; if (s.t > (s.fell ? 6 : 9)) this.start(s); },
      draw(V, s) { const T = R.fk(s.m, s.q); V.line([[0, 0, 0], [0, 0, 2.05]], ink.line, 2, [5, 5]); V.boxes([rodBox(T[0], 1, .09, ink.mark), rodBox(T[1], 1, .09, ink.steel)]); T.forEach((t, i) => V.dot(pos(t), i ? ink.force : ink.ink, i ? 8 : 6)); V.text(pos(T[1]), 'motor', ink.ink, 14, 4); V.text([0, 0, 0], 'free pivot', ink.ink, 14, 14);
        return `tilt of rod 1 = ${f((s.q[0] - Math.PI) * 57.2958, 2)}°\nelbow torque  = ${f(s.u, 1)} N·m\n${s.fell ? 'Left the region where the linear model holds.' : 'LQR is balancing.'}`; } },

    swingup: { cam: { flat: true, yaw: -Math.PI / 2, pitch: 0, dist: 20, zoom: 5.2, at: [0, 0, 0] }, play: 1, controls: [pick('fb', 'Gains of the planner', ['off', 'on'], 1), slider('d', 'Start off by', -8, 8, 3, .5, '°')], button: ['Plan again', s => { s.plan = 0; D.swingup.start(s); }],
      start(s) { const h = .04, N = 75; s.m = R.chain(2); if (!s.plan) { s.task = { m: s.m, motors: [1], goal: () => ({ q: [Math.PI, 0], v: [0, 0], u: [0] }), running: [1, 1, 1, 1], final: [1000, 1000, 100, 100], effort: [.1], low: [-10], high: [10], h };
          s.now = R.rollout(s.task, { q: [[0, 0]], v: [[0, 0]], u: Array.from({ length: N }, () => [0]) }); s.memory = { damping: 0 }; s.n = 0; s.K = 0; s.plan = 1; }
        s.q = [s.d * Math.PI / 180, 0]; s.v = [0, 0]; s.t = 0; s.u = 0; s.path = []; },
      tick(dt, s) { if (!s.K) { const next = R.ilqrStep(s.task, s.now, s.memory), done = s.now.cost - next.cost < 1e-7 * s.now.cost; s.now = next; s.n++; if (done) s.K = R.gains(s.task, next); return; }
        const L = [-294.928, -74.6564, -108.275, -31.9593], h = .01; s.acc = Math.min((s.acc || 0) + dt, .05);
        while (s.acc > h) { s.acc -= h; const step = Math.round(s.t / h), i = step >> 2, on = +s.fb;
          if (i >= s.now.u.length) s.u = on ? -dot(L, [s.q[0] - Math.PI, s.q[1], ...s.v]) : 0;
          else if (step % 4 === 0) s.u = s.now.u[i][0] + (on ? dot(s.K[i][0], [...add(s.q, s.now.q[i], -1), ...add(s.v, s.now.v[i], -1)]) : 0);
          s.u = Math.max(-14, Math.min(14, s.u)); [s.q, s.v] = R.rk4(s.m, s.q, s.v, h, [0, s.u]); s.t += h; if (step % 2 === 0) { s.path.push(act(R.fk(s.m, s.q)[1], [0, 0, -1])); if (s.path.length > 180) s.path.shift(); } }
        if (s.t > 7) this.start(s); },
      draw(V, s) { const tip = q => act(R.fk(s.m, q)[1], [0, 0, -1]), T = R.fk(s.m, s.q); V.line(s.now.q.map(tip), s.K ? ink.line : ink.force, s.K ? 4 : 2); if (s.path.length > 1) V.line(s.path, ink.force, 2);
        V.boxes([rodBox(T[0], 1, .09, ink.mark), rodBox(T[1], 1, .09, ink.steel)]); T.forEach((t, i) => V.dot(pos(t), i ? ink.force : ink.ink, i ? 8 : 6)); V.text(pos(T[1]), 'motor', ink.ink, 14, 4);
        if (!s.K) return `planning: iteration ${s.n}\ncost = ${f(s.now.cost, 1)}\nplan ends ${f(Math.abs(s.now.q.at(-1)[0] - Math.PI) * 57.2958, 1)}° from upright`;
        return `planned in ${s.n} iterations, cost ${f(s.now.cost, 1)}\nt = ${f(s.t, 1)} s, ${s.t < 3 ? 'swinging up' : +s.fb ? 'holding with LQR' : 'no torque'}\nelbow torque = ${f(s.u, 1)} N·m`; } },

    trot: { cam: { dist: 4, zoom: 5, yaw: -.9, pitch: .25, at: [0, 0, .2] }, play: 1, controls: [slider('go', 'Speed', 0, .8, .4, .1, ' m/s'), slider('mu', 'Ground friction μ', .1, 1, .6, .05)], button: ['Push it', s => { s.push = 5; }],
      // which feet stand is decided here, diagonal legs swinging together; everything else is planned
      swing(k, leg) { const at = ((k % 10) + 10) % 10; return k >= 0 && at < 9 && (Math.floor(k / 10) % 2 === 1) === (leg === 1 || leg === 2) ? at / 9 : -1; },
      start(s) { const Q = R.quadruped(); s.m = Q.m; s.feet = Q.feet; s.q = s.stand = [trans(0, 0, .5 * Math.cos(.7)), ...[0, 1, 2, 3].flatMap(() => [0, .7, -1.4])]; s.v = new Array(18).fill(0); s.k = -10; s.x = 0; s.acc = 0; s.push = 0; s.hit = []; s.see = []; s.fell = 0;
        const b = R.bias(s.m, s.q, s.v), T = R.fk(s.m, s.q); s.own = b.slice(6); s.weight = b[5]; s.per = s.feet.map(([i, r]) => R.pointJac(s.m, s.q, i, r, eye(3), T[i])[2].slice(6).map(x => -x)); s.plan = Array.from({ length: 16 }, (_, i) => this.want(s, i).u); },
      want(s, i) { const q = s.stand.slice(), v = new Array(18).fill(0), sw = [0, 1, 2, 3].map(l => this.swing(s.k + i, l)), n = sw.filter(x => x < 0).length; let u = s.own; q[0] = trans(s.x + s.go * i / 50, 0, pos(q[0])[2]); v[3] = +s.go;
        sw.forEach((x, l) => { const b = .4 * Math.sin(Math.PI * Math.max(0, x)); q[3 * l + 2] += b; q[3 * l + 3] -= 2 * b; if (x < 0) u = add(u, s.per[l], s.weight / n); }); return { q, v, u }; },
      tick(dt, s) { const h = 1 / 50, W = [20, 20, 20, 5, 20, 200, ...[0, 1, 2, 3].flatMap(() => [4, 2, 2]), .5, .5, .5, 5, 5, 1, ...new Array(12).fill(.02)]; s.acc = Math.min(s.acc + dt, 2 * h); if (s.acc < h) return; s.acc -= h; // at most one plan per frame: a slow computer shows it slowly
        const goals = Array.from({ length: 17 }, (_, i) => this.want(s, i)), task = { m: s.m, motors: s.own.map((_, i) => i + 6), goal: i => goals[i], running: W, final: scale(W, .3), effort: new Array(12).fill(.002), low: new Array(12).fill(-40), high: new Array(12).fill(40), h,
          schedule: { pts: s.feet, n: [0, 0, 1], d: 0, mu: .4, standing: i => [0, 1, 2, 3].map(l => this.swing(s.k + i, l) < 0), weight: .2, beta: .2 } };
        const out = R.mpcOnGround(task, s.q, s.v, s.plan, 1), up = rot(s.q[0])[2][2]; if (!out || !(up > .7) || !(pos(s.q[0])[2] > .2)) { s.fell = 1; this.start(s); s.fell = 1; return; }
        s.plan = out[1]; s.see = out[2].q.map(q => pos(q[0])); const tau = [0, 0, 0, 0, 0, 0, ...out[0]]; let ex; s.pushing = s.push > 0; if (s.pushing) { s.push--; ex = new Array(18).fill(0); mv(tr(rot(s.q[0])), [0, 80, 0]).forEach((x, i) => { ex[3 + i] = x; }); }
        for (let j = 0; j < 5; j++) { const r = R.step(s.m, s.q, s.v, tau, h / 5, s.feet, { n: [0, 0, 1], d: 0, mu: +s.mu }, { iters: 40, push: ex }); Object.assign(s, { q: r.q, v: r.v, hit: r.hit }); } s.k++; s.x += s.go * h; },
      draw(V, s) { const T = R.fk(s.m, s.q), p = pos(T[0]); V.at = [p[0], 0, .2]; V.grid(trans(Math.round(p[0] / .15) * .15, 0, 0), 6, .15); const L = [{ T: T[0], s: [.5, .25, .12], col: ink.mark }]; T.slice(1).forEach((t, i) => { if (i % 3) L.push(rodBox(t, .25, i % 3 === 1 ? .045 : .032, ink.steel)); }); V.boxes(L);
        for (const c of s.hit) V.arrow(c.x, scale(c.f, 250 * .005 * .6), ink.force, 3); if (s.pushing) V.arrow(add(p, [0, -.45, 0]), [0, .28, 0], ink.ink, 5, '80 N'); if (s.see.length > 1) V.line(s.see, ink.force, 2, [5, 4]);
        return `feet on the ground: ${s.hit.length}\nforward ${f(p[0])} m, aside ${f(100 * p[1], 1)} cm\n${s.fell ? 'it fell, and started again' : 'torso height ' + f(p[2], 3) + ' m'}`; } },

    mpc: { cam: { dist: 9, zoom: 4.2, yaw: .6, pitch: .35, at: [0, 0, 1.1] }, play: 1, controls: [slider('N', 'Horizon', 3, 20, 12, 1, ' steps'), slider('top', 'Largest thrust', 1.1, 3, 2.5, .1, ' × weight')], button: ['Knock it', s => { s.v[0] += 5; }],
      start(s) { s.m = R.model([{ parent: -1, M: eye(4), S: R.FREE, G: R.inertia(1, R.boxI(1, .4, .4, .08)) }]); s.q = [pose(exp3([3, 0, 0]), [0, 0, 1.5])]; s.v = [0, 0, 0, 0, 0, 0]; s.t = 0; s.acc = 0; s.low = 9; s.u = [0, 0, 0, 0]; s.path = []; s.see = []; s.plan = Array.from({ length: +s.N }, () => [0, 0, 0, 9.81]); },
      want: t => ({ q: [trans(Math.cos(t), Math.sin(t), 1.5)], v: [0, 0, 0, -Math.sin(t), Math.cos(t), 0], u: [0, 0, 0, 9.81] }),
      tick(dt, s) { const h = 1 / 30, w = [1, 1, .3, 10, 10, 10, .1, .1, .1, 1, 1, 1], W = [5, 5, 1.5, 25, 25, 25, .5, .5, .5, 2.5, 2.5, 2.5]; s.acc = Math.min(s.acc + dt, h); if (s.acc < h - 1e-9) return; s.acc = 0;
        const t0 = s.t, task = { m: s.m, motors: [0, 1, 2, 5], goal: k => this.want(t0 + k * h), running: w, final: W, effort: [1, 1, 1, .02], low: [-.5, -.5, -.1, 0], high: [.5, .5, .1, s.top * 9.81], h };
        let now; [s.u, s.plan, now] = R.mpc(task, s.q, s.v, s.plan, 1); s.see = now.q.map(q => pos(q[0])); for (let k = 0; k < 4; k++) [s.q, s.v] = R.rk4(s.m, s.q, s.v, h / 4, [s.u[0], s.u[1], s.u[2], 0, 0, s.u[3]]); s.t += h;
        const p = pos(s.q[0]); s.low = Math.min(s.low, p[2]); s.path.push(p); if (s.path.length > 90) s.path.shift(); if (!(norm(p) < 40)) this.start(s); },
      draw(V, s) { V.grid(eye(4), 6, .3); V.line(Array.from({ length: 61 }, (_, i) => [Math.cos(i * Math.PI / 30), Math.sin(i * Math.PI / 30), 1.5]), ink.line, 3); if (s.path.length > 1) V.line(s.path, ink.mute, 2);
        const T = s.q[0], z = rot(T).map(r => r[2]); V.boxes([{ T, s: [.4, .4, .08], col: ink.mark }]); V.arrow(pos(T), scale(z, s.u[3] / 25), ink.force, 4); if (s.see.length > 1) V.line(s.see, ink.force, 2, [5, 4]); V.dot(pos(this.want(s.t).q[0]), ink.ink, 5);
        const e = norm(add(pos(T), pos(this.want(s.t).q[0]), -1)); return `distance to the target: ${f(e)} m\nthrust = ${f(s.u[3] / 9.81)} × weight\nlowest height so far: ${f(s.low)} m`; } },

    hooks: { cam: { flat: true, yaw: -Math.PI / 2, pitch: 0, dist: 20, zoom: 14, at: [.78, 0, -.4] }, play: 1, controls: [slider('n', 'Rods', 4, 10, 6, 2)], button: ['Let go', s => { s.held = false; }],
      start(s) { const n = +s.n, l = 2 / n; s.l = l; s.m = R.chain(n, l, 1 / n); s.pts = [[n - 1, [0, 0, -l]]]; let at = 0; s.q = Array.from({ length: n }, (_, i) => { const a = i < n / 2 - 1 || i === n / 2 ? -.9 : .9 - Math.PI, d = a - at; at = a; return d; }); s.v = s.q.map(() => 0); s.t = 0; s.acc = 0; s.held = true; s.f = [0, 0, 0]; s.x0 = this.end(s); },
      end: s => act(R.fk(s.m, s.q)[s.m.nv - 1], s.pts[0][1]),
      tick(dt, s) { const h = 1 / 240, rate = (q, v) => { const [a, f] = R.heldAccel(s.m, q, v, scale(v, -.03), s.held ? s.pts : []); return [v, a, f[0] || [0, 0, 0]]; }; s.acc += dt;
        while (s.acc > h) { s.acc -= h; s.t += h; const { q, v } = s, [k1, a1, f] = rate(q, v), [k2, a2] = rate(add(q, k1, h / 2), add(v, a1, h / 2)), [k3, a3] = rate(add(q, k2, h / 2), add(v, a2, h / 2)), [k4, a4] = rate(add(q, k3, h), add(v, a3, h)); s.f = f;
          s.q = q.map((x, i) => x + h / 6 * (k1[i] + 2 * k2[i] + 2 * k3[i] + k4[i])); s.v = v.map((x, i) => x + h / 6 * (a1[i] + 2 * a2[i] + 2 * a3[i] + a4[i])); } },
      draw(V, s) { V.line([[-.4, 0, 0], [1.7, 0, 0]], ink.line, 2); const T = R.fk(s.m, s.q), x = this.end(s); V.boxes(T.map(t => rodBox(t, s.l, .045, ink.steel))); T.forEach(t => V.dot(pos(t), ink.ink, 4)); V.dot(s.x0, ink.mark, 6); if (s.held) V.arrow(x, scale(s.f, .05), ink.force, 4);
        return s.held ? `right hook: ${f(s.f[0])} N sideways, ${f(s.f[2])} N up\nhalf the weight: 4.91 N\nheld end drifted by ${f(1000 * norm(add(x, s.x0, -1)), 3)} mm` : 'right hook: no force\nhalf the weight: 4.91 N\nthe end is free'; } },

    quadruped: { cam: { dist: 4, zoom: 5.4, yaw: .6, pitch: .28, at: [0, 0, .2] }, play: 1, controls: [slider('mu', 'Ground friction μ', .1, 1, .6, .05), slider('sw', 'Sway', 0, 8, 4, 1, ' cm')], button: ['Push it', s => { s.push = .15; }],
      start(s) { const Q = R.quadruped(), b = .7; s.m = Q.m; s.feet = Q.feet; s.q = [trans(0, 0, .5 * Math.cos(b)), ...[0, 1, 2, 3].flatMap(() => [0, b, -2 * b])]; s.v = new Array(18).fill(0); s.t = 0; s.push = 0; s.hit = []; s.acc = 0; s.F = undefined; },
      tick(dt, s) { const h = .004; s.acc = Math.min(s.acc + dt, .05); while (s.acc > h) { s.acc -= h; s.t += h; const T = R.fk(s.m, s.q), Q = rot(T[0]), p = pos(T[0]), a = Math.sin(Math.PI * s.t) * Math.min(1, s.t), Td = pose(exp3([0, .1 * a, .15 * a]), [0, s.sw / 100 * a, .36 + .02 * a]), w = mv(Q, s.v.slice(0, 3)), u = mv(Q, s.v.slice(3, 6)), M = 12.8;
          const F = add(add(scale(add(pos(Td), p, -1), 150 * M), u, -20 * M), [0, 0, 9.81 * M]), er = mv(tr(Q), add(scale(log3(mul(rot(Td), tr(Q))), 200), w, -25)), mo = mv(Q, [.35 * er[0], .55 * er[1], .75 * er[2]]);
          let com = [0, 0, 0]; s.m.bodies.forEach((b, i) => { const m = b.G[5][5]; com = add(com, act(T[i], [b.G[2][4] / m, b.G[0][5] / m, b.G[1][3] / m]), m / M); }); const arms = s.feet.map(([i, r]) => add(act(T[i], r), com, -1)); s.F = R.distribute(arms, [...mo, ...F], .4, 1e-4, 30, s.F);
          let tau = R.bias(s.m, s.q, s.v.map(() => 0)); s.feet.forEach(([i, r], k) => { const J = R.pointJac(s.m, s.q, i, r, eye(3), T[i]); tau = add(tau, R.tmv(J, s.F.slice(3 * k, 3 * k + 3)), -1); }); for (let i = 0; i < 6; i++) tau[i] = 0;
          let ex; if (s.push > 0) { s.push -= h; ex = new Array(18).fill(0); mv(tr(Q), [0, 40, 0]).forEach((x, i) => { ex[3 + i] = x; }); }
          const r = R.step(s.m, s.q, s.v, tau, h, s.feet, { n: [0, 0, 1], d: 0, mu: +s.mu }, { iters: 30, push: ex }); Object.assign(s, { q: r.q, v: r.v, hit: r.hit }); const P = pos(r.q[0]); if (!(Math.hypot(P[0], P[1]) < .9 && P[2] > .12 && P[2] < .8)) return this.start(s); } },
      draw(V, s) { V.grid(eye(4), 5, .15); const T = R.fk(s.m, s.q), L = [{ T: T[0], s: [.5, .25, .12], col: ink.mark }]; T.slice(1).forEach((t, i) => { if (i % 3) L.push(rodBox(t, .25, i % 3 === 1 ? .045 : .032, ink.steel)); }); V.boxes(L); for (const c of s.hit) V.arrow(c.x, scale(c.f, 250 * .005), ink.force, 3); if (s.push > 0) V.arrow(add(pos(T[0]), [0, -.45, 0]), [0, .28, 0], ink.ink, 5, '40 N');
        const ratio = Math.max(0, ...s.hit.map(c => Math.hypot(c.f[0], c.f[1]) / (c.f[2] || 1))); return `feet on the ground: ${s.hit.length}\nlargest tangent/normal ${f(ratio)} (limit ${f(+s.mu)})\ntorso height: ${f(pos(T[0])[2], 3)} m`; } },

    hero: { cam: { dist: 8, zoom: 3.3, yaw: .5, pitch: .3 }, play: 1, bare: 1, controls: [],
      start(s) { s.m = R.model([{ parent: -1, M: eye(4), S: R.FREE, G: R.inertia(1, [2, 1, 3]) }], [0, 0, 0]); s.q = [pose(exp3([0, -Math.PI / 2, 0]), [0, 0, 0])]; s.v = [3.2, .03, .02, 0, 0, 0]; s.path = []; if (calm) for (let i = 0; i < 260; i++) { this.tick(1 / 60, s); this.trace(s); } },
      tick(dt, s) { for (let i = 0; i < 2; i++) [s.q, s.v] = R.rk4(s.m, s.q, s.v, dt / 2, [0, 0, 0, 0, 0, 0]); this.trace(s); },
      trace(s) { s.path.push(act(s.q[0], [.2, 1.42, 0])); if (s.path.length > 420) s.path.shift(); },
      draw(V, s) { const T = s.q[0], n = s.path.length, K = '#17150f'; V.g.lineCap = 'butt'; for (let i = 0; i + 8 < n; i += 8) { V.g.globalAlpha = .15 + .75 * i / n; V.line(s.path.slice(i, i + 9), i + 80 > n ? '#c4142b' : K, i + 80 > n ? 4 : 1.6); } V.g.globalAlpha = 1;
        V.boxes([{ T, s: [.34, 2.6, .34], c: [.1, 0, 0], col: 'rgb(58,56,52)' }, { T, s: [1.5, .3, .3], c: [-.8, 0, 0], col: 'rgb(250,250,247)' }]);
        const [x, y] = V.p(act(T, [0, 0, 0])), g = V.g, r = 15; for (let k = 0; k < 4; k++) { g.fillStyle = k % 2 ? K : '#fff'; g.beginPath(); g.moveTo(x, y); g.arc(x, y, r, k * Math.PI / 2, (k + 1) * Math.PI / 2); g.fill(); } g.strokeStyle = K; g.lineWidth = 2; g.beginPath(); g.arc(x, y, r, 0, 7); g.stroke(); return ''; } }
  };

  // ---- line chart on a log axis
  function plot(svg, P) {
    const W = svg.clientWidth || 600, H = 300, l = 46, r = W < 480 ? 12 : 100, t = 12, b = 34, X = x => l + (x - P.x[0]) / (P.x[1] - P.x[0]) * (W - l - r), Y = y => t + (P.y[1] - Math.log10(y)) / (P.y[1] - P.y[0]) * (H - t - b);
    let o = ''; for (let k = -16; k <= 0; k += 4) o += `<line x1="${l}" x2="${W - r}" y1="${Y(10 ** k)}" y2="${Y(10 ** k)}" stroke="var(--line)"/><text x="${l - 8}" y="${Y(10 ** k) + 5}" text-anchor="end">${k ? '10' + String(k).replace('-', '⁻').replace(/\d/g, d => '⁰¹²³⁴⁵⁶⁷⁸⁹'[d]) : '1'}</text>`;
    for (let k = 0; k <= 20; k += 5) o += `<text x="${X(k)}" y="${H - 10}" text-anchor="middle">${k}${k === 20 ? ' s' : ''}</text>`;
    const ends = P.series.map(s => ({ s, y: Y(s.pts.at(-1)[1]) })).sort((a, b) => a.y - b.y); ends.forEach((e, i) => { if (i) e.y = Math.max(e.y, ends[i - 1].y + 17); }); for (let i = ends.length - 1, m = H - b; i >= 0; i--) { ends[i].y = Math.min(ends[i].y, m); m = ends[i].y - 17; }
    for (const s of P.series) o += `<polyline fill="none" stroke="var(--${s.col})" stroke-width="2" points="${s.pts.map(([x, y]) => X(x).toFixed(1) + ',' + Y(y).toFixed(1)).join(' ')}"/>`;
    if (W >= 480) for (const e of ends) o += `<text x="${W - r + 8}" y="${e.y + 5}">${e.s.name}</text>`;
    svg.setAttribute('height', H); svg.innerHTML = o + `<line class="cur" y1="${t}" y2="${H - b}" stroke="var(--mute)" visibility="hidden"/>`;
    return px => { const x = Math.max(0, Math.min(20, (px - l) / (W - l - r) * 20)), c = svg.querySelector('.cur'); c.setAttribute('x1', X(x)); c.setAttribute('x2', X(x)); c.setAttribute('visibility', 'visible'); return `at ${f(x, 1)} s\n` + P.series.map(s => s.name.padEnd(12) + s.pts.reduce((a, p) => Math.abs(p[0] - x) < Math.abs(a[0] - x) ? p : a)[1].toExponential(1)).join('\n'); };
  }

  // ---- mount
  const live = [];
  function mount(el) {
    const id = el.dataset.demo, d = D[id], s = {}, box = document.createElement('div'); box.className = 'panel';
    const media = document.createElement(d.chart ? 'div' : 'canvas'); let svg;
    if (d.chart) { media.className = 'chart'; media.innerHTML = `<div class="key"></div><svg width="100%" role="img" aria-label="Line chart of integrator error over time"></svg>`; svg = media.querySelector('svg'); } else { media.setAttribute('role', 'img'); media.setAttribute('aria-label', el.dataset.label || 'Interactive simulation'); }
    const out = document.createElement('pre'); out.className = 'read'; const ctl = document.createElement('div'); ctl.className = 'controls';
    const o = { el, d, s, on: false, run: !!d.play && !calm, dirty: true };
    d.controls.forEach(c => { const w = document.createElement('div'), cid = `${id}-${c.id}`; w.className = 'ctl'; s[c.id] = c.value;
      if (c.options) { w.innerHTML = `<span id="${cid}">${c.label}</span><div class="seg" role="group" aria-labelledby="${cid}">${c.options.map((x, i) => `<button type="button" id="${cid}-${i}" aria-pressed="${i === c.value}">${x}</button>`).join('')}</div>`; w.querySelectorAll('button').forEach((b, i) => { b.onclick = () => { s[c.id] = i; w.querySelectorAll('button').forEach((x, j) => x.setAttribute('aria-pressed', i === j)); change(c.id); }; }); }
      else { w.innerHTML = `<label for="${cid}">${c.label}</label><output for="${cid}">${c.value}${c.unit}</output><input type="range" id="${cid}" min="${c.min}" max="${c.max}" step="${c.step}" value="${c.value}">`; const i = w.querySelector('input'); i.oninput = () => { s[c.id] = +i.value; w.querySelector('output').textContent = i.value + c.unit; change(c.id); }; }
      ctl.append(w); });
    const change = k => { if (d.start && !(id === 'integrators' && k === 'k') && id !== 'quadruped' && id !== 'trot') d.start(s); if (k === 'c') s.err = []; o.dirty = true; wake(); };
    if (d.play && !d.bare) { const row = document.createElement('div'); row.className = 'btns'; const p = document.createElement('button'), r = document.createElement('button'); p.type = r.type = 'button'; const lab = () => { p.textContent = o.run ? 'Pause' : 'Play'; }; lab(); p.onclick = () => { o.run = !o.run; lab(); wake(); }; r.textContent = 'Restart'; r.onclick = () => { d.start(s); o.dirty = true; wake(); }; row.append(p, r);
      if (d.button) { const b = document.createElement('button'); b.type = 'button'; b.className = 'main'; b.textContent = d.button[0]; b.onclick = () => { d.button[1](s); o.run = true; lab(); wake(); }; row.append(b); } ctl.append(row); }
    if (d.bare) { el.append(media); if (d.play) { const p = document.createElement('button'); p.type = 'button'; p.className = 'pause'; const lab = () => { p.textContent = o.run ? 'Pause' : 'Play'; }; lab(); p.onclick = () => { o.run = !o.run; lab(); wake(); }; el.append(p); } } else { box.append(media, out, ctl); el.prepend(box); }
    o.start = () => { if (d.start) d.start(s); o.started = true; if (!svg) o.view = new View(media, { ...d.cam }); };
    o.paint = () => { if (svg) { const P = d.plot(s); media.querySelector('.key').innerHTML = P.series.map(x => `<span><i style="background:var(--${x.col})"></i>${x.name}</span>`).join(''); const at = plot(svg, P); out.textContent = at(1e9); svg.onpointermove = svg.onpointerdown = e => { out.textContent = at(e.clientX - svg.getBoundingClientRect().left); }; return; } o.view.begin(); const t = d.draw(o.view, s); if (t !== out.textContent) out.textContent = t; };
    new IntersectionObserver(e => { o.on = e.at(-1).isIntersecting; o.dirty = true; wake(); }, { rootMargin: '80px' }).observe(el); new ResizeObserver(() => { o.dirty = true; wake(); }).observe(media); live.push(o);
  }
  let going = false, last = 0;
  const wake = () => { if (!going) { going = true; last = performance.now(); requestAnimationFrame(loop); } };
  addEventListener('pointermove', wake);
  function loop(now) { const dt = Math.min(1 / 30, (now - last) / 1000); last = now; let more = false;
    for (const o of live) { if (!o.on) continue; if (!o.started) o.start(); if (o.run && dt > 0) { o.d.tick(dt, o.s); o.dirty = true; } if (o.dirty || o.view?.dirty) { o.dirty = false; if (o.view) o.view.dirty = false; o.paint(); } more ||= o.run; }
    if (more) requestAnimationFrame(loop); else going = false; }
  const recolour = () => { readInk(); live.forEach(o => { o.dirty = true; }); wake(); };
  readInk(); document.querySelectorAll('[data-demo]').forEach(mount);
  new MutationObserver(recolour).observe(document.documentElement, { attributes: true, attributeFilter: ['data-theme'] }); matchMedia('(prefers-color-scheme: dark)').addEventListener('change', recolour); document.fonts?.ready.then(recolour);
}
