import sys
from tpl import *; from dig import *; import lt,numpy as np
SL="switched-capacitor-filter"; D2=outdir(37,SL)
PH1="PULSE(0 1.8 0 1n 1n 450n 1u)"; PH2="PULSE(0 1.8 500n 1n 1n 450n 1u)"
def sw(s,n,x,y,clk):
    m=s.add("nmos4",n,x,y-48,"N1 W=2u L=0.2u","R90",show="2/0.2"); m.show=m.nm=""; s.w(m["B"],(m["B"][0],y+24)); s.gnd((m["B"][0],y+24)); s.net(m["G"],clk,"up"); return m["S"],m["D"]
def mk(title,vin,sh,mode,*d):
    s=Sch(title); y=176; v=s.put("voltage","VIN","+",(16,y+48),vin,show=sh); s.gnd(v["-"]); s.w((16,y+48),(16,y)); s.net((16,y),"in","up")
    a,b=sw(s,"M1",208,y,"phi1"); s.w((16,y),a); s.w(b,(256,y)); s.w((256,y),(256,y+48)); cap(s,"C1",256,y+48,"1p"); s.net((256,y),"x","up")
    a,b=sw(s,"M2",416,y,"phi2"); s.w((256,y),a); s.w(b,(480,y)); s.net((480,y),"out","up"); s.w((480,y),(480,y+48))
    if mode=="res": v=s.put("voltage","VOUT","+",(480,y+48),"0.4",show="0.4 V"); s.gnd(v["-"])
    else: cap(s,"C2",480,y+48,"10p")
    src(s,"VPH1",672,y+48,"phi1",PH1,"1 MHz"); src(s,"VPH2",832,y+48,"phi2",PH2,"1 MHz")
    if mode=="both":
        r=s.put("res","R1","B",(208,y+240),"1meg","R90",show="1 MΩ"); l,q=sorted((r["A"],r["B"])); s.w((l[0]-48,l[1]),l); s.net((l[0]-48,l[1]),"in","left"); s.w(q,(q[0]+80,q[1])); s.net((q[0]+80,q[1]),"rc","right"); s.w((q[0]+32,q[1]),(q[0]+32,q[1]+24)); cap(s,"C3",q[0]+32,q[1]+24,"10p")
    s.d(N1); s.d(*d); return s
C1=mk("Lesson 37: a capacitor that works as a resistor","0.8","0.8 V","res",".tran 0 20u 0 1n",".meas tran iav AVG -I(VIN) FROM 5u TO 20u")
C2=mk("Lesson 37: switched-capacitor low-pass and RC low-pass","SINE(0.6 0.3 {FIN})","sine, FIN","both",".tran 0 {60u+3/FIN} 0 5n",".step param FIN list 4k 16k 64k")
N=["sc_resistor","sc_filter"]
for n,c in zip(N,(C1,C2)): c.save(D2+"/"+n)
MK=[(168,96,168,96,"none","M1  2/0.2"),(376,96,376,96,"none","M2  2/0.2")]
C1.fig(TMP+"/l37a.png",5.8,marks=MK); C2.fig(TMP+"/l37b.png",5.8,marks=MK)
if __name__!="__main__": raise SystemExit
R=lt.both(D2,N)
print(R[N[0]].m); z=R[N[1]]
FI=[4e3,16e3,64e3]
def amp(t,v,f):
    T=t[-1]; g=np.linspace(T-2/f,T,40001)[:-1]; y=np.interp(g,t,v); return 2*np.mean((y-y.mean())*np.exp(-2j*np.pi*f*g)), y.mean()
AM={}
for f,s in zip(FI,z.steps()):
    for n in("out","rc","in"): AM[f,n]=amp(z.x[s],z[f"V({n})"][s],f)
    print(f,[(n,round(abs(AM[f,n][0]/AM[f,"in"][0]),3),round(float(np.degrees(np.angle(AM[f,n][0]/AM[f,"in"][0]))),1),round(AM[f,n][1],4)) for n in("out","rc")],1/np.sqrt(1+(f/15.9e3)**2))

if "chk" in sys.argv:
    a=D2+"/"+N[0]+".cir"; c=D2+"/"+N[1]+".cir"
    print("2MHz",lt.alt(a,(" 1u)"," 0.5u)"),("450n","200n"),("0 1.8 500n","0 1.8 250n"),name="x37a").m)
    print("overlap",lt.alt(a,("450n","550n"),name="x37b").m)
    r=lt.alt(c,(".step param FIN list 4k 16k 64k",".param FIN=1010k"),("60u+3/FIN","360u"),name="x37c"); print("alias",abs(amp(r.x,r["V(out)"],1e4)[0]),abs(amp(r.x,r["V(rc)"],1.01e6)[0]))
    p=r.x>300e-6; print(r["V(out)"][p].min(),r["V(out)"][p].max())
fm=lambda f,n:abs(AM[f,n][0]/AM[f,"in"][0])
F,ax=plt.subplots(1,2,figsize=(6.9,2.6),gridspec_kw=dict(width_ratios=(1.5,1)))
s=z.steps()[1]; t=z.x[s]*1e6; x=ax[0]; x.plot(t,z["V(in)"][s],color=GR,lw=1.3,label="in"); x.plot(t,z["V(rc)"][s],color=O,lw=1.8,label="rc"); x.plot(t,z["V(out)"][s],color=B,lw=1.6,label="out"); x.set_xlim(150,240); x.set_ylim(.25,1.08); x.set_xlabel("Time (µs)"); x.set_ylabel("Voltage (V)"); x.set_title("Input 16 kHz",fontsize=9); x.legend(frameon=False,fontsize=8,ncol=3,loc="upper center")
x=ax[1]; w=np.logspace(3,5.3,100); x.semilogx(w/1e3,-10*np.log10(1+(w/15.92e3)**2),color=O,lw=1.8,label="RC formula"); x.plot([f/1e3 for f in FI],[20*np.log10(fm(f,"out")) for f in FI],"o",color=B,label="switched capacitor"); x.set_xlabel("Frequency (kHz)"); x.set_ylabel("Gain (dB)"); x.legend(frameon=False,fontsize=8,loc="lower left")
for x in ax: x.grid(color="#ececec"); x.tick_params(length=0)
p1=done(F,"l37p")
S=[P("On a chip, a resistor of 1 MΩ is large and can be wrong by 20%. Capacitors are small, and two of them match to 0.1% (lesson 14). So chip designers replace the resistor by a capacitor and two switches. Filters, amplifiers and the delta-sigma converter of lesson 42 are made this way."),
P("After this lesson you can explain why a switched capacitor acts like a resistor, and design a filter whose frequency is set by a clock. You need lessons 1 and 36."),
P("1. The circuit",h2),img(TMP+"/l37b.png",W*.92),
P("M1, M2 and C1 take the place of the resistor in a low-pass filter. The two clocks `phi1` and `phi2` are never 1 at the same time. The ordinary RC filter below it is there to compare."),
P("2. How it works",h2),P("Think of C1 as a <b>bucket</b> that carries charge from the input to the output."),
P("<b>Phase 1:</b> M1 is closed. C1 fills up to VIN and holds the charge C1·VIN. <b>Phase 2:</b> M2 is closed. C1 now connects to the output and keeps only C1·VOUT. The difference has moved to the output."),
P("This happens f times per second, and charge per second is a current:")]
S+=eq(r"$I=f\,C_1\,(V_{IN}-V_{OUT})\qquad\Rightarrow\qquad R_{eq}=\frac{V_{IN}-V_{OUT}}{I}=\frac{1}{f\,C_1}$",13.5)
S+=[P("Now put this resistor into the corner frequency of lesson 1:")]
S+=eq(r"$f_c=\frac{1}{2\pi R_{eq}C_2}=\frac{f}{2\pi}\cdot\frac{C_1}{C_2}$",13.5)
S+=[P("Only a <b>ratio</b> of capacitors and a clock frequency are left. Both are very accurate on a chip. And you can tune the filter by changing the clock."),
P("<b>Two limits.</b> The clocks must not overlap, or both switches connect the input directly to the output. And the circuit takes samples. A signal close to the clock frequency looks like a slow signal, which is called <b>aliasing</b>. So the clock should be much faster than the signal, and an ordinary filter comes first."),
P("3. Worked example",h2),P("C1 = 1 pF at 1 MHz gives Req = 1/(10^{6} × 10^{−12}) = <b>1 MΩ</b>. With C2 = 10 pF:"),
P("fc = 1 MHz/(2π) × 1/10 = <b>15.9 kHz</b>"),
P("With 0.8 V on one side and 0.4 V on the other, the average current is 1 MHz × 1 pF × 0.4 V = <b>0.40 µA</b>."),
P("4. Simulate it",h2)]+files([(N[0],"Average current of the switched capacitor between 0.8 V and 0.4 V"),(N[1],"The filter and its RC twin at 4, 16 and 64 kHz")])
S+=steps(["Run `sc_resistor.asc`. Plot `V(x)`: the capacitor jumps between 0.8 V and 0.4 V. The log shows the average current `iav`.","Run `sc_filter.asc`. Plot `V(in)`, `V(out)` and `V(rc)`. Right-click the plot and choose Select Steps to look at one frequency.","Zoom in on `V(out)`. It is a staircase with one small step per clock period."])
S+=[shot(p1,head=SEE,cap="<b>The filter works like its RC twin.</b> Left: both outputs at 16 kHz. Right: the gain at three frequencies on the curve of the formula.")]
g=lambda f,n:f"{fm(f,n):.3f}"
S+=tab([["Quantity","RC formula","RC simulated","Switched capacitor"],["Average current","0.40 µA","",f"{R[N[0]].m['iav']*1e6:.2f} µA"]]+[[f"Gain at {int(f/1e3)} kHz",f"{1/np.sqrt(1+(f/15.915e3)**2):.3f}",g(f,"rc"),g(f,"out")] for f in FI],(.28,.22,.22,.28))
S+=[P("The switched capacitor is about 2% to 4% lower at the higher frequencies. The equation treats the charge packets as a steady current, and that is only exact when the clock is much faster than the signal."),
P("<b>If your result is different:</b> if the average current is far too large, the two clocks overlap. If the output does not move, one clock is missing.")]
S+=ex(["Double the clock frequency. What are Req and fc now?","You want fc = 1 kHz with the same clock and C1 = 1 pF. How large must C2 be? What is the problem?","Make each clock pulse 550 ns long instead of 450 ns, so that they overlap. What happens to the average current?","All capacitors on a chip are 15% too large. How much does fc change for the RC filter, and for the switched-capacitor filter?","A signal of 1.01 MHz enters the filter with the 1 MHz clock. What comes out?","Why is the RC filter still needed in front of this one?"])
S+=[P("Key points",h2),P("A capacitor switched f times per second acts like a resistor 1/(fC). The corner frequency depends on a capacitor ratio and a clock, so it is accurate and tunable. The price is that the filter samples the signal, with aliasing and switch errors.")]
A=["Req = <b>500 kΩ</b> and fc = <b>31.8 kHz</b>. In the simulation the average current doubles to 0.80 µA.","C2 = 10^{6} × 10^{−12}/(2π × 1000) = <b>159 pF</b>. That needs a very large area. A slower clock or a smaller C1 is better.","It rises from 0.40 to about <b>21 µA</b>. During the overlap the current flows straight through both switches.","RC: about <b>13% lower</b>, and the error of the resistor comes on top. Switched capacitor: <b>no change</b>, because only the ratio counts.","A <b>10 kHz</b> sine, the difference between signal and clock. In the simulation its amplitude is 0.25 V for an input of 0.3 V. The RC filter reduces the same signal to 5 mV.","It removes signals near the clock frequency <b>before</b> they are sampled. Afterwards nobody can tell them from a real 10 kHz signal. This is the <b>anti-aliasing filter</b>. It may be simple and inaccurate."]
if __name__=="__main__": build(37,SL,"The switched-capacitor filter","Mixed-signal circuits. About 60 minutes.",S,A,[qs("both schematics and their `.cir` copies ran and gave the same results. The answers to exercises 1, 3 and 5 were checked with extra runs."),QS])
