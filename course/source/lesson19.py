from tpl import *; from ota import ota; import lt,numpy as np
from concurrent.futures import ThreadPoolExecutor as TP
SL="two-stage-op-amp"; D2=outdir(19,SL); NS=".nodeset V(o1)=1.1 V(out)=1.0 V(t)=0.31 V(x)=1.1"
K=dict(tail="m",stage2=True,vn=None)
AC=(NS,".ac dec 50 1 1G",".meas ac a0 FIND mag(V(out)) AT=10",".meas ac fu WHEN mag(V(out))=1 FALL=1",".meas ac ph FIND ph(V(out)) WHEN mag(V(out))=1 FALL=1")
N=["opamp_op","opamp_gain","opamp_gain_rz","opamp_buffer_step"]
C=[ota("Two-stage CMOS op amp, operating point",NS,".op",".options logopinfo",vp="1.0",fb="servo",**K),ota("Two-stage CMOS op amp, open-loop gain",*AC,fb="servo",**K),ota("Two-stage CMOS op amp, with and without RZ",NS,".step param RZ list 1 1.5k",".ac dec 50 1 1G",fb="servo",rz="{RZ}",**K),ota("Two-stage CMOS op amp as a buffer",NS,".step param RZ list 1 1.5k",".tran 0 300n 0 0.1n",vp="PULSE(0.95 1.05 50n 0.1n 0.1n 200n 1u)",showp="0.1 V step",fb="r",rz="{RZ}",**K)]
for s,n in zip(C,N): s.save(f"{D2}/{n}")
C[1].fig(TMP+"/l19a.png",7,fs=8.5)
if __name__!="__main__": raise SystemExit
R=lt.both(D2,N); Q=lt.op(R[N[0]]); print({k:(v["Id"],v["Vds"],v["Vdsat"],v["Gm"],v["Gds"],v["Cgs"],v["Cgd"]) for k,v in Q.items()}); print({k:float(R[N[0]][f"V({k})"][0]) for k in("o1","out","t","x")})
def pm(f,h): ph=np.degrees(np.unwrap(np.angle(h))); ph-=round(ph[0]/360)*360; fu=np.exp(np.interp(0,-np.log(abs(h)),np.log(f))); return fu,180+np.interp(fu,f,ph),abs(h[0]),ph
r=R[N[1]]; fu,p_,a0,ph=pm(r.x,r["V(out)"]); print(fu,p_,a0,20*np.log10(a0)); r2=R[N[2]]; PM=[pm(r2.x[s],r2["V(out)"][s])[:2] for s in r2.steps()]; print(PM)
F,ax=plt.subplots(2,1,figsize=(6.7,3.7),sharex=True); ax[0].semilogx(r.x,20*np.log10(abs(r["V(out)"])),color=B,lw=2); ax[1].semilogx(r.x,ph,color=B,lw=2); ax[0].axhline(0,color=GR,lw=1); ax[1].axhline(-180,color=GR,ls="--",lw=1); mark(ax[0],fu,0,f"{fu/1e6:.1f} MHz",(8,5)); ax[1].plot([fu]*2,[-180,p_-180],color=B,lw=1.3); mark(ax[1],fu,p_-180,f"{p_:.0f}° margin",(-72,-4)); ax[0].set_ylim(-30,85); ax[1].set_ylim(-190,5); ax[1].set_yticks([0,-90,-180]); ax[0].set_ylabel("Gain (dB)"); ax[1].set_ylabel("Phase (°)"); ax[1].set_xlim(10,1e9); ax[1].set_xticks([10,1e3,1e5,1e7,1e9],["10","1k","100k","10M","1G"]); ax[1].set_xlabel("Frequency (Hz)")
for x in ax: x.grid(color="#ececec"); x.tick_params(length=0)
p1=done(F,"l19p"); r=R[N[3]]; F,x=fig("s",h=2.4); ov=[]
for s,c,l in zip(r.steps(),(O,B),("without RZ","with RZ")): y=r["V(out)"][s]; t=r.x[s]; ov.append((y[t<240e-9].max()-1.05)/.1); x.plot(t*1e9,y,color=c,lw=2,label=l)
x.legend(frameon=False); x.set_xlim(30,200); x.set_xlabel("Time (ns)"); x.set_ylabel("V(out) (V)"); p2=done(F,"l19s"); print("ov",ov)
f=D2+"/opamp_gain.cir"
def xx(a): r=lt.alt(f,*a[1],name=a[0]); q=pm(r.x,r["V(out)"]); return a[0],q[0]/1e6,q[1],20*np.log10(q[2])
with TP(3) as p: print("EX",list(p.map(xx,[("k1",[("@CC","CC * 1p")]),("k2",[("@CL","CL * 4p")]),("k3",[("@CC","CC * 4p"),("@CL","CL * 4p")])])))
S=[P("This is the lesson where all the parts come together. You take the five-transistor amplifier from lesson 17, add a common-source stage, and get a complete op amp. Real chips use this circuit every day."),
P("After this lesson you can explain what each of the eight transistors does, calculate gain, bandwidth and phase margin by hand, and choose the compensation capacitor. You need lessons 8, 17 and 18."),
P("1. The circuit",h2),img(TMP+"/l19a.png",W),
P("<b>First stage:</b> the pair M1 and M2, the mirror M3 and M4, and the tail M5. <b>Second stage:</b> M6 amplifies, and M7 is its current source load. <b>Bias:</b> IB and MB set the gate voltage for M5 and M7. <b>Compensation:</b> CC and RZ."),
P("LFB and CFB are only for the test. At DC the inductor connects the output to `inn` and sets the operating point. For signals it is an open circuit, so you see the full gain."),
P("2. How it works",h2),
P("<b>The signal path.</b> When `inp` rises, M2 draws more current and pulls `o1` down. M6 is a PMOS, so it turns on harder and pulls `out` up. The second stage inverts, so the + and − inputs are swapped compared with lesson 17."),
P("<b>Gain.</b> Two stages multiply:")]
S+=eq(r"$A_0=\dfrac{g_{m1}}{g_{ds2}+g_{ds4}}\times\dfrac{g_{m6}}{g_{ds6}+g_{ds7}}$")
S+=[P("<b>Stability.</b> Each stage has a high-resistance output with a capacitor, so there are two slow poles. Lesson 18 showed that this rings. CC solves it with the Miller effect: the second stage makes CC look about 50 times larger at `o1`, so the first pole moves far down. At the same time CC links the gate and drain of M6 at high frequency, which moves the second pole up. The two poles split apart.")]
S+=eq(r"$f_u\approx\dfrac{g_{m1}}{2\pi C_C}\qquad f_{p2}\approx\dfrac{1}{2\pi}\cdot\dfrac{g_{m6}\,C_C}{C_1C_L+C_C(C_1+C_L)}\qquad (C_1=\mathrm{gate\ capacitance\ of\ M6})$",11.5)
S+=[P("<b>Why RZ?</b> CC also lets a little signal run forward, straight past M6. It arrives with the wrong sign and costs phase. RZ in series with CC stops this. With RZ = 1/g_{m6} the effect disappears, and a slightly larger RZ even wins back some phase."),
P("<b>Matching the stages.</b> With balanced inputs M6 must carry just the current that M7 draws. M7 carries twice the tail current, which is four times the current of M4. So M6 must be four times as wide as M4: 80 µm against 20 µm."),
P("3. Worked example",h2),P("From the operating point: g_{m1} = 0.42 mS, g_{ds2} + g_{ds4} = 4.5 µS, g_{m6} = 1.03 mS, g_{ds6} + g_{ds7} = 18.8 µS. M6 has a gate capacitance of about 0.46 pF.")]
S+=eq(r"$A_0=\dfrac{420}{4.5}\times\dfrac{1030}{18.8}=94\times 55\approx 5100=74\,\mathrm{dB}\qquad f_u\approx\dfrac{0.42\,\mathrm{mS}}{2\pi\cdot 2\,\mathrm{pF}}=33\,\mathrm{MHz}$",11.5)
S+=eq(r"$f_{p2}\approx\dfrac{1}{2\pi}\cdot\dfrac{1.03\,\mathrm{mS}\times 2}{0.92+4.92}\cdot\dfrac{1}{\mathrm{pF}}=56\,\mathrm{MHz}$",11.5)
S+=[P("At the simulated 28.5 MHz, the first pole takes 90° and the second takes 27°. RZ gives back about 11°. The mirror M3/M4 and RZ with the gate of M6 take about 11° together. That leaves about 63°."),
P("4. Simulate it",h2)]+files([(N[0],"Operating point with g_{m} and g_{ds}"),(N[1],"Open-loop gain and phase"),(N[2],"The same without and with RZ"),(N[3],"The op amp as a buffer")])
S+=steps(["Run `opamp_op.asc` and open the log with Ctrl+L. Look up g_{m} and g_{ds} and repeat the calculation above.","Run `opamp_gain.asc` and plot `V(out)`. Read the gain at 10 Hz, the frequency at 0 dB and the phase there.","Run `opamp_buffer_step.asc`. The output is wired straight to `inn`. Compare the two values of RZ."])
S+=[shot(p1,head=SEE,cap="<b>Open-loop gain and phase.</b>"),shot(p2,"<b>The op amp as a buffer, 0.1 V step.</b> Without RZ it rings.")]
S+=tab([["Quantity","By hand","Simulated"],["DC gain","74 dB",f"{20*np.log10(a0):.1f} dB"],["f_{u}","33 MHz",f"{fu/1e6:.1f} MHz"],["Phase margin with RZ = 1.5 kΩ","about 63°",f"{p_:.0f}°"],["Phase margin with RZ = 1 Ω","about 40°",f"{PM[0][1]:.0f}°"],["Supply current","200 µA","200 µA"]],(.44,.28,.28))
S+=[P("The hand value for f_{u} is a little high because the second pole already reduces the gain there. You saw the same effect in lesson 18."),
P("<b>If your result is different:</b> if the output sits near 0 V or 1.8 V, the DC loop is wrong. Check that LFB goes to `inn`, the gate of M1. If the gain is right but the phase margin is much too small, check CC and RZ.")]
S+=ex(["The supply is 1.8 V. How much power does the op amp use?","CC is changed to 1 pF. Estimate the new f_{u}. What happens to the phase margin?","The load CL grows to 4 pF and nothing else changes. Which pole moves? Is the op amp more or less stable?","How can you make the op amp stable again with CL = 4 pF, and what does it cost?","How high and how low can the output swing before M6 or M7 leaves saturation? V_{Dsat} is 0.20 V for M6 and 0.23 V for M7.","M7 is made 40 µm wide by mistake, but M6 stays at 80 µm. What goes wrong?"])
S+=[P("Key points",h2),P("Two stages give the gain, and one capacitor makes the op amp stable. f_{u} is g_{m1}/(2πC_{C}). The second pole depends on g_{m6} and the load. RZ removes the unwanted forward path through CC.")]
A=["IB takes 50 µA, the first stage 48 µA and the second 102 µA. 200 µA × 1.8 V = <b>0.36 mW</b>.","By hand 67 MHz, but the second pole is now below that. The simulation gives <b>43 MHz and only 35°</b>. Faster on paper, but it rings.","The <b>second pole moves down</b>, so it is less stable. The simulation gives 24.6 MHz and 47°.","Make CC larger too. With CC = 4 pF the simulation gives <b>70°</b>, but f_{u} falls to <b>15 MHz</b>. The other way is more current in M6, which costs power.","From about <b>0.23 V to 1.6 V</b>.","M7 now wants twice the current. M6 can only supply it if `o1` falls, so M3 and M4 no longer match, and an <b>input offset voltage</b> appears. The gain and phase margin change as well."]
if __name__=="__main__": build(19,SL,"A complete two-stage op amp","Inside the op amp. About 75 minutes.",S,A,[qs("all four schematics and their `.cir` copies ran and gave the same results. The answers to exercises 2, 3 and 4 were checked with extra runs."),QS])
