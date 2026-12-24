from tpl import *; from sch import Sch; from models import *; import lt,numpy as np
SL="bjt-curves"; D2=outdir(5,SL)
def mk(title,ib,*d):
    s=Sch(title); m=s.add("npn","Q1",256,96,"QN",show=""); dd=s.add("voltage","VCE",448,112,"2.5",show="")
    if ib: g=s.put("current","IB","-",(144,144),"1u",rot="R180",show="1 µA"); g1=g["-"]; g2=g["+"]
    if ib: s.c.pop(); g=s.put("current","IB","+",(144,224),"1u",rot="R180",show="1 µA"); s.w(g["-"],m["B"]); s.gnd(g["+"]); s.net((144,144),"b","up")
    else: g=s.add("voltage","VBE",144,144,"0.65",show=""); s.w(g["+"],(144,144),m["B"]); s.gnd(g["-"]); s.net((144,144),"b","up")
    s.gnd(m["E"]); s.w(m["C"],(320,80),(448,80),dd["+"]); s.gnd(dd["-"]); s.net((448,80),"c","up"); s.d(*d,QN); return s
a=mk("NPN transfer curve",0,".dc VBE 0.4 0.75 0.0001",".meas dc ic1 FIND -I(VCE) AT=0.65",".meas dc ic2 FIND -I(VCE) AT=0.71",".meas dc gm DERIV -I(VCE) AT=0.65",".meas dc ib FIND -I(VBE) AT=0.65")
b_=mk("NPN output curves",1,".dc VCE 0 5 0.01 IB 0.5u 2u 0.5u")
c=mk("NPN operating point",0,".op",".options logopinfo")
for s,n in((a,"npn_transfer_curve"),(b_,"npn_output_curves"),(c,"npn_operating_point")): s.save(f"{D2}/{n}")
a.fig(TMP+"/l5a.png",3.6); b_.fig(TMP+"/l5b.png",3.6)
R=lt.both(D2,["npn_transfer_curve","npn_output_curves","npn_operating_point"]); Q=lt.op(R["npn_operating_point"])["Q1"]; print(Q)
r=R["npn_transfer_curve"]; ic=-r["I(VCE)"]; ib=-r["I(VBE)"]; F,x=fig("a",h=2.45); x.semilogy(r.x,ic,color=B,lw=2); x.semilogy(r.x,ib,color=O,lw=2); x.text(.505,1.2e-7,"collector current",color=B,ha="right"); x.text(.615,8e-10,"base current, 150 times less",color=O)
for v in(.65,.71): mark(x,v,np.interp(v,r.x,ic),{.65:"8.4 µA",.71:"85 µA"}[v],(-42,4))
x.set_yticks([1e-10,1e-8,1e-6,1e-4],["0.1 nA","10 nA","1 µA","100 µA"]); x.set_ylim(1e-11,2e-3); x.set_xlim(.4,.75); x.set_xlabel("Base voltage V$_{BE}$ (V)"); x.set_ylabel("Current, log scale"); p1=done(F,"l5t")
r=R["npn_output_curves"]; F,x=fig("o",h=2.4)
for sl,cc,v in zip(r.steps(),(V,G,O,B),(.5,1,1.5,2)):
    y=-r["I(VCE)"][sl]*1e6; x.plot(r.x[sl],y,color=cc,lw=2); x.text(5.05,y[-1],f"I$_B$ = {v:g} µA",color=cc,va="center")
    if v==1: i1,i4=[np.interp(q,r.x[sl],y) for q in(1,4)]; print(i1,i4)
x.set_xlim(0,5.9); x.set_ylim(0,340); x.axvspan(0,.2,color="#f3f3f3"); x.text(.25,318,"saturation: below about 0.2 V",color=GR); x.set_xlabel("Collector voltage V$_{CE}$ (V)"); x.set_ylabel("Collector current (µA)"); p2=done(F,"l5o")
m=R["npn_transfer_curve"].m; ro=3/(i4-i1)
S=[P("The bipolar transistor does the same job as the MOSFET with different physics. It gives far more transconductance for the same current, but it needs a small base current. Good analog design means knowing which one suits the job."),
P("After this lesson you can calculate I_{C}, g_{m}, r_{π} and r_{o} for a BJT and compare it with a MOSFET. You need lesson 4."),
P("1. The circuit",h2),Table([[img(TMP+"/l5a.png",W*.49),img(TMP+"/l5b.png",W*.49)]],colWidths=[W*.5]*2),P("On the left, a voltage drives the base. On the right, a fixed current drives it. The emitter is grounded in both."),
P("2. How it works",h2),P("In normal use the base-emitter junction is forward biased. The emitter then sends electrons into the base. The base is so thin that nearly all of them cross it and are collected. The number sent rises exponentially with V_{BE}:")]
S+=eq(r"$I_C=I_S\,e^{V_{BE}/V_T}\left(1+\dfrac{V_{CB}}{V_A}\right)\qquad V_T=\dfrac{kT}{q}=25.9\ \mathrm{mV\ at\ 27^\circ C}\qquad I_B=\dfrac{I_C}{\beta}$",11.8)
S+=[P("Ten times more current needs only V_{T} ln 10 = 60 mV more. That is why V_{BE} is always around 0.6 to 0.8 V, and why you never set a bias current by picking V_{BE} by hand."),
P("<b>Early effect.</b> A higher collector voltage widens the depletion region and thins the base, so I_{C} creeps up. V_{A} is the Early voltage. This is the BJT's version of λ in a MOSFET."),
P("<b>Small signals.</b> The slope of an exponential is proportional to its height, so g_{m} depends only on current and temperature, not on size:")]
S+=eq(r"$g_m=\dfrac{I_C}{V_T}\qquad\qquad r_\pi=\dfrac{\beta}{g_m}\qquad\qquad r_o\approx\dfrac{V_A}{I_C}\qquad\qquad \mathrm{maximum\ gain}\approx\dfrac{V_A}{V_T}$")
S+=[P("r_{π} is the resistance seen looking into the base."),
P("<b>A trap in the names.</b> BJT saturation means V_{CE} is below about 0.2 V, where the current collapses. It matches the MOSFET's <i>triode</i> region. The flat part of a BJT curve is called <b>forward active</b>."),
P("3. Worked example",h2),P("The model has I_{S} = 10^{−16} A, β = 150 and V_{A} = 80 V. Take V_{BE} = 0.65 V and V_{CE} = 2.5 V, so V_{CB} = 1.85 V.")]
S+=eq(r"$I_C=10^{-16}\times e^{650/25.87}\times\left(1+\dfrac{1.85}{80}\right)=8.4\ \mathrm{\mu A}\qquad g_m=\dfrac{8.4\ \mathrm{\mu A}}{25.87\ \mathrm{mV}}=0.32\ \mathrm{mS}$",11.5)
S+=[P("4. Simulate it",h2)]+files([("npn_transfer_curve","I_{C} and I_{B} against V_{BE}"),("npn_output_curves","I_{C} against V_{CE}"),("npn_operating_point","g_{m} and r_{π} in the log")])
S+=steps(["Run `npn_transfer_curve.asc` and click the collector of Q1. Right-click the vertical axis and choose Logarithmic. The curve becomes a straight line.","The log gives the current at 0.65 V and 0.71 V, and the slope `gm`. Divide `gm` by `ic1`: you should get 38.7 per volt.","Run `npn_output_curves.asc`. Four base currents give four almost flat lines.","Run `npn_operating_point.asc` and read `Gm`, `Rpi` and `Ro` in the log."])
S+=[shot(p1,head=SEE,cap="<b>Transfer curve on a log scale.</b> 60 mV more gives 10 times the current."),shot(p2,"<b>Output curves.</b> The slight upward slope is the Early effect.")]
S+=tab([["Quantity","By hand","Simulated"],["I_{C} at V_{BE} = 0.65 V","8.4 µA",f"{m['ic1']*1e6:.2f} µA"],["I_{C} at V_{BE} = 0.71 V","85 µA",f"{m['ic2']*1e6:.1f} µA"],["g_{m}/I_{C}","38.7 per volt",f"{m['gm']/m['ic1']:.1f} per volt"],["r_{o} with I_{B} = 1 µA","530 kΩ",f"{ro*1e3:.0f} kΩ"]],(.4,.3,.3))
S+=[P("<b>BJT against MOSFET.</b> The lesson 4 MOSFET at 251 µA has g_{m} = 1.0 mS, or 4 per volt. A BJT at the same current gives 9.7 mS, almost ten times more.")]
S+=tab([["","MOSFET","BJT"],["Control","Voltage, no DC gate current","Voltage, with base current I_{C}/β"],["g_{m} per ampere","2/V_{OV}, about 4 to 15 per volt","1/V_{T} = 38.7 per volt"],["Set by","Current and W/L","Current only"],["Maximum gain here","47","about 3000"],["Needs at least","V_{DS} = V_{OV}","V_{CE} = 0.2 V"]],(.26,.37,.37))
S+=[P("<b>If your result is different:</b> a current of many amperes means V_{BE} is too high. Each extra 0.1 V multiplies the current by about 50.")]
S+=ex(["How much must V_{BE} rise to double I_{C}?","Find g_{m} and r_{π} at I_{C} = 1 mA with β = 150.","What overdrive would a MOSFET need to match 38.7 per volt? Is the square law still valid there?","A BJT has V_{A} = 80 V. Estimate its maximum gain.","Two identical BJTs run at 10 µA and 100 µA. What is the difference between their V_{BE}? (You will use this in lessons 12 and 25.)","The source of a signal has 10 kΩ resistance and drives the base of a BJT at 1 mA. Roughly how much of the signal is lost?"])
S+=[P("Key points",h2),P("A BJT has an exponential law, so g_{m} = I_{C}/V_{T} whatever its size. It gives more gain per ampere than a MOSFET, but takes base current. Keep V_{CE} above about 0.2 V.")]
A=["V_{T} ln 2 = <b>17.9 mV</b>.","g_{m} = 1 mA/25.87 mV = <b>38.7 mS</b>, and r_{π} = 150/38.7 mS = <b>3.9 kΩ</b>.","2/V_{OV} = 38.7 gives V_{OV} = <b>52 mV</b>. The square law fails that close to threshold, where a real MOSFET becomes exponential too, but with a smaller g_{m}/I than a BJT.","V_{A}/V_{T} = 80/0.02587 = <b>about 3100</b>, ten times or more above a typical MOSFET.","V_{T} ln 10 = <b>59.6 mV</b>, whatever I_{S} is.","r_{π} = 3.9 kΩ forms a divider with 10 kΩ, so only 3.9/13.9 = 28% arrives. About <b>72% is lost</b>."]
if __name__=="__main__": build(5,SL,"BJT curves","Amplifiers. About 60 minutes.",S,A,[qs("all three schematics and their `.cir` copies ran and gave the same results. The plots and the table in section 5 come from those runs."),QS])
