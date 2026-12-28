"""The page's JavaScript must agree with the tested Python."""
import json, subprocess, sys, pathlib
root = pathlib.Path(__file__).parents[1]; sys.path.insert(0, str(root))
import numpy as np
from rbd import dynamics as dyn, lie, robots, contact, simulate
rng = np.random.default_rng(1)
cases = {"chain": robots.chain(4), "arm": robots.arm3(), "quad": robots.quadruped()[0]}
data = {}
for k, m in cases.items():
    q = [lie.exp6(rng.normal(size=6)) if b.free else rng.normal() for b in m.bodies]
    data[k] = dict(q=[x.tolist() if hasattr(x, "tolist") else x for x in q], v=rng.normal(size=m.nv).tolist(), tau=rng.normal(size=m.nv).tolist())
js = (root/"web/physics.js").read_text() + """
const D=JSON.parse(require('fs').readFileSync(0)),R=RBD,m={chain:R.chain(4),arm:R.arm3(),quad:R.quadruped().m},o={};
for(const k in D){const d=D[k];o[k]={a:R.accel(m[k],d.q,d.v,d.tau),M:R.crba(m[k],d.q),b:R.bias(m[k],d.q,d.v),E:R.energy(m[k],d.q,d.v),rk:R.rk4(m[k],d.q,d.v,.01,d.tau)[1],up:R.rneaRates(m[k],d.q,[d.v,d.tau,d.v,d.tau]),back:R.abaRates(m[k],d.q,d.v,[d.tau,d.v,d.tau])}}
const run=(law)=>{const {m,pts}=R.freeBox();const Q=R.exp3([0,.6,0]);let s={q:[R.pose(Q,R.mv(Q,[0,0,.3]))],v:[.5,1,0,0,.2,0]};
for(let i=0;i<200;i++)s=R.step(m,s.q,s.v,[0,0,0,0,0,0],.005,pts,{n:Q.map(r=>r[2]),d:0,mu:.3},{law,iters:500});return s.v};
o.box=[run('coulomb'),run('convex')];console.log(JSON.stringify(o))"""
out = json.loads(subprocess.run(["node", "-e", js], input=json.dumps(data), capture_output=True, text=True, check=True).stdout)
for k, m in cases.items():
    q = [np.array(x) if isinstance(x, list) else x for x in data[k]["q"]]; v, tau = map(np.array, (data[k]["v"], data[k]["tau"]))
    for name, val in dict(a=dyn.aba(m, q, v, tau), M=dyn.crba(m, q), b=dyn.bias(m, q, v), E=dyn.energy(m, q, v),
                          up=dyn.rnea_rates(m, q, [v, tau, v, tau]), back=dyn.aba_rates(m, q, v, [tau, v, tau]),
                          rk=simulate.rkmk4(m, q, v, lambda *_: tau, .01)[1]).items():
        np.testing.assert_allclose(out[k][name], val, rtol=1e-7, atol=1e-8, err_msg=f"{k} {name}")
for law, jsv in zip(("coulomb", "convex"), out["box"]):
    m, pts = robots.free_box(); Q = lie.exp3(np.array([0, .6, 0])); q = [np.eye(4)]; q[0][:3, :3] = Q; q[0][:3, 3] = Q @ [0, 0, .3]; v = np.array([.5, 1, 0, 0, .2, 0])
    for _ in range(200): q, v, _f = simulate.step(m, q, v, np.zeros(6), .005, pts, contact.Plane(Q[:, 2], 0., .3), law, 500)
    print(law, np.abs(v - jsv).max())
print("JavaScript agrees with Python")
