from tpl import *; from sch import Sch; from models import *; import lt,numpy as np
from concurrent.futures import ThreadPoolExecutor as TP
SL="wide-swing-mirror"; D2=outdir(13,SL)
def mk(title,WB,*d):
    s=Sch(title); y=320
    a=s.add("nmos","M1",256,y,"N1 W=10u L=1u","M0",show="10/1"); b=s.add("nmos","M2",320,y,"N1 W=10u L=1u",show="10/1"); c=s.add("nmos4","M3",256,144,"N1 W=10u L=1u","M0",show="10/1"); e=s.add("nmos4","M4",320,144,"N1 W=10u L=1u",show="10/1")
    s.w(a["G"],b["G"]); s.gnd(a["S"]); s.gnd(b["S"]); s.w(c["G"],e["G"]); s.w((208,128),c["D"]); s.w((208,128),(288,128),(288,400)); s.w(c["S"],a["D"]); s.w(e["S"],b["D"])
    for q,x in((c,176),(e,400)): s.w(q["B"],(x,192),(x,240)); s.flags.append(((x,240),"0"))
    s.net((304,224),"bc","down"); s.net((288,128),"a","up"); s.net((208,272),"x1","left"); s.net((368,272),"x2","right")
    i=s.put("current","I1","-",(208,112),"50u",show="50 µA"); s.w(i["-"],(208,128)); m=s.add("nmos","MB",32,144,f"N1 W={WB} L=1u",show="2/1"); j=s.put("current","I2","-",(80,112),"50u",show="50 µA"); s.w(j["-"],m["D"]); s.w((80,128),(16,128),(16,224),m["G"]); s.gnd(m["S"]); s.net((16,128),"bc","up")
    v=s.add("voltage","VDD",-128,64,"1.8",show="1.8 V"); s.w(v["+"],(-128,16),(208,16),i["+"]); s.w((80,16),j["+"]); s.gnd(v["-"])
    vo=s.add("voltage","VO",496,224,"1.0",show="output\nvoltage"); s.w(e["D"],(368,112),(496,112),vo["+"]); s.gnd(vo["-"]); s.net((432,112),"out","up"); s.d(*d,N1); return s
DC=(".dc VO 0 1.8 0.002",".meas dc i13 FIND -I(VO) AT=1.3",".meas dc i17 FIND -I(VO) AT=1.7",".meas dc vmin WHEN -I(VO)=0.99*i17 RISE=1"); OP=(".op",".options logopinfo")
N=["wide_swing_mirror","wide_swing_op","wide_swing_bias_sweep"]; C=[mk("Wide-swing cascode mirror","2u",*DC),mk("Wide-swing cascode mirror, operating point","2u",*OP),mk("Wide-swing mirror with three bias sizes","{WB}",".step param WB list 1.4u 2u 4u",".dc VO 0 1.8 0.002")]
for s,n in zip(C,N): s.save(f"{D2}/{n}")
C[0].fig(TMP+"/l13.png",5.6,fs=9); R=lt.both(D2,N); m=R[N[0]].m; ro=.4/(m["i17"]-m["i13"]); Q=lt.op(R[N[1]]); print("Rout",ro,{k:(v["Vds"],v["Vdsat"],v["Vgs"],v["Vth"],v["Gm"],v["Gmb"],v["Gds"]) for k,v in Q.items()}); O1=R[N[1]]; print({k:float(O1[f"V({k})"][0]) for k in("a","bc","x1","x2")})
old=lt.run(f"{T}/lesson-11-mosfet-mirrors/circuits/cascode_mirror.cir"); F,x=fig("a",h=2.7); r=R[N[0]]; x.plot(old.x,-old["I(VO)"]*1e6,color=O,lw=2); x.plot(r.x,-r["I(VO)"]*1e6,color=B,lw=2); x.set_xlim(0,1.8); x.set_ylim(40,52); x.text(.78,48.6,"lesson 11 cascode",color=O); x.text(.36,50.7,"wide swing",color=B); x.set_xlabel("Output voltage (V)"); x.set_ylabel("Output current (µA)"); p1=done(F,"l13a")
y=-old["I(VO)"]*1e6; print("old99",old.x[np.where(y>.99*np.interp(1.7,old.x,y))[0][0]])
r=R[N[2]]
for sl in r.steps(): y=-r["I(VO)"][sl]*1e6; X=r.x[sl]; print("WB", float(r["V(bc)"][sl][0]), "I",np.interp(1.5,X,y),"Rout M",.4/(np.interp(1.7,X,y)-np.interp(1.3,X,y)), "99%",X[np.where(y>.99*np.interp(1.7,X,y))[0][0]])
S=[P("The cascode mirror of lesson 11 is accurate, but it needs almost 1 V at the output and 1.6 V at the input. On a 1.8 V chip that is too much. A small change in the wiring gives the same accuracy with only two overdrive voltages, about 0.45 V. Most modern op amps use this version."),
P("After this lesson you can explain where the lost voltage goes and design the bias for a wide-swing cascode. You need lesson 11."),
P("1. The circuit",h2),img(TMP+"/l13.png",W*.8),P("Two nodes named `bc` are connected by their name, without a wire. In LTspice, press `F4` or `N` to place such a label."),
P("2. How it works",h2),P("<b>Where the old mirror wastes voltage.</b> In lesson 11 the drain of M2 sits at V_{GS} = 0.73 V. But M2 only needs V_{OV} = 0.24 V to stay in saturation. The rest, one full threshold voltage, is wasted."),
P("<b>The fix has two parts.</b> First, give the upper gates their own bias voltage V_{BC}, just high enough to leave V_{OV} across M1 and M2. Second, tie the lower gates to node `a`, the drain of M3, instead of to the drain of M1. The loop still works: if I1 is larger than the current in M1 and M3, node `a` rises until they match.")]
S+=eq(r"$V_{BC}=V_{OV1}+V_{TH3}+V_{OV3}\qquad\qquad V_{out,min}=V_{OV2}+V_{OV4}$")
S+=[P("The input side now needs only one V_{GS}, 0.74 V, instead of two."),
P("<b>Making V_{BC}.</b> A single diode-connected transistor, MB, does it. All transistors run at the same current. Overdrive goes as 1/√(W/L), so a narrower transistor has a larger overdrive. MB needs twice the normal overdrive, so its W/L must be 4 times smaller. The body effect raises V_{TH3} a little, so in practice it must be 5 times smaller or more."),
P("3. Worked example",h2),P("Take 50 µA and W/L = 10, so V_{OV} is about 0.24 V. The source of M3 sits at 0.24 V, so its threshold is 0.5 + 0.45(√1.04 − √0.8) = 0.56 V.")]
S+=eq(r"$V_{BC}=0.24+0.56+0.24=1.04\ \mathrm{V}\qquad\qquad V_{OV,MB}=1.04-0.50=0.54\ \mathrm{V}$")
S+=[P("The size follows from the square law: W/L = 50/(85 × 0.54^{2} × 1.10) = 1.8. The file uses 2/1, which gives 1.02 V. That is right at the edge, with no margin. The lowest output voltage is about 0.24 + 0.24 = <b>0.48 V</b>."),
P("4. Simulate it",h2)]+files([("wide_swing_op","All V_{DS} and V_{OV}"),("wide_swing_mirror","Output current"),("wide_swing_bias_sweep","MB with W = 1.4, 2 and 4 µm")])
S+=steps(["Run `wide_swing_op.asc`. In the log compare `Vds` and `Vdsat` of M1 and M2. They are almost equal, so there is no margin left.","Run `wide_swing_mirror.asc` and plot `-I(VO)`. Compare it with `cascode_mirror.asc` from lesson 11.","Run `wide_swing_bias_sweep.asc`. The three curves show V_{BC} with margin, at the edge, and too low."])
S+=[P("The log may say that direct Newton iteration failed. LTspice then uses another method and finds the answer, so you can ignore the message."),
shot(p1,head=SEE,cap="<b>The same accuracy with less voltage.</b> The vertical axis starts at 40 µA.")]
S+=tab([["Quantity","By hand","Simulated"],["V_{BC}","1.04 V wanted","1.02 V"],["Input voltage at node a","0.74 V","0.74 V"],["Lowest output, 1% low","about 0.48 V",f"{m['vmin']:.2f} V"],["Same for lesson 11","about 0.97 V","0.72 V"]],(.4,.3,.3))
S+=[P("The 1% point comes a bit before M4 fully saturates, so it is lower than the hand value. The comparison is what counts: the output gains more than 0.3 V."),
P("<b>How much margin?</b> The sweep of MB shows why the bias deserves care:")]
S+=tab([["MB width","V_{BC}","V_{DS} of M2","R_{out}"],["1.4 µm","1.11 V","with margin","25 MΩ"],["2 µm","1.02 V","at the edge","7 MΩ"],["4 µm","0.87 V","too low, M2 in triode","0.55 MΩ"]],(.22,.2,.36,.22))
S+=[P("At the edge of saturation r_{o} of M2 is already falling. Designers add 50 to 100 mV of margin. Here 1.4 µm is the better choice."),
P("<b>If your result is different:</b> if the current is far too low, one of the two `bc` labels is probably missing or misspelled, so the upper gates float.")]
S+=ex(["Without body effect, how many times smaller than M3 must MB be?","What input voltage does each of the two cascode mirrors need, and how much of 1.8 V is left for the current source above it?","The supply drops to 1.2 V. Which mirror still works?","Why not make V_{BC} much higher, for example 1.5 V, to be safe?","The current rises 4 times to 200 µA in all branches. What happens to V_{OV} and to the lowest output voltage?","How would you use this idea on the PMOS side of an op amp?"])
S+=[P("Key points",h2),P("A cascode only needs two overdrives if its upper gates are biased at V_{TH} + 2V_{OV}. A diode-connected transistor with W/L about 5 to 7 times smaller makes that voltage. Leave 50 to 100 mV of margin.")]
A=["Twice the overdrive at the same current means a W/L <b>4 times smaller</b>.","Lesson 11: 1.62 V, which leaves <b>0.18 V</b>. Wide swing: 0.74 V, which leaves <b>1.06 V</b>.","Only the <b>wide-swing</b> mirror. The lesson 11 mirror needs 1.62 V at its input. MB still has 1.2 − 1.02 = 0.18 V above it, which is tight.","M1 and M2 would be very safe, but M4 needs an output above V_{BC} − V_{TH4}, about <b>0.9 V</b>. You would be back at the lesson 11 mirror.","V_{OV} <b>doubles</b> to about 0.48 V, and so does the lowest output voltage, to nearly 1 V. Low headroom needs wide transistors or small currents.","Turn it upside down: sources to the supply, and an upper-gate bias at V_{DD} − |V_{TH}| − 2V_{OV}. The <b>folded cascode</b> in lesson 23 uses both kinds."]
if __name__=="__main__": build(13,SL,"Wide-swing cascode mirror","Current mirrors. About 60 minutes.",S,A,[qs("all three schematics and their `.cir` copies ran and gave the same results. All simulated values in section 5 come from those runs."),QS])
