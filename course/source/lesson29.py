from tpl import *; from ringosc import *; import lt,numpy as np
from concurrent.futures import ThreadPoolExecutor as TP
SL="ring-oscillator"; D2=outdir(29,SL)
IC=".ic V(n5)=0 V(n1)=1.8 V(n2)=0 V(n3)=1.8 V(n4)=0"
MS=lambda v:(f".meas tran period TRIG V(n5) VAL={v} RISE=3 TARG V(n5) VAL={v} RISE=8",".meas tran iavg AVG -I(VDD) FROM=10n TO=40n")
# ring_supply: at 1.2 V a fixed window holds start-up edges and part periods, so average from rise 3 to rise 8
MSW=lambda v:(MS(v)[0],f".meas tran t3 WHEN V(n5)={v} RISE=3",f".meas tran t8 WHEN V(n5)={v} RISE=8",".meas tran iavg AVG -I(VDD) FROM=t3 TO=t8")
N=["ring_oscillator","ring_supply"]
C=[ring("Ring oscillator with five inverters",".ic V(n5)=0",".options plotwinsize=0",".tran 0 50n 0 10p uic",*MS("0.9")),
 ring("Ring oscillator with five supply voltages",".ic V(n5)=0",".options plotwinsize=0",".step param VS list 1.2 1.5 1.8 2.0",".tran 0 200n 0 20p uic",*MSW("{VS/2}"),vdd="{VS}",sh="1.2 to 2 V")]
for s,n in zip(C,N): s.save(f"{D2}/{n}")
C[0].fig(TMP+"/l29a.png",7.2,fs=8)
if __name__!="__main__": raise SystemExit
R=lt.both(D2,N); m=R[N[0]].m; T=m["period"]/5; print(m,T*1e9,"I",m["iavg"]*1e6)
def per(t,y,th): k=np.where((y[:-1]<th)&(y[1:]>=th))[0]; tt=t[k]+(th-y[k])/(y[k+1]-y[k])*(t[k+1]-t[k]); return float(np.diff(tt[2:8]).mean())
r=R[N[1]]; V=(1.2,1.5,1.8,2.0); FR=[]
for z,v in zip(r.steps(),V):
    t=r.x[z]; p=per(t,r["V(n5)"][z],v/2); w=(t>20e-9)&(t<20e-9+p*round((min(150e-9,t[-1])-20e-9)//p)); FR.append((1e-6/p,-np.trapezoid(r["I(VDD)"][z][w],t[w])/(t[w][-1]-t[w][0])*1e6)); 
print(FR)
r=R[N[0]]; t=r.x; tp=[]
def cross(y,th,a,up): k=np.where(((y[:-1]<th)&(y[1:]>=th)) if up else ((y[:-1]>th)&(y[1:]<=th)))[0]; k=k[t[k]>a][0]; return t[k]+(th-y[k])/(y[k+1]-y[k])*(t[k+1]-t[k])
c0=cross(r["V(n5)"],.9,20e-9,True); c1=cross(r["V(n1)"],.9,c0,False); c2=cross(r["V(n2)"],.9,c1,True); print("tp",(c1-c0)*1e9,(c2-c1)*1e9)
def xx(a): q=lt.alt(f"{D2}/{N[0]}.cir",*a[1],name=a[0]); return a[0],per(q.x,q["V(n5)"],.9)*1e9
import re as _r; cir=open(f"{D2}/{N[0]}.cir").read()
with TP(3) as p: print(*p.map(xx,[("k1",[("0 10f","0 100f")]),("k2",[("L=1u","L=0.5u")]),("k3",[("W=5.67u","W=11.34u"),("W=2u","W=4u")])]),sep="\n")
F,ax=plt.subplots(1,2,figsize=(6.9,2.6),gridspec_kw={"width_ratios":[1.5,1]}); x=ax[0]; r=R[N[0]]
for q,c in(("n5",B),("n1",O),("n2",G)): x.plot(r.x*1e9,r[f"V({q})"],color=c,lw=1.7,label=q)
x.legend(frameon=False,fontsize=8,loc="lower left",ncol=3,bbox_to_anchor=(0,.98)); x.set_xlim(20,30); x.set_xlabel("Time (ns)"); x.set_ylabel("Voltage (V)"); x=ax[1]; x.plot(V,[a for a,b in FR],color=B,lw=2,marker="o"); x.set_xlabel("VDD (V)"); x.set_ylabel("Frequency (MHz)"); x.set_ylim(0,360)
for x in ax: x.grid(color="#ececec"); x.tick_params(length=0)
p1=done(F,"l29p"); f0=1e3/(T*1e9)
S=[P("Connect an odd number of inverters in a circle and the circuit can never come to rest. It becomes a clock. It is also the first thing a chip factory builds to find out how fast a new process is."),
P("After this lesson you can calculate the frequency and current of a ring oscillator and explain why it reacts to the supply voltage. You will meet it again in the phase-locked loop of lesson 43. You need lesson 27."),
P("1. The circuit",h2),img(TMP+"/l29a.png",W),P("Five equal inverters. The output of the last one goes back to the first. The 10 fF capacitors stand for the wires."),
P("2. How it works",h2),P("<b>No stable state.</b> Suppose `n5` is 0. Then `n1` is 1, `n2` is 0, `n3` is 1, `n4` is 0, and so `n5` must be 1. That is a contradiction. The change runs around the ring forever. With an even number of inverters there is no contradiction, and the ring simply stores one bit. That is the memory cell of lesson 35."),
P("<b>Frequency.</b> A change needs one delay t_{p} per inverter. After one trip around the ring, every node has switched once. For a full period it must go around twice:")]
S+=eq(r"$f=\\dfrac{1}{2\\,N\\,t_p}\\qquad\\qquad I=N\\,C\\,V_{DD}\\,f$".replace("\\\\","\\"),12)
S+=[P("<b>The load</b> of each inverter is mostly the gate of the next one. This is why a ring oscillator measures the process itself: the transistor current divided by the gate capacitance."),
P("<b>Start.</b> A perfect simulator can find the balance point with all nodes at 0.9 V and stay there. We push it off with `.ic V(n5)=0`. A real ring starts from its own noise."),
P("3. Worked example",h2),P("The gate capacitance is 8.6 fF/µm² × 7.67 µm² = 66 fF. With the wire, C = 76 fF. For a sudden input step, lesson 27 gives:")]
S+=eq(r"$t_p=\dfrac{76\,\mathrm{fF}\times 0.9\,\mathrm{V}}{310\,\mathrm{\mu A}}=0.22\,\mathrm{ns}$",11.5)
S+=[P("But in a ring the input of each inverter is not a sudden step. It is the slow edge of the one before it, and for part of the time both transistors conduct. That costs roughly 50% extra. With 0.33 ns we expect f = 1/(2 × 5 × 0.33 ns) = 300 MHz and I = 5 × 76 fF × 1.8 V × 300 MHz = 0.2 mA."),
P("4. Simulate it",h2)]+files([(N[0],"Five inverters at 1.8 V"),(N[1],"The same with VDD = 1.2, 1.5, 1.8 and 2.0 V")])
S+=steps(["Run `ring_oscillator.asc` and plot `V(n5)`, `V(n1)` and `V(n2)`. Zoom in on a few periods.","Open the log with Ctrl+L. `period` covers five periods, so divide it by 5. `iavg` is the average supply current.","Run `ring_supply.asc` and compare the periods."])
S+=[shot(p1,head=SEE,cap="<b>Left:</b> each node follows the one before it, upside down and a little later. <b>Right:</b> a higher supply voltage makes the ring faster.")]
S+=tab([["Quantity","By hand","Simulated"],["Frequency at 1.8 V","300 MHz",f"{f0:.0f} MHz"],["Delay per inverter","0.33 ns",f"{T*1e9/10:.2f} ns"],["Supply current","0.2 mA",f"{m['iavg']*1e3:.2f} mA"]]+[[f"Frequency at {v:.1f} V","",f"{a:.0f} MHz"] for v,(a,b) in zip(V,FR) if v!=1.8],(.4,.3,.3))
S+=[P("Between 1.2 V and 2 V the frequency grows by a factor of three. This is useful, because a voltage can now control a frequency. That is a <b>voltage-controlled oscillator</b>, or VCO. It is also a problem, because every bit of supply noise shakes the clock. This shaking is called jitter."),
P("<b>If your result is different:</b> if all nodes stay at 0.9 V, the start condition is missing. Check the `.ic` line and the word `uic` in the `.tran` line. If the frequency changes when you change the time step, the step is too large. We use 10 ps.")]
S+=ex(["What frequency do you expect from 11 inverters of the same size?","The wires get longer and each capacitor grows from 10 to 100 fF. Estimate the new period.","All transistors are made twice as wide. Does the ring run twice as fast?","The transistors are made half as long, L = 0.5 µm. How do the current and the gate capacitance change, and what happens to the period?","Why does a ring with four inverters not work?","At 1.0 V this ring stops completely. Look at the threshold voltages and explain why."])
S+=[P("Key points",h2),P("An odd number of inverters in a ring makes a clock with f = 1/(2·N·t_{p}). Wider transistors do not help, shorter ones do. The frequency follows the supply voltage.")]
A=["The frequency falls by 11/5: <b>about 127 MHz</b>.","The load goes from 76 to 166 fF, so the period becomes about 3.6 × 166/76 = 7.8 ns. The simulation gives <b>8.5 ns</b>.","<b>No.</b> The current doubles, but so does the gate capacitance of the next inverter. Only the 10 fF wire counts less. The simulation gives 3.31 ns instead of 3.59 ns.","Twice the current and half the capacitance, so about <b>four times faster</b> without the wire. The simulation gives 1.17 ns, three times faster. This is why the industry keeps making transistors shorter.","With an even number the states fit together: 0, 1, 0, 1. The ring <b>locks</b> and stays there.","The NMOS needs 0.5 V to turn on and the PMOS needs 0.5 V below VDD. At 1.0 V and with the input in the middle, <b>both are off</b>, and nothing drives the output. Real transistors still conduct a little there, so a real ring would run, but very slowly."]
if __name__=="__main__": build(29,SL,"The ring oscillator","Digital circuits. About 45 minutes.",S,A,[qs("both schematics and their `.cir` copies ran and gave the same results. The answers to exercises 2, 3 and 4 were checked with extra runs."),QS])
