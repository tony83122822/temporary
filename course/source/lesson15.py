from tpl import *; from sch import Sch; from models import *; import lt,numpy as np
from concurrent.futures import ThreadPoolExecutor as TP
SL="differential-pair"; D2=outdir(15,SL)
def mk(kind,title,vp,vn,*d):
    s=Sch(title); bj=kind=="bjt"; y=192; by=48 if bj else 80; cx=64 if bj else 48
    k="npn" if bj else "nmos4"; v="QN" if bj else "N1 W=20u L=1u"; p="Q" if bj else "M"; sh=""
    a=s.add(k,p+"1",224-cx,y,v,show=sh); b=s.add(k,p+"2",416+cx,y,v,"M0",show=sh); C,B_,E_=("C","B","E") if bj else ("D","G","S")
    r1=s.put("res","R1","B",(224,144),"20k",show="20 kΩ"); r2=s.put("res","R2","B",(416,144),"20k",show="20 kΩ"); s.w(r1["B"],a[C]); s.w(r2["B"],b[C]); s.net((224,160),"o1","left"); s.net((416,160),"o2","right")
    V=s.add("voltage","VCC" if bj else "VDD",624,80,"5",show="5 V"); s.w(r1["A"],(224,32),(624,32),V["+"]); s.w((416,32),r2["A"]); s.gnd(V["-"])
    s.w(a[E_],(224,320),(416,320),b[E_]); i=s.put("current","IT","+",(272,336),"100u",show="100 µA"); s.w((272,320),i["+"]); s.gnd(i["-"]); rt=s.put("res","RT","A",(416,336),"1Meg",show="1 MΩ"); s.w((416,320),rt["A"]); s.gnd(rt["B"]); s.net((336,320),"t","up")
    P1=s.add("voltage","VP",48,288,vp,show="2.5 V\n+ signal"); s.w(P1["+"],(48,y+by),a[B_]); s.gnd(P1["-"]); P2=s.add("voltage","VN",592,288,vn,show="2.5 V\n− signal"); s.w(P2["+"],(592,y+by),b[B_]); s.gnd(P2["-"]); s.net((48,y+by),"inp","up"); s.net((592,y+by),"inn","up")
    if not bj:
        s.w(a["B"],(320,y+48),b["B"]); s.w((320,y+48),(320,y+64)); s.flags.append(((320,y+64),"0"))
    s.d(*d,QN if bj else N1); return s
DC=lambda v:(".dc VP 2 3 0.0005",f".meas dc i1 FIND I(R1) AT=2.5",".meas dc gm DERIV I(R1) AT=2.5",".meas dc v90 WHEN I(R1)=9*I(R2) RISE=1")
AD=(".ac dec 10 1 1k",".meas ac adiff FIND mag(V(o1)) AT=10"); AC=(".ac dec 10 1 1k",".meas ac acm FIND mag(V(o1)) AT=10")
N=[]; C=[]
for k,t in(("bjt","BJT"),("mos","MOSFET")):
    N+=[k+"_pair_dc",k+"_pair_diff",k+"_pair_common"]; C+=[mk(k,t+" differential pair, DC sweep","2.5","2.5",*DC(0)),mk(k,t+" differential pair, differential gain","2.5 AC 0.5","2.5 AC 0.5 180",*AD),mk(k,t+" differential pair, common-mode gain","2.5 AC 1","2.5 AC 1",*AC)]
for s,n in zip(C,N): s.save(f"{D2}/{n}")
C[0].fig(TMP+"/l15a.png",5,fs=9); C[3].fig(TMP+"/l15b.png",5,fs=9)
R=lt.both(D2,N); db=lambda r,k:10**(r.m[k][0]/20); g=[db(R[N[1]],"adiff"),db(R[N[2]],"acm"),db(R[N[4]],"adiff"),db(R[N[5]],"acm")]; print(g)
F,x=fig("a",h=2.9)
for n,c in((N[0],O),(N[3],B)): r=R[n]; x.plot((r.x-2.5)*1e3,r["I(R1)"]*1e6,color=c,lw=2); x.plot((r.x-2.5)*1e3,r["I(R2)"]*1e6,color=c,lw=1.3,ls="--"); print(n,[(q,float(np.interp(2.5+q,r.x,r["I(R1)"]*1e6))) for q in(-.01,.01,.06,.13,.2,.3)])
x.set_xlim(-300,300); x.set_ylim(0,110); x.text(62,97,"BJT",color=O,ha="right"); x.text(150,86,"MOSFET",color=B); x.set_xlabel("Input difference (mV)"); x.set_ylabel("Current (µA)"); p1=done(F,"l15p")
f=D2+"/"
with TP(4) as p:
    J=[p.submit(lt.alt,f+N[3]+".cir",("M1","M1"),name="g0"),p.submit(lt.alt,f+N[4]+".cir",("@IT","IT * 400u"),("R1 vdd o1 20k","R1 vdd o1 5k") if 0 else ("@R1","R1 * 5k"),("@R2","R2 * 5k"),name="g1"),p.submit(lt.alt,f+N[2]+".cir",("@RT","RT * 10Meg"),name="g2")]
    print("EX",db(J[1].result(),"adiff"),db(J[2].result(),"acm"))
S=[P("Every op amp starts with this circuit. It amplifies the difference between two inputs and ignores what they have in common, such as noise, hum or a drifting bias level."),
P("After this lesson you can predict how a pair steers its current, find its gain and CMRR, and choose between BJT and MOSFET inputs. You need lessons 6, 7 and 11."),
P("1. The circuits",h2),Table([[img(TMP+"/l15a.png",W*.49),img(TMP+"/l15b.png",W*.49)]],colWidths=[W*.5]*2,style=[("VALIGN",(0,0),(-1,-1),"BOTTOM"),("LEFTPADDING",(0,0),(-1,-1),0),("RIGHTPADDING",(0,0),(-1,-1),0)]),P("Two equal transistors (W/L = 20 for the MOSFETs) share one <b>tail current</b> IT. Both inputs sit at 2.5 V, and the signal is the difference between them. RT stands for the output resistance of a real current source, which would be a mirror."),
P("2. How it works",h2),P("<b>Current steering.</b> The tail fixes the total current. If `inp` rises above `inn`, the left transistor takes more of it, and the right one is left with less. One current goes up exactly as much as the other goes down. For a large difference, one side takes everything. For the BJT pair the law is a smooth S-curve:")]
S+=eq(r"$I_{C1}=\dfrac{I_T}{1+e^{-v_d/V_T}}\qquad\qquad v_d=V_{inp}-V_{inn}$")
S+=[P("<b>Small signals.</b> For small differences the tail node `t` does not move, because one side pulls up as much as the other pulls down. It acts as ground, so each half is a common-emitter or common-source stage that sees half of the input:")]
S+=eq(r"$A_{diff}=\dfrac{v_{o1}}{v_d}=-\dfrac{g_mR}{2}\ \mathrm{(one\ output)}\qquad\qquad \dfrac{v_{o1}-v_{o2}}{v_d}=-g_mR\ \mathrm{(both\ outputs)}$")
S+=[P("<b>Common signals.</b> If both inputs rise together, node `t` rises too. An ideal tail would keep the current fixed and nothing would happen. With a real tail, only the small current through R_{T} changes, and it splits in two:")]
S+=eq(r"$A_{cm}\approx-\dfrac{R}{2R_T}\qquad\qquad \mathrm{CMRR}=\dfrac{A_{diff}}{A_{cm}}\approx g_mR_T$")
S+=[P("CMRR is the common-mode rejection ratio. A better tail source, such as a cascode mirror, raises it directly."),
P("3. Worked example",h2),P("The tail gives 100 µA, plus about 1.7 µA through R_{T}. So each side runs at 51 µA."),
P("<b>BJT:</b> g_{m} = 51/25.87 = 1.96 mS. The gain to one output is 1.96 × 19.7 kΩ/2 = 19.3. For a 90 to 10 split, the input must be V_{T} ln 9 = 57 mV."),
P("<b>MOSFET,</b> W/L = 20: the overdrive is √(102/(3400 × 1.23)) = 0.156 V, so g_{m} = 0.65 mS. With r_{o} in parallel, the gain to one output is 0.65 × 18.5/2 = 6.0. A 90 to 10 split takes 0.156 × (√1.8 − √0.2) = 140 mV."),
P("The common-mode gain is about 20 kΩ/2 MΩ = 0.01 for both."),
P("4. Simulate it",h2)]+tab([["LTspice (each has a `.qsch` twin)","What it shows"],["`bjt_pair_dc.asc`, `mos_pair_dc.asc`","Current steering"],["`bjt_pair_diff.asc`, `mos_pair_diff.asc`","Differential gain"],["`bjt_pair_common.asc`, `mos_pair_common.asc`","Common-mode gain"]],(.65,.35))
S+=steps(["Run the two `_dc` files and plot `I(R1)` and `I(R2)`. The sweep moves `inp` from 2 V to 3 V while `inn` stays at 2.5 V.","Run the two `_diff` files. One input has `AC 0.5` and the other `AC 0.5 180`, so the difference is 1 and the average is 0.","Run the two `_common` files. Both inputs have `AC 1`, so the difference is 0. The output is tiny."])
S+=[shot(p1,head=SEE,cap="<b>Steering the tail current.</b> Solid lines: left side. Dashed lines: right side.")]
v9=[(R[N[i]].m["v90"]-2.5)*1e3 for i in(0,3)]; cm=[20*np.log10(g[0]/g[1]),20*np.log10(g[2]/g[3])]
S+=tab([["Quantity","BJT by hand","BJT simulated","MOSFET by hand","MOSFET simulated"],["Gain to one output","19.3",f"{g[0]:.1f}","6.0",f"{g[2]:.1f}"],["90 to 10 split","57 mV",f"{v9[0]:.0f} mV","140 mV",f"{v9[1]:.0f} mV"],["Common-mode gain","0.010",f"{g[1]:.4f}","0.010",f"{g[3]:.4f}"],["CMRR","66 dB",f"{cm[0]:.0f} dB","56 dB",f"{cm[1]:.0f} dB"]],(.24,.18,.2,.19,.19))
S+=[P("<b>Which one?</b> The BJT pair has three times the gain and matches better, but it takes base current and handles only about ±25 mV before it bends. The MOSFET pair takes no input current and stays linear for larger signals. You can widen its range by raising the overdrive, at the cost of gain."),
P("<b>If your result is different:</b> if both outputs stay equal, the two inputs are probably driven by the same phase. The second one needs `AC 0.5 180`.")]
S+=ex(["What output difference does the BJT pair give for a 1 mV input difference, taken between both outputs?","Raise R_{T} to 10 MΩ. What are the new common-mode gain and CMRR of the BJT pair?","Raise the tail current of the MOSFET pair to 400 µA and lower both resistors to 5 kΩ. What happens to the gain?","The inputs are both at 2.5 V. How low can both go together before the BJT pair stops working, if the tail source needs 0.3 V?","Q1 and Q2 have a V_{BE} mismatch of 1 mV. What is the input offset voltage?","The pair must have a high output swing on one output only. What wastes half of the signal here? (Lesson 16 fixes it.)"])
S+=[P("Key points",h2),P("A differential pair steers a fixed tail current. It amplifies the difference with the g_{m} of one transistor and rejects common signals with the output resistance of its tail.")]
A=["g_{m}R = 1.96 mS × 19.7 kΩ = 38.6, so about <b>39 mV</b>.","20 kΩ/20 MΩ = <b>0.001</b>, ten times less. CMRR gains 20 dB, to <b>about 86 dB</b>. LTspice gives 0.0009.","The overdrive doubles, so g_{m} doubles, and R is 4 times lower. The gain is <b>halved</b>, to about 3. LTspice gives 3.03.","The tail node may go down to 0.3 V, and the base is one V_{BE} higher: <b>about 1.0 V</b>.","<b>1 mV.</b> The mismatch sits directly in series with the input.","The current change in the <b>other side</b> is thrown away in its load resistor. A current mirror can bring it over to the used output."]
if __name__=="__main__": build(15,SL,"Differential pair: BJT against MOSFET","Inside the op amp. About 60 minutes.",S,A,[qs("all six schematics and their `.cir` copies ran and gave the same results. The answers to exercises 2 and 3 were checked with extra runs."),QS])
