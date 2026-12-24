from tpl import *; from ota import ota; import lt,numpy as np
from concurrent.futures import ThreadPoolExecutor as TP
SL="op-amp-specs"; D2=outdir(20,SL); NS=".nodeset V(o1)=1.1 V(out)=1.0 V(t)=0.31 V(x)=1.1"
K=dict(tail="m",stage2=True,vn=None); AC=(NS,".ac dec 20 1 1G",".meas ac a0 FIND mag(V(out)) AT=10")
N=["opamp_slew","opamp_input_range","opamp_diff_gain","opamp_cm_gain","opamp_supply_gain"]
C=[ota("Op amp slew rate",NS,".tran 0 300n 0 0.05n",".meas tran t1 WHEN V(out)=1.05 RISE=1",".meas tran t2 WHEN V(out)=1.25 RISE=1",".meas tran t3 WHEN V(out)=1.25 FALL=1",".meas tran t4 WHEN V(out)=1.05 FALL=1",vp="PULSE(0.95 1.35 50n 0.1n 0.1n 120n 1u)",showp="0.4 V step",fb="r",**K),
 ota("Op amp input range",NS,".dc VP 0 1.8 5m",vp="1.0",showp="0 to 1.8 V",fb="r",**K),
 ota("Op amp gain for the wanted signal",*AC,fb="servo",**K),ota("Op amp gain for a common signal",*AC,fb="cm",**K),ota("Op amp gain from the supply",*AC,vdd="1.8 AC 1",vp="1.0",showp="1.0 V",fb="servo",**K)]
for s,n in zip(C,N): s.save(f"{D2}/{n}")
C[0].fig(TMP+"/l20a.png",7,fs=8.5); C[3].fig(TMP+"/l20b.png",7,fs=8.5)
if __name__!="__main__": raise SystemExit
R=lt.both(D2,N); m=lambda r:{k:v[0] if isinstance(v,tuple) else v for k,v in r.m.items()}
q=m(R[N[0]]); SR=[.2/(q["t2"]-q["t1"])/1e6,.2/(q["t4"]-q["t3"])/1e6]; g=[20*np.log10(abs(R[n]["V(out)"][20])) for n in N[2:]]; print("SR",SR,"g",g,"cmrr",g[0]-g[1],"psrr",g[0]-g[2])
r=r0=R[N[1]]; v=r.x; e=(r["V(out)"]-v)*1e3; print([(round(float(a),2),round(float(b),3)) for a,b in zip(v[100::16],e[100::16])]); ok=v[abs(e)<5]; print("range",ok.min(),ok.max(), "off",np.interp(1,v,e))
r=R[N[0]]; F,x=fig("s",h=2.4); x.plot(r.x*1e9,r["V(inp)"],color=O,lw=1.6,label="input"); x.plot(r.x*1e9,r["V(out)"],color=B,lw=2,label="output"); x.legend(frameon=False,loc="upper right"); x.set_xlim(30,230); x.set_xlabel("Time (ns)"); x.set_ylabel("Voltage (V)"); p1=done(F,"l20p")
k=[n for n in r0.v if n.lower()=="id(m5)"][0] if hasattr(r0,"v") else "Id(M5)"; it=np.abs(r0[k])*1e6
F,ax=plt.subplots(2,1,figsize=(6.7,2.9),sharex=True)
for x,y,l,lim in((ax[0],e,"Error (mV)",(-10,10)),(ax[1],it,"Tail (µA)",(0,60))): x.plot(v,y,color=B,lw=2); x.set_ylim(*lim); x.set_ylabel(l); x.grid(color="#ececec"); x.tick_params(length=0); x.axvspan(.92,1.7,color=G,alpha=.1)
ax[1].set_xlim(.4,1.8); ax[1].set_xlabel("Input voltage (V)"); p2=done(F,"l20r"); print("tail",[(u,float(np.interp(u,v,it))) for u in(.6,.7,.8,.9,1,1.6)])
F,x=fig("s",h=2.5)
for n,c,l in zip(N[2:],(B,O,G),("wanted signal","both inputs","supply")): r=R[n]; x.semilogx(r.x,20*np.log10(abs(r["V(out)"])),color=c,lw=2,label=l)
x.legend(frameon=False,fontsize=8); x.set_xlim(10,1e9); x.set_ylim(-60,85); x.set_xlabel("Frequency (Hz)"); x.set_ylabel("Gain to V(out) (dB)"); p3=done(F,"l20g")
def xx(a):
    r=lt.alt(f"{D2}/{N[0]}.cir",*a[1],(".tran 0 300n",".tran 0 900n"),("50n 0.1n 0.1n 120n 1u","50n 0.1n 0.1n 400n 2u"),name=a[0]); q=m(r); return a[0],.2/(q["t2"]-q["t1"])/1e6,.2/(q["t4"]-q["t3"])/1e6
with TP(2) as p: print("EX",list(p.map(xx,[("a1",[("@CC","CC * 4p")]),("a2",[("@CL","CL * 20p")])])))

S=[P("An op amp in a data sheet comes with a page of numbers. This lesson explains the most important ones, using the op amp you built in lesson 19. For each one you see which transistor sets it."),
P("After this lesson you can read an op amp data sheet, measure slew rate, input range, CMRR and PSRR in a simulator, and say how to improve each one. You need lesson 19."),
P("1. The circuit",h2),img(TMP+"/l20a.png",W),P("The op amp is unchanged. Only the test around it changes. Here it is a buffer: RF connects the output to `inn`."),
P("2. How it works",h2),
P("<b>Slew rate.</b> A small step is limited by f_{u}. A large step pushes the input pair completely to one side, and then all of the tail current flows into CC. That is all the current there is, so the output moves in a straight line:")]
S+=eq(r"$SR=\dfrac{I_{tail}}{C_C}\qquad\qquad f_{max}=\dfrac{SR}{2\pi V_{peak}}\ \mathrm{(largest\ sine\ without\ slewing)}$",11.5)
S+=[P("<b>Input range.</b> The input must be high enough for M1 and M5: V_{GS1} plus the saturation voltage of M5. It must be low enough that M1 stays saturated and the output can follow."),
P("<b>Offset.</b> Even with equal inputs the output is not exactly right. The simulator shows only the systematic part. In a real chip the random mismatch from lesson 14 is much larger, often a few millivolts."),
P("<b>CMRR</b>, the common-mode rejection ratio, compares the gain for the difference between the inputs with the gain for a change on both. A good tail current source makes it large. <b>PSRR</b>, the power-supply rejection ratio, does the same for noise on the supply.")]
S+=eq(r"$CMRR=\dfrac{A_0}{A_{cm}}\approx\dfrac{2g_{m1}g_{m3}}{g_{ds5}(g_{ds2}+g_{ds4})}\qquad\qquad PSRR=\dfrac{A_0}{A_{dd}}$",11.5)
S+=[P("<b>Why supply noise gets through.</b> M3 and M4 make node `o1` follow the supply. So V_{GS} of M6 hardly changes, which is good. What remains is the voltage divider made by the output resistances of M6 and M7. It passes about half of the supply noise."),
P("3. Worked example",h2)]
S+=eq(r"$SR=\dfrac{48\,\mu A}{2\,\mathrm{pF}}=24\,\mathrm{V/\mu s}\qquad V_{in,min}=0.69+0.23=0.92\,\mathrm{V}$",11.5)
S+=eq(r"$CMRR\approx\dfrac{2\times 420\times 248}{4.66\times 4.48}\approx 10^4=80\,\mathrm{dB}\qquad PSRR\approx\dfrac{5100}{0.5}\approx 10^4=80\,\mathrm{dB}$",11.5)
S+=[P("4. Simulate it",h2)]+files([(N[0],"Large step as a buffer"),(N[1],"Input swept from 0 to 1.8 V"),(N[2],"Gain for the wanted signal"),(N[3],"Gain with both inputs driven"),(N[4],"Gain from the supply")])
S+=[img(TMP+"/l20b.png",W*.86),P("<b>The common-mode test.</b> CFB now goes to `inp` instead of ground, so both inputs receive the same signal.")]
S+=steps(["Run `opamp_slew.asc` and plot `V(inp)` and `V(out)`. Measure the slope of the straight part with two cursors.","Run `opamp_input_range.asc`. Plot `V(out)-V(inp)` and the current of M5.","Run the three gain files and note the gain at 10 Hz. CMRR and PSRR are the differences in dB."])
S+=[shot(p1,head=SEE,cap="<b>Slewing.</b> The output moves in a straight line, however fast the input is."),shot(p2,"<b>Input range.</b> The green band is where the op amp works at full speed. Below it the output is still right at DC, but the tail current shrinks and the op amp gets slow."),shot(p3,"<b>Three gains to the output.</b> CMRR and PSRR are the distances below the blue line.")]
S+=tab([["Quantity","By hand","Simulated"],["Slew rate, rising","24 V/µs",f"{SR[0]:.1f} V/µs"],["Slew rate, falling","24 V/µs",f"{SR[1]:.1f} V/µs"],["Lowest input for full tail current (simulated: 95%)","0.92 V",f"{float(v[np.argmax(it>.95*np.interp(1,v,it))]):.2f} V"],["CMRR at 10 Hz","80 dB",f"{g[0]-g[1]:.1f} dB"],["PSRR at 10 Hz","80 dB",f"{g[0]-g[2]:.1f} dB"],["Systematic offset at 1 V","","0.06 mV"]],(.44,.28,.28))
S+=[P("The slew rate is a little below the hand value because the tail current also charges the transistor capacitances. In the gain plot, look at the supply curve: it stays flat while the wanted gain falls. <b>So PSRR gets worse at high frequency</b>, and at f_{u} supply noise passes straight to the output. That is why chips need clean supplies and capacitors close to them."),
P("<b>If your result is different:</b> if the step looks rounded and not straight, it is too small to make the op amp slew. Use 0.4 V. If CMRR comes out near 0 dB, check that CFB goes to `inp`.")]
S+=ex(["What is the highest frequency for a sine wave of 0.3 V peak without slewing? Use 21 V/µs.","CC is doubled to 4 pF. What is the new slew rate?","The load CL is 20 pF. The falling edge is now much slower than the rising edge. Why? Hint: M7 can sink only 102 µA.","The supply has 10 mV of noise at 1 kHz. How much appears at the output of the buffer?","How would you change M5 to improve CMRR?","A data sheet says the offset is ±3 mV. The amplifier has a closed-loop gain of 100. What is the output error?"])
S+=[P("Key points",h2),P("Tail current and CC set the slew rate. The tail transistor sets the lowest input voltage and the CMRR. CMRR and PSRR are both high at low frequency, and PSRR falls as fast as the gain.")]
A=["21 V/µs / (2π × 0.3 V) = <b>11 MHz</b>.","Half: <b>12 V/µs</b> by hand. The simulation gives 11.4 V/µs.","M7 has to discharge both CC and CL, 22 pF in total, with only 102 µA. That limits the slope to 102 µA / 22 pF = 4.6 V/µs. The simulation gives <b>4.3 V/µs falling</b> and 17.6 V/µs rising, where M6 can supply more current.","PSRR is 80 dB, so 10 mV / 10 000 = <b>1 µV</b>.","Make it <b>longer</b>, so g_{ds5} falls, or use a cascode tail. Both cost some input range or area.","3 mV × 100 = <b>0.3 V</b>. This is why high-gain circuits need a low offset."]
if __name__=="__main__": build(20,SL,"Op amp specifications","Inside the op amp. About 60 minutes.",S,A,[qs("all five schematics and their `.cir` copies ran and gave the same results. The answers to exercises 2 and 3 were checked with extra runs."),QS])
