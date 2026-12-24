from tpl import *; from sch import Sch; import lt,numpy as np
D2=f"{T}/lesson-02-rlc-in-ltspice/circuits"; os.makedirs(D2,exist_ok=True)
def mk(title,*dirs):
    s=Sch(title); v=s.add("voltage","V1",96,176,"PULSE(0 1 1u 1n 1n 100u 200u) AC 1",show="1 V step")
    r=s.put("res","R1","B",(192,144),"{R}",rot="R90",show="200 Ω"); l=s.put("ind","L1","B",(336,144),"1m",rot="R90",show="1 mH")
    c=s.put("cap","C1","A",(480,208),"1n",show="1 nF")
    s.w(v["+"],(96,144),r["B"]); s.w(r["A"],l["B"]); s.w(l["A"],(480,144),c["A"]); s.w((480,144),(544,144)); s.w(v["-"],(96,304),(480,304),c["B"]); s.gnd((96,304))
    s.net((96,144),"in","up"); s.net((544,144),"out"); s.d(".param R=200",*dirs); return s
ac=mk("RLC low-pass, frequency response",".ac dec 400 10k 10Meg",".meas ac peak MAX mag(V(out))",".meas ac fpeak WHEN mag(V(out))=peak")
tr=mk("RLC low-pass, step response",".tran 0 60u 0 10n",".meas tran vpk MAX V(out)")
sw=mk("RLC low-pass, three resistor values",".tran 0 60u 0 10n",".step param R list 200 1k 2k",".meas tran vpk MAX V(out)")
sw.dirs.remove(".param R=200")
for s,n in((ac,"rlc_ac"),(tr,"rlc_step"),(sw,"rlc_three_r")): s.save(f"{D2}/{n}")
tr.fig(f"{TMP}/l2.png",5.2)
R={n:lt.run(f"{D2}/{n}.asc") for n in("rlc_ac","rlc_step","rlc_three_r")}; C={n:lt.run(f"{D2}/{n}.cir") for n in R}
for n in R: print(n,R[n].m,C[n].m)
a=R["rlc_ac"]; f=a.x; db=20*np.log10(abs(a["V(out)"])); k=db.argmax(); f3=np.interp(-3.01,-0*db+0 if 0 else 0,0) if 0 else f[np.where(db>-3.01)[0][-1]]; print("peak",db[k],f[k],"f3",f3)
F,x=fig("ac",h=2.7); x.semilogx(f,db,color=B,lw=2); x.set_ylim(-70,22); x.set_xlim(1e4,1e7); mark(x,f[k],db[k],f"Resonance: {f[k]/1e3:.0f} kHz, +{db[k]:.0f} dB"); x.set_xticks([1e4,1e5,1e6,1e7],["10k","100k","1M","10M"]); x.set_xlabel("Frequency (Hz)"); x.set_ylabel("Gain (dB)"); x.text(1.1e6,-22,"falls 40 dB per decade"); pac=done(F,"l2ac")
s=R["rlc_three_r"]; F,x=fig("st",h=2.9)
vp=[]
for sl,c,n in zip(s.steps(),(B,O,G),("200 Ω","1 kΩ","2 kΩ")): x.plot(s.x[sl]*1e6,s["V(out)"][sl],color=c,lw=2,label=n); vp.append(s["V(out)"][sl].max())
print("vp",vp); x.set_xlim(0,40); x.set_ylim(0,1.9); x.set_xlabel("Time (µs)"); x.set_ylabel("V(out) (V)"); x.legend(frameon=False,ncol=3,loc="upper right"); mark(x,4.15,vp[0],"1.73 V peak",(10,-2)); pst=done(F,"l2st")
S=[P("Lesson 1 had one energy store, a capacitor. Add an inductor and the circuit can ring, because energy swings back and forth between the two. You will meet the same ringing later, when an op amp has too little phase margin."),
P("After this lesson you can draw a circuit in LTspice, run time and frequency tests, sweep a component value, and let the program measure results for you. You need lesson 1."),
P("1. The circuit",h2),img(f"{TMP}/l2.png",W*.8),Spacer(1,6),P("The input drives R1, L1 and C1 in series. The output is the voltage across C1."),
P("2. How it works",h2),
P("<b>At low frequency</b> the inductor is nearly a short and the capacitor nearly open, so the output follows the input. <b>At high frequency</b> both parts act against the signal, so the gain falls twice as fast as in lesson 1: 40 dB per decade."),
P("<b>In between</b>, at the resonant frequency f_{0}, the inductor and capacitor impedances are equal in size and opposite in sign. They cancel, and only R1 limits the current:")]
S+=eq(r"$f_0=\dfrac{1}{2\pi\sqrt{LC}}\qquad\qquad Z_0=\sqrt{\dfrac{L}{C}}\qquad\qquad Q=\dfrac{Z_0}{R}$")
S+=[P("Z_{0} is the impedance of L or C at resonance. The quality factor Q is the gain at f_{0}. A large Q means a tall peak and long ringing."),
P("<b>In time</b>, the damping ratio ζ (zeta) says how fast the ringing dies. For a step input the first peak goes past the final value by a fraction called the overshoot:")]
S+=eq(r"$\zeta=\dfrac{1}{2Q}=\dfrac{R}{2Z_0}\qquad\qquad \mathrm{overshoot}=e^{-\pi\zeta/\sqrt{1-\zeta^2}}$")
S+=[P("With ζ below 1 the output rings. At ζ = 1 it is critically damped: as fast as possible with no overshoot."),
P("3. Worked example",h2),P("Take R = 200 Ω, L = 1 mH and C = 1 nF:")]
S+=eq(r"$f_0=\dfrac{1}{2\pi\sqrt{10^{-3}\times10^{-9}}}=159.2\ \mathrm{kHz}\qquad Z_0=\sqrt{\dfrac{10^{-3}}{10^{-9}}}=1\ \mathrm{k\Omega}\qquad Q=\dfrac{1000}{200}=5$")
S+=[P("So the gain at resonance is 5, or +14 dB. The damping ratio is 0.1, the overshoot is e^{−0.316} = 0.73, and a 1 V step should peak at 1.73 V."),
P("4. Simulate it",h2),P("A. Draw it yourself, once",h3)]
S+=steps(["In LTspice, start a new schematic. Press `R` for a resistor, `L` for an inductor, `C` for a capacitor, and `G` for ground. Press `P` and choose `voltage` for the source. Ctrl+R turns a part before you place it.",
"Press `W` and draw the wires. Press `N` to name the output wire `out`.",
"Right-click each part to set its value. Right-click the source, choose Advanced, and enter a pulse: 0 V, 1 V, delay 1u, rise 1n, fall 1n, on time 100u, period 200u. Set the AC amplitude to 1.",
"Press `.` (full stop), type `.tran 0 60u 0 10n` and place the text on the sheet. Run, then click the `out` wire."])
S+=[P("LTspice changed some shortcuts between versions. If a key does something else, use the Edit menu. You can also open the ready-made files below.",sm),
P("B. Use the files",h3)]
S+=tab([["Test","LTspice","QSPICE","What it shows"],["Step","`rlc_step.asc`","`rlc_step.qsch`","Ringing"],["Frequency","`rlc_ac.asc`","`rlc_ac.qsch`","Resonance peak"],["Three resistors","`rlc_three_r.asc`","`rlc_three_r.qsch`","Effect of damping"]],(.2,.27,.27,.26))
S+=steps(["Run `rlc_step.asc` and plot `V(out)`. Read the first peak with a cursor.",
"Run `rlc_ac.asc`. Find the height and frequency of the peak.",
"Run `rlc_three_r.asc`. The line `.step param R list 200 1k 2k` repeats the run for three values, because R1 has the value `{R}`.",
"Open the log from the View menu. The `.meas` lines on the sheet have written the peak values there, so you do not need cursors."])
S+=[P("The commands you will use all course",h3)]
S+=tab([["Command","Meaning"],["`.op`","Find the steady DC voltages and currents"],["`.tran 0 60u 0 10n`","Simulate 60 µs in steps no longer than 10 ns"],["`.ac dec 400 10k 10Meg`","Sweep frequency, 400 points per decade"],["`.dc V1 0 5 0.01`","Sweep a source and plot against its value"],["`.step param R list 200 1k`","Repeat the run for each value"],["`.meas tran vpk MAX V(out)`","Measure a result and write it in the log"]],(.45,.55))
S+=[P("5. What you should see",h2),shot(pac,"<b>Frequency response.</b> The gain rises to a peak at resonance, then falls steeply."),
shot(pst,"<b>Step response</b> for three values of R1. With 2 kΩ there is no overshoot at all.")]
S+=tab([["Quantity","Formula","Simulated"],["Peak gain","5.00 (14.0 dB)",f"{10**(db[k]/20):.2f} ({db[k]:.1f} dB)"],["Peak frequency","159.2 kHz",f"{f[k]/1e3:.1f} kHz"],["Step peak, 200 Ω","1.73 V",f"{vp[0]:.2f} V"],["Step peak, 1 kΩ","1.16 V",f"{vp[1]:.2f} V"],["Step peak, 2 kΩ","1.00 V",f"{vp[2]:.2f} V"]],(.4,.3,.3))
S+=[P("The simulated peak is slightly taller and lower in frequency than the formula. With Q = 5 the true maximum sits just below f_{0}. The difference disappears as Q grows."),
P("<b>If your result is different:</b> no ringing usually means the time step is too long or `1m` was typed as `1`. A flat AC plot means the source has no `AC 1`. Remember that `M` means milli in SPICE. Mega is `Meg`."),
KeepTogether([P("6. Exercises",h2),P("Calculate first, then check in LTspice. Answers are on the last page.")]+steps(["What R1 gives critical damping?","Change C1 to 100 pF and keep the rest. Find f_{0}, Z_{0} and Q.","You may allow 5% overshoot. What damping ratio and what R1 do you need?","With R1 = 200 Ω, how long does one ringing cycle last?","A 5 V chip supply has 10 nH of package inductance and 1 nF on the chip. At what frequency does it ring?","Add a `.meas` line that finds when the output first reaches 0.5 V."])),
P("Key points",h2),P("Two energy stores can exchange energy, so the circuit can ring. f_{0} = 1/(2π√(LC)) sets how fast, and Q = Z_{0}/R sets how much. In LTspice, `.step` compares values and `.meas` reads results for you.")]
A=["ζ = 1 needs R = 2Z_{0} = <b>2 kΩ</b>.","f_{0} = 1/(2π√(10^{−3} × 10^{−10})) = <b>503 kHz</b>. Z_{0} = √(10^{−3}/10^{−10}) = <b>3.16 kΩ</b>. Q = 3160/200 = <b>15.8</b>.","ln(0.05) = −3.00. Solving 3.00 = πζ/√(1 − ζ^{2}) gives ζ = <b>0.69</b>, so R = 2 × 0.69 × 1 kΩ = <b>1.38 kΩ</b>.","About 1/f_{0} = <b>6.3 µs</b>. The damping makes it longer by only 0.5%.","f_{0} = 1/(2π√(10 nH × 1 nF)) = <b>50 MHz</b>. This is one reason chips have capacitors on the supply, and why some resistance there helps.","`.meas tran t50 WHEN V(out)=0.5 RISE=1`. The answer includes the 1 µs delay before the step: about <b>2.09 µs</b>."]
t=R["rlc_step"]; j=np.where(t["V(out)"]>.5)[0][0]; print("t50",np.interp(.5,t["V(out)"][j-1:j+1],t.x[j-1:j+1]))
import subprocess
if __name__=="__main__": build(2,"rlc-in-ltspice","RLC circuit in LTspice","Warm-up. About 60 minutes.",S,A,[qs("all three schematics and their `.cir` copies ran and gave the same results. The table and plots in section 5 come from those runs."),QS])
