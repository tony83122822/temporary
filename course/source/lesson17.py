from tpl import *; from ota import ota; import lt,numpy as np
from concurrent.futures import ThreadPoolExecutor as TP
SL="five-transistor-ota"; D2=outdir(17,SL)
def buf(title,vp,*d,show="input"):
    s=ota(title,*d,tail="m",vp=vp,vn=None,showp=show); r=s.put("res","RF","A",(640,352),"1",show="1 Ω feedback"); s.w((640,352-16),r["A"]); s.net((640,336),"o1","up"); s.w(r["B"],(640,448)); s.net((640,448),"inn","down"); return s
AC=(".ac dec 50 1k 1G",".meas ac a0 FIND mag(V(o1)) AT=1k",".meas ac f3db WHEN mag(V(o1))=a0/sqrt(2) FALL=1",".meas ac gbw WHEN mag(V(o1))=1 FALL=1")
N=["ota_op","ota_gain","ota_common_mode","ota_buffer_step","ota_buffer_range"]
C=[ota("Five-transistor OTA, operating point",".op",".options logopinfo",tail="m",vp="1.0"),ota("Five-transistor OTA, gain",*AC,tail="m",shown="1.0 V"),ota("Five-transistor OTA, common-mode gain",".ac dec 10 1k 1G",".meas ac acm FIND mag(V(o1)) AT=1k",tail="m",vn="1.0 AC 1",shown="1.0 V\n+ signal"),
buf("OTA as a buffer, step","PULSE(1.0 1.4 50n 0.1n 0.1n 150n 400n)",".tran 0 400n 0 0.2n",".meas tran t1 WHEN V(o1)=1.1 RISE=1",".meas tran t2 WHEN V(o1)=1.3 RISE=1",show="1.0 to 1.4 V"),buf("OTA as a buffer, input range","1.0",".dc VP 0 1.8 0.005")]
for s,n in zip(C,N): s.save(f"{D2}/{n}")
C[1].fig(TMP+"/l17a.png",5.8,fs=9)
R=lt.both(D2,N); db=lambda r,k:10**(r.m[k][0]/20); m=R[N[1]].m; a0=db(R[N[1]],"a0"); cm=db(R[N[2]],"acm"); q=R[N[3]].m; sr=.2/(q["t2"]-q["t1"])/1e6; Q=lt.op(R[N[0]]); print(a0,m,cm,20*np.log10(a0/cm),"SR",sr); print({k:(v["Id"],v["Vgs"],v["Vds"],v["Vdsat"],v["Vth"],v["Gm"],v["Gds"]) for k,v in Q.items()})
F,x=fig("a",h=2.5); r=R[N[1]]; x.semilogx(r.x,20*np.log10(abs(r["V(o1)"])),color=B,lw=2); mark(x,m["f3db"],20*np.log10(a0)-3,f"{m['f3db']/1e3:.0f} kHz",(8,4)); mark(x,m["gbw"],0,f"gain 1 at {m['gbw']/1e6:.0f} MHz",(8,5)); x.set_xlim(1e3,1e9); x.set_ylim(-30,50); x.set_xticks([1e3,1e4,1e5,1e6,1e7,1e8,1e9],["1k","10k","100k","1M","10M","100M","1G"]); x.set_xlabel("Frequency (Hz)"); x.set_ylabel("Gain (dB)"); p1=done(F,"l17b")
F,ax=plt.subplots(1,2,figsize=(6.7,2.5)); r=R[N[3]]; ax[0].plot(r.x*1e9,r["V(inp)"],color=GR,lw=1.3); ax[0].plot(r.x*1e9,r["V(o1)"],color=B,lw=2); ax[0].set_xlabel("Time (ns)"); ax[0].set_ylabel("Voltage (V)"); ax[0].set_title("Step response",fontsize=9.5,loc="left"); ax[0].set_xlim(0,400)
r=R[N[4]]; ax[1].plot([0,1.8],[0,1.8],color=GR,lw=1.2,ls="--"); ax[1].plot(r.x,r["V(o1)"],color=B,lw=2); ax[1].set_xlabel("Input (V)"); ax[1].set_title("Output against input",fontsize=9.5,loc="left"); ax[1].set_xlim(0,1.8); ax[1].set_ylim(0,1.8)
for y in ax: y.grid(color="#ececec"); y.tick_params(length=0)
p2=done(F,"l17c"); e=r["V(o1)"]-r.x; print("err",[(v,round(float(np.interp(v,r.x,e))*1e3,1)) for v in(.6,.7,.8,.9,1,1.1,1.2,1.4,1.5,1.6,1.7)])
f=D2+"/ota_gain.cir"
with TP(3) as p: J=[p.submit(lt.alt,f,("@IB","IB * 100u"),name="i1"),p.submit(lt.alt,f,("@CL","CL * 4p"),name="i2")]; print("EX",[(db(j.result(),"a0"),j.result().m["gbw"]/1e6) for j in J])
S=[P("Replace the ideal tail of lesson 16 by a mirror transistor and add a load capacitor. The result is a complete amplifier made of five transistors, known as the five-transistor OTA. It is used as it stands in many chips, and it is the first stage of the op amp in lesson 19."),
P("After this lesson you can design an OTA from a specification: gain, bandwidth, slew rate and input range. You need lesson 16."),
P("1. The circuit",h2),img(TMP+"/l17a.png",W*.8),P("M1 to M4 are the pair and its mirror load, all with W/L = 20. M5 is the tail. It copies the bias current from MB. OTA stands for operational transconductance amplifier: a voltage difference goes in and a <b>current</b> comes out."),
P("2. How it works",h2),P("The OTA turns the input difference into a current g_{m1}v_{d}. At low frequency this current flows into the output resistance, at high frequency into the load capacitor. Two simple formulas follow:")]
S+=eq(r"$A_0=\dfrac{g_{m1}}{g_{ds2}+g_{ds4}}\qquad\qquad GBW=\dfrac{g_{m1}}{2\pi C_L}$")
S+=[P("GBW is the frequency where the gain reaches 1. The output resistance is not in this formula, just as in lesson 10. To make an OTA faster you need more g_{m} or a smaller load."),
P("<b>Slew rate.</b> When the input difference is large, the pair steers the whole tail current to one side. The output can then deliver no more than I_{5}, and the voltage on C_{L} moves along a straight line, however large the input is:")]
S+=eq(r"$SR=\dfrac{I_5}{C_L}\qquad\qquad \dfrac{SR}{2\pi\,GBW}=\dfrac{I_5}{g_{m1}}=V_{OV1}$")
S+=[P("The second formula is useful. Once GBW is fixed, only a larger overdrive in the input pair gives more slew rate."),
P("<b>Input range.</b> The inputs must be high enough to leave V_{OV5} across M5, and low enough to keep M1 in saturation:")]
S+=eq(r"$V_{GS1}+V_{OV5}\;<\;V_{in}\;<\;V_x+V_{TH1}$")
S+=[P("3. Worked example",h2),P("The bias is 50 µA. M5 has less V_{DS} than MB, so it delivers 48 µA. Each side gets 24 µA, and g_{m1} = 0.42 mS as in lesson 16. With C_{L} = 2 pF:")]
S+=eq(r"$A_0=94\qquad GBW=\dfrac{0.42\ \mathrm{mS}}{2\pi\times2\ \mathrm{pF}}=33\ \mathrm{MHz}\qquad SR=\dfrac{48\ \mathrm{\mu A}}{2\ \mathrm{pF}}=24\ \mathrm{V/\mu s}$",11.8)
S+=[P("For the input range, the lower limit is about 0.67 + 0.23 = 0.9 V. The upper limit is 1.11 + 0.6 = 1.7 V."),
P("4. Simulate it",h2)]+files([(N[0],"Bias of all six transistors"),(N[1],"Gain and GBW"),(N[2],"Common-mode gain"),(N[3],"Buffer, 0.4 V step"),(N[4],"Buffer, input from 0 to 1.8 V")])
S+=steps(["Run `ota_op.asc`. For each transistor check that `Vds` is above `Vdsat`. M5 has the least margin.","Run `ota_gain.asc`. The log gives the gain, the −3 dB frequency and `gbw`.","Run `ota_common_mode.asc`. Divide the two gains to get the CMRR.","In the two buffer files, a 1 Ω resistor connects the output to the inverting input. This is negative feedback with a gain of 1."])
S+=[shot(p1,head=SEE,cap="<b>Gain with 2 pF.</b>"),shot(p2,"<b>The OTA as a buffer.</b> On the left it slews along a straight line and then settles.")]
S+=tab([["Quantity","By hand","Simulated"],["Low-frequency gain","94",f"{a0:.1f}"],["GBW","33 MHz",f"{m['gbw']/1e6:.1f} MHz"],["−3 dB frequency","355 kHz",f"{m['f3db']/1e3:.0f} kHz"],["Slew rate","24 V/µs",f"{sr:.0f} V/µs"],["CMRR","",f"{20*np.log10(a0/cm):.0f} dB"],["Input range","0.9 to 1.7 V","see below"]],(.4,.3,.3))
S+=[P("The simulated GBW and slew rate are a little lower, because the transistors add about 0.1 pF and because the slewing already slows down near the end."),
P("The buffer follows its input within 6 mV from 0.5 V to 1.6 V. That is wider than the 0.9 V limit by hand. Between 0.5 and 0.9 V, M5 leaves saturation and the tail current shrinks. The circuit still follows, but it is slower and its CMRR is worse. Below 0.5 V M1 turns off."),
P("The error of a few millivolts comes from the low gain: 1/94 is about 1%. That is why an op amp needs a second stage."),
P("<b>If your result is different:</b> if the step response is stuck, check that `inn` is connected to `o1` and that there is no VN source left.")]
S+=ex(["You need GBW = 50 MHz with a 1 pF load. What g_{m1} is required? With V_{OV} = 0.12 V, what tail current is that?","What slew rate does that design have?","Double the bias current to 100 µA. How do gain and GBW change?","Double the load capacitor. Which of these change: gain, GBW, slew rate?","You need to handle inputs near 0 V. How would you change the circuit?","The load is 10 kΩ to ground. Can this OTA drive it?"])
S+=[P("Key points",h2),P("An OTA has GBW = g_{m1}/(2πC_{L}) and a slew rate of I_{5}/C_{L}. Its load capacitor sets the speed and also keeps it stable. The gain is limited to about 100, and the input range by the tail and the threshold.")]
A=["g_{m1} = 2π × 50 MHz × 1 pF = <b>0.31 mS</b>. Each side needs 0.31 × 0.12/2 = 19 µA, so the tail is <b>38 µA</b>.","38 µA/1 pF = <b>38 V/µs</b>, which equals 2π × 50 MHz × 0.12 V.","g_{m} grows by √2 and g_{ds} doubles. The gain falls to <b>67</b> and GBW rises to <b>45 MHz</b>.","The gain does <b>not change</b>. GBW and slew rate are both <b>halved</b>, to 16 MHz and 12 V/µs.","Use a <b>PMOS input pair</b> with an NMOS mirror. Everything is upside down, so the input range includes 0 V. Lesson 23 does this.","<b>No.</b> The tail current of 48 µA gives only 0.48 V across 10 kΩ, and the gain would fall to 0.42 mS × 9.6 kΩ = 4."]
if __name__=="__main__": build(17,SL,"Five-transistor amplifier (OTA)","Inside the op amp. About 60 minutes.",S,A,[qs("all five schematics and their `.cir` copies ran and gave the same results. The answers to exercises 3 and 4 were checked with extra runs, except the slew rate."),QS])
