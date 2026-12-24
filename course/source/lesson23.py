from tpl import *; from sch import Sch; from models import *; import lt,numpy as np
from concurrent.futures import ThreadPoolExecutor as TP
SL="folded-cascode"; D2=outdir(23,SL)
def mk(title,vp,sh,mode,*d):
    s=Sch(title); m=lambda n,k,p,at,w,rot="R0":s.put(k,n,p,at,f"{'P1' if k[0]=='p' else 'N1'} W={w}u L=1u",rot,show=f"{w}/1")
    i=s.put("current","IT","+",(240,24),"50u",show="50 µA"); s.w((240,0),i["+"]); s.w(i["-"],(240,128)); s.w((160,128),(320,128)); s.net((288,128),"t","up")
    a=m("M1","pmos","S",(160,144),60,"M180"); b=m("M2","pmos","S",(320,144),60,"R180"); s.w((160,128),a["S"]); s.w((320,128),b["S"])
    s.w(a["G"],(96,160)); s.net((96,160),"inp","left"); s.w(b["G"],(384,160)); s.net((384,160),"inn","up")
    for q,n in((a,"f1"),(b,"f2")): p=(q["D"][0],272); s.w(q["D"],p); s.net(p,n,"down")
    s.w((240,0),(720,0)); s.net((560,0),"vdd","up")
    i=s.put("current","IB","+",(416,24),"50u",show="50 µA"); s.w((416,0),i["+"]); e=m("MB","nmos","D",(416,432),20,"M0"); s.w(i["-"],e["D"]); s.w((416,400),(480,400),(480,512)); s.net((480,400),"bn","right"); s.gnd(e["S"])
    f=m("M3","nmos","D",(576,432),20); s.w(e["G"],f["G"]); s.gnd(f["S"]); g=m("M4","nmos","D",(736,432),20,"M0"); s.w(g["G"],(800,512)); s.net((800,512),"bn","right"); s.gnd(g["S"])
    h=m("M5","nmos4","D",(576,272),20); k=m("M6","nmos4","D",(736,272),20,"M0"); h.show=k.show=""; s.w(h["S"],f["D"]); s.w(k["S"],g["D"]); s.w(h["B"],k["B"]); s.w((656,h["B"][1]),(656,336)); s.gnd((656,336))
    s.net((576,400),"f1","right"); s.net((736,400),"f2","left"); 
    for q,x,z in((h,512,"left"),(k,800,"right")): s.w(q["G"],(x,q["G"][1])); s.net((x,q["G"][1]),"bc",z)
    u=m("M7","pmos","S",(576,16),60,"R180"); v=m("M8","pmos","S",(736,16),60,"M180"); s.w((720,0),(736,0),v["S"]); s.w((576,0),u["S"]); s.w(u["G"],v["G"]); s.w((656,32),(656,240),(576,240))
    o=m("M9","pmos","S",(576,128),60,"M180"); w=m("M10","pmos","S",(736,128),60,"R180"); s.w(u["D"],o["S"]); s.w(v["D"],w["S"]); s.w(o["D"],h["D"]); s.w(w["D"],k["D"]); s.net((576,120),"y1","left"); s.net((736,120),"y2","right"); s.net((576,248),"x","left")
    for q,x,z in((o,512,"left"),(w,800,"right")): s.w(q["G"],(x,q["G"][1])); s.net((x,q["G"][1]),"bp",z)
    s.w((736,240),(896,240)); c=s.put("cap","CL","A",(864,264),"2p",show="2 pF"); s.w((864,240),c["A"]); s.gnd(c["B"]); s.net((896,240),"out")
    for n,X,y,net,vv,hh in(("VDD",1008,24,"vdd","1.8","1.8 V"),("VP",1008,184,"inp",vp,sh),("VC1",1008,344,"bc","1.0","1.0 V"),("VC2",1152,344,"bp","0.75","0.75 V")): z=s.put("voltage",n,"+",(X,y),vv,show=hh); s.net(z["+"],net,"up"); s.gnd(z["-"])
    x=1152
    if mode=="servo": l=s.put("ind","LFB","A",(x,24),"1G",show="1 GH"); s.net(l["A"],"out","up"); c=s.put("cap","CFB","A",(x,152),"1",show="1 F"); s.w(l["B"],c["A"]); s.net((x,136),"inn","right"); y=(x,248); s.w(c["B"],y); s.gnd(y)
    else: r=s.put("res","RF","A",(x,24),"1",show="1 Ω"); s.net(r["A"],"out","up"); s.net(r["B"],"inn","down")
    s.d(*d,".nodeset V(out)=0.7 V(x)=1.1 V(f1)=0.3 V(f2)=0.3 V(y1)=1.5 V(y2)=1.5 V(t)=1.4",N1,P1); return s
N=["folded_op","folded_gain","folded_step"]
C=[mk("Folded cascode op amp, operating point","0.7","0.7 V","servo",".op",".options logopinfo"),mk("Folded cascode op amp, open-loop gain","0.7 AC 1","0.7 V\n+ signal","servo",".ac dec 50 1 1G",".meas ac a0 FIND mag(V(out)) AT=1",".meas ac fu WHEN mag(V(out))=1 FALL=1"),
 mk("Folded cascode op amp as a buffer","PULSE(0.5 1.1 20n 0.1n 0.1n 100n 1u)","0.6 V step","r",".tran 0 220n 0 0.05n",".meas tran t1 WHEN V(out)=0.6 RISE=1",".meas tran t2 WHEN V(out)=0.8 RISE=1",".meas tran t3 WHEN V(out)=1.0 FALL=1",".meas tran t4 WHEN V(out)=0.8 FALL=1")]
for s,n in zip(C,N): s.save(f"{D2}/{n}")
C[1].fig(TMP+"/l23a.png",7.2,fs=8)
if __name__!="__main__": raise SystemExit
R=lt.both(D2,N); q=lt.op(R[N[0]]); print({k:{a:b for a,b in v.items() if a in("Id","Vgs","Vds","Vdsat","Gm","Gds","Gmb")} for k,v in q.items()}); r=R[N[0]]; print({k:round(float(r[f"V({k})"][0]),3) for k in("out","inn","f1","f2","x","y1","y2","t","bn")})
def pm(f,h): ph=np.degrees(np.unwrap(np.angle(h))); ph-=round(ph[0]/360)*360; fu=np.exp(np.interp(0,-np.log(abs(h)),np.log(f))); return fu,180+np.interp(fu,f,ph),abs(h[0]),ph
r=R[N[1]]; fu,p_,a0,ph=pm(r.x,r["V(out)"]); print(fu,p_,a0,20*np.log10(a0)); m={k:v[0] if isinstance(v,tuple) else v for k,v in R[N[2]].m.items()}; SR=[.2/(m["t2"]-m["t1"])/1e6,.2/(m["t4"]-m["t3"])/1e6]; print(SR)
def xx(a): r=lt.alt(f"{D2}/{N[1]}.cir",*a[1],name=a[0]); z=pm(r.x,r["V(out)"]); return a[0],z[0]/1e6,z[1],20*np.log10(z[2])
with TP(3) as p: print("EX",list(p.map(xx,[("c1",[("@CL","CL * 4p")]),("c2",[("@CL","CL * 0.5p")]),("c3",[(".ac","RL out 0 100k\n.ac")])])))

F,ax=plt.subplots(2,1,figsize=(6.7,3.5),sharex=True); r=R[N[1]]; ax[0].semilogx(r.x,20*np.log10(abs(r["V(out)"])),color=B,lw=2); ax[1].semilogx(r.x,ph,color=B,lw=2); ax[0].axhline(0,color=GR,lw=1); ax[1].axhline(-180,color=GR,ls="--",lw=1); mark(ax[0],fu,0,f"{fu/1e6:.1f} MHz",(8,5)); ax[1].plot([fu]*2,[-180,p_-180],color=B,lw=1.3); mark(ax[1],fu,p_-180,f"{p_:.0f}° margin",(8,3)); ax[0].set_ylim(-30,90); ax[1].set_ylim(-190,5); ax[1].set_yticks([0,-90,-180]); ax[0].set_ylabel("Gain (dB)"); ax[1].set_ylabel("Phase (°)"); ax[1].set_xlim(10,1e9); ax[1].set_xticks([10,1e3,1e5,1e7,1e9],["10","1k","100k","10M","1G"]); ax[1].set_xlabel("Frequency (Hz)")
for x in ax: x.grid(color="#ececec"); x.tick_params(length=0)
p1=done(F,"l23p"); r=R[N[2]]; F,x=fig("s",h=2.3); x.plot(r.x*1e9,r["V(inp)"],color=O,lw=1.6,label="input"); x.plot(r.x*1e9,r["V(out)"],color=B,lw=2,label="output"); x.legend(frameon=False); x.set_xlabel("Time (ns)"); x.set_ylabel("Voltage (V)"); x.set_xlim(0,220); p2=done(F,"l23s")
S=[P("The two-stage op amp needs a compensation capacitor to stay stable. Is there a way to get the same gain in a single stage? Yes: put cascodes on top of cascodes and fold the signal path. Chips use this circuit wherever the load is a capacitor, for example in converters and filters."),
P("After this lesson you can explain the word “folded”, calculate the gain from the output resistances, and say when this op amp is better than the one in lesson 19. You need lessons 10, 13 and 19."),
P("1. The circuit",h2),img(TMP+"/l23a.png",W),
P("Nodes with the same name are connected: the drains of M1 and M2 go to `f1` and `f2`. M5 and M6 are 20/1. <b>Input pair:</b> M1 and M2, this time PMOS. <b>Bottom:</b> M3 and M4 are current sinks of about 50 µA each. <b>Cascodes:</b> M5 and M6. <b>Top:</b> M7 to M10 form the wide-swing cascode mirror of lesson 13."),
P("2. How it works",h2),
P("<b>The fold.</b> M4 always pulls about 50 µA out of node `f2`. Half of it comes from M2, and the rest must come down through M6. If M2 gives 1 µA more, M6 must give 1 µA less. So the signal current runs down through M2 and then turns up through M6 to the output. That turn is the fold."),
P("<b>Why fold?</b> In the simple cascode of lesson 10 all transistors stand on one stack and share the supply voltage. Folding puts the input pair beside the stack. The inputs and the output then get more room, even at 1.8 V."),
P("<b>Gain.</b> There is only one high-resistance node, the output. Cascodes above and below make its resistance very high:")]
S+=eq(r"$A_0=g_{m1}\left(R_{up}\,\|\,R_{down}\right)\qquad R_{down}\approx\dfrac{g_{m6}+g_{mb6}}{g_{ds6}}\cdot\dfrac{1}{g_{ds2}+g_{ds4}}\qquad R_{up}\approx\dfrac{g_{m10}}{g_{ds10}}\cdot\dfrac{1}{g_{ds8}}$",11)
S+=[P("<b>Stability for free.</b> The slow pole is at the output, so the load capacitor itself is the compensation. The next pole is at `f1` and `f2`, where the resistance is only about 1/g_{m6}, so it is very fast. A larger load makes this op amp slower but <b>more</b> stable. For the two-stage op amp it was the opposite.")]
S+=eq(r"$f_u\approx\dfrac{g_{m1}}{2\pi C_L}\qquad\qquad SR\approx\dfrac{I_T}{C_L}$",11.5)
S+=[P("3. Worked example",h2),P("From the operating point: g_{m1} = 0.445 mS. For M6, (406 + 87)/2.25 = 219 and g_{ds2} + g_{ds4} = 7.0 µS, so R_{down} = 31 MΩ. For M10, 423/2.19 = 193 and g_{ds8} = 2.24 µS, so R_{up} = 86 MΩ. In parallel that is 23 MΩ.")]
S+=eq(r"$A_0=0.445\,\mathrm{mS}\times 23\,\mathrm{M}\Omega=10\,200=80\,\mathrm{dB}\qquad f_u=\dfrac{0.445\,\mathrm{mS}}{2\pi\cdot 2\,\mathrm{pF}}=35\,\mathrm{MHz}\qquad SR=\dfrac{50\,\mu A}{2\,\mathrm{pF}}=25\,\mathrm{V/\mu s}$",10.5)
S+=[P("4. Simulate it",h2)]+files([(N[0],"Operating point with g_{m} and g_{ds}"),(N[1],"Open-loop gain and phase"),(N[2],"Large step as a buffer")])
S+=steps(["Run `folded_op.asc` and open the log with Ctrl+L. Check that every V_{DS} is larger than its V_{Dsat}. For M9 the room is only 60 mV.","Run `folded_gain.asc` and plot `V(out)`.","Run `folded_step.asc` and measure the slope of both edges."])
S+=[shot(p1,head=SEE,cap="<b>Open-loop gain and phase.</b>"),shot(p2,"<b>A 0.6 V step as a buffer.</b>")]
S+=tab([["Quantity","By hand","Simulated","Two-stage op amp, lesson 19"],["DC gain","80 dB",f"{20*np.log10(a0):.0f} dB","74 dB"],["f_{u}","35 MHz",f"{fu/1e6:.1f} MHz","28.5 MHz"],["Phase margin","",f"{p_:.0f}°","60°"],["Slew rate, rising / falling","25 V/µs",f"{SR[0]:.0f} / {SR[1]:.0f} V/µs","22 / 20 V/µs"],["Supply current","150 µA","147 µA","200 µA"],["Output range, by hand","0.43 to 1.25 V","","0.23 to 1.6 V"]],(.28,.2,.22,.3))
S+=[P("More gain, more bandwidth, less current and no compensation capacitor. What is the catch? <b>The output swing is smaller</b>, because four transistors are stacked at the output. And it <b>cannot drive a resistor</b>: even 100 kΩ is tiny compared with 23 MΩ. Exercise 2 shows how bad that is."),
P("The simulated f_{u} and slew rate are a little lower than by hand, because the transistors add their own capacitance to CL."),
P("<b>If your result is different:</b> a gain below 60 dB means that one transistor has left saturation. Look for a V_{DS} below V_{Dsat} in the log, then check the bias voltages `bc` and `bp`.")]
S+=ex(["CL grows to 4 pF. What are the new f_{u} and the trend of the phase margin?","A 100 kΩ resistor is connected from the output to ground. Estimate the new gain.","M3 and M4 must carry at least the full tail current. Why? Think of a large step, when all of IT flows into one side.","Which node has the second pole? Name two ways to make it faster.","The input pair is PMOS. Can the inputs go down to 0 V? The gate may be |V_{TP}| = 0.5 V below the drain at `f1`, which sits at 0.31 V.","You must drive a 1 kΩ load with a gain of 80 dB. What would you add to this circuit?"])
S+=[P("Key points",h2),P("Folding gives cascode gain at a low supply voltage. There is one high-resistance node, so the load capacitor keeps the op amp stable. Use it for capacitive loads. For resistive loads use two stages or add an output stage.")]
A=["Half the speed: the simulation gives <b>17.1 MHz</b>. The phase margin <b>rises</b>, from 69° to 79°.","0.445 mS × 100 kΩ = 44.5, or <b>33 dB</b>. The simulation gives 32.7 dB instead of 80 dB.","If M4 carried less than IT, the extra current would have nowhere to go. M6 would turn off, `f2` would rise until M2 leaves saturation, and the amplifier would need <b>extra time to recover</b>.","Nodes <b>`f1` and `f2`</b>. Give M5 and M6 more current for a higher g_{m}, or use shorter transistors, which have less capacitance.","The lowest gate voltage is about 0.31 − 0.5 = <b>−0.19 V</b>. So yes, 0 V works. That is the main reason to choose a PMOS pair.","An <b>output stage</b>, for example the class AB stage of lesson 21 or a second gain stage with compensation."]
if __name__=="__main__": build(23,SL,"The folded cascode op amp","Inside the op amp. About 75 minutes.",S,A,[qs("all three schematics and their `.cir` copies ran and gave the same results. The answers to exercises 1 and 2 were checked with extra runs."),QS])
