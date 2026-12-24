from tpl import *; from sch import Sch; from models import *; import lt,numpy as np
from concurrent.futures import ThreadPoolExecutor as TP
SL="ldo-regulator"; D2=outdir(26,SL)
def mk(title,vdd,il,ils,*d,co="1u",re="0.1",cos=None,res=None,vs=None):
    s=Sch(title); e=s.put("e","EA","P",(112,160),"table=(-0.9m,0,0.9m,1.8)",show="gain 1000"); s.w(e["P"],(64,160)); s.net((64,160),"fb","left"); s.w(e["N"],(64,208),(64,240)); v=s.put("voltage","VREF","+",(64,264),"0.6",show="0.6 V"); s.w((64,240),v["+"]); s.gnd(v["-"]); s.net((64,232),"ref","left"); s.gnd(e["-"])
    x=e["+"][0]; r=s.put("res","REA","B",(208,128),"1Meg",rot="R90",show="1 MΩ"); s.w(e["+"],(x,128),r["B"]); s.net((x,128),"e1","up"); m=s.put("pmos","MP","S",(432,112),"P1 W=2m L=1u","M180",show="2000/1"); s.w(r["A"],(384,128),m["G"]); s.net((320,128),"g","up")
    s.w((432,48),m["S"]); s.w((432,48),(432,64)); s.net((432,48),"vdd","up"); s.w(m["D"],(432,240)); s.w((432,240),(736,240)); s.net((656,240),"out","up")
    a=s.put("res","R1","A",(432,256),"100k",show="100 kΩ"); s.w((432,240),a["A"]); b=s.put("res","R2","A",(432,368),"100k",show="100 kΩ"); s.w(a["B"],b["A"]); s.net((432,352),"fb","left"); s.gnd(b["B"])
    c=s.put("cap","CO","A",(592,256),co,show=cos or co.replace("u"," µF")); s.w((592,240),c["A"]); q=s.put("res","RE","A",(592,368),re,show=res or "0.1 Ω"); s.w(c["B"],q["A"]); s.gnd(q["B"]); s.net((592,344),"xc","left")
    i=s.put("current","IL","+",(736,264),il,show=ils); s.w((736,240),i["+"]); s.gnd(i["-"])
    v=s.put("voltage","VDD","+",(880,80),vdd,show=vs or vdd+" V"); s.w((880,64),v["+"]); s.net((880,64),"vdd","up"); s.gnd(v["-"]); s.d(*d,P1); return s
ST="PULSE(1m 21m 20u 0.1u 0.1u 100u 300u)"
N=["ldo_load_step","ldo_input_sweep","ldo_esr"]
C=[mk("Voltage regulator, load step","1.8",ST,"1 mA\n21 mA",".tran 0 220u 0 20n",".meas tran vb FIND V(out) AT=19u",".meas tran vmin MIN V(out) FROM=20u TO=100u",".meas tran va FIND V(out) AT=119u",".meas tran vmax MAX V(out) FROM=120u TO=220u"),
 mk("Voltage regulator, input voltage sweep","1.8","20m","20 mA",".step param I list 1m 20m 50m",".dc VDD 1 2.2 0.002",vs="1 to 2.2 V"),
 mk("Voltage regulator, three values of ESR","1.8",ST,"1 mA\n21 mA",".step param ESR list 1m 100m 1",".tran 0 220u 0 20n",re="{ESR}",res="ESR")]
C[1].c=[c if c.n!="IL" else (setattr(c,"val","{I}"),setattr(c,"show","load"),c)[2] for c in C[1].c]
for s,n in zip(C,N): s.save(f"{D2}/{n}")
C[0].fig(TMP+"/l26a.png",6.4,fs=8.5)
if __name__!="__main__": raise SystemExit
R=lt.both(D2,N); r=R[N[1]]
for z in r.steps(): v=r.x[z]; o=r["V(out)"][z]; print("drop",float(v[np.argmax(o>=.98*1.2)]),float(np.interp(1.8,v,o)),float(np.interp(2.2,v,o)))
r=R[N[2]]
for z in r.steps(): t=r.x[z]*1e6; o=r["V(out)"][z]; w=(t>20)&(t<120); print("esr",float(o[w].min()),t[w][np.argmin(o[w])],float(np.interp(119,t,o)),float(o[t>120].max()),[round(float(np.interp(a,t,o)),4) for a in(21,22,24,28,35,50)])

r=R[N[1]]; r2=R[N[2]]; F,ax=plt.subplots(1,2,figsize=(6.9,2.6)); x=ax[0]; v=r.x[r.steps()[0]]; x.plot(v,v,color=GR,ls="--",lw=1); x.text(1.27,1.31,"V(out) = VDD",color=GR,fontsize=8); DR=[]
for z,c,l in zip(r.steps(),(B,O,G),("1 mA","20 mA","50 mA")): o=r["V(out)"][z]; x.plot(r.x[z],o,color=c,lw=2,label=l); DR.append((float(r.x[z][np.argmax(o>=1.18)]),float(np.interp(1.8,r.x[z],o)),float(np.interp(2.2,r.x[z],o))))
x.legend(frameon=False,fontsize=8,loc="lower right"); x.set_xlim(1,2.2); x.set_ylim(.6,1.4); x.set_xlabel("VDD (V)"); x.set_ylabel("V(out) (V)"); x.set_title("Input sweep",fontsize=9); x=ax[1]
for z,c,l in zip(r2.steps(),(O,B,G),("1 mΩ","0.1 Ω","1 Ω")): x.plot(r2.x[z]*1e6,r2["V(out)"][z],color=c,lw=1.6,label="ESR "+l)
x.legend(frameon=False,fontsize=8,loc="lower right"); x.set_xlim(10,80); x.set_xlabel("Time (µs)"); x.set_title("Load step from 1 to 21 mA",fontsize=9)
for x in ax: x.grid(color="#ececec"); x.tick_params(length=0)
p1=done(F,"l26p"); print(DR); m={k:v[0] if isinstance(v,tuple) else v for k,v in R[N[0]].m.items()}
S=[P("A phone battery gives 3 to 4 V, and it changes all day. The circuits on a chip want a fixed, clean 1.2 V. A linear regulator does this job. It is also called an LDO, which means low dropout: it still works when the input is only slightly higher than the output."),
P("After this lesson you can set the output voltage, calculate the dropout voltage and the efficiency, and explain the dip when the load changes. You need lessons 3, 18 and 25."),
P("1. The circuit",h2),img(TMP+"/l26a.png",W*.92),
P("MP is a very wide PMOS that passes the load current. EA is the error amplifier, with its output limited to 0 to 1.8 V. VREF comes from a bandgap through a divider. CO is a real capacitor: RE is its internal series resistance, called <b>ESR</b>. IL is the load."),
P("2. How it works",h2),
P("<b>The loop.</b> R1 and R2 feed half of the output back to `fb`. If the output drops, `fb` falls below 0.6 V, the amplifier pulls the gate of MP down, and MP delivers more current. It is the non-inverting amplifier of lesson 3 with a power transistor inside:")]
S+=eq(r"$V_{OUT}=V_{REF}\left(1+\dfrac{R_1}{R_2}\right)\qquad\qquad\mathrm{efficiency}\approx\dfrac{V_{OUT}}{V_{DD}}$",11.5)
S+=[P("<b>Dropout.</b> When VDD falls close to the output voltage, the gate reaches 0 V and cannot go lower. MP is then just a resistor, and the output follows VDD down. The smallest VDD − V(out) that still works is the dropout voltage. It grows with the load current."),
P("<b>The load step.</b> When a digital block wakes up, the current jumps in nanoseconds. The loop is slower, because the amplifier must first charge the large gate of MP. Until then CO delivers the current and its voltage falls:")]
S+=eq(r"$\Delta V\approx\dfrac{\Delta I\cdot t}{C_O}+\Delta I\cdot ESR$",11.5)
S+=[P("<b>Stability.</b> The loop has one pole at the output and one at the gate of MP. Lesson 18 told you what that means: a small phase margin and ringing. The ESR helps here. Together with CO it adds a <b>zero</b>, which gives phase back above the frequency 1/(2π·ESR·CO). That is why data sheets of regulators ask for a certain ESR."),
P("3. Worked example",h2),P("<b>Output voltage:</b> 0.6 V × (1 + 100/100) = 1.2 V. <b>Efficiency:</b> 1.2/1.8 = 67%. At 20 mA, MP turns 0.6 V × 20 mA = 12 mW into heat."),
P("<b>Dropout at 20 mA:</b> with VDD = 1.4 V and the gate at 0 V, MP has 0.9 V above its threshold. In the triode region of lesson 4 the drop is:")]
S+=eq(r"$V_{DS}\approx\dfrac{I}{K_P\frac{W}{L}\left(V_{ov}-\frac{V_{DS}}{2}\right)}=\dfrac{20\,\mathrm{mA}}{0.12\times(0.9-0.1)}=0.21\,\mathrm{V}$",11.5)
S+=[P("<b>The dip:</b> if the loop needs about 3 µs, CO loses 20 mA × 3 µs / 1 µF = 60 mV."),
P("4. Simulate it",h2)]+files([(N[0],"Load jumps from 1 to 21 mA and back"),(N[1],"VDD from 1 to 2.2 V with 1, 20 and 50 mA"),(N[2],"Load step with ESR = 1 mΩ, 0.1 Ω and 1 Ω")])
S+=steps(["Run `ldo_load_step.asc` and plot `V(out)`. Add `V(g)` to see how slowly the gate moves.","Run `ldo_input_sweep.asc`. Find the VDD where each curve leaves 1.2 V.","Run `ldo_esr.asc` and compare the ringing."])
S+=[shot(p1,head=SEE,cap="<b>Left:</b> below a certain VDD the output follows the input. <b>Right:</b> more ESR gives less ringing.")]
S+=tab([["Quantity","By hand","Simulated"],["V(out) at 1 mA","1.200 V",f"{m['vb']:.4f} V"],["V(out) at 21 mA, settled","1.200 V",f"{m['va']:.4f} V"],["Lowest V(out) during the step","1.14 V",f"{m['vmin']:.3f} V"],["Dropout voltage at 20 mA","0.21 V",f"{DR[1][0]-1.18:.2f} V"],["Dropout voltage at 50 mA","",f"{DR[2][0]-1.18:.2f} V"]],(.46,.27,.27))
S+=[P("Between 1 and 21 mA the settled output changes by only 0.9 mV. This is called <b>load regulation</b>. It is not zero because the gate must move by about 0.45 V and the amplifier has a gain of 1000. That needs 0.45 mV at its input, and the divider doubles it."),
P("Look at the slow slope after the load is removed at 120 µs. MP turns off, but a PMOS cannot pull the output down. Only the small remaining load discharges CO."),
P("<b>If your result is different:</b> if the output sits at 1.8 V or 0 V, the amplifier inputs are swapped. The feedback goes to the + input here, because MP inverts.")]
S+=ex(["Choose R1 for an output of 0.9 V. R2 stays at 100 kΩ.","CO is changed to 4.7 µF. Does the dip get smaller by exactly 4.7 times?","You set R1 to 200 kΩ. What output do you expect, and why does the circuit miss it at 21 mA with VDD = 1.8 V?","The battery gives 3.6 V and the output is 1.2 V. What is the efficiency, and what would you use instead for a large current?","An NMOS pass transistor would be smaller. Why does an LDO use a PMOS?","The capacitor has an ESR of 1 Ω. How large is the sudden drop at the start of the 20 mA step?"])
S+=[P("Key points",h2),P("An LDO is a feedback amplifier with a power transistor. Its accuracy comes from the reference and the loop gain. Its dropout comes from the size of MP. The output capacitor carries the load until the loop reacts, and its ESR influences stability.")]
A=["0.9/0.6 − 1 = 0.5, so R1 = <b>50 kΩ</b>.","<b>Nearly</b>: the simulation gives a dip of 12 mV instead of 56 mV.","The target is 0.6 × 3 = <b>1.8 V</b>. That leaves nothing for MP. At 21 mA the output reaches only 1.66 V: the regulator is in dropout.","Only <b>33%</b>. For large currents use a <b>switching regulator</b> with an inductor, often followed by an LDO that cleans the output.","The gate of an NMOS must be at least a threshold voltage <b>above the output</b>. With a low VDD that voltage is not available. The PMOS gate only has to go down towards 0 V.","20 mA × 1 Ω = <b>20 mV</b>, immediately. So a large ESR calms the loop but adds its own drop."]
if __name__=="__main__": build(26,SL,"A low-dropout voltage regulator","References and regulators. About 60 minutes.",S,A,[qs("all three schematics and their `.cir` copies ran and gave the same results. The answers to exercises 2 and 3 were checked with extra runs."),QS])
