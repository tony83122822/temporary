import sys
from tpl import *; from dig import *; import lt,numpy as np
from concurrent.futures import ThreadPoolExecutor as TP
SL="sample-and-hold"; D2=outdir(36,SL)
def mk(title,vin,sh,ck,shck,*d,tg=False):
    s=Sch(title); y=176; v=s.put("voltage","VIN","+",(16,y+48),vin,show=sh); s.gnd(v["-"]); s.w((16,y+48),(16,y)); s.net((16,y),"in","up"); xo=288
    m=s.add("nmos4","M1",xo-64,y-48,"N1 W=10u L=0.2u","R90",show="10/0.2"); a,b=m["S"],m["D"]; m.show=""; m.nm=""
    s.w((16,y),a); s.w(b,(xo+64,y)); s.w(m["B"],(m["B"][0],y+24)); s.gnd((m["B"][0],y+24)); s.net(m["G"],"clk","up"); 
    if tg:
        z=y+144; p=s.add("pmos4","M2",xo-64,z+48,"P1 W=10u L=0.2u","M270",show="10/0.2"); p.show="";p.nm=""; l,r=sorted((p["S"],p["D"]))
        s.w(l,(l[0]-32,z)); s.w((l[0]-32,z),(l[0]-32,y)); s.w(r,(r[0]+32,z)); s.w((r[0]+32,z),(r[0]+32,y)); s.w(p["B"],(p["B"][0],z-24)); s.net((p["B"][0],z-24),"vdd","up"); s.net(p["G"],"clkb","down")
    c=cap(s,"CH",xo+64,y+48,"1p"); s.w((xo+64,y),(xo+64,y+48)); s.net((xo+64,y),"out","up")
    src(s,"VCK",464,y+48,"clk",ck,shck)
    if tg: src(s,"VCKB",464,y+208,"clkb",ck.replace("1.8 0","0 1.8"),"inverse clock"); src(s,"VDD",640,y+48,"vdd","1.8","1.8 V")
    s.d(*([N1,P1] if tg else [N1])); s.d(*d); return s
MK=lambda tg:[(200,100,200,100,"none","M1  10/0.2")]+([(200,366,200,366,"none","M2  10/0.2")] if tg else [])
SIN="SINE(0.6 0.4 1meg)"; CK="PULSE(0 1.8 0 0.2n 0.2n 49.8n 100n)"; FALL="PULSE(1.8 0 20n 0.2n 0.2n 1 2)"
ST=("[X]",)
EM=(".tran 0 40n 0 0.02n",".meas tran held FIND V(out) AT=35n",".meas tran err PARAM held-VIN",".step param VIN 0.2 1.6 0.2")
C1=mk("Lesson 36: sample and hold with one NMOS switch",SIN,"1 MHz sine",CK,"10 MHz",".tran 0 2u 0 0.5n")
C2=mk("Lesson 36: error of one NMOS switch","{VIN}","VIN",FALL,"falling edge",*EM)
C3=mk("Lesson 36: error of a transmission gate","{VIN}","VIN",FALL,"falling edge",*EM,tg=True)
N=["sample_hold","switch_error_nmos","switch_error_tgate"]
for n,c in zip(N,(C1,C2,C3)): c.save(D2+"/"+n)
C1.fig(TMP+"/l36a.png",5.2,marks=MK(0)); C3.fig(TMP+"/l36b.png",5.6,marks=MK(1))
if __name__!="__main__": raise SystemExit
R=lt.both(D2,N)
VI=np.arange(.2,1.7,.2)
def held(z,at=35e-9): return np.array([float(np.interp(at,z.x[s],z["V(out)"][s])) for s in z.steps()])
def err(z): return (held(z)-VI)*1e3
def pre(z): return held(z,19.9e-9)
EN,ET=err(R[N[1]]),err(R[N[2]])
if "chk" in sys.argv:
    print(EN.round(2),pre(R[N[1]]).round(3),ET.round(2),sep="\n"); c=D2+"/"+N[1]+".cir"
    for k,a in dict(c10=[(" 1p"," 10p")],w2=[("W=10u","W=2u")],w2c10=[("W=2u","W=2u")]).items():
        try: print(k,err(lt.alt(c,*a,name="x36"+k)).round(2))
        except Exception as e: print(k,e)
    print(lt.alt(D2+"/"+N[0]+".cir",(" 1p"," 200p"),name="x36t")["V(out)"][-50:])
r=R[N[0]]; T=r.x*1e6; F,x=fig("s",h=2.5); x.plot(T,r["V(in)"],color=GR,lw=1.4,label="in"); x.plot(T,r["V(out)"],color=B,lw=1.9,label="out"); x.set_xlim(0,1.2); x.set_xlabel("Time (µs)"); x.set_ylabel("Voltage (V)"); x.legend(frameon=False,loc="lower left"); p1=done(F,"l36p")
F,x=fig("s",h=2.3); x.plot(VI,EN,"o-",color=O,lw=1.9,ms=4,label="one NMOS"); x.plot(VI,ET,"o-",color=B,lw=1.9,ms=4,label="transmission gate"); x.set_ylim(-30,5); x.set_xlabel("Input voltage (V)"); x.set_ylabel("Error (mV)"); x.annotate("NMOS stops conducting",(1.03,-28),(1.1,-26),fontsize=8.5,color=O); x.legend(frameon=False,loc="lower left"); p2=done(F,"l36e")
S=[P("An analog-to-digital converter needs time to measure a voltage. During that time the voltage must stand still. A sample and hold takes a quick picture of the signal and keeps it. It is the door between the analog and the digital world, and it is only a switch and a capacitor."),
P("After this lesson you can choose the size of the switch and the capacitor, and you know the three errors of a MOSFET switch. You need lessons 3 and 28."),
P("1. The circuit",h2),img(TMP+"/l36a.png",W*.8),
P("The transistor M1 is a switch between the input and the hold capacitor CH. When `clk` is 1.8 V the switch is closed and the output follows the input: the circuit <b>tracks</b>. When `clk` is 0 V the switch is open and the capacitor <b>holds</b> the last value."),
P("2. How it works",h2),
P("<b>The switch has a resistance.</b> A closed MOSFET works in the triode region. With almost no voltage across it, it is a resistor, and with CH it forms the RC circuit of lesson 1:")]
S+=eq(r"$R_{ON}=\frac{1}{K_P\frac{W}{L}\,(V_{DD}-V_{IN}-V_T)}\qquad\qquad \tau=R_{ON}\,C_H$",13)
S+=[P("<b>Error 1: high inputs.</b> When VIN comes close to VDD − VT, the resistance becomes infinite. An NMOS alone cannot pass voltages near VDD."),
P("<b>Error 2: charge.</b> The closed switch has a layer of electrons under its gate. When it opens, they must go somewhere, and about half of them go onto CH. This is <b>charge injection</b>. The falling clock also pulls the output down through the overlap capacitance of the gate, which is <b>clock feedthrough</b>:")]
S+=eq(r"$\Delta V\approx-\frac{\frac{1}{2}WLC_{ox}(V_{DD}-V_{IN}-V_T)\;+\;C_{ov}(V_{IN}+V_T)}{C_H}$",13)
S+=[P("<b>Error 3: noise.</b> The noise of the resistor (lesson 24) is frozen on the capacitor too. Its size is √(kT/C), and it does not depend on the resistance. For 1 pF it is 64 µV."),
P("<b>The better switch.</b> Put a PMOS in parallel and drive it with the opposite clock. This is a <b>transmission gate</b>. The NMOS passes low voltages, the PMOS passes high ones, and their charges have opposite signs and partly cancel."),
img(TMP+"/l36b.png",W*.8),
P("3. Worked example",h2),P("Take VIN = 0.6 V, W/L = 10/0.2 and CH = 1 pF. With the body effect VT is about 0.63 V."),
P("<b>Speed:</b> RON = 1/(170 µA/V² × 50 × 0.57 V) = 206 Ω, so τ = 0.21 ns. For 10 bits the error must be below 1/1000, which takes 7τ = <b>1.4 ns</b>. We have 50 ns."),
P("<b>Charge:</b> the gate capacitance is 10 × 0.2 µm² × 8.6 fF/µm² = 17 fF. Half of the channel charge is 8.6 fF × 0.57 V = 4.9 fC. The overlap adds 3 fF × 1.23 V = 3.7 fC. Together ΔV = −8.6 fC/1 pF = <b>−9 mV</b>."),
P("4. Simulate it",h2)]+files([(N[0],"A 1 MHz sine, sampled at 10 MHz"),(N[1],"Error for inputs from 0.2 to 1.6 V"),(N[2],"The same with a transmission gate")])
S+=steps(["Run `sample_hold.asc`. Plot `V(in)` and `V(out)`.","Zoom in at 50 ns, where the clock falls. You see a small step down. That is the charge.","Run `switch_error_nmos.asc` and then `switch_error_tgate.asc`. Choose View, SPICE Error Log to read `err` for every input voltage."])
S+=[shot(p1,head=SEE,cap="<b>Track and hold.</b> The output follows the input for 50 ns and then stands still for 50 ns."),
shot(p2,cap="<b>Error of the held value.</b> The single NMOS fails above 1 V. The transmission gate works for every input.")]
S+=tab([["Quantity at 0.6 V","By hand","Simulated"],["Error, one NMOS","−9 mV",f"−{-EN[2]:.0f} mV"],["Error, transmission gate","smaller",f"−{-ET[2]:.1f} mV"],["Highest voltage an NMOS can pass","about 1.1 V",f"{pre(R[N[1]])[-1]:.2f} V"]],(.45,.27,.28))
S+=[P("The formula is only an estimate, and our simple transistor model also counts the charge only roughly. Trust the direction and the size of the error, not the last millivolt."),
P("<b>If your result is different:</b> if both switches give the same error, check that the PMOS gets the inverse clock `clkb`. If the output never moves, the NMOS body is not connected to ground.")]
S+=ex(["Make CH ten times larger. What happens to the error and to the speed?","Go back to 1 pF and make W five times smaller. What happens now?","Look at the last two answers. Can you win speed and accuracy at the same time?","An 8-bit converter with a 1.8 V range has steps of 7 mV. Is the single NMOS good enough at 0.6 V?","How large must CH be so that the noise √(kT/C) is 20 µV?","The held voltage falls because of a leakage current of 1 pA. How much does it lose on 1 pF in 1 µs, and in 1 s?"])
S+=[P("Key points",h2),P("A sample and hold is a switch and a capacitor. A bigger switch is faster and injects more charge. A bigger capacitor is quieter and slower. A transmission gate passes the full range and cancels part of the charge.")]
A=["The error falls to about a tenth (<b>−1.2 mV</b> in the simulation), and the circuit is <b>ten times slower</b>, with τ = 2.1 ns.","The error falls to about a fifth (<b>−2.5 mV</b>), and the circuit is <b>five times slower</b>.","<b>No.</b> The error multiplied by τ stays nearly the same whatever W and CH are. Only a shorter channel, cancellation or a cleverer circuit helps.","<b>No.</b> 12 mV is more than one step. A constant error would only be an offset. But the error changes with the input, from −14 to −9 mV, and that bends the characteristic.","C = kT/V² = 4.14 × 10^{−21}/(20 µV)² = <b>10 pF</b>.","ΔV = I·t/C = <b>1 µV</b> after 1 µs, but <b>1 V</b> after 1 s. An analog memory forgets."]
if __name__=="__main__": build(36,SL,"Sample and hold","Mixed-signal circuits. About 60 minutes.",S,A,[qs("all three schematics and their `.cir` copies ran and gave the same results. The answers to exercises 1 and 2 were checked with extra runs."),QS])
