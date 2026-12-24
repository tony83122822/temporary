from tpl import *; from sch import Sch; from models import *; import lt,numpy as np
SL="common-source-amplifier"; D2=outdir(6,SL)
def mk(title,vg,*d,load=1):
    s=Sch(title); m=s.add("nmos","M1",256,176,"N1 W=10u L=1u",show="10/1"); g=s.add("voltage","VG",96,240,vg,show="0.7 V bias\nplus signal"); r=s.put("res","RD","B",(304,144),"20k",show="20 kΩ"); v=s.add("voltage","VDD",480,96,"1.8",show="1.8 V")
    s.w(g["+"],m["G"]); s.gnd(g["-"]); s.gnd(m["S"]); s.w(r["B"],m["D"]); s.w((304,160),(400,160)); s.net((400,160),"out"); s.w(r["A"],(304,48),(480,48),v["+"]); s.gnd(v["-"]); s.net((96,256),"in","up"); s.net((400,48),"vdd","up"); s.d(*d,N1); return s
a=mk("Common-source amplifier, small signal","0.7 AC 1",".ac dec 20 1 1Meg",".meas ac gain FIND mag(V(out)) AT=1k")
b_=mk("Common-source amplifier, DC transfer curve","0.7",".dc VG 0 1.8 0.001",".meas dc vout FIND V(out) AT=0.7",".meas dc slope DERIV V(out) AT=0.7")
c=mk("Common-source amplifier, sine input","SINE(0.7 {A} 10k)",".tran 0 200u 0 0.1u",".step param A list 10m 100m")
q=mk("Common-source amplifier, operating point","0.7",".op",".options logopinfo")
N=["cs_gain","cs_dc_transfer","cs_sine","cs_operating_point"]
for s,n in zip((a,b_,c,q),N): s.save(f"{D2}/{n}")
a.fig(TMP+"/l6.png",4.8); R=lt.both(D2,N); Q=lt.op(R[N[3]])["M1"]; print(Q)
g=10**(R[N[0]].m["gain"][0]/20); vo=R[N[1]].m["vout"]; print(g,vo)
r=R[N[1]]; F,x=fig("a",h=2.8); y=r["V(out)"]; x.axvspan(0,.5,color="#f3f3f3"); k=np.where(y<r.x-.5)[0][0]; x.axvspan(r.x[k],1.8,color="#f3f3f3"); print("triode at",r.x[k],y[k]); x.plot(r.x,y,color=B,lw=2); mark(x,.7,vo,"bias point: 1.05 V, slope −7.0",(12,6)); x.text(.25,1.62,"off",ha="center",color=GR); x.text(1.35,.5,"triode: gain collapses",ha="center",color=GR); x.text((.5+r.x[k])/2,.12,"saturation",ha="center",color=GR); x.set_xlabel("Input V$_{GS}$ (V)"); x.set_ylabel("Output (V)"); x.set_xlim(0,1.8); x.set_ylim(0,1.9); p1=done(F,"l6d")
r=R[N[2]]; F,ax=plt.subplots(1,2,figsize=(6.7,2.4),sharey=True); pk=[]
for x,sl,t,cc in zip(ax,r.steps(),("10 mV peak input","100 mV peak input"),(B,O)):
    x.plot(r.x[sl]*1e6,r["V(out)"][sl],color=cc,lw=2); x.set_title(t,fontsize=9.5,loc="left"); x.grid(color="#ececec"); x.tick_params(length=0); x.set_xlabel("Time (µs)"); x.axhline(vo,color=GR,lw=1,ls="--"); pk.append((r["V(out)"][sl].min(),r["V(out)"][sl].max()))
ax[0].set_ylabel("Output (V)"); ax[0].set_ylim(0,1.9); p2=done(F,"l6s"); print(pk)
def at(vg): d=R[N[1]]; return np.interp(vg,d.x,d["V(out)"])
print("ex",at(.75),(at(.7505)-at(.7495))/.001,at(.7995)-at(.8005))
db=lambda r,k="gain":10**(r.m[k][0]/20)
f=D2+"/cs_gain.cir"
print("EX",db(lt.alt(f,(" 20k"," 10k"))),db(lt.alt(f,(".ac","CL out x 1\nRL x 0 20k\n.ac"))),lt.op(lt.alt(D2+"/cs_operating_point.cir",("0.7","0.9"))))
S=[P("This is the basic voltage amplifier made from one MOSFET. The gain stages inside an op amp are this circuit with better loads."),
P("After this lesson you can choose a bias point, predict gain by hand, and see how large a signal the stage can handle. You need lesson 4."),
P("1. The circuit",h2),img(TMP+"/l6.png",W*.7),P("The signal is added to a steady 0.7 V on the gate. The transistor turns gate voltage into drain current, and RD turns that current back into a voltage."),
P("2. How it works",h2),P("When the gate rises, the drain current rises, RD drops more voltage, and the output <b>falls</b>. So the stage inverts. Design it in two separate steps."),
P("<b>Step 1, the bias point.</b> Set all signals to zero and find the DC current and output voltage. The transistor must be in saturation, V_{DS} above V_{OV}, with room for the output to move both ways."),
P("<b>Step 2, the small signal.</b> Replace the transistor by its slopes. A small input v_{in} produces a drain current g_{m}v_{in}. That current flows in RD and r_{o} in parallel, because the supply does not move and so counts as ground for signals:")]
S+=eq(r"$A_v=\dfrac{v_{out}}{v_{in}}=-g_m\,(R_D\,\|\,r_o)$")
S+=[P("<b>Where can more gain come from?</b> If r_{o} is large, put g_{m} = 2I_{D}/V_{OV} into the formula:")]
S+=eq(r"$|A_v|\approx\dfrac{2I_DR_D}{V_{OV}}=\dfrac{2\times(\mathrm{DC\ voltage\ across\ }R_D)}{V_{OV}}$")
S+=[P("The supply limits the voltage across RD, so a resistor load cannot give a large gain on 1.8 V. That is why op amps use current mirrors as loads. A mirror behaves like a very large resistor without needing a large voltage."),
P("3. Worked example",h2),P("Take W/L = 10, V_{GS} = 0.7 V, RD = 20 kΩ and a 1.8 V supply. The overdrive is 0.2 V."),
P("First ignore λ: I_{D} = 85 µA × 10 × 0.2^{2} = 34 µA, which puts the output near 1.12 V. Now include λ with V_{DS} about 1.05 V:")]
S+=eq(r"$I_D=34\ \mathrm{\mu A}\times1.105=37.6\ \mathrm{\mu A}\qquad V_{out}=1.8-37.6\ \mathrm{\mu A}\times20\ \mathrm{k\Omega}=1.05\ \mathrm{V}$",11.8)
S+=[P("The output is far above V_{OV}, so the transistor is saturated. Then g_{m} = 2 × 37.6 µA/0.2 V = 0.376 mS and r_{o} = 1/3.4 µS = 294 kΩ:")]
S+=eq(r"$A_v=-0.376\ \mathrm{mS}\times(20\ \mathrm{k\Omega}\,\|\,294\ \mathrm{k\Omega})=-0.376\ \mathrm{mS}\times18.7\ \mathrm{k\Omega}=-7.0$",11.8)
S+=[P("4. Simulate it",h2)]+files([("cs_operating_point","Bias point, g_{m} and g_{ds}"),("cs_dc_transfer","Output for every input voltage"),("cs_gain","Small-signal gain with `.ac`"),("cs_sine","10 mV and 100 mV sine inputs")])
S+=steps(["Run `cs_operating_point.asc`. In the log, check that `Vds` is larger than `Vdsat`. Always do this first.","Run `cs_dc_transfer.asc` and plot `V(out)`. The slope at 0.7 V is the gain.","Run `cs_gain.asc`. The source has `AC 1`, so the output amplitude is the gain itself. LTspice plots it in dB.","Run `cs_sine.asc` and compare the two outputs. Look at the top and bottom of the larger one."])
S+=[P("An `.ac` run uses the slopes at the bias point. It never shows clipping, even with `AC 1`, so check large signals with `.tran`."),
shot(p1,head=SEE,cap="<b>DC transfer curve.</b> The gain is the slope of the steep part."),shot(p2,"<b>Small and large signals.</b> The dashed line is the bias level.")]
S+=tab([["Quantity","By hand","Simulated"],["I_{D}","37.6 µA",f"{Q['Id']*1e6:.1f} µA"],["Output bias","1.05 V",f"{vo:.2f} V"],["Gain","−7.0",f"−{g:.2f}"]],(.4,.3,.3))
S+=[P(f"With a 100 mV input the output goes up by {pk[1][1]-vo:.2f} V but down by {vo-pk[1][0]:.2f} V. The square law bends the wave. This is distortion, and the stage has it long before it clips."),
P("<b>If your result is different:</b> a gain below 1 usually means the transistor is off or in triode. Check `Vds` against `Vdsat` in the log.")]
S+=ex(["Change RD to 10 kΩ. Find the new gain.","Raise the gate bias to 0.9 V with RD = 20 kΩ. What goes wrong?","A 20 kΩ load is connected to the output through a large capacitor. What is the gain now?","Replace RD by an ideal current source of 37.6 µA. What is the gain?","The voltage across RD is 0.75 V and V_{OV} is 0.2 V. What does the quick formula give, and why is it a little high?","Build the same stage with a PMOS. Where does its source go, and what W/L gives the same g_{m} at the same current? K_{P} is 60 µA/V^{2}."])
S+=[P("Key points",h2),P("Bias first, then small signal. The gain is −g_{m}(R_{D} || r_{o}). With a resistor load it is limited to about twice the DC voltage across R_{D} divided by V_{OV}.")]
A=["The output rises to 1.41 V and I_{D} becomes 38.8 µA, so g_{m} = 0.388 mS. The gain is 0.388 mS × 9.67 kΩ = <b>3.75</b>.","The square law asks for 136 µA, which would drop 2.7 V across RD. The supply is only 1.8 V, so the output falls to 0.15 V and the transistor goes into <b>triode</b>. The gain collapses.","0.376 mS × (18.7 kΩ || 20 kΩ) = <b>3.6</b>. A load resistor steals gain, which is why lesson 9 adds a follower.","Only r_{o} is left: 0.376 mS × 294 kΩ = <b>about 110</b>.","2 × 0.75/0.2 = <b>7.5</b>. It ignores r_{o}, which takes 6% of the signal current.","The source goes to the <b>1.8 V supply</b> and RD goes to ground. g_{m} = √(2K_{P}(W/L)I_{D}), so W/L must be 170/60 times larger: <b>about 28</b>."]
if __name__=="__main__": build(6,SL,"Common-source amplifier (MOSFET)","Amplifiers. About 60 minutes.",S,A,[qs("all four schematics and their `.cir` copies ran and gave the same results. The answers to exercises 1 to 3 were checked with extra runs."),QS])
