import sys
from tpl import *; from cjs import C; import cj,json,numpy as np
SL="pll"; D2=outdir(43,SL)
def pll(fr=500,r4="10000",sc=True,speed="45",n=4):
    s=C(speed=speed); y=160
    rf=s.add(f"R 176 {y} 80 {y} 1 2 {fr} 2.5 2.5 0 0.5"); s.text(56,y-28,"reference"); s.add(f"161 176 {y} 208 {y} 0"); s.text(180,y-52,"phase detector")
    s.add(f"r 272 {y} 368 {y} 0 22000"); s.add(f"r 368 {y} 368 {y+64} 0 {r4}"); s.add(f"c 368 {y+64} 368 {y+112} 0 0.000001 0"); s.add(f"g 368 {y+112} 368 {y+128} 0"); s.w((368,y),(416,y))
    s.add(f"a 416 {y-16} 512 {y-16} 8 5 0 1000000 0 0 100000"); s.w((416,y-32),(416,y-80)); s.w((416,y-80),(512,y-80)); s.w((512,y-80),(512,y-16)); s.w((512,y-16),(576,y-16)); vc=s.add(f"O 512 {y-80} 560 {y-80} 1"); s.text(530,y-100,"control voltage")
    s.add(f"158 576 {y-16} 608 {y-16} 0"); s.add(f"c 672 {y-16} 672 {y+16} 0 1e-8 0"); s.add(f"r 672 {y+48} 768 {y+48} 0 16000"); s.add(f"r 672 {y+80} 768 {y+80} 0 1000000"); s.w((768,y+48),(768,y+80)); s.add(f"g 768 {y+80} 768 {y+112} 0")
    s.w((576,y+80),(576,y+320)); vo=s.M(576,y+320); s.text(640,y+325,"output"); s.w((576,y+320),(224,y+320))
    s.w((224,y+320),(224,y+240)); s.w((224,y+240),(272,y+240))
    def ff(x): s.add(f"155 {x} {y+208} {x+32} {y+208} 0 0"); s.w((x+96,y+272),(x+96,y+288)); s.w((x+96,y+288),(x-16,y+288)); s.w((x-16,y+288),(x-16,y+208)); s.w((x-16,y+208),(x,y+208))
    ff(272)
    if n==4: s.w((368,y+272),(416,y+272)); s.w((416,y+272),(416,y+240)); s.w((416,y+240),(448,y+240)); ff(448); q=(544,y+208)
    else: q=(368,y+208)
    s.w(q,(q[0],y+176)); s.w((q[0],y+176),(144,y+176)); s.w((144,y+176),(144,y+32)); s.w((144,y+32),(176,y+32)); s.text(170,y+166,f"divided by {n}"); fb=s.M(144,y+176) if 0 else s.add(f"M 144 {y+176} 96 {y+176} 0 2.5")
    if sc: s.scope(rf,0); s.scope(fb,1); s.scope(vo,2); s.scope(vc,3)
    return str(s),[rf,fb,vo,vc]
open(D2+"/pll_circuitjs.txt","w").write(pll()[0])
if __name__!="__main__": raise SystemExit
cache=TMP+"/l43.json"
if not os.path.exists(cache):
    J=cj.run({"p500":pll(),"f500":pll(sc=False),"f400":pll(400,sc=False),"f600":pll(600,sc=False)},ms=9000,shots=TMP); J.update(cj.run({"r0":pll(r4="1000"),"n2":pll(n=2),"f1200":pll(1200)},ms=9000,shots=TMP)); json.dump(J,open(cache,"w"))
J=json.load(open(cache))
def an(k):
    a=np.array(J[k]["S"]); t=a[:,0]; ed=lambda c:t[1:][(np.abs(a[1:,c])>2.5)&(np.abs(a[:-1,c])<=2.5)]; r=[]
    for c in(1,2,3): e=ed(c); e=e[e>t[-1]*.7]; r.append((len(e)-1)/(e[-1]-e[0]))
    m=t>t[-1]*.7; e1,e2=ed(1),ed(2); e1=e1[e1>t[-1]*.8]; ph=np.mean([e2[np.argmin(abs(e2-z))]-z for z in e1]); return [round(float(x),4) for x in(t[0],t[-1],*r,a[m,4].mean(),a[m,4].min(),a[m,4].max(),ph*1e6)]
for k in J: print(k,an(k))
cj.pic("f500",box=(8,62,1850,1600))
def sm(k):
    a=np.array(J[k]["S"]); t=a[:,0]; g=np.arange(t[0],t[-1],2e-5); v=np.interp(g,t,a[:,4]); n=100; return g[n//2:len(g)-n//2+1]*1e3,np.convolve(v,np.ones(n)/n,"valid")
F,ax=plt.subplots(1,2,figsize=(6.9,2.8),gridspec_kw=dict(width_ratios=(1.25,1))); x=ax[0]
for k,c,l in(("r0",O,"R4 = 1 kΩ"),("f500",B,"R4 = 10 kΩ")): u,v=sm(k); x.plot(u,v,color=c,lw=1.8,label=l)
x.set_xlim(0,300); x.set_xlabel("Time (ms)"); x.set_ylabel("Control voltage (V), smoothed"); x.legend(frameon=False,fontsize=8,loc="lower right"); x.grid(color="#ececec")
x=ax[1]; a=np.array(J["f500"]["S"]); t=(a[:,0]-.3)*1e3; m=(t>=0)&(t<=6)
for i,(c,cl,l) in enumerate(((1,GR,"reference"),(2,G,"divided"),(3,B,"output"))): x.plot(t[m],(np.abs(a[m,c])>2.5)*.7+2.4-1.2*i,color=cl,lw=1.6); x.text(-.15,2.65-1.2*i,l,ha="right",color=cl,fontsize=8)
x.set_yticks([]); x.set_xlabel("Time (ms)"); x.spines["left"].set_visible(False)
for x in ax: x.tick_params(length=0)
p1=done(F,"l43p"); E={k:an(k) for k in J}
S=[P("A crystal gives a very exact frequency, but a slow one, perhaps 25 MHz. A processor needs 4 GHz. A phase-locked loop (PLL) multiplies the frequency and keeps the accuracy of the crystal. Every processor, radio and phone contains several."),
P("After this lesson you can name the four blocks of a PLL, set its output frequency, and explain why the loop needs a resistor to be stable. You need lessons 18, 29 and 33."),
P("1. The circuit",h2),img(TMP+"/cjp_f500.png",W*.9),
P("The reference is 500 Hz, slow enough to watch. The output is four times faster. The box on the right with Vi and Vo is the oscillator."),
P("2. How it works",h2)]
S+=steps(["<b>The phase detector</b> compares two edges. If the reference comes first, its output O is 5 V until the other edge arrives. If the reference is late, O is 0 V. In between, it lets go and nothing flows.","<b>The loop filter</b> collects these pulses on the 1 µF capacitor. The result is the control voltage. The op amp is only a buffer.","<b>The oscillator (VCO)</b> changes its frequency with the control voltage. It could be the ring oscillator of lesson 29 with a variable supply.","<b>The divider</b> makes one pulse out of four, with the flip-flops of lesson 33."])
S+=[P("If the output is too slow, the divided edge comes late. The pulses then charge the capacitor and the oscillator gets faster. The loop is quiet only when both edges come together. Then the two frequencies at the phase detector are <b>exactly</b> equal:")]
S+=eq(r"$f_{OUT}=N\cdot f_{REF}$",13.5)
S+=[P("<b>Why the resistor R4?</b> The capacitor is one integrator. The oscillator is a second one, because phase is the sum of frequency over time. Two integrators have a phase shift of 180° and no phase margin, as in lesson 18. The 10 kΩ resistor in series with the capacitor adds a zero and makes the loop stable:")]
S+=eq(r"$\omega_n=\sqrt{\frac{2.5\,\mathrm{V}\cdot K_{VCO}}{N\,R_3C}}\qquad\qquad \zeta=\frac{\omega_n R_4 C}{2}$",13)
S+=[P("KVCO is the change of frequency in hertz per volt, R3 is the 22 kΩ resistor, and ζ is the damping. A good value is about 0.7."),
P("3. Worked example",h2),P("<b>The oscillator.</b> The control voltage makes a current through 16 kΩ. It charges and discharges 10 nF by 4 V. So KVCO = 1/(16 kΩ × 2 × 4 V × 10 nF) = <b>780 Hz/V</b>. For 2000 Hz the control voltage must be about 2000/780 = 2.56 V. The 1 MΩ resistor adds a little, about 60 Hz, so <b>2.48 V</b> is enough."),
P("<b>The loop.</b> ωn = √(2.5 × 780/(4 × 22 kΩ × 1 µF)) = 149 rad/s, which is 24 Hz. ζ = 149 × 10 kΩ × 1 µF/2 = <b>0.74</b>. The loop settles in about 4/(ζωn) = <b>36 ms</b>."),
P("The loop must be much slower than the reference. Here it is 24 Hz against 500 Hz, a factor of 20."),
P("4. Simulate it",h2)]
S+=steps([f"Open the {link(cj.link(pll()[0]),'phase-locked loop')}. If the link fails, choose File, Import From Text, and paste `pll_circuitjs.txt`. The scopes show the reference, the divided signal, the output and the control voltage.","Press Reset and watch the control voltage climb and settle.","Double-click the reference and change it to 600 Hz. The loop follows.","Change the 10k resistor of the loop filter to 1k and press Reset."])
S+=[shot(p1,head=SEE,cap="<b>Left:</b> the control voltage after the start. With 1 kΩ the loop rings for a long time. <b>Right:</b> in lock, each reference edge meets a divided edge, and there are four output periods in between.")]
S+=tab([["Reference","Output by hand","Output simulated","Control voltage by hand","Simulated"]]+[[f"{f_} Hz",f"{4*f_} Hz",f"{E[f'f{f_}'][4]:.0f} Hz",f"{(4*f_-62.5)/781.25:.2f} V",f"{E[f'f{f_}'][5]:.2f} V"] for f_ in(400,500,600)],(.16,.19,.2,.25,.2))
S+=[P("The control voltage is about 4% higher than by hand, because the simulated oscillator switches a little late. The output frequency does not care. The loop corrects every error of the oscillator."),
P("<b>If your result is different:</b> if the control voltage goes to 5 V or 0 V and stays there, the two inputs of the phase detector are swapped, or the wanted frequency is out of range.")]
S+=ex(["A chip has a 25 MHz crystal and needs 1.2 GHz. What is N?","Take the feedback from the first flip-flop, so that N = 2. What are the output frequency and the control voltage?","Set the reference to 1200 Hz. What happens, and why?","What is ζ with R4 = 1 kΩ? Compare with the picture.","The oscillator on a real chip changes its frequency by 30% with temperature. How much does the output of the PLL change?","The spikes on the control voltage make the output edges move a little. What is this called, and why does it hurt a processor?"])
S+=[P("Key points",h2),P("A PLL compares phases and steers an oscillator until both edges come together. The divider sets the multiplication. The loop contains two integrators, so it needs a zero from a resistor to be stable. It should be at least ten times slower than the reference.")]
A=["1200/25 = <b>48</b>.",f"<b>1000 Hz</b>. By hand the control voltage is (1000 − 62.5)/781 = 1.20 V, and the simulation gave {E['n2'][5]:.2f} V.",f"The output should be 4800 Hz, but the control voltage cannot go above 5 V. The oscillator stops at about <b>{E['f1200'][4]/1000:.1f} kHz</b> and the loop does <b>not lock</b>.","Ten times smaller: <b>0.07</b>. The control voltage swings many times before it settles, as in lesson 18 with a small phase margin.","<b>Not at all</b>, as long as the control voltage can correct it. The frequency depends only on the crystal and on N.","It is called <b>jitter</b>. Some clock periods become shorter, and the logic has less time for its work. The clock must be slower to be safe."]
if __name__=="__main__": build(43,SL,"The phase-locked loop","Mixed-signal circuits. About 75 minutes.",S,A,["<b>circuitjs1:</b> the circuit was opened on falstad.com with references of 400, 500, 600 and 1200 Hz, with R4 = 1 kΩ, and with N = 2. The frequencies were measured from the edges of the signals. The clicks in section 4 were not tried."])
