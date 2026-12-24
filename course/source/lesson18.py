from tpl import *; from sch import Sch; import lt,numpy as np
from concurrent.futures import ThreadPoolExecutor as TP
SL="loop-gain-stability"; D2=outdir(18,SL)
def mk(title,closed,v,*d,show="test signal"):
    s=Sch(title); V=s.add("voltage","VIN",32,208,v,show=show); e=s.put("e","E1","P",(192,160),"1000",show="gain 1000"); r=s.put("res","R1","B",(320,144),"100k",rot="R90",show="100 kΩ"); c=s.put("cap","C1","A",(432,160),"1.592n",show="1.592 nF")
    f=s.put("e","E2","P",(528,160),"1",show="gain 1"); r2=s.put("res","R2","B",(656,144),"1k",rot="R90",show="1 kΩ"); c2=s.put("cap","C2","A",(784,160),"{C2}",show="C2")
    s.w(V["+"],(32,160),e["P"]); s.gnd(V["-"]); s.net((32,160),"in","up"); s.w(e["+"],r["B"]); s.w(r["A"],(432,144),c["A"]); s.w((432,144),(512,144),(512,160),f["P"]); s.gnd(e["-"]); s.gnd(c["B"]); s.w(f["N"],(528,224),f["-"]); s.gnd(f["-"]); s.w(f["+"],r2["B"]); s.w(r2["A"],(784,144),c2["A"]); s.gnd(c2["B"]); s.w((784,144),(864,144)); s.net((864,144),"out")
    if closed: s.w((848,144),(848,288),(160,288),(160,208),e["N"])
    else: s.w(e["N"],(176,208),(176,224)); s.gnd((176,224))
    s.d(".step param C2 list 15.92p 159.2p 1.592n",*d); return s
N=["loop_gain","closed_loop_step","closed_loop_ac"]
C=[mk("Loop gain of a two-pole amplifier",0,"AC 1",".ac dec 200 10 100Meg",".meas ac fu WHEN mag(V(out))=1 FALL=1",".meas ac ph FIND ph(V(out)) WHEN mag(V(out))=1 FALL=1"),mk("The same amplifier with feedback, step response",1,"PULSE(0 1 1u 1n 1n 40u 80u)",".tran 0 20u 0 5n",".meas tran vpk MAX V(out)",show="1 V step"),mk("The same amplifier with feedback, frequency response",1,"AC 1",".ac dec 200 10k 100Meg",".meas ac peak MAX mag(V(out))")]
for s,n in zip(C,N): s.save(f"{D2}/{n}")
C[0].fig(TMP+"/l18a.png",6.2,fs=8.5); C[1].fig(TMP+"/l18b.png",6.2,fs=8.5); R=lt.both(D2,N)
r=R[N[0]]; res=[]; F,ax=plt.subplots(2,1,figsize=(6.7,4.1),sharex=True); cs=(B,O,G); lb=("10 MHz","1 MHz","100 kHz")
for sl,c,l in zip(r.steps(),cs,lb):
    f=r.x[sl]; h=r["V(out)"][sl]; ph=np.degrees(np.unwrap(np.angle(h))); fu=np.exp(np.interp(0,-np.log(abs(h)),np.log(f))); pm=180+np.interp(fu,f,ph); res.append([fu,pm]); ax[0].semilogx(f,20*np.log10(abs(h)),color=c,lw=2,label=f"second pole at {l}"); ax[1].semilogx(f,ph,color=c,lw=2); ax[1].plot([fu]*2,[-180,pm-180],color=c,lw=1.3); ax[1].plot(fu,pm-180,"o",color=c,mec="w",ms=7)
ax[0].axhline(0,color=GR,lw=1); ax[0].set_ylim(-60,70); ax[0].legend(frameon=False,fontsize=8.5); ax[0].set_ylabel("Loop gain (dB)"); ax[1].axhline(-180,color=GR,lw=1,ls="--"); ax[1].set_ylim(-190,5); ax[1].set_yticks([0,-45,-90,-135,-180]); ax[1].set_ylabel("Phase (°)"); ax[1].set_xlim(100,1e8); ax[1].set_xticks([1e2,1e3,1e4,1e5,1e6,1e7,1e8],["100","1k","10k","100k","1M","10M","100M"]); ax[1].set_xlabel("Frequency (Hz)")
for x in ax: x.grid(color="#ececec"); x.tick_params(length=0)
p1=done(F,"l18p")
r=R[N[1]]; F,x=fig("s",h=2.6)
for q,sl,c in zip(res,r.steps(),cs): y=r["V(out)"][sl]; q.append(y.max()); x.plot(r.x[sl]*1e6,y,color=c,lw=2,label=f"{q[1]:.0f}° margin")
x.legend(frameon=False,ncol=3,loc="lower right"); x.set_xlim(0,20); x.set_ylim(0,1.75); x.set_xlabel("Time (µs)"); x.set_ylabel("V(out) (V)"); p2=done(F,"l18s")
r=R[N[2]]
for q,sl in zip(res,r.steps()): q.append(abs(r["V(out)"][sl]).max())
print(res)
f=D2+"/loop_gain.cir"
def pmof(g,c2="159.2p"):
    q=lt.alt(f,(".step param C2 list 15.92p 159.2p 1.592n",f".param C2={c2}"),("1000",str(g)),name="j%s"%g); h=q["V(out)"]; ph=np.degrees(np.unwrap(np.angle(h))); fu=np.exp(np.interp(0,-np.log(abs(h)),np.log(q.x))); return fu/1e3,180+np.interp(fu,q.x,ph)
with TP(2) as p: print("EX",list(p.map(pmof,(100,10000))))
S=[P("Feedback makes an amplifier accurate, but it can also make it ring or oscillate. The reason is delay. This lesson shows how to see the danger in a frequency plot before you close the loop. You need it to design any op amp."),
P("After this lesson you can find the phase margin of a loop, predict its overshoot, and say what to change. You need lessons 2 and 3."),
P("1. The circuit",h2),img(TMP+"/l18a.png",W*.92),P("<b>Loop open, for testing.</b> A gain of 1000 is followed by two RC delays. R1 and C1 give the first pole at 1 kHz. R2 and C2 give the second pole. E2 is a buffer that keeps the two apart. We try three values of C2."),
img(TMP+"/l18b.png",W*.92),P("<b>Loop closed.</b> The same amplifier with its output connected to the inverting input. It should copy the input."),
P("2. How it works",h2),P("In a feedback loop the signal goes around: through the amplifier with gain A, back through the feedback network with factor β. The product Aβ is the <b>loop gain</b>. The closed-loop gain is A/(1 + Aβ)."),
P("Negative feedback means that the returning signal opposes the input. But every pole delays the signal, and a delay at a given frequency is a phase shift. One pole shifts up to 90°, and two poles shift up to 180°. At 180° the opposing signal has turned into a supporting one. If the loop gain is still 1 or more there, the signal sustains itself: the circuit oscillates."),
P("<b>Phase margin</b> tells how far away that is. Find the frequency f_{u} where the loop gain falls to 1. The phase margin is what is left there until 180°:")]
S+=eq(r"$PM=180^\circ-\arctan\dfrac{f_u}{f_{p1}}-\arctan\dfrac{f_u}{f_{p2}}$")
S+=[P("The first pole always takes about 90° at f_{u}. So what matters is the second pole: it should lie well above f_{u}."),
P("<b>Link to lesson 2.</b> A loop with two poles behaves just like an RLC circuit. Its damping depends only on the ratio of the second pole to the gain-bandwidth product:")]
S+=eq(r"$\zeta=\dfrac{1}{2}\sqrt{\dfrac{f_{p2}}{GBW}}\qquad\qquad \mathrm{overshoot}=e^{-\pi\zeta/\sqrt{1-\zeta^2}}\qquad\qquad \zeta\approx\dfrac{PM}{100^\circ}\ \mathrm{(up\ to\ 60^\circ)}$",11.5)
S+=[P("3. Worked example",h2),P("The gain is 1000 and the first pole is at 1 kHz, so GBW = 1 MHz. Put the second pole at 1 MHz as well. At f_{u} the second pole already takes some gain, so f_{u} is not 1 MHz but 0.79 MHz:")]
S+=eq(r"$PM=180^\circ-90^\circ-\arctan(0.79)=52^\circ\qquad \zeta=\dfrac{1}{2}\sqrt{1}=0.5\qquad \mathrm{overshoot}=16\%$",11.8)
S+=[P("4. Simulate it",h2)]+files([(N[0],"Loop gain and phase"),(N[1],"Step response"),(N[2],"Closed-loop gain")])
S+=steps(["Run `loop_gain.asc` and plot `V(out)`. LTspice shows gain as a solid line and phase as a dotted line.","Find where the gain crosses 0 dB. Read the phase there and add 180°. That is the phase margin.","Run `closed_loop_step.asc` and compare the ringing with the phase margin.","Run `closed_loop_ac.asc`. A low phase margin shows up as a peak, as in lesson 2."])
S+=[shot(p1,head=SEE,cap="<b>Loop gain and phase.</b> The vertical lines show the phase margin at the frequency where the gain is 1."),shot(p2,"<b>The same three amplifiers with the loop closed.</b>")]
S+=tab([["Second pole","f_{u}","Phase margin by hand","Simulated","Overshoot by hand","Simulated"]]+[[l,f"{q[0]/1e6:.2f} MHz",h,f"{q[1]:.1f}°",o,f"{max(0,(q[2]-1)*100):.0f}%"] for l,h,o,q in zip(lb,("84°","52°","18°"),("none","16%","60%"),res)],(.16,.15,.22,.15,.19,.13))
S+=[P("Most designers aim for 60° or more, which gives less than 10% overshoot and settles fast. Under 45° is risky, because real transistors vary."),
P("<b>How to gain phase margin:</b> move the second pole up, or lower the first pole so that f_{u} falls. The second way is called <b>dominant-pole compensation</b>. It trades speed for stability, and in lesson 19 the Miller effect makes it cheap."),
P("<b>If your result is different:</b> phase readings can differ by 360°, or by 180° if the loop contains an inversion. Check the phase at low frequency first: for this circuit it must start at 0°.")]
S+=ex(["The second pole must give a phase margin of at least 60°. How many times above f_{u} must it be?","The amplifier with its second pole at 1 MHz is used for a gain of 10, so β = 0.1. What are the new f_{u} and the phase margin?","The gain rises from 1000 to 10 000 and both poles stay (1 kHz and 1 MHz). What is the phase margin now?","Which is harder to keep stable, a buffer with a gain of 1 or an amplifier with a gain of 100? Why?","A loop has three equal poles. At what phase of each pole does it reach 180°?","You see 30% overshoot on the oscilloscope. Estimate ζ and the phase margin."])
S+=[P("Key points",h2),P("Look at the loop gain where it falls to 1. The phase left until 180° is the phase margin. With 60° or more a loop settles cleanly, with 18° it rings for a long time. Keep the second pole well above f_{u}.")]
A=["arctan(f_{u}/f_{p2}) may be at most 30°, so f_{p2} must be at least <b>1.7 times f_{u}</b>. Designers usually take 2 to 3 times.","The loop gain is 10 times smaller, so f_{u} is about <b>100 kHz</b>. The second pole takes only 6° there, and the phase margin is <b>85°</b>.","GBW is 10 MHz and f_{u} is about √(10 MHz × 1 MHz) = 3.1 MHz. The margin falls to <b>18°</b>. More gain means less stability, unless the first pole moves down.","<b>The buffer.</b> It has β = 1, the largest loop gain and the highest f_{u}. An op amp that is stable as a buffer is called unity-gain stable.","At <b>60° each</b>. There every pole has reduced the gain by half, so the loop oscillates if its DC gain exceeds 8. The ring oscillator in lesson 29 uses this.","Solving the overshoot formula for 0.30 gives ζ = <b>0.36</b>, so the phase margin is <b>about 36 to 39°</b>."]
if __name__=="__main__": build(18,SL,"Loop gain and stability","Inside the op amp. About 60 minutes.",S,A,[qs("all three schematics and their `.cir` copies ran and gave the same results. The answers to exercises 2 and 3 were checked with extra runs."),QS])
