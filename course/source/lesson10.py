from tpl import *; from sch import Sch; from models import *; import lt,numpy as np
from concurrent.futures import ThreadPoolExecutor as TP
SL="cascode-amplifier"; D2=outdir(10,SL)
def mk(title,cas,I,*d,cl=1):
    s=Sch(title); Y=288 if cas else 160
    m=s.add("nmos","M1",192,Y,"N1 W=10u L=1u",show="10/1"); g=s.add("voltage","VG",64,Y+64,"0.7 AC 1",show="0.7 V\n+ signal"); s.w(g["+"],m["G"]); s.gnd(g["-"]); s.gnd(m["S"])
    if cas:
        q=s.add("nmos4","M2",192,144,"N1 W=10u L=1u",show="10/1"); b=s.add("voltage","VB",64,208,"1.1",show="1.1 V"); s.w(b["+"],q["G"]); s.gnd(b["-"]); s.w(q["S"],m["D"]); s.w(q["B"],(272,192),(272,240)); s.flags.append(((272,240),"0")); s.net((240,256),"x"); T=q["D"]
    else: T=m["D"]
    y=128; i=s.put("current","I1","-",(240,112),I,show=I.replace("u"," µA")); s.w(i["-"],T); s.w((240,y),(464,y)); s.net((464,y),"out"); v=s.add("voltage","VDD",560,48,"1.8",show="1.8 V"); s.w(i["+"],(240,0),(560,0),v["+"]); s.gnd(v["-"])
    l=s.put("ind","LB","A",(416,160),"1G",show="1 GH"); vm=s.put("voltage","VM","+",(416,272),"1.2",show="1.2 V"); s.w((416,y),l["A"]); s.w(l["B"],vm["+"]); s.gnd(vm["-"])
    c=s.put("cap","CL","A",(336,160),"100f",show="100 fF"); s.w((336,y),c["A"]); s.gnd(c["B"]); s.net((64,m["G"][1]),"in","up"); s.d(*d,N1); return s
def wb(title,cas,*d):
    s=Sch(title); Y=352 if cas else 176
    m=s.add("nmos","M1",320,Y,"N1 W=10u L=1u",show="10/1"); g=s.add("voltage","VG",48,Y+96,"0.7 AC 1",show="0.7 V\n+ signal"); rs=s.put("res","RS","B",(96,Y+80),"10k",rot="R90",show="10 kΩ"); s.w(g["+"],(48,Y+80),rs["B"]); s.w(rs["A"],m["G"]); s.gnd(g["-"]); s.gnd(m["S"])
    yo=160; r=s.put("res","RD","B",(368,128),"20k",show="20 kΩ"); v=s.add("voltage","VDD",624,96,"1.8",show="1.8 V"); cl=s.put("cap","CL","A",(496,176),"100f",show="100 fF"); s.w((368,yo),(496,yo),cl["A"]); s.w((496,yo),(544,yo)); s.gnd(cl["B"]); s.net((544,yo),"out"); s.w(r["A"],(368,32),(624,32),v["+"]); s.gnd(v["-"])
    if cas: q=s.add("nmos4","M2",320,176,"N1 W=10u L=1u",show="10/1"); b=s.add("voltage","VB",96,240,"1.1",show="1.1 V"); s.w(b["+"],q["G"]); s.gnd(b["-"]); s.w(r["B"],q["D"]); s.w(q["S"],m["D"]); s.w(q["B"],(400,224),(400,256)); s.flags.append(((400,256),"0"))
    else: s.w(r["B"],m["D"])
    c=s.put("cap","CM","B",(240,m["D"][1]-(0)),"100f",rot="R90",show="100 fF"); s.w((208,m["G"][1]),(208,m["D"][1]),c["B"]); s.w(c["A"],m["D"]); s.net((48,Y+80),"in","up"); s.d(*d,N1); return s
AC=(".ac dec 20 1 10G",".meas ac gain FIND mag(V(out)) AT=10"); OP=(".op",".options logopinfo"); BW=(".ac dec 100 10k 10G",".meas ac a0 FIND mag(V(out)) AT=10k",".meas ac f3db WHEN mag(V(out))=a0/sqrt(2) FALL=1")
N=["single_gain","cascode_gain","cascode_op","single_bandwidth","cascode_bandwidth"]
C=[mk("One transistor with a current-source load",0,"38.08u",*AC),mk("Cascode with a current-source load",1,"35.12u",*AC),mk("Cascode, operating point",1,"35.12u",*OP),wb("Common source with 20k load, bandwidth",0,*BW),wb("Cascode with 20k load, bandwidth",1,*BW)]
for s,n in zip(C,N): s.save(f"{D2}/{n}")
C[1].fig(TMP+"/l10a.png",5.2,fs=9); C[4].fig(TMP+"/l10b.png",5.2,fs=9)
R=lt.both(D2,N); db=lambda r,k="gain":10**(r.m[k][0]/20); g=[db(R[n]) for n in N[:2]]; Q=lt.op(R[N[2]]); print(g,Q); f=[R[n].m["f3db"]/1e6 for n in N[3:]]; a0=[db(R[n],"a0") for n in N[3:]]; print(f,a0)
F,x=fig("a",h=2.9)
for n,c in zip(N[:2],(O,B)): r=R[n]; x.loglog(r.x,abs(r["V(out)"]),color=c,lw=2)
x.set_xlim(1,1e10); x.set_ylim(.05,5e4); x.set_xticks([1,1e2,1e4,1e6,1e8,1e10],["1","100","10k","1M","100M","10G"]); x.set_yticks([.1,1,10,100,1000,10000],["0.1","1","10","100","1000","10 000"]); x.text(2,1.8e4,"cascode",color=B); x.text(2,150,"one transistor",color=O); x.set_xlabel("Frequency (Hz)"); x.set_ylabel("Gain"); p1=done(F,"l10c")
r=R[N[1]]; y=abs(r["V(out)"]); print("unity",r.x[np.where(y<1)[0][0]]); c=D2+"/cascode_gain.cir"
with TP(3) as p:
    J=[p.submit(lt.alt,c,("VB n1 0 1.1","VB n1 0 1.3"),name="d1") if "VB n1 0 1.1" in open(c).read() else None,p.submit(lt.alt,c,("LB out","RP out 0 294k\nLB out"),name="d2")]; print("EX",[db(j.result()) if j else open(c).read() for j in J])
S=[P("Lesson 6 showed that one MOSFET gives a gain of at most about 100. Put a second transistor on top and the gain rises more than a hundred times, with no extra current. The same trick removes the Miller effect. Cascodes appear in most op amps and in every precise current mirror."),
P("After this lesson you can calculate the gain, output resistance and headroom of a cascode. You need lessons 6, 8 and 9."),
P("1. The circuit",h2),img(TMP+"/l10a.png",W*.76),P("M1 is the common-source amplifier. M2 sits on top, with its gate at a fixed 1.1 V. The load is an ideal current source. LB and VM are a test trick: with such high gain, the output would drift to a supply rail. At DC the inductor is a short, which holds the output at 1.2 V. For signals it is an open circuit."),
P("2. How it works",h2),P("<b>M2 is a shield.</b> Its gate is fixed, so its source, node x, stays almost still. When the output moves by 1 V, node x moves only a few millivolts. M1 therefore sees a nearly constant drain voltage, and its r_{o} hardly takes any current."),
P("Another view: M2 has M1's r_{o} under its source, like the emitter resistor in lesson 7. The feedback multiplies the output resistance:")]
S+=eq(r"$R_{out}\approx r_{o1}\,\left[1+(g_{m2}+g_{mb2})\,r_{o2}\right]\qquad\qquad |A_v|=g_{m1}R_{out}$")
S+=[P("The signal current still comes from M1, so g_{m} does not change. Only the output resistance grows."),
P("<b>The price is headroom.</b> Both transistors must stay in saturation, so the output cannot go below V_{B} − V_{TH2}. At best that is two overdrive voltages, where one transistor needs only one."),
P("3. Worked example",h2),P("The log of the operating point gives g_{m1} = 0.351 mS, g_{ds1} = 3.40 µS, g_{m2} = 0.360 mS, g_{mb2} = 0.076 mS and g_{ds2} = 3.23 µS:")]
S+=eq(r"$\mathrm{one\ transistor:}\ \dfrac{g_{m1}}{g_{ds1}}=\dfrac{0.351\ \mathrm{mS}}{3.40\ \mathrm{\mu S}}=103\qquad \mathrm{shield\ factor:}\ 1+\dfrac{0.436\ \mathrm{mS}}{3.23\ \mathrm{\mu S}}=136$",11.5)
S+=[P("The cascode gain is 103 × 136 = <b>14 000</b>, or 83 dB. The output resistance goes from 294 kΩ to 40 MΩ. V_{TH2} is 0.58 V, so the output must stay above 1.1 − 0.58 = 0.52 V."),
P("4. Simulate it",h2)]+files([("cascode_op","Bias, g_{m} and g_{ds} of both"),("single_gain","Gain of one transistor"),("cascode_gain","Gain of the cascode"),("single_bandwidth","Lesson 8 circuit, for reference"),("cascode_bandwidth","Lesson 8 circuit with a cascode")])
S+=steps(["Run `cascode_op.asc`. Check in the log that `Vds` is above `Vdsat` for both transistors.","Run the two `_gain` files and compare `V(out)`. In `cascode_gain.asc` also plot `V(x)`. Its signal is tiny next to the output.","Run the two `_bandwidth` files. These use a 20 kΩ load and a 10 kΩ source, as in lesson 8."])
S+=[img(TMP+"/l10b.png",W*.72),P("The bandwidth circuit. CM now goes to node x, which barely moves, so the Miller effect is almost gone."),shot(p1,head=SEE,cap="<b>Gain with a current-source load</b> and 100 fF at the output.")]
S+=tab([["Quantity","By hand","Simulated"],["Gain, one transistor (1.2 V output)","112",f"{g[0]:.0f}"],["Gain, cascode","14 000",f"{g[1]:.0f}".replace("14","14 ",1)],["Bandwidth, 20 kΩ load, one transistor","12.5 MHz",f"{f[0]:.1f} MHz"],["Bandwidth, 20 kΩ load, cascode","32 MHz",f"{f[1]:.1f} MHz"]],(.5,.25,.25))
S+=[P("In the plot both curves share the same slope on the right. A larger output resistance raises the gain at low frequency but not at high frequency. There the gain is g_{m}/(2πfC), whatever the resistance is."),
P("With the 20 kΩ load both stages have a gain of 7. The cascode does not help the gain there, because RD is far below either output resistance. It helps only the speed."),
P("<b>If your result is different:</b> a gain near 100 means one transistor has left saturation. Usually V_{B} is too low, which squeezes M1, or the output is too low, which squeezes M2.")]
S+=ex(["What is the lowest output voltage of this cascode, and what is the lowest for M1 alone?","Raise V_{B} to 1.3 V. What gets better and what gets worse?","The real load is one PMOS with r_{o} = 294 kΩ, not an ideal source. What is the gain now? What do you conclude?","A BJT cascode has R_{out} of about β × r_{o}. Estimate its gain with β = 150 and V_{A} = 80 V.","Estimate the frequency where the cascode gain falls to 1, using 103 fF.","What is the voltage gain from the input to node x? Use it to explain the higher bandwidth."])
S+=[P("Key points",h2),P("A cascode multiplies output resistance and gain by about (g_{m} + g_{mb})r_{o}, here 136 times. It costs one more overdrive of headroom. It also keeps the input transistor's drain still, which removes most of the Miller effect.")]
A=["The cascode needs V_{B} − V_{TH2} = <b>0.52 V</b>. M1 alone needs only its overdrive, <b>0.2 V</b>.","M1 gets more V_{DS}, so its margin <b>improves</b>. But the lowest output rises by almost 0.2 V, so the swing gets <b>worse</b>.","40 MΩ || 294 kΩ is 292 kΩ, so the gain is only <b>about 102</b>. The load must be cascoded as well. Lesson 23 does that.","β × V_{A}/V_{T} = 150 × 3100 = <b>about 460 000</b>, or 113 dB.","0.351 mS/(2π × 103 fF) = <b>540 MHz</b>. LTspice gives a little less, about 500 MHz, because node x adds a delay.","About −g_{m1}/(g_{m2} + g_{mb2}) = <b>−0.8</b>, a bit more with a 20 kΩ load. So CM looks 1.8 to 1.9 times larger and not 8 times."]
if __name__=="__main__": build(10,SL,"Cascode amplifier","Amplifiers. About 60 minutes.",S,A,[qs("all five schematics and their `.cir` copies ran and gave the same results. The answers to exercises 3 and 5 were checked with extra runs."),QS])
