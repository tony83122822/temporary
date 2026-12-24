from tpl import *; from sch import Sch; from models import *; import lt,numpy as np
from concurrent.futures import ThreadPoolExecutor as TP
SL="bjt-op-amp"; D2=outdir(22,SL)
def mk(title,vp,sh,mode,*d,cl=False):
    s=Sch(title); T,Bo=-96,448; sq=lambda n,k,p,at,sz=1,rot="R0":s.put(k,n,p,at,("QN" if k=="npn" else "QP")+(f" {sz}" if sz>1 else ""),rot,show=f"×{sz}" if sz>1 else "")
    s.w((240,T),(864,T)); s.w((160,Bo),(864,Bo)); s.net((400,T),"vcc","up"); s.net((400,Bo),"vee","down")
    i=s.put("current","IT","+",(240,-16),"20u",show="20 µA"); s.w((240,T),i["+"]); s.w(i["-"],(240,112)); s.w((160,112),(320,112)); s.net((288,112),"t","up")
    a=sq("Q1","pnp","E",(160,112),rot="M180"); b=sq("Q2","pnp","E",(320,112),rot="R180"); s.w(a["B"],(64,160)); s.net((64,160),"inn","left"); s.w(b["B"],(400,160)); s.net((400,160),"inp","right")
    c=sq("Q3","npn","C",(160,272),rot="M0"); e=sq("Q4","npn","C",(320,272)); s.w(a["C"],c["C"]); s.w(b["C"],e["C"]); s.w(c["B"],e["B"]); s.w((240,320),(240,240),(160,240)); s.w(c["E"],(160,Bo)); s.w(e["E"],(320,Bo))
    s.net((160,224),"m1","left"); s.w((320,240),(400,240)); s.net((344,240),"a1","up"); s.w((400,208),(400,272),(432,272)); g=sq("Q5","npn","B",(432,272)); s.w(g["C"],(496,T)); s.w((496,320),(496,336)); r=s.put("res","R5","A",(496,344),"50k",show="50 kΩ"); s.w((496,336),r["A"]); s.w(r["B"],(496,Bo)); s.w((496,328),(560,328)); s.net((536,328),"f","up"); h=sq("Q6","npn","B",(560,328),2); s.w(h["E"],(624,Bo))
    k=s.put("cap","CC","B",(528,208),"30p",rot="R90",show="30 pF"); s.w((400,208),k["B"]); s.w(k["A"],(624,208),h["C"]); s.w((624,208),(704,208)); s.net((744,208),"b2","down")
    j=s.put("current","I6","+",(704,-80),"0.5m",show="0.5 mA"); s.w((704,T),j["+"]); s.w(j["-"],(704,16)); u=sq("Q9","npn","C",(704,16),4); s.w(u["B"],(640,16),(704,16)); w=sq("Q10","pnp","E",(704,112),4,"M180"); s.w(w["B"],(640,208)); s.net((744,16),"b1","up"); s.net((704,112),"c","right")
    o=sq("Q7","npn","B",(800,16),20); q=sq("Q8","pnp","B",(800,208),20,"M180"); s.w((704,16),(800,16)); s.w((704,208),(800,208)); s.w(o["C"],(864,T)); s.w(q["C"],(864,Bo)); s.w(o["E"],q["E"])
    r=s.put("res","RL","A",(928,136),"10k",show="10 kΩ"); s.w((864,112),(928,112),r["A"]); s.gnd(r["B"]); s.net((896,112),"out","up")
    X=1040
    if cl: r=s.put("cap","CL","A",(1008,144),"20p",show="20 pF"); s.w((928,112),(1008,112),r["A"]); s.gnd(r["B"]); X=1120
    for n,yy,net,v,h_ in(("VCC",-48,"vcc","15","15 V"),("VEE",112,"vee","-15","−15 V"),("VP",272,"inp",vp,sh)): z=s.put("voltage",n,"+",(X,yy),v,show=h_); s.net(z["+"],net,"up"); s.gnd(z["-"])
    x=X+160
    if mode=="servo": l=s.put("ind","LFB","A",(x,-48),"1G",show="1 GH"); s.net(l["A"],"out","up"); c=s.put("cap","CFB","A",(x,80),"1",show="1 F"); s.w(l["B"],c["A"]); s.net((x,64),"inn","right"); y=(x,176); s.w(c["B"],y); s.gnd(y)
    else: r=s.put("res","RF","A",(x,-48),"1",show="1 Ω"); s.net(r["A"],"out","up"); s.net(r["B"],"inn","down")
    s.d(*d,QN,QP); return s
N=["bjt_opamp_op","bjt_opamp_gain","bjt_opamp_slew"]
C=[mk("BJT op amp, operating point","0","0 V","servo",".op",".options logopinfo"),mk("BJT op amp, open-loop gain","0 AC 1","signal","servo",".ac dec 50 0.1 100Meg",".meas ac a0 FIND mag(V(out)) AT=0.1",".meas ac fu WHEN mag(V(out))=1 FALL=1"),
 mk("BJT op amp slew rate","PULSE(-5 5 5u 10n 10n 40u 100u)","−5 to 5 V step","r",".tran 0 80u 0 10n",".meas tran t1 WHEN V(out)=-3 RISE=1",".meas tran t2 WHEN V(out)=3 RISE=1",".meas tran t3 WHEN V(out)=3 FALL=1",".meas tran t4 WHEN V(out)=-3 FALL=1",cl=True)]
for s,n in zip(C,N): s.save(f"{D2}/{n}")
C[1].fig(TMP+"/l22a.png",7.4,fs=8)
if __name__!="__main__": raise SystemExit
R=lt.both(D2,N); q=lt.op(R[N[0]]); print({k:{a:b for a,b in v.items() if a in("Ic","Vbe","Gm","Ro","Rpi","BetaDC","Betadc")} for k,v in q.items()}); r=R[N[0]]; print({k:float(r[f"V({k})"][0]) for k in("out","inn","m1","a1","f","b1","b2","t")}); print(list(q["Q1"]))
def pm(f,h): ph=np.degrees(np.unwrap(np.angle(h))); ph-=round(ph[0]/360)*360; fu=np.exp(np.interp(0,-np.log(abs(h)),np.log(f))); return fu,180+np.interp(fu,f,ph),abs(h[0]),ph
r=R[N[1]]; fu,p_,a0,ph=pm(r.x,r["V(out)"]); print(fu,p_,a0,20*np.log10(a0)); m={k:v[0] if isinstance(v,tuple) else v for k,v in R[N[2]].m.items()}; SR=[6/(m["t2"]-m["t1"])/1e6,6/(m["t4"]-m["t3"])/1e6]; print(SR)
def xx(a): r=lt.alt(f"{D2}/{N[1]}.cir",*a[1],name=a[0]); z=pm(r.x,r["V(out)"]); return a[0],z[0]/1e6,z[1],20*np.log10(z[2])
with TP(3) as p: print("EX",list(p.map(xx,[("c1",[("@CC","CC * 10p")]),("c2",[("@RL","RL * 1k")]),("c3",[("@IT","IT * 40u")])])))
F,ax=plt.subplots(2,1,figsize=(6.7,3.6),sharex=True); r=R[N[1]]; ax[0].semilogx(r.x,20*np.log10(abs(r["V(out)"])),color=B,lw=2); ax[1].semilogx(r.x,ph,color=B,lw=2); ax[0].axhline(0,color=GR,lw=1); ax[1].axhline(-180,color=GR,ls="--",lw=1); mark(ax[0],fu,0,f"{fu/1e6:.2f} MHz",(8,5)); ax[1].plot([fu]*2,[-180,p_-180],color=B,lw=1.3); mark(ax[1],fu,p_-180,f"{p_:.0f}° margin",(8,3)); ax[0].set_ylim(-40,130); ax[1].set_ylim(-190,5); ax[1].set_yticks([0,-90,-180]); ax[0].set_ylabel("Gain (dB)"); ax[1].set_ylabel("Phase (°)"); ax[1].set_xlim(.1,1e8); ax[1].set_xticks([.1,10,1e3,1e5,1e7],["0.1","10","1k","100k","10M"]); ax[1].set_xlabel("Frequency (Hz)")
for x in ax: x.grid(color="#ececec"); x.tick_params(length=0)
p1=done(F,"l22p"); r=R[N[2]]; F,x=fig("s",h=2.3); x.plot(r.x*1e6,r["V(inp)"],color=O,lw=1.6,label="input"); x.plot(r.x*1e6,r["V(out)"],color=B,lw=2,label="output"); x.legend(frameon=False); x.set_xlabel("Time (µs)"); x.set_ylabel("Voltage (V)"); x.set_xlim(0,80); p2=done(F,"l22s")
S=[P("The first op amps on a chip were built from bipolar transistors, and many good ones still are. This lesson builds one in the style of the famous 741, simplified to ten transistors. You already know every part of it."),
P("After this lesson you can read a BJT op amp schematic block by block, calculate its gain, bandwidth and slew rate, and compare it with the CMOS op amp of lesson 19. You need lessons 12, 19 and 21."),
P("1. The circuit",h2),img(TMP+"/l22a.png",W),
P("Read it from left to right in three blocks."),
P("<b>Input stage:</b> the PNP pair Q1 and Q2 with the tail current IT. The NPN mirror Q3 and Q4 is the load, as in lesson 16. <b>Gain stage:</b> the follower Q5 drives the common-emitter transistor Q6. I6 is its load, and CC is the Miller capacitor. <b>Output stage:</b> class AB with Q7 and Q8. Q9 and Q10 set the idle current."),
P("2. How it works",h2),
P("<b>Why Q5?</b> A MOSFET gate takes no current, but a BJT base does. If Q6 were connected directly to `a1`, its input resistance of 9 kΩ would destroy the gain of the first stage. The follower Q5 raises that to about 1.8 MΩ."),
P("<b>Gain.</b> Again two stages multiply. R_{in5} is the input resistance of Q5, and R_{L}' is the load as seen through the output stage, about 94 times RL:")]
S+=eq(r"$A_0\\approx g_{m1}\\,(r_{o2}\\|r_{o4}\\|R_{in5})\\times 0.83\\times g_{m6}\\,(r_{o6}\\|R_L')$".replace("\\\\","\\"),11.5)
S+=[P("The factor 0.83 is the gain of the follower Q5. The BJT gives much more gain than the MOSFET because its g_{m} is higher at the same current."),
P("<b>Speed.</b> The formulas are those of lessons 19 and 20: f_{u} = g_{m1}/(2πC_{C}) and SR = I_{T}/C_{C}. But for a BJT, g_{m1} is fixed by the current: g_{m1} = I_{T}/(2V_{T}). Put the two together:")]
S+=eq(r"$SR=2V_T\times 2\pi f_u\approx 52\,\mathrm{mV}\times 2\pi f_u\qquad\mathrm{(BJT\ pair)}$",11.5)
S+=[P("So a simple BJT op amp has a slow slew rate for its bandwidth. For the MOSFET pair of lesson 19 the voltage in this formula is 114 mV instead of 52 mV, which is more than twice as good."),
P("<b>Input current.</b> The bases of Q1 and Q2 need a small DC current. Data sheets call it the input bias current. It must flow through your feedback resistors, so very large resistors cause an error."),
P("3. Worked example",h2),P("From the operating point: g_{m1} = 0.38 mS, r_{o2} = 6.4 MΩ, r_{o4} = 8.3 MΩ, g_{m6} = 20.4 mS, r_{o6} = 177 kΩ, R_{in5} = 1.8 MΩ and R_{L}' = 0.94 MΩ.")]
S+=eq(r"$A_1=0.38\,\mathrm{mS}\times 1.2\,\mathrm{M}\Omega=457\qquad A_2=0.83\times 20.4\,\mathrm{mS}\times 149\,\mathrm{k}\Omega=2520$",11.5)
S+=eq(r"$A_0=1.15\times 10^6=121\,\mathrm{dB}\qquad f_u=\dfrac{0.38\,\mathrm{mS}}{2\pi\cdot 30\,\mathrm{pF}}=2.0\,\mathrm{MHz}\qquad SR=\dfrac{20\,\mu A}{30\,\mathrm{pF}}=0.67\,\mathrm{V/\mu s}$",11)
S+=[P("4. Simulate it",h2)]+files([(N[0],"Operating point with g_{m} and r_{o}"),(N[1],"Open-loop gain and phase"),(N[2],"Slew rate as a buffer")])
S+=steps(["Run `bjt_opamp_op.asc` and open the log with Ctrl+L. Compare the currents of Q1 and Q2, then of Q3 and Q4.","Run `bjt_opamp_gain.asc` and plot `V(out)`. The first pole is so low that the sweep starts at 0.1 Hz.","Run `bjt_opamp_slew.asc` and measure the slope of `V(out)`."])
S+=[shot(p1,head=SEE,cap="<b>Open-loop gain and phase.</b>"),shot(p2,"<b>A 10 V step as a buffer.</b> The output needs about 15 µs.")]
S+=tab([["Quantity","By hand","Simulated","CMOS op amp, lesson 19"],["DC gain","121 dB",f"{20*np.log10(a0):.0f} dB","74 dB"],["f_{u}","2.0 MHz",f"{fu/1e6:.2f} MHz","28.5 MHz"],["Phase margin","",f"{p_:.0f}°","60°"],["Slew rate, rising","0.67 V/µs",f"{SR[0]:.2f} V/µs","21.7 V/µs"],["Input bias current","0.15 µA",f"{abs(q['Q1']['Ib'])*1e6:.2f} µA","0"],["Offset at the output of a buffer","","0.4 mV","0.06 mV"]],(.3,.18,.22,.3))
S+=[P("The two are built for different jobs. The BJT version works from ±15 V, drives a real load and has a very high DC gain. The CMOS version runs from 1.8 V, drives only 2 pF, and is much faster. The real 741 has about 106 dB, 1 MHz and 0.5 V/µs."),
P("<b>If your result is different:</b> if the gain is far too low, check that the load is 10 kΩ. If the simulator reports that no operating point was found, check the direction of IT and I6. Both must point down.")]
S+=ex(["CC is changed to 10 pF. What are the new f_{u} and slew rate? Is the op amp still stable as a buffer?","The load RL is changed to 1 kΩ. Does the gain rise or fall? Which block feels the load?","Q5 is removed and Q6 is connected straight to `a1`. Estimate the new gain of the first stage.","You need a slew rate of 2 V/µs and want to keep f_{u} at 2 MHz. Why is changing IT and CC not enough here?","The bias current of 0.15 µA flows through a feedback resistor of 1 MΩ. What error voltage does it cause?","What sets the idle current of Q7? Calculate it."])
S+=[P("Key points",h2),P("A BJT op amp has the same three blocks as a CMOS one, plus a follower that protects the first stage. Its gain is very high. Its slew rate is tied to the bandwidth by the thermal voltage, and its inputs need a small current.")]
A=["Three times more: <b>6 MHz and 2 V/µs</b>. It is still stable: the simulation gives 6.05 MHz and a phase margin of 79°.","It <b>falls</b>. The output stage passes the load on to Q6 as only about 94 kΩ. The simulation gives 113 dB instead of 120 dB.","The load of Q2 is then the 8.6 kΩ input resistance of Q6. The gain is 0.38 mS × 8.6 kΩ = <b>about 3</b> instead of 457.","SR = 52 mV × 2πf_{u} for every value of IT and CC, so 2 MHz always gives 0.65 V/µs. You must <b>lower g_{m1} at the same current</b>, for example with emitter resistors in Q1 and Q2.","0.15 µA × 1 MΩ = <b>0.15 V</b>.","The ratio of Q7 to Q9: 0.5 mA × 20/4 = <b>2.5 mA</b>. The simulation gives 2.9 mA, because Q7 has a much larger collector voltage (Early effect)."]
if __name__=="__main__": build(22,SL,"Inside a BJT op amp","Inside the op amp. About 75 minutes.",S,A,[qs("all three schematics and their `.cir` copies ran and gave the same results. The gain, bandwidth and phase margin in answers 1 and 2 were checked with extra runs."),QS])
