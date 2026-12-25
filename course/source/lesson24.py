from tpl import *; from sch import Sch; from models import *; import lt,numpy as np
SL="noise"; D2=outdir(24,SL); k=1.38e-23*300.15
def rc(title,*d):
    s=Sch(title); v=s.add("voltage","VIN",64,128,"0 AC 1",show="0 V"); r=s.put("res","R1","B",(160,96),"{R}",rot="R90",show="R"); c=s.put("cap","C1","A",(304,128),"1p",show="1 pF")
    s.w(v["+"],(64,96),r["B"]); s.w(r["A"],(368,96)); s.w((304,96),c["A"]); s.gnd(v["-"]); s.gnd(c["B"]); s.net((368,96),"out"); s.net((64,96),"in","up"); s.d(*d); return s
KF="N1 W=20u L=1u"; NN=N1.replace("Tox","Kf={KF} Af=1 Tox")
def cs(title,*d):
    s=Sch(title); m=s.add("nmos","M1",240,176,KF,show="20/1"); r=s.put("res","RD","B",(288,144),"10k",show="10 kΩ"); v=s.add("voltage","VIN",96,240,"0.705 AC 1",show="0.705 V"); u=s.add("voltage","VDD",576,96,"1.8",show="1.8 V"); c=s.put("cap","CL","A",(400,176),"1p",show="1 pF")
    s.w(v["+"],m["G"]); s.gnd(v["-"]); s.gnd(m["S"]); s.w(r["B"],m["D"]); s.w((288,152),(448,152)); s.w((400,152),c["A"]); s.gnd(c["B"]); s.net((448,152),"out"); s.w(r["A"],(288,32),(576,32),u["+"]); s.gnd(u["-"]); s.net((400,32),"vdd","up"); s.net((96,256),"in","up"); s.d(*d,NN); return s
N=["rc_noise","amplifier_noise","amplifier_op"]
C=[rc("Noise of an RC filter",".step param R list 1k 10k 100k",".noise V(out) VIN dec 50 1 100G",".meas noise vn INTEG V(onoise)"),cs("Noise of a common-source amplifier",".step param KF list 0 1e-25",".noise V(out) VIN dec 50 1 10G",".meas noise vn INTEG V(onoise)"),cs("Common-source amplifier, operating point",".param KF=0",".op",".options logopinfo")]
for s,n in zip(C,N): s.save(f"{D2}/{n}")
C[0].fig(TMP+"/l24a.png",3.4); C[1].fig(TMP+"/l24b.png",4.2)
if __name__!="__main__": raise SystemExit
R=lt.both(D2,N); q=lt.op(R[N[2]])["M1"]; print(q,R[N[2]]["V(out)"][0]); print(sorted(R[N[1]].v))
for n in N[:2]: print([l for l in R[n].log.split("\n") if l.strip()][-14:])
r=R[N[0]]; print([(r["V(onoise)"][s][0]*1e9,np.sqrt(np.trapezoid(r["V(onoise)"][s]**2,r.x[s]))*1e6) for s in r.steps()],np.sqrt(k/1e-12)*1e6)
r=R[N[1]]
for s in r.steps(): f=r.x[s]; i=r["V(inoise)"][s]; o=r["V(onoise)"][s]; print([(g,float(np.interp(g,f,i))*1e9) for g in(1,1e3,1e5,1e6,1e7)],np.sqrt(np.trapezoid(o**2,f))*1e6)

from concurrent.futures import ThreadPoolExecutor as TP
r0,r1=R[N[0]],R[N[1]]; st=r1.steps(); band=lambda r,z,a,b,n:float(np.sqrt(np.trapezoid(np.interp(g:=np.geomspace(a,b,4000),r.x[z],r[n][z])**2,g)))
print("band 1-1k",[band(r1,z,1,1e3,"V(inoise)")*1e9 for z in st])
def xx(a):
    r=lt.alt(f"{D2}/{N[a[1]]}.cir",*a[2],name=a[0]); return a[0],[(float(r["V(onoise)"][z][0])*1e9,float(np.interp(1e7,r.x[z],r["V(inoise)"][z]))*1e9,float(r["V(inoise)"][z][0])*1e9,float(np.sqrt(np.trapezoid(r["V(onoise)"][z]**2,r.x[z])))*1e6) for z in r.steps()]
with TP(3) as p: print(*p.map(xx,[("n1",0,[(" 1p"," 4p")]),("n2",1,[("W=20u L=1u","W=80u L=4u")]),("n3",1,[("10k","5k"),("W=20u","W=40u"),("0.705","0.7")])]),sep="\n")
F,ax=plt.subplots(1,2,figsize=(6.9,2.6)); x=ax[0]
for z,c,l in zip(r0.steps(),(B,O,G),("1 kΩ","10 kΩ","100 kΩ")): x.loglog(r0.x[z],r0["V(onoise)"][z]*1e9,color=c,lw=2,label=l)
x.legend(frameon=False,fontsize=8); x.set_xlim(1e4,1e10); x.set_ylim(.1,100); x.set_ylabel("Output noise (nV/√Hz)"); x.set_xlabel("Frequency (Hz)"); x.set_title("RC filter",fontsize=9)
x=ax[1]
for z,c,l in zip(st,(B,O),("thermal only","with flicker noise")): x.loglog(r1.x[z],r1["V(inoise)"][z]*1e9,color=c,lw=2,label=l)
x.legend(frameon=False,fontsize=8); x.set_xlim(1,1e8); x.set_ylim(1,1000); x.set_ylabel("Input noise (nV/√Hz)"); x.set_xlabel("Frequency (Hz)"); x.set_title("Amplifier",fontsize=9)
for x in ax: x.grid(color="#ececec"); x.tick_params(length=0); x.minorticks_off()
p1=done(F,"l24p")
S=[P("Turn up an amplifier with no input and you hear a hiss. That is noise, and it sets the smallest signal a circuit can handle. Every converter in the later lessons is limited by it."),
P("After this lesson you can calculate the noise of a resistor, a capacitor and a transistor, and choose the size of a sampling capacitor. You need lessons 1 and 6."),
P("1. The circuit",h2),Table([[img(TMP+"/l24a.png",W*.44),img(TMP+"/l24b.png",W*.54)]],colWidths=[W*.45,W*.55],style=[("VALIGN",(0,0),(-1,-1),"MIDDLE")]),
P("Left: the RC filter of lesson 1 with a tiny capacitor and no input signal. Right: the common-source amplifier of lesson 6. Here too the only thing we look at is noise."),
P("2. How it works",h2),
P("<b>Thermal noise.</b> The electrons in a resistor move at random, and that makes a small random voltage. It is spread evenly over all frequencies, so data sheets give it as a <b>density</b> in nV/√Hz. A MOSFET channel is also a kind of resistor, and it makes a noise current:")]
S+=eq(r"$v_R=\sqrt{4kTR}\qquad\qquad i_{D}=\sqrt{4kT\cdot\frac{2}{3}g_m}\qquad\qquad 4kT=1.66\times 10^{-20}\ \mathrm{J\ at\ 27\,^\circ C}$",11.5)
S+=[P("A number to remember: <b>1 kΩ makes 4 nV/√Hz</b>. Noise sources add as squares, not directly: 3 nV and 4 nV together give 5 nV."),
P("<b>From density to volts.</b> The total noise is the density times the square root of the bandwidth. For one RC pole the effective bandwidth is π/2 times the pole frequency. For the RC filter something surprising happens. A larger R makes more noise, but it also lowers the bandwidth by the same factor. R cancels:")]
S+=eq(r"$v_{total}=\sqrt{4kTR\times\frac{\pi}{2}\cdot\frac{1}{2\pi RC}}=\sqrt{\dfrac{kT}{C}}$",12)
S+=[P("This is called <b>kT/C noise</b>. Only the capacitor counts. Whenever a circuit stores a voltage on a capacitor, this noise is stored with it."),
P("<b>Flicker noise</b>, or 1/f noise, comes from traps at the surface of the MOSFET. It grows at low frequency. The frequency where it equals the thermal noise is the <b>corner frequency</b>. A larger gate area W × L reduces it."),
P("<b>Input noise.</b> To compare amplifiers, divide the output noise by the gain. The result is the noise that a perfect amplifier would need at its input."),
P("3. Worked example",h2),P("<b>The filter:</b>")]
S+=eq(r"$v_{total}=\sqrt{\dfrac{1.38\times 10^{-23}\times 300}{1\,\mathrm{pF}}}=64\,\mathrm{\mu V}$",11.5)
S+=[P("<b>The amplifier:</b> g_{m} = 0.77 mS and RD = 10 kΩ. Referred to the input, M1 gives 3.8 nV/√Hz and RD gives 12.9 nV / 7.7 = 1.7 nV/√Hz:")]
S+=eq(r"$v_{in}=\sqrt{\dfrac{4kT\cdot\frac{2}{3}}{g_m}+\dfrac{4kT}{R_D\,g_m^2}}=\sqrt{3.8^2+1.7^2}=4.2\,\mathrm{nV/\sqrt{Hz}}$",11.5)
S+=[P("The transistor dominates, and that is what you want. Its gain makes the noise of everything behind it less important."),
P("4. Simulate it",h2)]+files([(N[0],"Noise of the filter for R = 1, 10 and 100 kΩ"),(N[1],"Amplifier without and with flicker noise"),(N[2],"Operating point, for g_{m}")])
S+=steps(["Run `rc_noise.asc` and plot `V(onoise)`. This is the density at the output.","Open the log with Ctrl+L. The line `vn` is the total noise in volts for each R. All three are the same.","Run `amplifier_noise.asc` and plot `V(inoise)`, the noise referred to the input. The run with KF = 1e-25 includes flicker noise. The QSPICE file uses KF = 3.747e-29, because QSPICE has another flicker noise formula.","In LTspice you can also hold Ctrl and click the name of a noise curve to see the total."])
to=lambda r,z:float(np.sqrt(np.trapezoid(r["V(onoise)"][z]**2,r.x[z])))*1e6
nin=lambda z,f0:float(np.interp(f0,r1.x[z],r1["V(inoise)"][z]))*1e9
S+=[shot(p1,head=SEE,cap="<b>Left:</b> a larger R gives a higher density but a smaller bandwidth. The total is the same. <b>Right:</b> flicker noise rises at low frequency.")]
S+=tab([["Quantity","By hand","Simulated"],["Filter, density for 1 kΩ","4.1 nV/√Hz",f"{r0['V(onoise)'][r0.steps()[0]][0]*1e9:.1f} nV/√Hz"],["Filter, total noise for 1, 10, 100 kΩ","64 µV"," / ".join(f"{to(r0,z):.1f}" for z in r0.steps())+" µV"],["Amplifier, input noise at 10 MHz","4.2 nV/√Hz",f"{nin(st[0],1e7):.1f} nV/√Hz"],["Amplifier, input noise at 1 kHz with flicker","",f"{nin(st[1],1e3):.0f} nV/√Hz"],["Flicker corner frequency","","about 34 kHz"],["Amplifier, total output noise","",f"{to(r1,st[0]):.0f} µV"]],(.46,.22,.32))
S+=[P("<b>Does flicker noise matter?</b> For this 17 MHz amplifier it changes the total output noise by only 1%. For a slow signal it is everything: in the band from 1 Hz to 1 kHz the input noise is 2.0 µV with flicker noise and 0.13 µV without."),
P("<b>Choosing a capacitor.</b> A sine wave of 1 V peak to peak has 0.354 V rms. SNR means signal-to-noise ratio, and each bit of a converter needs about 6 dB:")]
S+=tab([["Capacitor","kT/C noise","SNR for 1 V peak to peak","Good for about"]]+[[c,f"{1e6*np.sqrt(k/v):.0f} µV" if v<5e-12 else f"{1e6*np.sqrt(k/v):.1f} µV",f"{20*np.log10(.35355/np.sqrt(k/v)):.0f} dB",f"{int((20*np.log10(.35355/np.sqrt(k/v))-1.76)/6.02)} bits"] for c,v in(("0.1 pF",1e-13),("1 pF",1e-12),("10 pF",1e-11),("100 pF",1e-10))],(.2,.22,.33,.25))
S+=[P("Ten times more capacitance buys only 10 dB. It also needs ten times more current to drive. This is why accurate converters use more power."),
P("<b>If your result is different:</b> if the total noise for 1 kΩ is too small, the sweep ends too early. It must go to 100 GHz, far above the 159 MHz pole.")]
S+=ex(["What is the noise density of a 100 kΩ resistor? Start from the number to remember.","How much noise is on a 4 pF sampling capacitor?","A 12-bit converter has a 1 V range. How large is one step, and is 64 µV of noise acceptable?","W and L of M1 are both made four times larger. What happens to the flicker noise at 1 Hz, and to the thermal noise?","You want to halve the thermal noise voltage of M1. By what factor must g_{m} grow, and what does that cost?","Two amplifier stages each have a gain of 10 and an input noise of 5 nV/√Hz. What is the input noise of the chain?"])
S+=[P("Key points",h2),P("1 kΩ makes 4 nV/√Hz. A capacitor always holds √(kT/C) of noise, which is 64 µV for 1 pF. More g_{m} lowers thermal noise, and more gate area lowers flicker noise. Put the gain first.")]
A=["√100 = 10 times more than 1 kΩ: <b>41 nV/√Hz</b>.","Half of the value for 1 pF: <b>32 µV</b>. The simulation gives 32.2 µV.","One step is 1 V/4096 = 244 µV. The noise is about a quarter of a step, so it is <b>acceptable</b>, but there is not much room for other noise.","The area is 16 times larger, so the flicker noise falls <b>by 4</b>. The simulation gives 190 instead of 761 nV/√Hz. W/L and g_{m} are the same, so the <b>thermal noise stays</b>.","<b>By 4</b>, because noise goes with 1/√g_{m}. With the same V_{ov} that costs four times the current.","The second stage counts only 5/10 = 0.5 nV. √(5^{2} + 0.5^{2}) = <b>5.02 nV/√Hz</b>. The first stage decides."]
if __name__=="__main__": build(24,SL,"Noise","Inside the op amp. About 60 minutes.",S,A,[qs("all three schematics and their `.cir` copies ran and gave the same results. The answers to exercises 2 and 4 were checked with extra runs."),QS])
