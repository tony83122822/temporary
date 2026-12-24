from tpl import *; from sch import Sch; from models import *; import lt,numpy as np
SL="common-emitter-amplifier"; D2=outdir(7,SL)
def mk(title,vb,re,*d):
    s=Sch(title); m=s.add("npn","Q1",240,176,"QN",show=""); g=s.add("voltage","VB",96,208,vb,show=""); r=s.put("res","RC","B",(304,144),"5k",show="5 kΩ"); v=s.add("voltage","VCC",480,96,"5",show="5 V")
    s.w(g["+"],m["B"]); s.gnd(g["-"]); s.w(r["B"],m["C"]); s.w((304,160),(400,160)); s.net((400,160),"out"); s.w(r["A"],(304,48),(480,48),v["+"]); s.gnd(v["-"]); s.net((96,224),"in","up"); s.net((400,48),"vcc","up")
    if re: e=s.put("res","RE","A",(304,304),"500",show="500 Ω"); s.w(m["E"],e["A"]); s.gnd(e["B"])
    else: s.gnd(m["E"])
    s.d(*d,QN); return s
AC=(".ac dec 20 1 1Meg",".meas ac gain FIND mag(V(out)) AT=1k",".meas ac rin FIND 1/mag(I(VB)) AT=1k"); OP=(".op",".options logopinfo"); TE=(".dc temp 0 70 1",)
N=["ce_plain_gain","ce_degenerated_gain","ce_plain_op","ce_degenerated_op","ce_plain_temperature","ce_degenerated_temperature"]
C=[mk("Common-emitter amplifier","0.7551 AC 1",0,*AC),mk("Common-emitter with emitter resistor","1.0067 AC 1",1,*AC),mk("Common-emitter amplifier, operating point","0.7551",0,*OP),mk("Common-emitter with emitter resistor, operating point","1.0067",1,*OP),mk("Common-emitter amplifier, temperature sweep","0.7551",0,*TE),mk("Common-emitter with emitter resistor, temperature sweep","1.0067",1,*TE)]
for s,n in zip(C,N): s.save(f"{D2}/{n}")
C[0].fig(TMP+"/l7a.png",3.7); C[1].fig(TMP+"/l7b.png",3.7); R=lt.both(D2,N); q0=lt.op(R[N[2]])["Q1"]; q1=lt.op(R[N[3]])["Q1"]; print(q0,q1); db=lambda x:10**(x[0]/20)
g0,g1=[db(R[N[i]].m["gain"]) for i in(0,1)]; r0,r1=[db(R[N[i]].m["rin"]) for i in(0,1)]; print(g0,g1,r0,r1)
F,x=fig("t",h=2.7)
for n,c,t in((N[4],O,"without RE"),(N[5],B,"with RE = 500 Ω")): r=R[n]; y=(5-r["V(out)"])/5e3*1e3; print(n,[float(np.interp(a,r.x,y)) for a in(0,17,27,37,70)]); x.plot(r.x,y,color=c,lw=2)
x.axhline(1,color=GR,ls="--",lw=1); x.text(1,1.03,"limit: 5 V/5 kΩ = 1 mA",color=GR); x.text(35.5,.87,"without RE",color=O,ha="right"); x.text(52,.44,"with RE",color=B); x.set_ylim(0,1.15); x.set_xlim(0,70); x.set_xlabel("Temperature (°C)"); x.set_ylabel("Collector current (mA)"); p1=done(F,"l7t")
f=D2+"/"
from concurrent.futures import ThreadPoolExecutor as TP
with TP(4) as p:
    J=[p.submit(lt.alt,f+N[1]+".cir",(" 500","  200"),("1.0067","0.8557"),name="a1"),p.submit(lt.alt,f+N[1]+".cir",(".ac","CE n1 0 1\n.ac"),name="a2"),p.submit(lt.alt,f+N[0]+".cir",("Q1 out in","RS in b 10k\nQ1 out b"),("0.7551","0.7869"),name="a3"),p.submit(lt.alt,f+N[1]+".cir",("Q1 out in","RS in b 10k\nQ1 out b"),("1.0067","1.0393"),name="a4")]
    print("EX",[db(j.result().m["gain"]) for j in J])
S=[P("This is lesson 6 built with a BJT. It gives over ten times more gain on the same job, but the bias point is touchy. One small resistor in the emitter fixes that, and shows feedback at work inside a single transistor stage."),
P("After this lesson you can design a common-emitter stage, with and without an emitter resistor, and explain the trade. You need lessons 5 and 6."),
P("1. The circuit",h2),Table([[img(TMP+"/l7a.png",W*.49),img(TMP+"/l7b.png",W*.49)]],colWidths=[W*.5]*2,style=[("VALIGN",(0,0),(-1,-1),"TOP")]),P("Left: the plain stage, with 0.755 V on the base. Right: 500 Ω added in the emitter, with 1.007 V on the base. Both run at about 0.5 mA."),
P("2. How it works",h2),P("<b>The plain stage</b> works like the common-source amplifier. The base voltage sets the collector current, and RC turns it into an inverted voltage:")]
S+=eq(r"$A_v=-g_m\,(R_C\,\|\,r_o)\approx-\dfrac{I_CR_C}{V_T}\qquad\qquad R_{in}=r_\pi=\dfrac{\beta}{g_m}$")
S+=[P("So the gain is the DC voltage across RC divided by 25.9 mV. With 2.5 V across RC you get nearly 100."),
P("<b>The weak point</b> is that same exponential law. At a fixed V_{BE}, the current of a silicon transistor grows by about 8% per °C. A fixed base voltage is therefore useless as a real bias method."),
P("<b>The emitter resistor.</b> If the current tries to rise, the emitter voltage rises too. That leaves less V_{BE}, which pushes the current back down. It is negative feedback, as in lesson 3, with g_{m}R_{E} as the loop gain:")]
S+=eq(r"$A_v\approx-\dfrac{g_mR_C}{1+g_mR_E}\approx-\dfrac{R_C}{R_E}\qquad\qquad R_{in}\approx r_\pi+(\beta+1)R_E$")
S+=[P("Everything changes by the same factor, 1 + g_{m}R_{E}. Gain falls by it. Input resistance, linear input range and bias stability all improve by about as much."),
P("3. Worked example",h2),P("Take I_{C} = 0.49 mA, RC = 5 kΩ and R_{E} = 500 Ω. Then g_{m} = 0.49 mA/25.87 mV = 18.9 mS and r_{o} = 168 kΩ.")]
S+=eq(r"$\mathrm{plain:}\ -18.9\ \mathrm{mS}\times4.86\ \mathrm{k\Omega}=-92\qquad\mathrm{with\ }R_E\mathrm{:}\ -\dfrac{18.9\times5}{1+18.9\times0.5}=-9.0$",11.8)
S+=[P("The input resistance goes from 150/18.9 mS = 7.9 kΩ to about 7.9 + 151 × 0.5 = 83 kΩ."),
P("4. Simulate it",h2)]+tab([["LTspice (each has a `.qsch` twin)","What it shows"],["`ce_plain_op.asc`, `ce_degenerated_op.asc`","Bias point, g_{m} and r_{π}"],["`ce_plain_gain.asc`, `ce_degenerated_gain.asc`","Gain and input resistance"],["`ce_plain_temperature.asc`, `ce_degenerated_temperature.asc`","Bias current from 0 to 70 °C"]],(.66,.34))
S+=steps(["Run the two `_op` files. In the log, check that `Ic` is about 0.5 mA and `Vce` is well above 0.2 V.","Run the two `_gain` files. The log gives `gain` and `rin`, both in dB. To convert, use 10^{x/20}: 39.2 dB is 91.6.","Run the two `_temperature` files and plot `Ic(Q1)`. The line `.dc temp 0 70 1` sweeps temperature."])
S+=[shot(p1,head=SEE,cap="<b>Bias current against temperature,</b> with the base voltage held fixed.")]
S+=tab([["Quantity","By hand","Simulated"],["Gain, plain","−92",f"−{g0:.1f}"],["Gain, with R_{E}","−9.0",f"−{g1:.2f}"],["Input resistance, plain","7.9 kΩ",f"{r0/1e3:.1f} kΩ"],["Input resistance, with R_{E}","83 kΩ",f"{r1/1e3:.0f} kΩ"],["Current at 70 °C, plain","runs into the limit","0.99 mA"],["Current at 70 °C, with R_{E}","","0.61 mA"]],(.4,.3,.3))
S+=[P("At 70 °C the plain stage has hit its 1 mA limit. The transistor is saturated and the gain is gone. Real designs go one step further: they set the current with a current mirror, not with a base voltage. That is lesson 12."),
P("<b>If your result is different:</b> the plain stage needs the base voltage exact to a millivolt. If `V(out)` is near 0 V or 5 V, check the source value first.")]
S+=ex(["The plain stage runs at 0.25 mA with RC = 10 kΩ. What is the gain?","Change R_{E} to 200 Ω and keep I_{C} at 0.5 mA. What is the gain? (Use 0.8557 V on the base.)","Put a very large capacitor across R_{E}. What happens to the signal gain and to the bias stability?","The signal source has 10 kΩ of resistance. What is the total gain of each version?","A 10 mV peak sine drives the plain stage. By what factor does the current go up and down at the peaks?","The gain with R_{E} is close to R_{C}/R_{E} = 10. Why is it a bit lower?"])
S+=[P("Key points",h2),P("A common-emitter stage gives a gain of I_{C}R_{C}/V_{T}. An emitter resistor divides the gain by 1 + g_{m}R_{E}, and in return the bias, input range and input resistance improve.")]
A=["The voltage across RC is still 2.5 V, so the gain is still 2.5/0.0259 = <b>about 97</b>, or a little less with r_{o}.","g_{m} = 19.2 mS, so 96/(1 + 3.84) = <b>19.8</b>. LTspice gives 19.6.","For signals the emitter is grounded again, so the gain returns to <b>about 93</b>. For DC nothing changes, so the bias <b>stays stable</b>.","Plain: 8.1/(8.1 + 10) × 92 = <b>41</b>. With R_{E}: 82/(82 + 10) × 9.0 = <b>8.0</b>. The large gap has shrunk a lot. This assumes the bias current is set again to 0.5 mA.","e^{10/25.87} = <b>1.47</b> up and e^{−10/25.87} = <b>0.68</b> down. Even 10 mV distorts visibly.","The loop gain g_{m}R_{E} is only 9.5, not infinite. That costs about 10%, the same error rule as in lesson 3."]
if __name__=="__main__": build(7,SL,"Common-emitter amplifier (BJT)","Amplifiers. About 60 minutes.",S,A,[qs("all six schematics and their `.cir` copies ran and gave the same results. The answers to exercises 2, 3 and 4 were checked with extra runs."),QS])
