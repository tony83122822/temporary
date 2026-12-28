"""The page's JavaScript must agree with the tested Python."""
import json, subprocess, sys, pathlib
root = pathlib.Path(__file__).parents[1]; sys.path.insert(0, str(root))
import numpy as np
from rbd import derivatives, dynamics as dyn, held, lie, robots, contact, simulate, trajopt, variational
from rbd.model import FREE, Body, Model, spatial_inertia
rng = np.random.default_rng(1)
cases = {"chain": robots.chain(4), "arm": robots.arm3(), "quad": robots.quadruped()[0]}
data = {}
for k, m in cases.items():
    q = [lie.exp6(rng.normal(size=6)) if b.free else rng.normal() for b in m.bodies]
    data[k] = dict(q=[x.tolist() if hasattr(x, "tolist") else x for x in q], v=rng.normal(size=m.nv).tolist(), tau=rng.normal(size=m.nv).tolist())
dog, feet = robots.quadruped()
stand = dict(q=[lie.trans(0, 0, .37) @ lie.exp6(.05*rng.normal(size=6))] + [x + .1*rng.normal() for x in [0, .7, -1.4]*4],
             v=.3*rng.normal(size=18), tau=np.r_[np.zeros(6), 3*rng.normal(size=12)])
data["stand"] = {k: [x.tolist() if hasattr(x, "tolist") else x for x in y] for k, y in stand.items()}
js = (root/"web/physics.js").read_text() + (root/"web/trajopt.js").read_text() + """
const D=JSON.parse(require('fs').readFileSync(0)),R=RBD,m={chain:R.chain(4),arm:R.arm3(),quad:R.quadruped().m},o={};
for(const k in m){const d=D[k];o[k]={a:R.accel(m[k],d.q,d.v,d.tau),M:R.crba(m[k],d.q),b:R.bias(m[k],d.q,d.v),E:R.energy(m[k],d.q,d.v),rk:R.rk4(m[k],d.q,d.v,.01,d.tau)[1],va:R.variational(m[k],d.q,d.v,.01,d.tau)[1],up:R.rneaRates(m[k],d.q,[d.v,d.tau,d.v,d.tau]),back:R.abaRates(m[k],d.q,d.v,[d.tau,d.v,d.tau])}}
const run=(law)=>{const {m,pts}=R.freeBox();const Q=R.exp3([0,.6,0]);let s={q:[R.pose(Q,R.mv(Q,[0,0,.3]))],v:[.5,1,0,0,.2,0]};
for(let i=0;i<200;i++)s=R.step(m,s.q,s.v,[0,0,0,0,0,0],.005,pts,{n:Q.map(r=>r[2]),d:0,mu:.3},{law,iters:500});return s.v};
o.box=[run('coulomb'),run('convex')];
for(const k in m){const d=D[k],x=m[k];o[k].D=R.rneaDerivatives(x,d.q,d.v,d.tau).flat();o[k].S=R.stepDerivatives(x,d.q,d.v,d.tau,.02,[0,x.nv-1]).flat()}
{const x=R.model([{parent:-1,M:R.eye(4),S:R.FREE,G:R.inertia(1,[.0139,.0139,.0267])}]),task={m:x,motors:[0,1,2,5],goal:i=>({q:[R.trans(0,0,.1*i)],v:[0,0,0,0,0,1],u:[0,0,0,9.81]}),running:Array(12).fill(1),final:Array(12).fill(20),effort:[1,1,1,.02],low:[-.5,-.5,-.1,0],high:[.5,.5,.1,25],h:.03};
const s=R.ilqr(task,[R.exp6([2,.3,0,0,0,0])],[0,0,1,0,0,0],Array.from({length:10},()=>[0,0,0,9.81]),4);o.plan={u:s.u,K:R.gains(task,s)}}
{const {m:x,feet}=R.quadruped(),w=D.stand,n=x.nv,on=i=>[true,i%4<2,i%4<2,true],s={pts:feet,n:[0,0,1],d:0,mu:.4,standing:on,weight:.2,beta:.2},h=.02;
const [a,f]=R.heldAccel(x,w.q,w.v,w.tau,[feet[0],feet[3]]),t=R.heldStep(x,w.q,w.v,w.tau,h,s,2,[...Array(n).keys()]);
const task={m:x,motors:[...Array(12).keys()].map(i=>i+6),goal:i=>({q:w.q,v:w.v.map(()=>0),u:w.tau.slice(6)}),running:Array(36).fill(5),final:Array(36).fill(2),effort:Array(12).fill(.01),low:Array(12).fill(-20),high:Array(12).fill(20),h,schedule:s};
let u,plan=Array(6).fill(w.tau.slice(6));[u,plan]=R.mpcOnGround(task,w.q,w.v,plan,3);const first=u;[u,plan]=R.mpcOnGround(task,w.q,w.v,plan,1);
o.held={a,f,v:t.v,F:t.f,A:t.A,B:t.B,C:t.C,first,u,K:plan.K}}
console.log(JSON.stringify(o))"""
out = json.loads(subprocess.run(["node", "-e", js], input=json.dumps(data), stdout=subprocess.PIPE, text=True, check=True).stdout)
for k, m in cases.items():
    q = [np.array(x) if isinstance(x, list) else x for x in data[k]["q"]]; v, tau = map(np.array, (data[k]["v"], data[k]["tau"]))
    for name, val in dict(a=dyn.aba(m, q, v, tau), M=dyn.crba(m, q), b=dyn.bias(m, q, v), E=dyn.energy(m, q, v),
                          up=dyn.rnea_rates(m, q, [v, tau, v, tau]), back=dyn.aba_rates(m, q, v, [tau, v, tau]),
                          rk=simulate.rkmk4(m, q, v, lambda *_: tau, .01)[1],
                          va=variational.variational_step(m, q, v, tau, .01)[1]).items():
        np.testing.assert_allclose(out[k][name], val, rtol=1e-7, atol=1e-8, err_msg=f"{k} {name}")
    np.testing.assert_allclose(out[k]["D"], np.vstack(derivatives.rnea_derivatives(m, q, v, tau)), atol=1e-8, err_msg=k)
    A, B = derivatives.step_derivatives(m, q, v, tau, .02)
    np.testing.assert_allclose(np.array(out[k]["S"][:2 * m.nv]), A, rtol=1e-7, atol=1e-8, err_msg=k)
    np.testing.assert_allclose(np.array(out[k]["S"][2 * m.nv:]), B[:, [0, m.nv - 1]], rtol=1e-7, atol=1e-8, err_msg=k)
def goal(i): T = np.eye(4); T[2, 3] = .1 * i; return [T], np.array([0, 0, 0, 0, 0, 1.]), np.array([0, 0, 0, 9.81])
m = Model([Body(-1, np.eye(4), FREE, spatial_inertia(1, np.diag([.0139, .0139, .0267])))])
task = trajopt.Task([0, 1, 2, 5], goal, np.ones(12), np.full(12, 20.), np.array([1, 1, 1, .02]), np.array([-.5, -.5, -.1, 0]), np.array([.5, .5, .1, 25]), .03)
(_, _, us), K, _ = trajopt.ilqr(m, task, [lie.exp6(np.array([2, .3, 0, 0, 0, 0]))], np.array([0, 0, 1., 0, 0, 0]), np.tile(goal(0)[2], (10, 1)), 4)
np.testing.assert_allclose(out["plan"]["u"], us, atol=1e-6); np.testing.assert_allclose(out["plan"]["K"], K, atol=1e-5)
q, v, tau = stand.values(); h, on = .02, lambda i: [True, i % 4 < 2, i % 4 < 2, True]
s = held.Schedule(feet, contact.Plane(np.array([0, 0, 1.]), 0., .4), on)
a, f = held.held_aba(dog, q, v, tau, [feet[0], feet[3]]); A, B, C, F = held.held_step_derivatives(dog, q, v, tau, h, s, 2)
task = trajopt.Task(list(range(6, 18)), lambda i: (q, 0*v, tau[6:]), np.full(36, 5.), np.full(36, 2.), np.full(12, .01), np.full(12, -20.), np.full(12, 20.), h, s)
first, plan = trajopt.mpc_on_ground(dog, task, q, v, np.tile(tau[6:], (6, 1)), 3); u, plan = trajopt.mpc_on_ground(dog, task, q, v, plan)
for name, val in dict(a=a, f=f, v=held.held_step(dog, q, v, tau, h, s, 2)[1], F=F, A=A, B=B, C=C, first=first, u=u, K=plan[1]).items():
    np.testing.assert_allclose(out["held"][name], val, rtol=1e-5, atol=1e-5 * np.abs(val).max(), err_msg="held " + name)
for law, jsv in zip(("coulomb", "convex"), out["box"]):
    m, pts = robots.free_box(); Q = lie.exp3(np.array([0, .6, 0])); q = [np.eye(4)]; q[0][:3, :3] = Q; q[0][:3, 3] = Q @ [0, 0, .3]; v = np.array([.5, 1, 0, 0, .2, 0])
    for _ in range(200): q, v, _f = simulate.step(m, q, v, np.zeros(6), .005, pts, contact.Plane(Q[:, 2], 0., .3), law, 500)
    print(law, np.abs(v - jsv).max())
print("JavaScript agrees with Python")
