import sys
from tpl import *; from dig import *; from cjs import C; import cj,lt,json,numpy as np
SL="r-2r-dac"; D2=outdir(39,SL)
def mk(title,pul,*d,r3="20k",show3="20 kΩ",cl=None):
    s=Sch(title); X=[176+176*i for i in range(4)]; y=112
    c=s.put("res","RT","A",(32,y+48),"20k",show="20 kΩ"); s.gnd(c["B"]); s.w((32,y+48),(32,y)); s.w((32,y),(X[0],y))
    for i,x in enumerate(X):
        s.w((x,y),(x,y+48)); q=s.put("res",f"RB{i}","A",(x,y+48),r3 if i==3 else "20k",show=show3 if i==3 else "20 kΩ")
        v=s.put("voltage",f"VB{i}","+",(x,q["B"][1]+48),pul[i],show=f"bit {i}"); s.w(q["B"],v["+"]); s.gnd(v["-"]); s.net((x,q["B"][1]+24),f"b{i}","left")
        if i<3: h=s.put("res",f"R{i}","B",(x+48,y),"10k","R90",show="10 kΩ"); a,b=sorted((h["A"],h["B"])); s.w((x,y),a); s.w(b,(X[i+1],y))
    e=X[3]+(96 if cl else 48); s.w((X[3],y),(e,y)); s.net((e,y),"out","right")
    if cl: s.w((e,y),(e,y+48)); cap(s,"CL",e,y+48,cl)
    s.d(*d); return s
B4=[f"PULSE(0 1.8 {t}u 1n 1n {t-.001:g}u {2*t}u)" for t in(1,2,4,8)]
C1=mk("Lesson 39: 4-bit R-2R digital-to-analog converter",B4,".tran 0 16u 0 2n")
C2=mk("Lesson 39: error of the resistor for bit 3",B4,".tran 0 16u 0 2n",".step param ERR list 0 0.2",r3="{20k*(1+ERR)}",show3="20 kΩ + error")
G=[f"PULSE(1.8 0 100n 0.5n 0.5n 1u 2u)"]*3+["PULSE(0 1.8 {100n+LATE} 0.5n 0.5n 1u 2u)"]
C3=mk("Lesson 39: glitch from code 7 to code 8",G,".tran 0 300n 0 0.2n",".step param LATE list 0 5n",cl="0.5p")
N=["dac_4bit","dac_mismatch","dac_glitch"]
for n,c in zip(N,(C1,C2,C3)): c.save(D2+"/"+n)
C1.fig(TMP+"/l39a.png",5.6)
def cjt(code=10):
    s=C(speed="50"); y=112; X=[176+128*i for i in range(4)]
    s.add(f"r 80 {y} 80 {y+128} 0 20000"); s.add(f"g 80 {y+128} 80 {y+144} 0"); s.w((80,y),(X[0],y))
    for i,x in enumerate(X):
        s.add(f"r {x} {y} {x} {y+128} 0 20000"); s.w((x,y+128),(x,y+144)); s.L(x,y+144,code>>i&1); s.text(x-40,y+176,f"bit {i}")
        if i<3: s.add(f"r {x} {y} {x+128} {y} 0 10000")
    s.w((X[3],y),(X[3]+64,y)); o=s.add(f"O {X[3]+64} {y} {X[3]+112} {y} 1"); return str(s),[o]
open(D2+"/dac_4bit_circuitjs.txt","w").write(cjt()[0])
if __name__!="__main__": raise SystemExit
cache=TMP+"/l39.json"
if not os.path.exists(cache): json.dump(cj.run({f"dac{c}":cjt(c) for c in(10,0,1,7,8,15)},ms=3000,shots=TMP),open(cache,"w"))
J=json.load(open(cache)); print({k:(round(v["S"][-1][1],4),set(v["types"])) for k,v in J.items()}); cj.pic("dac10")
R=lt.both(D2,N)
r=R[N[0]]; lev=lambda t,v:np.array([float(np.interp((k+.5)*1e-6,t,v)) for k in range(16)])
L0=lev(r.x,r["V(out)"]); print(L0.round(4)); z=R[N[1]]; LL=[lev(z.x[s],z["V(out)"][s]) for s in z.steps()]; print(LL[1].round(4)); g=R[N[2]]; print([(g["V(out)"][s].min(),g["V(out)"][s][-1],g["V(out)"][s][0]) for s in g.steps()])
F,ax=plt.subplots(1,2,figsize=(6.9,2.7),gridspec_kw=dict(width_ratios=(1.3,1)))
x=ax[0]; x.plot(r.x*1e6,r["V(out)"],color=B,lw=1.8,label="ideal"); s=z.steps()[1]; x.plot(z.x[s]*1e6,z["V(out)"][s],color=O,lw=1.5,label="RB3 20% too large"); x.set_xlabel("Time (µs) = code"); x.set_ylabel("V(out) (V)"); x.legend(frameon=False,fontsize=8,loc="upper left")
x=ax[1]
for s,c,l in zip(g.steps(),(B,O),("all bits together","bit 3 is 5 ns late")): x.plot(g.x[s]*1e9-100,g["V(out)"][s],color=c,lw=1.8,label=l)
x.set_xlim(-10,50); x.set_ylim(.2,1.3); x.set_xlabel("Time (ns)"); x.legend(frameon=False,fontsize=8,loc="upper right"); x.set_title("From 7 to 8",fontsize=9)
for x in ax: x.grid(color="#ececec"); x.tick_params(length=0)
p1=done(F,"l39p"); cc=cjt()[0]
S=[P("A digital-to-analog converter (DAC) turns a number into a voltage. You hear one in every phone. It is also the inner part of the converter of lesson 41, and only two resistor values are needed to build one."),
P("After this lesson you can calculate the output of an R-2R ladder, explain resolution, INL and DNL, and say how accurate the resistors must be. You need lesson 14."),
P("1. The circuit",h2),img(TMP+"/l39a.png",W*.82),
P("Each bit is a logic output of 0 V or 1.8 V. Bit 3 is the largest and sits next to the output. In LTspice the four sources count from 0 to 15."),
P("2. How it works",h2),
P("<b>The trick of the ladder.</b> Look from the first node to the left: RT and RB0 are both 20 kΩ, and together they are 10 kΩ. Add R0 and you have 20 kΩ again. The next node looks exactly the same. So at every node the resistance to the left is 2R, however long the ladder is."),
P("<b>Every step divides by two.</b> The voltage from the left meets an equal resistor 2R at the next node and is halved. Bit 0 passes four such dividers and bit 3 only one. So the bits have the weights 1/16, 1/8, 1/4 and 1/2:")]
S+=eq(r"$V_{OUT}=V_{REF}\left(\frac{b_3}{2}+\frac{b_2}{4}+\frac{b_1}{8}+\frac{b_0}{16}\right)=V_{REF}\,\frac{\mathrm{code}}{2^N}$",13)
S+=[P("The smallest step is called the <b>LSB</b> (least significant bit). It is VREF/2^{N}."),
P("<b>Errors.</b> <b>DNL</b> says how much one step differs from 1 LSB. <b>INL</b> says how far the output is from the ideal straight line. If the DNL is below −1 LSB, the output goes <b>down</b> when the code goes up. The worst place is the middle, from 0111 to 1000. There all bits change, and the large bit 3 replaces the sum of all the others."),
P("3. Worked example",h2),P("With VREF = 1.8 V and 4 bits, 1 LSB = 1.8/16 = <b>112.5 mV</b>. The code 1010 is 10, so VOUT = <b>1.125 V</b>."),
P("Now RB3 is 20% too large, which is 24 kΩ. The rest of the ladder is a source of 20 kΩ. For code 7 its voltage is 1.8 × 7/8 = 1.575 V:"),
P("Code 7: 1.575 × 24/(24 + 20) = 0.859 V. Code 8: 1.8 × 20/(24 + 20) = 0.818 V. The output <b>falls by 41 mV</b> where it should rise by 112.5 mV. DNL = −41/112.5 − 1 = <b>−1.4 LSB</b>."),
P("<b>How accurate?</b> Bit 3 must be right within about 1 LSB. For N bits, that means an error of the resistor of roughly 1/2^{N−1}: 12% for 4 bits, 0.8% for 8 bits and only 0.05% for 12 bits."),
P("4. Simulate it",h2)]+files([(N[0],"The ladder counts from 0 to 15"),(N[1],"RB3 is 20% too large"),(N[2],"Bit 3 arrives 5 ns late")])
S+=steps([f"First play with the {link(cj.link(cc),'R-2R ladder in circuitjs1')}. If the link fails, choose File, Import From Text, and paste `dac_4bit_circuitjs.txt`. Click the letters L and H to set the bits and read the output. This one uses 5 V, so 1 LSB = 0.3125 V.","Run `dac_4bit.asc`. Plot `V(out)`. One code takes 1 µs, so the time axis shows the code.","Run `dac_mismatch.asc` and look at 8 µs.","Run `dac_glitch.asc` and look at 100 ns."])
S+=[shot(p1,head=SEE,cap="<b>Left:</b> a clean staircase, and one that goes down at code 8. <b>Right:</b> a late bit 3 causes a deep spike.")]
v=lambda a:f"{a:.4f} V"
S+=tab([["Code","By hand","Ideal ladder","RB3 20% too large"]]+[[f"{k} ({k:04b})",f"{1.8*k/16:.4f} V",v(L0[k]),v(LL[1][k])] for k in(1,7,8,15)],(.25,.25,.25,.25))
S+=[P(f"<b>The spike is a glitch.</b> For 5 ns the code is 0000, and the output falls to {g['V(out)'][g.steps()[1]].min():.2f} V. In a sound system you would hear it. Fast converters therefore switch all bits with one common clock."),
P("<b>If your result is different:</b> if the circuitjs output is about half of what you expect, something loads the output. If the staircase runs backwards, the order of the bits is swapped.")]
S+=ex(["What is VOUT of the ideal ladder for the code 0110?","How many bits do you need for a step below 1 mV with VREF = 1.8 V?","Connect a load of 10 kΩ from the output to ground. What is the output for code 8? What is the solution?","How large may the error of RB3 be so that the step from 7 to 8 is not negative?","How many resistors does an 8-bit R-2R ladder have? How many unit resistors R would a DAC need that uses R, 2R, 4R and so on up to 128R?","How can a DAC be built that never goes down, whatever the mismatch is?"])
S+=[P("Key points",h2),P("An R-2R ladder halves the voltage at every node, so each bit has twice the weight of the one before it. The matching of the largest bit limits the resolution. The critical step is in the middle, where all bits change.")]
A=["1.8 × 6/16 = <b>0.675 V</b>.","2^{11} = 2048 gives 0.88 mV, so <b>11 bits</b>.","The ladder has an output resistance of R = 10 kΩ. So the output halves from 0.9 V to <b>0.45 V</b>. Use an <b>op amp as a buffer</b> (lesson 17).","Code 7: 1.575·x/(x + 20), code 8: 1.8 × 20/(x + 20). They are equal for x = 36/1.575 = <b>22.9 kΩ, which is 14%</b> too large. The rule of thumb gave 12%.","R-2R: 9 resistors of 2R and 7 of R, <b>16</b>. The other one: 1 + 2 + 4 + … + 128 = <b>255</b> units.","Use <b>equal elements</b> that are switched on one after the other, for example 15 equal current sources for 4 bits. Every step adds something, so the output can only rise. This is a <b>thermometer code</b>, and you meet it in lesson 40."]
if __name__=="__main__": build(39,SL,"The R-2R digital-to-analog converter","Mixed-signal circuits. About 60 minutes.",S,A,[qs("all three schematics and their `.cir` copies ran and gave the same results. The answers to exercises 3 and 4 were checked with extra runs."),"<b>circuitjs1:</b> the ladder was opened on falstad.com with the codes 0, 1, 7, 8, 10 and 15, and all six outputs were right. The clicks in section 4 were not tried.",QS])
