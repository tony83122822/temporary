from tpl import *; from dig import *; import lt,numpy as np
from concurrent.futures import ThreadPoolExecutor as TP
SL="cmos-inverter"; D2=outdir(27,SL)
def mk(title,vin,sh,*d,cl=None,**k):
    s=Sch(title); inv(s,304,48,**k); s.w((304,176),(464 if cl else 400,176)); s.net((464 if cl else 400,176),"out"); v=s.put("voltage","VIN","+",(96,208),vin,show=sh); s.gnd(v["-"]); s.net((96,176),"in","up"); s.w((96,208),(96,176),(240,176))
    if cl: s.w((400,176),(400,192)); cap(s,"CL",400,192,cl)
    src(s,"VDD",576,112,"vdd","1.8","1.8 V"); s.d(*d,N1,P1); return s
PU="PULSE(0 1.8 1n 0.02n 0.02n 5n 10n)"; TR=(".tran 0 21n 0 5p",".meas tran tphl TRIG V(in) VAL=0.9 RISE=1 TARG V(out) VAL=0.9 FALL=1",".meas tran tplh TRIG V(in) VAL=0.9 FALL=1 TARG V(out) VAL=0.9 RISE=1",".meas tran charge INTEG -I(VDD) FROM=0.5n TO=10.5n")
N=["inverter_curve","inverter_sizes","inverter_delay"]
C=[mk("CMOS inverter, transfer curve","0","0 to 1.8 V",".dc VIN 0 1.8 1m",".meas dc vm FIND V(in) WHEN V(out)=V(in)"),
 mk("CMOS inverter with three PMOS widths","0","0 to 1.8 V",".step param WP list 1u 5.67u 20u",".dc VIN 0 1.8 1m",".meas dc vm FIND V(in) WHEN V(out)=V(in)",wp="{WP}",showp="WP/1"),mk("CMOS inverter, delay and energy",PU,"0 / 1.8 V\n100 MHz",*TR,cl="100f")]
for s,n in zip(C,N): s.save(f"{D2}/{n}")
C[2].fig(TMP+"/l27a.png",4.6)
if __name__!="__main__": raise SystemExit
R=lt.both(D2,N); r=R[N[0]]; vi,vo=r.x,r["V(out)"]; g=np.gradient(vo,vi); k=np.where(g<-1)[0]; VIL,VIH=vi[k[0]],vi[k[-1]]; ip=np.abs(r["I(VDD)"])*1e6; VM=float(vi[np.argmin(abs(vi-vo))]); print(VIL,VIH,vo[k[0]],vo[k[-1]],"gain",g.min(),"ipk",ip.max(),vi[ip.argmax()],"idle",ip[0],ip[-1])
r1=R[N[1]]; VS=[float(r1.x[z][np.argmin(abs(r1.x[z]-r1["V(out)"][z]))]) for z in r1.steps()]; print(VS); m=R[N[2]].m; print(m)
def xx(a): return a[0],lt.alt(f"{D2}/{N[2]}.cir",*a[1],name=a[0]).m
with TP(3) as p: print(*p.map(xx,[("i1",[("@CL","CL * 200f")]),("i2",[("W=5.67u","W=2u")]),("i3",[("VDD vdd 0 1.8","VDD vdd 0 1.2"),("0 1.8 1n","0 1.2 1n"),("VAL=0.9","VAL=0.6")])]),sep="\n")
F,ax=plt.subplots(1,2,figsize=(6.9,2.7)); x=ax[0]; x.plot(vi,vo,color=B,lw=2); x.plot(vi,vi,color=GR,lw=1,ls="--"); mark(x,VM,VM,"V$_M$ = 0.90 V",(10,3)); x.axvspan(0,VIL,color=G,alpha=.1); x.axvspan(VIH,1.8,color=O,alpha=.1); x.text(.08,.3,"input\nreads 0",color=G,fontsize=8); x.text(1.3,1.2,"input\nreads 1",color=O,fontsize=8); x.set_xlabel("V(in) (V)"); x.set_ylabel("V(out) (V)"); x.set_title("Transfer curve",fontsize=9)
x=ax[1]; x.plot(vi,ip,color=B,lw=2); x.set_xlabel("V(in) (V)"); x.set_ylabel("Supply current (µA)"); x.set_title("Current during the switch",fontsize=9)
for x in ax: x.grid(color="#ececec"); x.tick_params(length=0); x.set_xlim(0,1.8)
p1=done(F,"l27p"); r=R[N[2]]; F,x=fig("s",h=2.3); x.plot(r.x*1e9,r["V(in)"],color=O,lw=1.6,label="input"); x.plot(r.x*1e9,r["V(out)"],color=B,lw=2,label="output"); x.axhline(.9,color=GR,lw=1,ls="--"); x.legend(frameon=False,loc="center right"); x.set_xlim(.5,8.5); x.set_xlabel("Time (ns)"); x.set_ylabel("Voltage (V)"); p2=done(F,"l27t")
S=[P("The digital half of the course starts here. You already know both transistors of this circuit from the analog lessons. Now they work as switches. Every digital chip is built from millions of circuits like this one."),
P("After this lesson you can size an inverter, read its noise margins, and calculate its delay and power. You need lessons 4 and 6."),
P("1. The circuit",h2),img(TMP+"/l27a.png",W*.72),
P("A PMOS pulls the output up to VDD, and an NMOS pulls it down to ground. Both gates are connected to the input. CL stands for the wires and the gates that the output has to drive."),
P("2. How it works",h2),
P("<b>Two switches.</b> With 0 V at the input, the NMOS is off and the PMOS is on, so the output is 1.8 V. With 1.8 V it is the other way round. In both states one transistor is off, so <b>no current flows from the supply</b>. This is why CMOS won."),
P("<b>In the middle</b> both conduct, and the circuit is the common-source amplifier of lesson 6 with a gain of about 50. That high gain is useful: it cleans up a weak signal. The input where V(out) = V(in) is the switching point V_{M}. It is at VDD/2 when both transistors are equally strong. Holes are slower than electrons, so the PMOS must be wider:")]
S+=eq(r"$\dfrac{W_P}{W_N}=\dfrac{K_{PN}}{K_{PP}}=\dfrac{170}{60}=2.83$",11.5)
S+=[P("<b>Noise margin.</b> Below V_{IL} the input surely reads as 0, and above V_{IH} as 1. These are the points where the gain is −1. A clean 0 may pick up noise as large as V_{IL} before anything goes wrong."),
P("<b>Delay and energy.</b> The output moves as fast as the transistors can charge CL. The delay is measured from the middle of the input edge to the middle of the output edge. For each full cycle the supply delivers the charge CL × VDD:")]
S+=eq(r"$t_p\approx\dfrac{C_L\,V_{DD}/2}{I_{avg}}\qquad\qquad E=C_L V_{DD}^2\qquad\qquad P=C_L V_{DD}^2\,f$",11.5)
S+=[P("3. Worked example",h2),P("<b>Sizes:</b> WN = 2 µm, so WP = 2 × 2.83 = 5.67 µm."),
P("<b>Delay:</b> while the output falls from 1.8 V to 0.9 V, the NMOS current goes from 340 to 280 µA, about 310 µA on average. So the delay is 100 fF × 0.9 V / 310 µA = 0.29 ns."),
P("<b>Power:</b> 100 fF × 1.8² = 0.32 pJ per cycle. At 100 MHz that is 32 µW. A chip with a million such gates would use 32 W, if all of them switched in every cycle."),
P("4. Simulate it",h2)]+files([(N[0],"Output against input"),(N[1],"The same with WP = 1, 5.67 and 20 µm"),(N[2],"Delay and charge at 100 MHz")])
S+=steps(["Run `inverter_curve.asc` and plot `V(out)`. Add `-I(VDD)` to see the current pulse in the middle.","Run `inverter_sizes.asc`. A wide PMOS moves the curve to the right, a narrow one to the left.","Run `inverter_delay.asc` and open the log with Ctrl+L. `tphl` is the delay of the falling output, `tplh` of the rising output, and `charge` is what the supply delivers in one cycle."])
S+=[shot(p1,head=SEE,cap="<b>Left:</b> the steep part cleans up the signal. <b>Right:</b> supply current flows only while the input passes the middle."),shot(p2,"<b>Switching with 100 fF.</b> The output needs time to charge and discharge CL.")]
E_=m["charge"]*1.8*1e12
S+=tab([["Quantity","By hand","Simulated"],["Switching point V_{M}","0.90 V",f"{VM:.2f} V"],["V_{M} with WP = 1 µm / 20 µm","lower / higher",f"{VS[0]:.2f} V / {VS[2]:.2f} V"],["V_{IL} and V_{IH}","",f"{VIL:.2f} V and {VIH:.2f} V"],["Delay, output falling","0.29 ns",f"{m['tphl']*1e9:.2f} ns"],["Delay, output rising","0.29 ns",f"{m['tplh']*1e9:.2f} ns"],["Energy per cycle","0.32 pJ",f"{E_:.2f} pJ"],["Power at 100 MHz","32 µW",f"{E_*100:.0f} µW"]],(.42,.29,.29))
S+=[P("The simulation is a little slower and uses a little more energy, because the transistors have capacitance of their own. Look at V_{M}: even a 20 times wider PMOS moves it by only 0.28 V. The inverter is not fussy about sizes."),
P("<b>A real chip leaks.</b> The models of this course turn off completely below the threshold voltage. Real small transistors still pass a tiny current, and with a billion of them it adds up."),
P("<b>If your result is different:</b> if the output only moves between 1.8 V and about 1 V, one transistor is missing or upside down. The source of the PMOS must be at VDD.")]
S+=ex(["CL is doubled to 200 fF. What are the new delay and energy?","WP is made equal to WN, 2 µm. Which edge gets slower, and by how much?","The supply is lowered to 1.2 V. By how much does the energy per cycle fall? What happens to the delay?","One inverter drives a second one of the same size. What load does the first one see?","An input signal is stuck at 0.9 V, for example because a wire is broken. Why is that bad?","A clock wire of 20 pF switches at 200 MHz with 1.8 V. What power does it use?"])
S+=[P("Key points",h2),P("An inverter is two switches that are never on together at rest. Make the PMOS about 2.8 times wider for equal edges. Delay grows with CL. Power is CL × VDD² × f, so a lower supply voltage saves the most.")]
A=["Nearly double: <b>0.60 ns</b> falling and 0.62 ns rising in the simulation. The energy is 0.69 pJ.","The <b>rising</b> edge, because the PMOS does that. It should be 2.8 times slower: the simulation gives 0.93 ns instead of 0.34 ns.","The energy goes with VDD²: (1.2/1.8)² = 0.44, so it falls by <b>56%</b>. The simulation gives 0.16 pJ instead of 0.36 pJ. But the delay <b>more than doubles</b>, to 0.72 and 0.79 ns.","The <b>gate capacitance</b> of its two transistors: C_{ox} × (WN + WP) × L = 8.6 fF/µm² × 7.67 µm² = 66 fF, plus the wire.","Both transistors conduct, and about <b>30 µA</b> flows from supply to ground all the time. On a chip no input may be left floating.","20 pF × 3.24 V² × 200 MHz = <b>13 mW</b>. The clock is often the largest consumer on a chip."]
if __name__=="__main__": build(27,SL,"The CMOS inverter","Digital circuits. About 60 minutes.",S,A,[qs("all three schematics and their `.cir` copies ran and gave the same results. The answers to exercises 1, 2 and 3 were checked with extra runs."),QS])
