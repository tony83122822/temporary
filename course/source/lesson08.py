from tpl import *; from sch import Sch; from models import *; import lt,numpy as np
from concurrent.futures import ThreadPoolExecutor as TP
SL="miller-effect"; D2=outdir(8,SL)
def mk(title,mil,*d):
    s=Sch(title); m=s.add("nmos","M1",320,176,"N1 W=10u L=1u",show="10/1"); g=s.add("voltage","VG",48,272,"0.7 AC 1",show="0.7 V bias\nplus signal"); rs=s.put("res","RS","B",(96,256),"10k",rot="R90",show="10 kΩ")
    r=s.put("res","RD","B",(368,128),"20k",show="20 kΩ"); v=s.add("voltage","VDD",624,96,"1.8",show="1.8 V"); cl=s.put("cap","CL","A",(496,176),"100f",show="100 fF")
    s.w(g["+"],(48,256),rs["B"]); s.w(rs["A"],m["G"]); s.gnd(g["-"]); s.gnd(m["S"]); s.w(r["B"],m["D"]); s.w((368,160),(496,160),cl["A"]); s.w((496,160),(544,160)); s.gnd(cl["B"]); s.net((544,160),"out")
    s.w(r["A"],(368,32),(624,32),v["+"]); s.gnd(v["-"]); s.net((48,256),"in","up"); s.net((208,256),"g","down" if mil else "up"); s.net((496,32),"vdd","up")
    if mil: c=s.put("cap","CM","B",(240,160),"100f",rot="R90",show="100 fF"); s.w((208,256),(208,160),c["B"]); s.w(c["A"],(368,160))
    else: c=s.put("cap","CM","A",(208,288),"100f",show="100 fF"); s.w((208,256),c["A"]); s.gnd(c["B"])
    s.d(*d,N1); return s
AC=(".ac dec 100 10k 10G",".meas ac a0 FIND mag(V(out)) AT=10k",".meas ac f3db WHEN mag(V(out))=a0/sqrt(2) FALL=1")
N=["cs_miller","cs_no_miller"]; C=[mk("Common-source stage, 100 fF from gate to drain",1,*AC),mk("Common-source stage, 100 fF from gate to ground",0,*AC)]
for s,n in zip(C,N): s.save(f"{D2}/{n}")
C[0].fig(TMP+"/l8.png",5.6); R=lt.both(D2,N); f=[R[n].m["f3db"]/1e6 for n in N]; print(f)
F,x=fig("a",h=2.9)
for n,c in zip(N,(O,B)): r=R[n]; y=20*np.log10(abs(r["V(out)"])); x.semilogx(r.x,y,color=c,lw=2)
for v,c,n in zip(f,(O,B),N): mark(x,v*1e6,20*np.log10(7.034)-3,f"{v:.1f} MHz",(-52,-10) if c==O else (8,3),c)
x.text(3.4e7,-11,"gate to drain",color=O,ha="right"); x.text(4.3e8,2,"gate to ground",color=B); x.set_ylim(-45,22); x.set_xlim(1e5,1e10); x.set_xticks([1e5,1e6,1e7,1e8,1e9,1e10],["100k","1M","10M","100M","1G","10G"]); x.set_xlabel("Frequency (Hz)"); x.set_ylabel("Gain (dB)"); p1=done(F,"l8a")
c=f"{D2}/{N[0]}.cir"
with TP(4) as p: print("EX",[j.result().m["f3db"]/1e6 for j in [p.submit(lt.alt,c,(a,z),name=f"b{i}") for i,(a,z) in enumerate([(" 10k\n"," 1\n"),(" 10k\n"," 20k\n"),("RD vdd out 20k","RD vdd out 10k")])]])
S=[P("Every amplifier gets slower as its gain goes up. The main reason is one tiny capacitor between input and output, which looks much larger than it is. This is the Miller effect. Later you will use it on purpose to make an op amp stable."),
P("After this lesson you can estimate the bandwidth of a stage by hand and say which capacitor limits it. You need lesson 6."),
P("1. The circuit",h2),img(TMP+"/l8.png",W*.78),P("The lesson 6 amplifier with three additions. RS is the resistance of whatever drives it. CL is the load. CM is 100 fF from gate to drain, either wiring or the transistor's own overlap. A femtofarad (fF) is 10^{−15} F."),
P("2. How it works",h2),P("Raise the gate by 1 mV. The drain falls by about 7 mV, since the gain is −7. CM therefore sees a change of 8 mV and not 1 mV, so the driver must supply 8 times the charge. Seen from the gate, CM looks like a capacitor to ground of size:")]
S+=eq(r"$C_{in}=C_M\,(1+|A_v|)$")
S+=[P("The driver charges this through RS, and that RC filter sets the bandwidth. The larger the gain, the larger the effect."),
P("<b>A quick way to estimate bandwidth.</b> Take each capacitor alone. Find the resistance it sees and multiply, which gives a time constant. Add them up. The sum gives a slightly low estimate of the −3 dB frequency:")]
S+=eq(r"$f_{-3\mathrm{dB}}\approx\dfrac{1}{2\pi\,(\tau_1+\tau_2+\tau_3)}$")
S+=tab([["Capacitor","Resistance it sees"],["Gate to ground","R_{S}"],["Gate to drain","R_{S}(1 + g_{m}R_{L}) + R_{L}, with R_{L} = R_{D} || r_{o}"],["Drain to ground","R_{L}"]],(.3,.7))
S+=[P("The largest term tells you what to fix first."),
P("3. Worked example",h2),P("From lesson 6: g_{m}R_{L} = 7.0 and R_{L} = 18.7 kΩ. The transistor itself adds about 61 fF from gate to ground and 3 fF from gate to drain.")]
S+=tab([["Capacitor","Value × resistance","Time constant"],["Gate to ground","61 fF × 10 kΩ","0.6 ns"],["Gate to drain","103 fF × 99 kΩ","10.2 ns"],["Drain to ground","100 fF × 18.7 kΩ","1.9 ns"]],(.3,.4,.3))
S+=[P("The sum is 12.7 ns, so the bandwidth is about 1/(2π × 12.7 ns) = <b>12.5 MHz</b>. The gate-to-drain capacitor makes up 80% of it."),
P("Now move CM so that it goes from gate to ground. The terms become 1.6 ns, 0.3 ns and 1.9 ns. The estimate rises to 42 MHz, with the same capacitor in a different place."),
P("4. Simulate it",h2)]+files([("cs_miller","CM from gate to drain"),("cs_no_miller","CM from gate to ground")])
S+=steps(["Run `cs_miller.asc` and plot `V(out)`. The log gives the low-frequency gain `a0` and the bandwidth `f3db`.","Run `cs_no_miller.asc`. The gain is the same but the bandwidth is not.","In `cs_miller.asc`, plot `V(g)` as well. The gate signal already falls at 13 MHz, so the loss happens at the input."])
S+=[shot(p1,head=SEE,cap="<b>Same amplifier, same capacitor.</b> Only the place of CM differs.")]
S+=tab([["Bandwidth","By hand","Simulated"],["CM from gate to drain","12.5 MHz",f"{f[0]:.1f} MHz"],["CM from gate to ground","42 MHz",f"{f[1]:.1f} MHz"]],(.4,.3,.3))
S+=[P("The estimate is close when one time constant dominates. When two are similar, as in the second case, it is too low. It is a safe side to err on."),
P("At very high frequency the orange curve is above the blue one. There CM passes the input straight to the output, without inversion. This path creates a <b>right-half-plane zero</b> at g_{m}/(2πC_{M}). In lesson 19 it will spoil an op amp's stability until we remove it."),
P("<b>If your result is different:</b> check that you typed `f` for femto. `100p` instead of `100f` makes the stage 1000 times slower.")]
S+=ex(["Set RS to almost zero. What limits the bandwidth now, and what is it?","Double RS to 20 kΩ. Estimate the bandwidth.","Halve RD to 10 kΩ, which gives a gain of 3.75. Is the bandwidth doubled?","A common-emitter stage has a gain of 92 and 0.3 pF from base to collector. What input capacitance does this create?","At what frequency is the right-half-plane zero here, with 103 fF?","You need high gain and also a small Miller effect. What would the drain of M1 have to do? (Lesson 10 answers this.)"])
S+=[P("Key points",h2),P("A capacitor across an inverting gain looks 1 + |A| times larger from the input. Add up the time constants to estimate bandwidth, and fix the largest one first.")]
A=["Only the output matters now: (103 + 100) fF × 18.7 kΩ = 3.8 ns, which gives <b>42 MHz</b>. LTspice gives 42.1 MHz.","1.2 + 18.5 + 1.9 = 21.6 ns, which gives <b>7.4 MHz</b>. LTspice gives 7.5 MHz.","R_{L} = 9.67 kΩ. The terms are 0.6, 5.9 and 1.0 ns, which gives 21 MHz. LTspice gives 22 MHz. So it is <b>less than double</b>, because the 1 in 1 + |A| and the other terms do not shrink as much.","0.3 pF × 93 = <b>28 pF</b>.","0.376 mS/(2π × 103 fF) = <b>581 MHz</b>.","Its voltage would have to <b>stay almost still</b> while its current still changes. A cascode transistor on top does exactly that."]
if __name__=="__main__": build(8,SL,"Frequency response and the Miller effect","Amplifiers. About 60 minutes.",S,A,[qs("both schematics and their `.cir` copies ran and gave the same results. The answers to exercises 1 to 3 were checked with extra runs."),QS])
