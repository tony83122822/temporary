from tpl import *; from sch import Sch; from models import *; import lt,numpy as np
from concurrent.futures import ThreadPoolExecutor as TP
SL="bandgap-reference"; D2=outdir(25,SL); BEST="2.2k"
def mk(title,r3,*d,sh=None):
    s=Sch(title); s.w((160,32),(560,32)); s.net((480,32),"vref","up")
    for n,x,o in(("R1",320,"a"),("R2",160,"b")): r=s.put("res",n,"A",(x,48),"20k",show="20 kΩ"); s.w((x,32),r["A"]); s.w(r["B"],(x,152)); s.net((x,152),o,"right")
    r=s.put("res","R3","A",(160,176),r3,show=sh or r3.replace("k"," kΩ")); s.w((160,152),r["A"]); s.w(r["B"],(160,280)); s.net((160,280),"c","right")
    for n,x,v,z in(("Q1",320,"QP","×1"),("Q2",160,"QP 8","×8")): q=s.put("pnp",n,"E",(x,288),v,"M180",show=z); s.w((x,152) if x==320 else (x,280),q["E"]); s.w(q["B"],(x-64,400),(x,400)); s.w(q["C"],(x,416)); s.gnd((x,416))
    e=s.put("e","E1","P",(512,136),"10k",show="gain 10k"); s.w(e["+"],(560,32)); s.gnd(e["-"]); s.w(e["P"],(464,e["P"][1])); s.net((464,e["P"][1]),"a","left"); s.w(e["N"],(464,e["N"][1])); s.net((464,e["N"][1]),"b","left")
    u=s.put("voltage","VDD","+",(560,304),"1.8",show="1.8 V"); s.net((560,296),"vdd","up"); s.w((560,296),u["+"]); s.gnd(u["-"]); r=s.put("res","RS","A",(448,304),"2Meg",show="2 MΩ"); s.net((448,296),"vdd","up"); s.w((448,296),r["A"]); s.net(r["B"],"a","down")
    s.d(*d,".nodeset V(vref)=1.2 V(a)=0.65 V(b)=0.65",QP); return s
N=["bandgap","bandgap_trim"]
C=[mk("Bandgap reference",BEST,".dc temp -40 125 1",".meas dc hi MAX V(vref)",".meas dc lo MIN V(vref)",".meas dc room FIND V(vref) AT=27"),mk("Bandgap reference with three values of R3","{R3}",".step param R3 list 1.8k "+BEST+" 2.7k",".dc temp -40 125 1",sh="R3")]
for s,n in zip(C,N): s.save(f"{D2}/{n}")
C[0].fig(TMP+"/l25a.png",5.2)
if __name__!="__main__": raise SystemExit
def scan(v): r=lt.alt(f"{D2}/{N[0]}.cir",(f" {BEST}",f" {v}k"),name="s"+v.replace(".","_")); y=r["V(vref)"]; return v,float(y.max()-y.min())*1e3,float(np.interp(27,r.x,y))
R=lt.both(D2,N)
with TP(4) as p: print(*p.map(scan,["2.1","2.15","2.2","2.25","2.3"]),sep="\n")
r=R[N[0]]; T=r.x; V=lambda k:r[f"V({k})"]; at=lambda y,t:float(np.interp(t,T,y)); print(T[0],T[-1],{k:at(V(k),27) for k in("vref","a","b","c")}); d=V("b")-V("c"); print("slopes mV/K",(at(V("a"),37)-at(V("a"),17))/20*1e3,(at(d,37)-at(d,17))/20*1e3,at(d,27)*1e3,"I",at(d,27)/2.2e3*1e6)
r=R[N[1]]; print([(float(r["V(vref)"][z].max()-r["V(vref)"][z].min())*1e3,float(np.interp(27,r.x[z],r["V(vref)"][z]))) for z in r.steps()])

def ex_(a): r=lt.alt(f"{D2}/{N[0]}.cir",*a[1],name=a[0]); y=r["V(vref)"]; return a[0],float(y.max()-y.min())*1e3,float(np.interp(27,r.x,y))
with TP(3) as p: print(*p.map(ex_,[("g1",[("E1 vref 0 a b 10k","VOS a a2 5m\nE1 vref 0 a2 b 10k")]),("g2",[("QP 8","QP 24"),(" 2.2k"," 3.36k")]),("g3",[("E1 vref 0 a b","E1 vref 0 b a")])]),sep="\n")
r=R[N[0]]; r2=R[N[1]]; F,ax=plt.subplots(1,2,figsize=(6.9,2.6)); x=ax[0]
x.plot(T,V("a"),color=O,lw=2); x.plot(T,V("vref")-V("a"),color=G,lw=2); x.plot(T,V("vref"),color=B,lw=2); x.text(-35,1.2,"V(vref), the sum",color=B); x.text(60,.67,"V(a) = V$_{EB}$",color=O); x.text(15,.36,"across R1",color=G); x.set_ylim(.2,1.35); x.set_ylabel("Voltage (V)"); x.set_title("Two slopes that cancel",fontsize=9)
x=ax[1]
for z,c,l in zip(r2.steps(),(O,B,G),("1.8 kΩ","2.2 kΩ","2.7 kΩ")): x.plot(r2.x[z],r2["V(vref)"][z],color=c,lw=2); x.text(0,float(np.interp(0,r2.x[z],r2["V(vref)"][z]))+.02,"R3 = "+l,color=c)
x.set_ylim(.95,1.4); x.set_title("Three values of R3",fontsize=9)
for x in ax: x.grid(color="#ececec"); x.tick_params(length=0); x.set_xlabel("Temperature (°C)"); x.set_xlim(-40,125)
p1=done(F,"l25p"); m=[(float(r2["V(vref)"][z].max()-r2["V(vref)"][z].min())*1e3,float(np.interp(27,r2.x[z],r2["V(vref)"][z]))) for z in r2.steps()]
S=[P("Every converter and every regulator compares its signal with a fixed voltage. That voltage must not change with temperature or supply. But transistors change with temperature all the time. The bandgap reference uses one change to cancel another."),
P("After this lesson you can explain the two opposite slopes, calculate the resistor values, and trim the circuit for the lowest drift. You need lessons 5, 7 and 12."),
P("1. The circuit",h2),img(TMP+"/l25a.png",W*.72),
P("Q1 and Q2 are PNP transistors wired as diodes. Q2 is eight times larger. E1 is an ideal op amp. It drives `vref` so that nodes `a` and `b` are equal. RS is a start-up resistor. This kind of PNP is available in every CMOS process."),
P("2. How it works",h2),
P("<b>The falling part.</b> At constant current, the emitter-base voltage of a silicon transistor falls by about 1.6 to 2 mV per °C. Lesson 7 showed the effect: a fixed base voltage gives more and more current as the chip warms up."),
P("<b>The rising part.</b> R1 and R2 are equal and their lower ends are at the same voltage, so both branches carry the same current. But Q2 is eight times larger, so it needs less voltage. The difference appears across R3, and it is proportional to the absolute temperature T in kelvin:")]
S+=eq(r"$\\Delta V_{EB}=V_T\\ln 8=54\\,\\mathrm{mV\\ at\\ 27\\,^\\circ C}\\qquad\\mathrm{slope}=\\dfrac{k}{q}\\ln 8=+0.18\\,\\mathrm{mV/^\\circ C}$".replace("\\\\","\\"),11.5)
S+=[P("<b>The sum.</b> The current through R3 also flows through R2, which multiplies the small voltage by R2/R3. Add V_{EB}, and choose the ratio so that the two slopes cancel:")]
S+=eq(r"$V_{REF}=V_{EB1}+\dfrac{R_2}{R_3}\,V_T\ln 8\qquad\qquad\dfrac{R_2}{R_3}=\dfrac{1.6\,\mathrm{mV/^\circ C}}{0.18\,\mathrm{mV/^\circ C}}\approx 9$",11.5)
S+=[P("The result is always near <b>1.2 V</b>. This is the bandgap voltage of silicon, and it gave the circuit its name."),
P("<b>Start-up.</b> The op amp only wants `a` = `b`. That is also true when both are 0 V and no current flows. So the circuit has a second, dead state. RS pushes a small current into `a` and makes sure that the circuit leaves it. Every real bandgap has such a start-up circuit."),
P("3. Worked example",h2),P("We choose R1 = R2 = 20 kΩ. The ratio of 9 gives R3 = 2.2 kΩ. The simulator gives V_{EB1} = 0.679 V at 27 °C:")]
S+=eq(r"$I=\dfrac{54\,\mathrm{mV}}{2.2\,\mathrm{k}\Omega}=24.5\,\mathrm{\mu A}\qquad V_{REF}=0.679+\dfrac{20}{2.2}\times 0.0538=1.17\,\mathrm{V}$",11.5)
S+=[P("4. Simulate it",h2)]+files([(N[0],"Sweep from −40 to 125 °C"),(N[1],"The same with R3 = 1.8, 2.2 and 2.7 kΩ")])
S+=steps(["Run `bandgap.asc`. The horizontal axis is the temperature. Plot `V(vref)`.","Add `V(a)` and `V(vref)-V(a)`. One falls, the other rises.","Plot `V(vref)` alone and let the axis zoom in. The whole curve stays within 4 mV.","Run `bandgap_trim.asc` and see what the wrong ratio does."])
S+=[shot(p1,head=SEE,cap="<b>Left:</b> the falling and the rising voltage add up to a constant. <b>Right:</b> with the wrong R3 one of them wins.")]
S+=tab([["R3","V(vref) at 27 °C","Change from −40 to 125 °C"]]+[[a,f"{v:.3f} V",f"{d_:.1f} mV"] for a,(d_,v) in zip(("1.8 kΩ","2.2 kΩ","2.7 kΩ"),m)],(.3,.33,.37))
S+=tab([["Quantity at 27 °C","By hand","Simulated"],["V(vref) with R3 = 2.2 kΩ","1.17 V",f"{m[1][1]:.3f} V"],["Voltage across R3","53.8 mV",f"{at(V('b')-V('c'),27)*1e3:.1f} mV"],["Slope of V(a)","",f"{(at(V('a'),37)-at(V('a'),17))/20*1e3:.2f} mV/°C"],["Slope across R3","0.18 mV/°C",f"{(at(V('b')-V('c'),37)-at(V('b')-V('c'),17))/20*1e3:.2f} mV/°C"]],(.46,.27,.27))
S+=[P("A change of 3.7 mV in 1.17 V over 165 °C is about 19 ppm per °C (ppm means parts per million). It does not reach zero, because V_{EB} is not a perfectly straight line."),
P("<b>In a real chip</b> the op amp has an offset of a few millivolts. It adds to the 54 mV across R3 and is multiplied by about 10. That is the largest error in most bandgaps, and it is why factories trim them."),
P("<b>If your result is different:</b> if `vref` is close to 0 V, the circuit is in the dead state. Check RS and the line `.nodeset`. A note about Gmin stepping in the log is harmless when the plot looks right.")]
S+=ex(["Q2 is made 24 times larger than Q1 instead of 8. What is the new voltage across R3 at 27 °C, and which R3 is right now?","With R3 = 1.8 kΩ, does V(vref) rise or fall with temperature? Why?","The op amp has an offset of 5 mV. Estimate the error at `vref`.","You need a reference of 0.6 V for the regulator in the next lesson. What is the simplest way to get it?","You swap the two inputs of E1. The DC sweep still shows 1.17 V. Would a real circuit work?","Which matters more in this circuit, the absolute value of R1, R2 and R3, or their ratio?"])
S+=[P("Key points",h2),P("V_{EB} falls with temperature. The difference between two V_{EB} values rises. Multiply the difference by about 9 and add them, and you get a steady 1.2 V. A bandgap needs a start-up circuit.")]
A=["25.9 mV × ln 24 = <b>82 mV</b>. R2/R3 can then be smaller by ln 24/ln 8 = 1.53, so R3 = 2.2 × 1.53 = <b>3.36 kΩ</b>. The simulation gives 1.171 V with 3.5 mV of drift.","It <b>rises</b>. A smaller R3 makes the current larger, so the rising part is multiplied too much.","5 mV × (1 + 20/2.2) = <b>50 mV</b>. The simulation gives 55 mV.","A <b>resistor divider</b> from `vref` to ground, with a buffer if the load draws current.","<b>No.</b> The feedback would be positive, and the output would run to one of its limits. A DC analysis finds a balance point but does not check that it is stable. Always check the feedback sign yourself, or run a transient analysis.","The <b>ratio</b>. It sets V(vref) and the slope. The absolute value changes only the current, and V_{EB} depends on it only weakly. On a chip ratios are accurate to about 0.1 to 1%, but absolute values only to about 20%."]
if __name__=="__main__": build(25,SL,"The bandgap reference","References and regulators. About 60 minutes.",S,A,[qs("both schematics and their `.cir` copies ran and gave the same results. The answers to exercises 1, 3 and 5 were checked with extra runs."),QS])
