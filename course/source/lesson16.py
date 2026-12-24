from tpl import *; from ota import ota; import lt,numpy as np
from concurrent.futures import ThreadPoolExecutor as TP
SL="mirror-load"; D2=outdir(16,SL)
D=dict(cl=None,shown="1.0 V\n− signal"); df=dict(vp="1.0 AC 0.5",vn="1.0 AC 0.5 180"); 
AC=(".ac dec 10 1 1k",".meas ac gain FIND mag(V(o1)) AT=10"); OP=(".op",".options logopinfo"); DC=(".dc VP 0.7 1.3 0.0005",)
N=["resistor_load_gain","mirror_load_gain","mirror_load_op","resistor_load_dc","mirror_load_dc"]
C=[ota("Differential pair with resistor loads",*AC,load="r",**df,**D),ota("Differential pair with a mirror load",*AC,**df,**D),ota("Mirror load, operating point",*OP,vp="1.0",**D),ota("Resistor loads, DC sweep",*DC,load="r",vp="1.0",**D),ota("Mirror load, DC sweep",*DC,vp="1.0",**D)]
for s,n in zip(C,N): s.save(f"{D2}/{n}")
C[1].fig(TMP+"/l16a.png",5.6,fs=9)
R=lt.both(D2,N); db=lambda r,k="gain":10**(r.m[k][0]/20); g=[db(R[n]) for n in N[:2]]; Q=lt.op(R[N[2]]); o=R[N[2]]; print(g,{k:(v["Id"],v["Vds"],v["Vdsat"],v["Gm"],v["Gds"]) for k,v in Q.items()},{k:float(o[f"V({k})"][0]) for k in("o1","x","t")})
F,x=fig("a",h=2.8)
for n,c in((N[3],O),(N[4],B)): r=R[n]; x.plot((r.x-1)*1e3,r["V(o1)"],color=c,lw=2)
r=R[N[4]]; print("range",[float(np.interp(q,r.x,r["V(o1)"])) for q in(.99,1,1.01,1.05,1.2)])
x.set_xlim(-200,200); x.set_ylim(0,1.9); x.text(12,.45,"mirror load",color=B); x.text(88,1.33,"resistor loads",color=O); x.set_xlabel("Input difference, inp − inn (mV)"); x.set_ylabel("V(o1) (V)"); p1=done(F,"l16p")
f=D2+"/"
with TP(3) as p:
    J=[p.submit(lt.alt,f+N[1]+".cir",("@IT","IT * 12u"),name="h1"),p.submit(lt.alt,f+N[1]+".cir",("@VDD","CX o1 y 1\nRL y 0 100k\nVDD * 1.8"),name="h2"),p.submit(lt.alt,f+N[1]+".cir",("W=20u L=1u\nM2","W=80u L=1u\nM2"),("W=20u L=1u\nM3","W=80u L=1u\nM3"),name="h3")]; print("EX",[db(j.result()) for j in J])
S=[P("Now two earlier ideas meet. The differential pair of lesson 15 wastes half of its signal, and its load resistors keep the gain low. A current mirror as the load cures both at once. This is the heart of almost every op amp."),
P("After this lesson you can explain how the mirror doubles the signal and calculate the gain of the stage. You need lessons 11 and 15."),
P("1. The circuit",h2),img(TMP+"/l16a.png",W*.78),P("M1 and M2 (W/L = 20 each) are the differential pair with a 48 µA tail. M3 and M4 form a PMOS mirror on top. The comparison circuit has two 32 kΩ resistors in place of the mirror. Labels with the same name are connected, so `vdd`, `inp` and `inn` go to the sources on the right."),
P("2. How it works",h2),P("Follow a small signal. Raise `inp` by v/2 and lower `inn` by v/2:")]
S+=steps(["M1 carries more current, by i = g_{m}v/2. This current also flows through M3.","The mirror copies it, so M4 also pushes i <b>more</b> into the output node.","M2 carries less current, by i, so it takes i <b>less</b> out of the output node.","The output node receives both changes, 2i = g_{m}v in total."])
S+=[P("The left side's signal is no longer lost. The mirror carries it across, and the output <b>current</b> is twice that of the resistor version."),
P("This current flows into whatever resistance hangs on the output. There is no load resistor any more, only the r_{o} of M2 and M4 in parallel:")]
S+=eq(r"$A_v=g_{m1}\,(r_{o2}\,\|\,r_{o4})=\dfrac{g_{m1}}{g_{ds2}+g_{ds4}}$")
S+=[P("<b>Why is this allowed on a 1.8 V supply?</b> A 220 kΩ resistor with 24 µA would drop over 5 V. The mirror gives the same small-signal resistance with a DC drop of only 0.7 V. It is a large resistance for signals, but not for DC."),
P("<b>The DC level</b> of the output looks after itself when the inputs are equal. M3 and M4 then have equal currents and equal gates, so by symmetry `o1` sits at the same voltage as `x`."),
P("3. Worked example",h2),P("Each side carries 24 µA. The overdrive of M1 is √(48/(3400 × 1.08)) = 0.114 V, so g_{m} = 48 µA/0.114 V = 0.42 mS. Both output conductances are about 2.2 µS.")]
S+=eq(r"$\mathrm{mirror:}\ \dfrac{0.42\ \mathrm{mS}}{2.22+2.24\ \mathrm{\mu S}}=94\qquad\qquad \mathrm{resistors:}\ \dfrac{1}{2}\times0.42\ \mathrm{mS}\times(32\ \mathrm{k\Omega}\,\|\,450\ \mathrm{k\Omega})=6.3$",11)
S+=[P("4. Simulate it",h2)]+files([(N[0],"Gain with resistors"),(N[1],"Gain with the mirror"),(N[2],"Currents, g_{m}, g_{ds}"),(N[3],"Output against input"),(N[4],"Output against input")])
S+=steps(["Run `mirror_load_op.asc`. Check that `V(o1)` equals `V(x)`, and read `Gm` and `Gds`.","Run the two `_gain` files and compare `V(o1)`.","In `mirror_load_gain.asc` also plot `Id(M4)` and `Id(M2)`. They change by the same amount in opposite directions.","Run the two `_dc` files. The slope in the middle is the gain."])
S+=[shot(p1,head=SEE,cap="<b>Output against input difference.</b> `inn` stays at 1.0 V.")]
S+=tab([["Quantity","By hand","Simulated"],["Gain, resistor loads","6.3",f"{g[0]:.2f}"],["Gain, mirror load","94",f"{g[1]:.1f}"],["V(o1) with equal inputs","equal to V(x)","1.11 V, equal"]],(.4,.3,.3))
S+=[P("The gain is 15 times higher at the same current and supply. The active region is narrow: 10 mV of difference already drives the output near its limits. In an op amp, feedback keeps the inputs within a few millivolts, so that is not a problem."),
P("The two limits differ. The output can go up to within one overdrive of the supply. On the way down it stops when M2 runs out of voltage, at about V_{inn} − V_{TH2}."),
P("<b>If your result is different:</b> if `V(o1)` sits near a rail with equal inputs, M3 and M4 are probably not the same size, or a body pin of a PMOS is not at the supply.")]
S+=ex(["The tail current is lowered to 12 µA. What happens to the gain?","A 100 kΩ load is connected to the output through a large capacitor. What is the gain now?","Make M1 and M2 four times wider at the same current. What happens to the gain?","Make M3 and M4 four times wider instead. Does the gain change much? What does change?","Which input is inverting with respect to `o1`, `inp` or `inn`?","How could you raise the gain to several thousand without a second stage?"])
S+=[P("Key points",h2),P("A mirror load brings the signal of both sides to one output and replaces the load resistor by r_{o}. The gain becomes g_{m}(r_{o2} || r_{o4}), here 94, at a DC cost of one V_{GS}.")]
A=["g_{m} halves and r_{o} becomes 4 times larger, so the gain <b>doubles</b> to 187. The stage also becomes slower.","224 kΩ || 100 kΩ = 69 kΩ, so 0.42 mS × 69 kΩ = <b>29</b>. This stage cannot drive resistors. It needs a second stage or a follower.","The overdrive halves, so g_{m} and the gain <b>double</b>, to 186.","The gain <b>hardly changes</b>, since g_{ds} depends on current. The V_{GS} of the mirror gets smaller, so there is more headroom, but the capacitance at node `x` grows.","`inn` is <b>inverting</b>: raising it makes M2 pull harder, and the output falls. `inp` is non-inverting.","<b>Cascode</b> both the pair and the mirror (lessons 10 and 13). Lesson 23 does exactly this."]
if __name__=="__main__": build(16,SL,"Current mirror as the load","Inside the op amp. About 60 minutes.",S,A,[qs("all five schematics and their `.cir` copies ran and gave the same results. The answers to exercises 1 to 3 were checked with extra runs."),QS])
