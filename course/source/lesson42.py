import sys
from tpl import *; from cjs import C; import cj,json,numpy as np
SL="delta-sigma-adc"; D2=outdir(42,SL)
DC=lambda v:f"0 40 {v} 0 0 0.5"; SINE="1 10 2 2.5 0 0.5"
def ds(wave,cint="5e-8",sc=True,speed="45",fc=5000):
    s=C(speed=speed); y=176
    vi=s.add(f"R 112 {y} 64 {y} 0 {wave}"); s.add(f"r 112 {y} 240 {y} 0 10000"); s.text(40,y+36,"input")
    s.w((240,y),(288,y)); s.w((240,y),(240,y-64)); s.add(f"c 240 {y-64} 416 {y-64} 0 {cint} 0.001"); s.w((416,y-64),(416,y+16))
    op=s.add(f"a 288 {y+16} 416 {y+16} 8 5 0 1000000 0 0 100000"); s.add(f"R 288 {y+32} 288 {y+80} 0 0 40 2.5 0 0 0.5")
    s.w((416,y+16),(480,y+16)); s.add(f"a 480 {y+32} 592 {y+32} 9 5 0 1000000 0 0 100000"); s.add(f"R 480 {y+48} 480 {y+96} 0 0 40 2.5 0 0 0.5")
    s.w((592,y+32),(656,y+32)); s.add(f"155 656 {y+32} 688 {y+32} 0 0"); s.w((656,y+64),(624,y+64)); s.w((624,y+64),(624,y+128)); s.add(f"R 624 {y+128} 624 {y+176} 1 2 {fc} 2.5 2.5 0 0.5"); s.text(640,y+150,"clock")
    s.w((752,y+32),(752,y-128)); s.w((752,y-128),(240,y-128)); s.add(f"r 240 {y-128} 240 {y-64} 0 10000"); s.text(420,y-140,"feedback")
    s.w((752,y+96),(816,y+96)); s.w((816,y+96),(816,y+32)); q=s.M(816,y+32); s.text(880,y+37,"bits")
    s.add(f"r 816 {y+96} 912 {y+96} 0 10000"); s.add(f"c 912 {y+96} 912 {y+160} 0 0.000001 0"); s.add(f"g 912 {y+160} 912 {y+176} 0"); s.w((912,y+96),(960,y+96)); o=s.add(f"O 960 {y+96} 1008 {y+96} 1"); s.text(948,y+76,"average")
    if sc: s.scope(vi,0); s.scope(q,1); s.scope(o,2)
    return str(s),[vi,q,o,op]
open(D2+"/delta_sigma_circuitjs.txt","w").write(ds(DC(2.0))[0]); open(D2+"/delta_sigma_sine_circuitjs.txt","w").write(ds(SINE)[0])
if __name__!="__main__": raise SystemExit
cache=TMP+"/l42.json"
if not os.path.exists(cache):
    J=cj.run({**{f"d{v}":ds(DC(v),sc=False) for v in(0.5,2.0,2.5,4.0)}},ms=9000,shots=TMP); J.update(cj.run({"sine":ds(SINE),"c2":ds(DC(2.0),cint="1e-7")},ms=9000,shots=TMP)); json.dump(J,open(cache,"w"))
J=json.load(open(cache))
def st(k):
    a=np.array(J[k]["S"]); t=a[:,0]; m=t>t[-1]*.3; return t[-1],a[m,2].mean()/5,a[-200:,3].mean(),a[m,4].min(),a[m,4].max(),a[m,3].min(),a[m,3].max()
for k in J: print(k,[round(float(x),4) for x in st(k)])
cj.pic("d2.0",box=(8,62,1850,1600))
def model(n,amp,cyc,order=1,seed=1):
    r_=np.random.default_rng(seed); x=amp*np.sin(2*np.pi*cyc*np.arange(n)/n)+1e-3*r_.standard_normal(n); a=b_=0.; y=np.empty(n); q=1.
    for i in range(n): a+=x[i]-q; q=1. if a>=0 else -1.; y[i]=q
    return y
M=2**16; y=model(M,.7,37); w=np.hanning(M); X=np.abs(np.fft.rfft(y*w))**2/(w.sum()/2)**2; f=np.arange(M//2+1)/M
def snr(osr): B_=M//2//osr; k=np.arange(4,B_+1); s=np.abs(k-37)<=3; return 10*np.log10(X[k[s]].sum()/X[k[~s]].sum())
print({o:round(float(snr(o)),1) for o in(16,32,64,128,256)})
a=np.array(J["d2.0"]["S"]); t=(a[:,0]-.2)*1e3; m=(t>=0)&(t<=4); F,ax=plt.subplots(1,2,figsize=(6.9,2.8)); x=ax[0]
x.plot(t[m],a[m,4]*.45+2.0,color=O,lw=1.6); x.plot(t[m],a[m,2]/5*.8-.5,color=B,lw=1.6); x.text(-.1,2,"integrator",ha="right",color=O,fontsize=8); x.text(-.1,-.15,"bits",ha="right",color=B,fontsize=8); x.set_yticks([]); x.set_xlabel("Time (ms), input 2.0 V"); x.spines["left"].set_visible(False); x.set_ylim(-.8,3)
x=ax[1]; g=np.geomspace(3e-4,.5,120); sm=[10*np.log10(X[(f>=l)&(f<h)].mean()) if ((f>=l)&(f<h)).any() else np.nan for l,h in zip(g,g[1:])]; x.semilogx(g[1:],sm,color=B,lw=1.6); x.set_xlabel("Frequency / clock frequency"); x.set_ylabel("Level (dB)"); x.annotate("signal",(6e-4,-8),(1.5e-3,-10),fontsize=8.5); x.text(.012,-38,"error moves to\nhigh frequencies",fontsize=8.5,color=B,ha="center"); x.grid(color="#ececec"); x.set_ylim(-110,5)
for x in ax: x.tick_params(length=0)
p1=done(F,"l42p"); ln=lambda d,s:link(cj.link(d),s); N4=("d0.5","d2.0","d2.5","d4.0")
S=[P("A delta-sigma converter does something surprising. Its quantizer has only one bit, and it still reaches 16 to 24 bits. The trick is speed: it takes many bad samples and makes the errors cancel each other. Every phone records sound this way."),
P("After this lesson you can explain the loop, read a stream of bits as a voltage, and say why oversampling gives accuracy. You need lessons 3, 32 and 40."),
P("1. The circuit",h2),img(TMP+"/cjp_d2.0.png",W*.98),
P("From left to right: an <b>integrator</b>, a <b>comparator</b>, and a <b>flip-flop</b> with a 5 kHz clock. The output of the flip-flop goes back to the input through the upper 10 kΩ resistor. The bits are taken from the inverted output, and the RC filter at the end shows their average."),
P("2. How it works",h2),
P("<b>Delta: the difference.</b> The two 10 kΩ resistors bring two currents to the integrator. One comes from the input, and the other from the last bit, which is worth 0 V or 5 V."),
P("<b>Sigma: the sum.</b> The integrator adds up everything that is left over. If its output is above 2.5 V at the clock edge, the feedback becomes 5 V, which pushes it down. If it is below, the feedback becomes 0 V and it goes up."),
P("<b>The result.</b> The integrator always stays near 2.5 V. This is only possible if the two currents cancel on average. So the average of the bits must follow the input:")]
S+=eq(r"$\frac{\mathrm{number\ of\ ones}}{\mathrm{number\ of\ clocks}}=\frac{V_{IN}}{V_{REF}}\qquad\qquad V_{REF}=5\,\mathrm{V}$",12.5)
S+=[P("<b>No error is lost.</b> An ordinary converter throws its rounding error away. Here the error stays in the integrator and is corrected by the next bits. So the error of the average gets smaller and smaller, and the remaining noise is at high frequencies. This is <b>noise shaping</b>. A digital filter then removes the high frequencies."),
P("<b>Oversampling ratio (OSR).</b> This is the clock frequency divided by twice the signal bandwidth. With one integrator, each doubling of the OSR gives 9 dB, which is 1.5 bits."),
P("3. Worked example",h2),P("VIN = 2.0 V: the share of ones is 2.0/5 = 0.4. So 2 of every 5 bits are ones, for example 0 1 0 1 0."),
P("The integrator: at an input of 2.5 V the feedback current is ±0.25 mA. In one clock of 200 µs the output moves by 0.25 mA × 200 µs/50 nF = <b>1.0 V</b>. The input adds up to the same again, so C must be large enough to keep the op amp inside its range."),
P("<b>How accurate?</b> For a sound signal with 20 kHz bandwidth and a clock of 10.24 MHz, OSR = 10.24 MHz/40 kHz = 256. For one integrator and one bit the theory gives SNR = 2.6 dB + 30·log(OSR) = <b>75 dB</b>, which is about 12 bits. With two or three integrators the gain is much larger."),
P("4. Simulate it",h2)]
S+=steps([f"Open the {ln(ds(DC(2.0))[0],'delta-sigma converter with 2.0 V')}. If the link fails, choose File, Import From Text, and paste `delta_sigma_circuitjs.txt`. The scopes show the input, the bits and the average.","Double-click the input source and try 0.5 V and 4 V. Watch how the pattern of the bits changes.",f"Open the {ln(ds(SINE)[0],'version with a 10 Hz sine')} (`delta_sigma_sine_circuitjs.txt`). There are more ones when the sine is high."])
S+=[shot(p1,head=SEE,cap="<b>Left:</b> the integrator goes up and down, and two of five bits are ones. <b>Right:</b> spectrum of the bits for a sine, calculated with a simple model of the loop. The error rises with frequency, so a low-pass filter removes most of it.")]
S+=tab([["Input","Share of ones by hand","Simulated","Average at the output"]]+[[f"{k[1:]} V",f"{float(k[1:])/5:.2f}",f"{st(k)[1]:.3f}",f"{st(k)[2]:.2f} V"] for k in N4],(.17,.3,.23,.3))
S+=[P("The ripple of about 0.1 V on the average comes from our simple RC filter. A real converter uses a digital filter with a sharp corner, called a <b>decimation filter</b>."),
P("<b>If your result is different:</b> if the bits stay at 0 or 1, the feedback has the wrong sign. Take the feedback from Q and the output from the inverted output.")]
S+=ex(["What share of the bits is 1 for VIN = 3.5 V?","You count 1000 clocks and find 437 ones. What is the input voltage?","How much SNR does one integrator give with OSR = 64? How many bits is that? Use SNR = 6.02·N + 1.76 dB.","Double the integrator capacitor to 100 nF. What changes in the output bits, and what changes at the integrator?","What happens for an input of 6 V?","Compare flash, SAR and delta-sigma. Which one do you take for a 24-bit scale, a microcontroller with 12 bits at 1 MHz, and a radar at 2 GHz?"])
S+=[P("Key points",h2),P("A delta-sigma converter keeps its rounding error and corrects it later. The share of ones is the input voltage divided by the reference. Noise moves to high frequencies, and a digital filter removes it. It trades speed for accuracy.")]
A=["3.5/5 = <b>0.7</b>.","0.437 × 5 V = <b>2.185 V</b>. The uncertainty is about one count, or 5 mV.","2.6 + 30·log(64) = <b>56.8 dB</b>, so N = (56.8 − 1.76)/6.02 = <b>9.1 bits</b>. Twice the OSR gives 65.8 dB, 1.5 bits more.",f"The share of ones is <b>the same</b> ({st('c2')[1]:.3f} in the simulation). Only the movement of the integrator is <b>half as large</b>. The value of C is not critical, and this is a great advantage on a chip.","The feedback can deliver at most 5 V. The integrator runs into its limit and all bits are 1. The converter is <b>overloaded</b>.","Scale: <b>delta-sigma</b>, slow and very accurate. Microcontroller: <b>SAR</b>. Radar: <b>flash</b>, or several fast converters that take turns."]
if __name__=="__main__": build(42,SL,"The delta-sigma converter","Mixed-signal circuits. About 60 minutes.",S,A,[f"<b>circuitjs1:</b> the circuit was opened on falstad.com with inputs of 0.5, 2.0, 2.5 and 4.0 V, with the sine, and with 100 nF. The clicks in section 4 were not tried.",f"<b>Spectrum:</b> calculated in Python with an ideal loop of one integrator. At OSR = 64 it gave {snr(64):.0f} dB for a sine at 70% of full scale, where the formula for full scale gives 57 dB."])
