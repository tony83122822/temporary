from tpl import *; from sch import Sch; from models import *; import lt,numpy as np
from concurrent.futures import ThreadPoolExecutor as TP
SL="mosfet-mirrors"; D2=outdir(11,SL)
def base(title,cas,W2="10u",*d):
    s=Sch(title); y=320 if cas else 176
    a=s.add("nmos","M1",256,y,"N1 W=10u L=1u","M0",show="10/1"); b=s.add("nmos","M2",320,y,f"N1 W={W2} L=1u",show="10/1"); s.w(a["G"],b["G"]); s.gnd(a["S"]); s.gnd(b["S"]); s.w((208,y-16),(288,y-16),(288,y+80)); s.w((208,y-16),a["D"])
    top=(208,y-16); od=b["D"]
    if cas:
        c=s.add("nmos4","M3",256,144,"N1 W=10u L=1u","M0",show="10/1"); e=s.add("nmos4","M4",320,144,"N1 W=10u L=1u",show="10/1"); s.w(c["G"],e["G"]); s.w((208,128),(288,128),(288,224)); s.w((208,128),c["D"]); s.w(c["S"],top); s.w(e["S"],b["D"])
        for q,x in((c,176),(e,400)): s.w(q["B"],(x,192),(x,240)); s.flags.append(((x,240),"0"))
        top=(208,128); od=e["D"]; s.net((368,272),"x","right"); s.net((208,272),"g1","left"); s.net((288,128),"g2","up")
    else: s.net((288,160),"g1","up")
    v=s.add("voltage","VDD",64,64,"1.8",show="1.8 V"); i=s.put("current","I1","-",(208,112),"50u",show="50 µA"); s.w(i["-"],top); s.w(v["+"],(64,16),(208,16),i["+"]); s.gnd(v["-"])
    vo=s.add("voltage","VO",496,(224 if cas else 176),"1.5",show="output\nvoltage"); s.w(od,(368,112),(496,112),vo["+"]); s.gnd(vo["-"]); s.net((432,112),"out","up"); s.d(*d,N1); return s
DC=(".dc VO 0 1.8 0.002",".meas dc i13 FIND -I(VO) AT=1.3",".meas dc i17 FIND -I(VO) AT=1.7"); OP=(".op",".options logopinfo")
N=["simple_mirror","cascode_mirror","simple_mirror_op","cascode_mirror_op","mirror_ratio"]
C=[base("Simple NMOS current mirror",0,"10u",*DC),base("Cascode NMOS current mirror",1,"10u",*DC),base("Simple mirror, operating point",0,"10u",*OP),base("Cascode mirror, operating point",1,"10u",*OP),base("Current ratio set by W",0,"{W2}",".step param W2 list 5u 10u 20u",".dc VO 0 1.8 0.01")]
for s,n in zip(C,N): s.save(f"{D2}/{n}")
C[0].fig(TMP+"/l11a.png",3.8,fs=8.5); C[1].fig(TMP+"/l11b.png",3.8,fs=8.5)
R=lt.both(D2,N); m=[R[n].m for n in N[:2]]; ro=[.4/(q["i17"]-q["i13"]) for q in m]; print("Rout",ro); print(lt.op(R[N[2]])); print(lt.op(R[N[3]]))
F,x=fig("a",h=2.9)
for n,c in zip(N[:2],(O,B)):
    r=R[n]; y=-r["I(VO)"]*1e6; x.plot(r.x,y,color=c,lw=2); j=np.where(y>.99*np.interp(1.7,r.x,y))[0][0]; print(n,"99% at",r.x[j],[float(np.interp(q,r.x,y)) for q in(.24,.5,.74,1,1.5)])
x.axhline(50,color=GR,ls="--",lw=1); x.set_xlim(0,1.8); x.set_ylim(40,58); x.text(1.1,53,"simple",color=O); x.text(1.1,48.6,"cascode",color=B); x.set_xlabel("Output voltage (V)"); x.set_ylabel("Output current (µA)"); p1=done(F,"l11c")
r=R[N[4]]; print([float(np.interp(.739,r.x[sl],-r["I(VO)"][sl]*1e6)) for sl in r.steps()])
c=D2+"/simple_mirror.cir"; r1=lt.alt(c,("@I1","R1 * 21.3k"),name="e1"); print("EX R:",[float(np.interp(.734,r1.x,-r1["I(VO)"]*1e6))]); r2=lt.alt(c,("@I1","R1 * 21.3k"),("@VDD","VDD * 1.98"),name="e2"); print(float(np.interp(.734,r2.x,-r2["I(VO)"]*1e6)))
S=[P("On a chip you make one good current and copy it everywhere. The copier is the current mirror. It biases every stage of an op amp, and in lesson 16 it also becomes the load that gives the op amp its gain."),
P("After this lesson you can size a mirror, predict its error, and choose between a simple and a cascode version. You need lessons 4 and 10."),
P("1. The circuit",h2),Table([[img(TMP+"/l11a.png",W*.49),img(TMP+"/l11b.png",W*.49)]],colWidths=[W*.5]*2,style=[("VALIGN",(0,0),(-1,-1),"BOTTOM"),("LEFTPADDING",(0,0),(-1,-1),0),("RIGHTPADDING",(0,0),(-1,-1),0)]),P("Left: simple mirror. Right: cascode mirror. I1 is the current to copy. VO is only a test source that sets the output voltage while we measure the output current."),
P("2. How it works",h2),P("<b>M1 turns current into voltage.</b> Its gate is tied to its drain, so it is called <b>diode-connected</b>. If I1 brings more current than M1 carries, the spare charge raises the gate until M1 takes all of it. The gate settles at exactly the V_{GS} that gives I1."),
P("<b>M2 turns voltage back into current.</b> It has the same V_{GS} as M1, so it wants to carry the same current. A wider M2 carries more:")]
S+=eq(r"$\dfrac{I_{out}}{I_1}=\dfrac{(W/L)_2}{(W/L)_1}\times\dfrac{1+\lambda V_{DS2}}{1+\lambda V_{DS1}}$")
S+=[P("The law of the transistor cancels. Threshold, K_{P} and temperature do not appear, as long as both transistors are alike. That is why mirrors work so well on chips, where neighbours match."),
P("<b>The error</b> is in the last factor. M1 has V_{DS} = V_{GS}, while M2 has whatever the load leaves it. The output is a current source with resistance r_{o}, not an ideal one."),
P("<b>The cascode mirror</b> puts a shield on top, as in lesson 10. M3 and M4 hold the drain of M2 at the same voltage as the drain of M1. Both V_{DS} are then equal, and the output resistance is multiplied:")]
S+=eq(r"$\mathrm{simple:}\ R_{out}=r_{o2}\qquad\qquad \mathrm{cascode:}\ R_{out}\approx r_{o2}\,\left[1+(g_{m4}+g_{mb4})\,r_{o4}\right]$",11.8)
S+=[P("3. Worked example",h2),P("Take 50 µA and W/L = 10. The overdrive is V_{OV} = √(50/(850 × 1.07)) = 0.234 V, so V_{GS} = 0.734 V. The simple mirror needs only 0.23 V at its output."),
P("With the output at 1.5 V the simple mirror gives 50 µA × 1.150/1.073 = <b>53.6 µA</b>, an error of 7%. Its r_{o} is 1/4.66 µS = <b>215 kΩ</b>."),
P("In the cascode, g_{m4} + g_{mb4} = 0.506 mS and r_{o4} = 216 kΩ. The factor is 110, so R_{out} is about <b>24 MΩ</b>. The two stacked V_{GS} put the upper gates at 0.734 + 0.887 = 1.62 V. M4 stays saturated down to 1.62 − 0.655 = <b>0.97 V</b>."),
P("4. Simulate it",h2)]+files([("simple_mirror","Output current against voltage"),("cascode_mirror","The same for the cascode"),("simple_mirror_op","V_{GS}, V_{DS}, g_{ds}"),("cascode_mirror_op","The same for four transistors"),("mirror_ratio","M2 with W = 5, 10 and 20 µm")])
S+=steps(["Run the two `_op` files. Compare `Vds` of M1 and M2 in each. Only the cascode makes them equal.","Run `simple_mirror.asc` and `cascode_mirror.asc`, and plot `-I(VO)`. Zoom in on the flat part.","Work out R_{out} from the log: 0.4 V divided by the difference between `i17` and `i13`.","Run `mirror_ratio.asc` to see 25, 50 and 100 µA."])
S+=[shot(p1,head=SEE,cap="<b>Output current.</b> The vertical axis starts at 40 µA to show the slope.")]
S+=tab([["Quantity","By hand","Simulated"],["Simple, output at 1.5 V","53.6 µA","53.6 µA"],["Cascode, output at 1.5 V","50.0 µA","50.0 µA"],["Simple, R_{out}","215 kΩ",f"{ro[0]/1e3:.0f} kΩ"],["Cascode, R_{out}","24 MΩ",f"{ro[1]/1e6:.0f} MΩ"],["Upper gate voltage","1.62 V","1.62 V"]],(.4,.3,.3))
S+=[P("The cascode copies almost perfectly above 0.97 V. Between 0.25 V and 0.97 V, M4 is in triode, and the circuit behaves like a simple mirror. It is 1% low at 0.72 V."),
P("On a 1.8 V supply the input side has a problem too. The upper gates sit at 1.62 V, which leaves only 0.18 V for whatever makes I1. Lesson 13 solves both problems."),
P("<b>If your result is different:</b> a negative current is only SPICE's sign rule. Current is counted as flowing into the + pin of a source, so plot `-I(VO)`.")]
S+=ex(["You need 200 µA from a 50 µA reference. What W should M2 have? Why is it better to use four copies of M1 side by side?","The simple mirror's output is at 0.734 V. What is the error?","Replace I1 by a resistor to the 1.8 V supply. What value gives 50 µA?","With that resistor, the supply rises by 10%. How much does the output current change?","Draw the PMOS version. Where do the sources go, and in which direction does the output current flow?","On a real process a longer L makes λ smaller. What does that do to the mirror, and what does it cost?"])
S+=[P("Key points",h2),P("A mirror forces equal V_{GS}, so the current ratio equals the W/L ratio. Unequal V_{DS} is the main systematic error. A cascode fixes it with about 100 times more output resistance, but needs more voltage.")]
A=["<b>40 µm</b>. Four identical copies have identical edges and surroundings, so the ratio stays exactly 4 even if every width comes out slightly wrong.","<b>None.</b> Both transistors then have the same V_{DS}.","(1.8 − 0.734) V/50 µA = <b>21.3 kΩ</b>.","The resistor current rises from 50 to about 57.6 µA, so the output follows: <b>about 15%</b>. A resistor bias passes supply changes on. Lesson 25 shows a better reference.","The sources go to the <b>supply</b>, and the output current flows <b>out of the drain</b> into the load. This version is the load in lesson 16.","The output resistance rises and the copying error falls. The cost is <b>area</b>: to keep the same W/L, W must grow as well. The simple model in these files keeps λ fixed, so it does not show this."]
if __name__=="__main__": build(11,SL,"MOSFET mirrors: simple and cascode","Current mirrors. About 60 minutes.",S,A,[qs("all five schematics and their `.cir` copies ran and gave the same results. The answers to exercises 1 to 4 were checked in those files or with extra runs."),QS])
