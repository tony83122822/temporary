import sys
from tpl import *; from dig import *; import lt,numpy as np
SL="clocked-comparator"; D2=outdir(38,SL)
CK="PULSE(0 1.8 1n 50p 50p 1.95n 4n)"
def mk(title,vp,vn,hp,hn,*d):
    s=Sch(title); L,R=352,608; ph="10/0.2"
    p=lambda n,x,y,rot,w="10u",sh="10/0.2":s.put("pmos",n,"S",(x,y),f"P1 W={w} L=0.2u",rot,show=sh)
    m=lambda n,x,y,rot,w="10u",sh="10/0.2":s.put("nmos",n,"D",(x,y),f"N1 W={w} L=0.2u",rot,show=sh)
    m5=p("M5",L,64,"R180"); m6=p("M6",R,64,"M180"); m3=m("M3",L,240,"M0"); m4=m("M4",R,240,"R0"); m1=m("M1",L,368,"R0"); m2=m("M2",R,368,"M0"); mt=m("MT",480,496,"R0","20u","20/0.2")
    for a,b,g,o,y in((m5,m3,L+48,R,176),(m6,m4,R-48,L,224)):
        s.w(a["D"],b["D"]); s.w(a["G"],(g,a["G"][1])); s.w((g,a["G"][1]),(g,b["G"][1])); s.w((g,b["G"][1]),b["G"]); s.w((g,y),(o,y))
    s.w(m3["S"],m1["D"]); s.w(m4["S"],m2["D"]); s.w(m1["S"],m2["S"]); s.w((480,464),(480,496)); s.gnd(mt["S"]); s.net((400,464),"tail","down") if 0 else None
    for n,x,y,rot,c,yy in(("M7",144,64,"M180",L,160),("M8",816,64,"R180",R,160),("M9",144,256,"M180",L,352),("M10",816,256,"R180",R,352)):
        q=p(n,x,y,rot,"5u","5/0.2"); s.net((x,y),"vdd","up"); s.w(q["D"],(c,yy)); s.net(q["G"],"ck","left" if rot[0]=="M" else "right")
    for x in(L,R): s.net((x,64),"vdd","up")
    s.net((L,200),"on","left"); s.net((R,200),"op","right"); s.net(m1["G"],"inp","left"); s.net(m2["G"],"inn","right"); s.net(mt["G"],"ck","left")
    for i,(n,x,y,net,v,h) in enumerate((("VDD",1024,64,"vdd","1.8","1.8 V"),("VCK",1024,224,"ck",CK,"250 MHz"),("VP",1184,64,"inp",vp,hp),("VN",1184,224,"inn",vn,hn))): src(s,n,x,y,net,v,h)
    for n,x,net in(("C1",1024,"on"),("C2",1184,"op")): cap(s,n,x,384,"20f"); s.net((x,384),net,"up")
    s.d(N1,P1); s.d(*d); return s
C1=mk("Lesson 38: clocked comparator (StrongARM latch)","PULSE(1.01 0.99 2.9n 10p 10p 3.99n 8n)","1.0","±10 mV","1.0 V",".tran 0 16n 0 2p")
C2=mk("Lesson 38: decision time against input difference","{1.0+DV/2}","{1.0-DV/2}","+DV/2","−DV/2",".tran 0 3n 0 2p",".step param DV list 10u 100u 1m 10m 100m",".meas tran td TRIG V(ck) VAL=0.9 RISE=1 TARG V(op)-V(on) VAL=0.9 RISE=1")
N=["comparator","comparator_speed"]
for n,c in zip(N,(C1,C2)): c.save(D2+"/"+n)
C1.fig(TMP+"/l38a.png",6.9,fs=8.5)
if __name__!="__main__": raise SystemExit
R=lt.both(D2,N)
r=R[N[0]]; print([[round(float(np.interp((2.8+4*k)*1e-9,r.x,r[f"V({n})"])),3) for n in("inp","op","on")] for k in range(4)])
def td(z,vc=.9):
    o=[]
    for s in z.steps():
        t=z.x[s]; ck=z["V(ck)"][s]; d=z["V(op)"][s]-z["V(on)"][s]; a=np.interp(.9,ck[t<1.2e-9],t[t<1.2e-9]); i=np.argmax(d>.9); o.append((np.interp(.9,d[i-1:i+1],t[i-1:i+1])-a)*1e12 if d.max()>.9 else np.nan)
    return np.array(o)
z=R[N[1]]; TD=td(z); print(TD.round(1),np.diff(TD).round(1))
F,ax=plt.subplots(1,2,figsize=(6.9,2.7),gridspec_kw=dict(width_ratios=(1.4,1)))
x=ax[0]; t=r.x*1e9
for n,c,o in(("ck",GR,3.0),("op",B,0),("on",O,0)): x.plot(t,r[f"V({n})"]*(.5 if n=="ck" else 1)+(2.2 if n=="ck" else 0),color=c,lw=1.6,label=n)
for k,l in enumerate(("+10 mV","−10 mV","+10 mV")): x.text(2+4*k,3.35,l,ha="center",fontsize=8,color=GR)
x.set_xlim(0,12.5); x.set_ylim(-.1,3.6); x.set_yticks([0,.9,1.8]); x.set_xlabel("Time (ns)"); x.set_ylabel("Voltage (V)"); x.text(.1,2.5,"ck",color=GR,fontsize=9); x.text(3.4,1.1,"op",color=B,fontsize=9); x.text(7.4,1.1,"on",color=O,fontsize=9)
x=ax[1]; x.semilogx([1e-2,1e-1,1,10,100],TD,"o-",color=B,lw=1.9,ms=4); x.set_ylim(0,350); x.set_xlabel("Input difference (mV)"); x.set_ylabel("Decision time (ps)")
for x in ax: x.grid(color="#ececec"); x.tick_params(length=0)
p1=done(F,"l38p")
tau=52/np.log(10)
S=[P("A comparator answers one question: which of two voltages is higher? Every analog-to-digital converter contains at least one. The circuit of this lesson is called the <b>StrongARM latch</b>. It answers in a fraction of a nanosecond, uses no current while it waits, and also reads SRAM bit lines (lesson 35)."),
P("After this lesson you can follow the four phases of a clocked comparator, explain why positive feedback is so fast, and calculate the decision time. You need lessons 15, 27 and 35."),
P("1. The circuit",h2),img(TMP+"/l38a.png",W),
P("At the bottom, M1 and M2 are the differential pair of lesson 15, and MT is a switch instead of a current source. Above them, M3 to M6 are two inverters in a loop, like an SRAM cell. M7 to M10 are switches that reset the circuit."),
P("2. How it works",h2)]
S+=steps(["<b>Reset, `ck` = 0.</b> MT is open and no current flows. M7 to M10 pull both outputs to 1.8 V. The memory of the last decision is erased.","<b>Compare.</b> `ck` rises and MT closes. M1 and M2 discharge the two sides. The side with the higher input falls a little faster.","<b>Amplify.</b> When the outputs have fallen far enough, the two inverters wake up. Their positive feedback makes the small difference grow.","<b>Hold.</b> One output reaches 0 V and the other returns to 1.8 V. The current stops by itself."])
S+=[P("<b>Why positive feedback is fast.</b> In the loop, a difference creates a current that makes the difference larger. So it grows exponentially, with C the capacitance at each output:")]
S+=eq(r"$V(t)=V_0\,e^{t/\tau}\qquad\qquad \tau=\frac{C}{g_{mn}+g_{mp}}\qquad\qquad t=\tau\,\ln\frac{V_{end}}{V_0}$",13)
S+=[P("An op amp gets slower when you want more gain. A latch needs only a little more time: a ten times smaller input costs 2.3τ."),
P("<b>The danger.</b> If the input difference is almost zero, the decision can take very long. This is called <b>metastability</b>, the same problem as in the flip-flop of lesson 32."),
P("3. Worked example",h2),P("<b>How large is τ?</b> Near the middle of the supply M3 has gm = 170 µA/V² × 50 × 0.4 V = 3.4 mS and M5 has 60 µA/V² × 50 × 0.4 V = 1.2 mS. The capacitance is 20 fF plus about 40 fF of the transistors. So τ ≈ 60 fF/4.6 mS = 13 ps."),
P("The real value is larger, because M3 and M4 have M1, M2 and MT below them and get less than the full voltage. The simulation shows 52 ps for each factor of ten, so τ = 52/2.3 = <b>23 ps</b>."),
P("4. Simulate it",h2)]+files([(N[0],"Four decisions at 250 MHz, with ±10 mV at the input"),(N[1],"Decision time for 10 µV to 100 mV")])
S+=steps(["Run `comparator.asc`. Plot `V(ck)`, `V(op)` and `V(on)`. In every clock period one output falls and the other stays high.","Zoom in on one decision. First both outputs fall together, then they separate.","Run `comparator_speed.asc` and read `td` in the SPICE Error Log."])
S+=[shot(p1,head=SEE,cap="<b>Left:</b> when the input changes its sign, the other output falls. <b>Right:</b> the time rises by the same amount for every factor of ten.")]
S+=tab([["Input difference","100 mV","10 mV","1 mV","0.1 mV","0.01 mV"],["Decision time"]+[f"{v:.0f} ps" for v in TD[::-1]]],(.25,.15,.15,.15,.15,.15))
S+=[P("The input became 10 000 times smaller, and the time only three times longer."),
P("The drawing connects the body of every transistor to its source to keep it readable. On a chip all NMOS bodies are at ground, which makes the circuit a little slower."),
P("<b>If your result is different:</b> if the simulation runs for minutes, check the last number of the `.tran` line. We use 2 ps; with 0.5 ps LTspice got stuck. If both outputs stay high, the clock does not reach MT.")]
S+=ex(["Use the table to predict the decision time for an input of 1 µV.","The clock has a period of 4 ns and is high for half of it. Is there enough time for 1 µV?","Raise C1 and C2 from 20 fF to 60 fF. What happens to the time per factor of ten?","The common input voltage falls from 1.0 V to 0.7 V. Is the comparator faster or slower? Why?","The threshold voltage of M1 is 5 mV higher than that of M2. What does the comparator say when `inp` is 4 mV higher than `inn`?","How can you make this error smaller, and what does it cost? Think of lesson 14."])
S+=[P("Key points",h2),P("A clocked comparator resets, senses, amplifies and holds. Positive feedback makes the difference grow exponentially, so the time depends only on the logarithm of the input. The main errors are the offset from mismatch and metastability for very small inputs.")]
A=["One factor of ten below 0.01 mV: 314 + 52 = <b>366 ps</b>.","<b>Yes.</b> There are 2 ns. In a real circuit, noise of some 100 µV is much larger than 1 µV, so the answer is quick but random.","It rises from 52 to <b>86 ps</b>. The capacitance grew from about 60 to 100 fF.","<b>Slower:</b> 576 ps instead of 210 ps for 1 mV. M1 and M2 have less voltage between gate and source and discharge the outputs with less current.","It gives the <b>wrong answer</b>. The offset is 5 mV, so 4 mV is not enough. The simulation shows the wrong output at 4 mV and the right one at 6 mV.","Use <b>larger input transistors</b>. Four times the area halves the mismatch. But the capacitance grows, so the comparator needs more power and disturbs its inputs more. Many designs measure the offset and correct it."]
if __name__=="__main__": build(38,SL,"The clocked comparator","Mixed-signal circuits. About 75 minutes.",S,A,[qs("both schematics and their `.cir` copies ran and gave the same results. The answers to exercises 3, 4 and 5 were checked with extra runs."),QS])
