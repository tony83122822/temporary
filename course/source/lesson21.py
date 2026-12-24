from tpl import *; from sch import Sch; from models import *; import lt,numpy as np
from concurrent.futures import ThreadPoolExecutor as TP
SL="output-stages"; D2=outdir(21,SL); T=(".options plotwinsize=0",".tran 0 3m 0 0.5u",".four 1k 9 V(out)")
def mk(title,kind,*d):
    s=Sch(title); ab=kind=="ab"; M=208
    q=s.put("npn","Q1","B",(320,112),"QN 20",show="×20"); s.w((384,0),q["C"]); s.w(q["E"],(384,M)); s.w((384,M),(496,M)); s.net((464,M),"out","up"); r=s.put("res","RL","A",(496,232),"100",show="100 Ω"); s.w((496,M),r["A"]); s.gnd(r["B"])
    if kind=="a": i=s.put("current","IS","+",(384,288),"12m",show="12 mA"); s.w((384,M),i["+"]); s.w(i["-"],(384,400))
    else: p=s.put("pnp","Q2","B",(320,304),"QP 20","M180",show="×20"); s.w((384,M),p["E"]); s.w(p["C"],(384,400))
    if ab:
        i=s.put("current","I1","+",(224,16),"0.5m",show="0.5 mA"); s.w((384,0),(224,0),i["+"]); s.w(i["-"],(224,112),(320,112)); s.net((288,112),"b1","up")
        j=s.put("current","I2","+",(224,320),"0.5m",show="0.5 mA"); s.w((320,304),(224,304),j["+"]); s.w(j["-"],(224,400),(384,400)); s.net((288,304),"b2","down")
        a=s.put("npn","Q3","C",(224,112),"QN 10",show="×10"); b=s.put("pnp","Q4","E",(224,208),"QP 10","M180",show="×10"); s.w(a["B"],(160,112),(224,112)); s.w(b["B"],(160,304),(224,304)); s.w((224,M),(0,M)); X=0
    elif kind=="a": s.w((320,112),(96,112)); X=96
    elif kind=="b": s.w((320,112),(320,304)); s.w((320,M),(96,M)); X=96
    else:
        s.w((320,112),(320,304)); e=s.put("e","E1","+",(208,M),"1000",show="×1000"); s.w(e["+"],(320,M)); s.gnd(e["-"]); s.w(e["P"],(0,e["P"][1])); s.w(e["N"],(144,e["N"][1]),(144,432),(448,432),(448,M)); s.net((272,M),"b","up"); X=0
    y=[p for p in((X,M),(X,112))][kind=="a"] if kind!="f" else (X,e["P"][1])
    v=s.put("voltage","VIN","+",(X,y[1]+32),"SIN(0.75 1 1k)" if kind=="a" else "SIN(0 1 1k)",show="1 V peak\n1 kHz"+("\n+0.75 V DC" if kind=="a" else "")); s.w(y,v["+"]); s.gnd(v["-"]); s.net(y,"in","up"); s.net((384,0),"vcc","up"); s.net((384,400),"vee","down")
    for n,yy,net,vv in(("VCC",80,"vcc","5"),("VEE",256,"vee","-5")): u=s.put("voltage",n,"+",(640,yy),vv,show=vv.replace("-","−")+" V"); s.net(u["+"],net,"up"); s.gnd(u["-"])
    s.d(*d,QN,QP); return s
N=["class_a","class_b","class_ab","class_b_feedback"]; KI=["a","b","ab","f"]
C=[mk(t,k,*T) for t,k in zip(("Class A output stage","Class B output stage","Class AB output stage","Class B output stage inside a feedback loop"),KI)]
for s,n,k in zip(C,N,KI): s.save(f"{D2}/{n}"); s.fig(TMP+f"/l21{k}.png",4.2)
if __name__!="__main__": raise SystemExit
R=lt.both(D2,N)
def info(r):
    t=np.arange(1e-3,3e-3,1e-6); y=np.interp(t,r.x,r["V(out)"]); f=np.abs(np.fft.rfft(y))/len(t)*2; h=f[2::2][:9]
    pw=-5*np.interp(t,r.x,r["I(VCC)"])+5*np.interp(t,r.x,r["I(VEE)"]); return dict(pk=y.max(),mn=y.min(),fund=h[0],thd=100*np.sqrt((h[1:]**2).sum())/h[0],P=pw.mean()*1e3,PL=(y**2).mean()/100*1e3,idle=-r["I(VCC)"][0]*1e3)
q=[info(R[n]) for n in N]
for n,a in zip(N,q): print(n,{k:round(float(v),4) for k,v in a.items()})
for n in N: print(re.findall(r"Total Harm.*",R[n].log)) if hasattr(R[n],"log") else None
f=f"{D2}/"
def xx(a): return a[0],{k:round(float(v),3) for k,v in info(lt.alt(f+a[1]+".cir",*a[2],name=a[0])).items()}
with TP(4) as p: print(*p.map(xx,[("b1","class_ab",[("QN 20","QN 40"),("QP 20","QP 40")]),("b2","class_ab",[("SIN(0 1 1k)","SIN(0 3 1k)")]),("b3","class_b",[("SIN(0 1 1k)","SIN(0 3 1k)")]),("b4","class_a",[("SIN(0.75 1 1k)","SIN(0.75 2 1k)")])]),sep="\n")

F,x=fig("s",h=2.7); t=np.linspace(0,1.5,1500)
for n,c,l,ls in((N[0],G,"class A","-"),(N[1],O,"class B","-"),(N[2],B,"class AB","-")): x.plot(t,np.interp(t*1e-3,R[n].x,R[n]["V(out)"]),color=c,lw=2,label=l)
x.plot(t,np.sin(2*np.pi*t),color=GR,lw=1,ls="--",label="1 V sine"); x.legend(frameon=False,fontsize=8,loc="upper right"); x.set_xlim(0,1.9); x.set_xlabel("Time (ms)"); x.set_ylabel("V(out) (V)"); p1=done(F,"l21t")
F,ax=plt.subplots(1,2,figsize=(6.7,2.3),sharey=True)
for x,n,l in((ax[0],N[1],"class B"),(ax[1],N[2],"class AB")):
    r=R[n]
    for k,c,z in(("Ic(Q1)",O,"Q1"),("Ic(Q2)",B,"Q2")): x.plot(t,np.abs(np.interp(t*1e-3,r.x,r[k]))*1e3,color=c,lw=2,label=z)
    x.set_title(l,fontsize=9); x.grid(color="#ececec"); x.tick_params(length=0); x.set_xlabel("Time (ms)"); x.set_xlim(0,1.5)
ax[0].set_ylabel("Current (mA)"); ax[0].legend(frameon=False,fontsize=8); p2=done(F,"l21i")
two=lambda a,b:Table([[img(TMP+a,W*.49),img(TMP+b,W*.49)]],colWidths=[W*.5]*2,style=[("VALIGN",(0,0),(-1,-1),"BOTTOM")])
S=[P("An op amp has plenty of gain, but its gain stage cannot drive a heavy load. A headphone or a cable needs milliamps. That is the job of the output stage. It adds no voltage gain, only current."),
P("After this lesson you can explain class A, B and AB, choose the idle current, and say why feedback alone does not cure crossover distortion. You need lessons 5 and 9."),
P("1. The circuit",h2),two("/l21a.png","/l21b.png"),P("Left: <b>class A</b>, one emitter follower with a current sink. Right: <b>class B</b>, an NPN that pushes and a PNP that pulls. The mark ×20 means a transistor 20 times the unit size."),
two("/l21ab.png","/l21f.png"),P("Left: <b>class AB</b>. Q3 and Q4 are wired as diodes and keep Q1 and Q2 slightly on. Right: the class B stage inside a feedback loop with a gain of 1000. The load is 100 Ω in all four."),
P("2. How it works",h2),
P("<b>Class A.</b> Q1 always conducts. When the output must go negative, the current sink pulls and Q1 turns down. So the sink must carry the largest load current all the time, even in silence. The signal is clean, but most of the power becomes heat."),
P("<b>Class B.</b> Q1 handles the positive half and Q2 the negative half. In silence neither conducts, so no power is wasted. The price: neither transistor conducts until the input passes about 0.7 V. In between, the output stays at zero. This flat piece is called <b>crossover distortion</b>."),
P("<b>Class AB.</b> Q3 and Q4 put about 1.4 V between the two bases. Now both transistors carry a small idle current, and one takes over smoothly from the other. Q3 and Q1 form a current mirror, as in lesson 12, so the size ratio sets the idle current:")]
S+=eq(r"$I_{idle}=I_1\,\dfrac{A_{Q1}}{A_{Q3}}\qquad\qquad P_{supply}\approx\dfrac{2V_{CC}V_{peak}}{\pi R_L}\ \mathrm{(class\ B)}\qquad\qquad R_{out}\approx\dfrac{V_T}{I_C}$",11.5)
S+=[P("<b>Temperature.</b> If Q1 gets hot, its current rises, and it gets hotter still. This is thermal runaway. On a chip Q3 and Q4 sit next to Q1 and Q2, so they warm up together and the idle current stays under control."),
P("3. Worked example",h2),P("A 1 V peak signal in 100 Ω needs 10 mA peak. The load gets 1²/(2 × 100) = 5 mW. The supplies are ±5 V."),
P("<b>Class A:</b> a 12 mA sink across 10 V uses 120 mW. The efficiency is only 4%. <b>Class AB:</b> the idle current in Q1 is 0.5 mA × 20/10 = 1 mA. The load current costs 2 × 5 × 1/(π × 100) = 32 mW, and the two 0.5 mA sources add 5 mW. The efficiency is about 13%, and the power falls to about 15 mW in silence."),
P("4. Simulate it",h2)]+files([(N[0],"Class A"),(N[1],"Class B"),(N[2],"Class AB"),(N[3],"Class B with feedback")])
S+=steps(["Run `class_b.asc` and plot `V(in)` and `V(out)`. Look at the flat piece around zero.","Run `class_ab.asc` and add `Ic(Q1)` and `Ic(Q2)`. Neither falls to zero at the crossing.","Open the log with Ctrl+L. The `.four` command prints the total harmonic distortion (THD).","Run `class_b_feedback.asc` and plot `V(b)`, the voltage at the bases."])
S+=[shot(p1,head=SEE,cap="<b>The same 1 V sine through three output stages.</b>"),shot(p2,"<b>Transistor currents.</b> In class B there is a gap at every crossing. In class AB the currents overlap.")]
S+=tab([["Stage","Output peak","THD","Idle supply current","Power from supplies"]]+[[l,f"{a['pk']:.2f} V","under 0.2%" if i==3 else f"{a['thd']:.1f}%",f"{a['idle']:.1f} mA",f"{a['P']:.0f} mW"] for i,(l,a) in enumerate(zip(("Class A","Class B","Class AB","Class B with feedback"),q))],(.27,.16,.15,.21,.21))
S+=[P("<b>Does feedback solve it?</b> Here it looks perfect. The amplifier jumps by 1.4 V at each crossing to carry the output over the gap. But this amplifier is ideal and jumps in no time. A real op amp needs time for it: at 20 V/µs, 1.4 V takes 70 ns, and during that time the loop is open. At high frequency the distortion returns. So real op amps use class AB <b>and</b> feedback."),
P("<b>If your result is different:</b> if class B shows no flat piece, the input is much larger than 1 V and the gap is hard to see. If class AB uses very much current, check the sizes of Q3 and Q4.")]
S+=ex(["Q1 and Q2 are made 40 units large. What is the new idle current? Does the distortion get better or worse?","The class A stage gets a 2 V peak input. Which half of the wave is clipped, and at what voltage?","The input of the class B stage grows to 3 V peak. Does the distortion in percent rise or fall?","Which stage would you use for headphones that run from a battery, and why?","In the class AB stage, I1 also supplies the base current of Q1, which has β = 150. How much load current can Q1 deliver at most?","What is the highest possible efficiency of a class B stage, when the output peak reaches the supply voltage?"])
S+=[P("Key points",h2),P("Class A is clean but wasteful. Class B is efficient but has a dead zone of about 1.4 V. Class AB adds a small idle current, set by a mirror, and is the usual choice for op amps.")]
A=["0.5 mA × 40/10 = <b>2 mA</b>. The distortion gets <b>better</b>: the simulation gives 0.4% instead of 0.9%.","The <b>negative half</b>. The sink can pull only 12 mA, so the output stops at −12 mA × 100 Ω = <b>−1.2 V</b>.","It <b>falls</b>, because the dead zone keeps its size. The simulation gives 15% instead of 54%. This is why crossover distortion is worst for quiet music.","<b>Class AB</b>. It uses little power in silence and has low distortion.","All of I1 goes into the base: 0.5 mA × 150 = <b>75 mA</b>.","The load gets V^{2}/(2R) and the supplies give 2V^{2}/(πR). The ratio is π/4 = <b>78.5%</b>."]
if __name__=="__main__": build(21,SL,"Output stages: class A, B and AB","Inside the op amp. About 60 minutes.",S,A,[qs("all four schematics and their `.cir` copies ran and gave the same results. The answers to exercises 1, 2 and 3 were checked with extra runs."),QS])
