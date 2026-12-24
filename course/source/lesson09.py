from tpl import *; from sch import Sch; from models import *; import lt,numpy as np
from concurrent.futures import ThreadPoolExecutor as TP
SL="followers"; D2=outdir(9,SL)
def mos(title,vg,*d,rl=0):
    s=Sch(title); m=s.add("nmos4","M1",240,112,"N1 W=20u L=1u",show="20/1"); g=s.add("voltage","VG",96,176,vg,show="1.4 V bias\nplus signal"); v=s.add("voltage","VDD",464,96,"1.8",show="1.8 V"); i=s.put("current","I1","+",(288,256),"100u",show="100 µA")
    s.w(g["+"],m["G"]); s.gnd(g["-"]); s.w(m["D"],(288,64),(464,64),v["+"]); s.gnd(v["-"]); s.w(m["S"],i["+"]); s.w((288,240),(384,240)); s.net((384,240),"out"); s.gnd(i["-"]); s.w(m["B"],(320,160),(320,208)); s.c[0].nm="M1"
    s.gnd((320,208)) if 0 else s.net((320,208),"0") if 0 else s.flags.append(((320,208),"0")); s.net((96,192),"in","up"); s.net((384,64),"vdd","up"); s.d(*d,N1); return s
def bjt(title,vb,*d):
    s=Sch(title); m=s.add("npn","Q1",256,112,"QN",show=""); g=s.add("voltage","VS",32,192,vb,show="2.5 V bias\nplus signal"); rs=s.put("res","RS","B",(80,160),"10k",rot="R90",show="10 kΩ"); v=s.add("voltage","VCC",544,96,"5",show="5 V"); i=s.put("current","I1","+",(320,240),"0.5m",show="0.5 mA"); rl=s.put("res","RL","A",(464,240),"10k",show="10 kΩ")
    s.w(g["+"],(32,160),rs["B"]); s.w(rs["A"],m["B"]); s.gnd(g["-"]); s.w(m["C"],(320,64),(544,64),v["+"]); s.gnd(v["-"]); s.w(m["E"],i["+"]); s.w((320,224),(464,224),rl["A"]); s.w((464,224),(512,224)); s.net((512,224),"out"); s.gnd(i["-"]); s.gnd(rl["B"]); s.net((32,160),"in","up"); s.net((448,64),"vcc","up"); s.d(*d,QN); return s
AC=(".ac dec 20 1 1Meg",".meas ac gain FIND mag(V(out)) AT=1k"); OP=(".op",".options logopinfo")
N=["source_follower_gain","source_follower_op","source_follower_dc","emitter_follower_gain","emitter_follower_op","emitter_follower_dc"]
C=[mos("Source follower, gain","1.4 AC 1",*AC),mos("Source follower, operating point","1.4",*OP),mos("Source follower, DC transfer","1.4",".dc VG 0 1.8 0.005"),bjt("Emitter follower, gain","2.5 AC 1",*AC),bjt("Emitter follower, operating point","2.5",*OP),bjt("Emitter follower, DC transfer","2.5",".dc VS 0 5 0.01")]
for s,n in zip(C,N): s.save(f"{D2}/{n}")
C[0].fig(TMP+"/l9a.png",3.7,fs=8.5); C[3].fig(TMP+"/l9b.png",4.2,fs=8.5)
def amp(fol,*d):
    s=Sch("Lesson 6 amplifier driving 2 kohm, "+("through a follower" if fol else "directly")); m=s.add("nmos","M1",208,176,"N1 W=10u L=1u",show="10/1"); g=s.add("voltage","VG",64,240,"0.7 AC 1",show="0.7 V\n+ signal"); r=s.put("res","RD","B",(256,128),"20k",show="20 kΩ"); v=s.add("voltage","VDD",736,96,"1.8",show="1.8 V")
    s.w(g["+"],m["G"]); s.gnd(g["-"]); s.gnd(m["S"]); s.w(r["B"],m["D"]); s.w(r["A"],(256,32),(736,32),v["+"]); s.gnd(v["-"]); x=544
    c=s.put("cap","CC","B",(560,224) if fol else (400,160),"1",rot="R90",show="very large"); rl=s.put("res","RL","A",(656,240),"2k",show="2 kΩ")
    if fol:
        f=s.add("nmos4","M2",352,80,"N1 W=20u L=1u",show="20/1"); s.w((256,160),f["G"]); s.w(f["D"],(400,32)); i=s.put("current","I1","+",(400,240),"100u",show="100 µA"); s.w(f["S"],i["+"]); s.gnd(i["-"]); s.w(f["B"],(432,128),(432,160)); s.flags.append(((432,160),"0")); s.w((400,224),c["B"]); s.net((400,208),"x","left")
    else: s.w((256,160),c["B"])
    s.w(c["A"],(656,c["A"][1]),rl["A"]); s.gnd(rl["B"]); s.net((656,224),"out"); s.net((64,256),"in","up"); s.d(*d,N1); return s
A2=[amp(0,*AC),amp(1,*AC)]; N2=["amplifier_direct","amplifier_with_follower"]
for s,n in zip(A2,N2): s.save(f"{D2}/{n}")
A2[1].fig(TMP+"/l9c.png",6,fs=8.5)
R=lt.both(D2,N+N2); db=lambda r:10**(r.m["gain"][0]/20); g=[db(R[n]) for n in(N[0],N[3],*N2)]; qm=lt.op(R[N[1]])["M1"]; qb=lt.op(R[N[4]])["Q1"]; vo=[float(R[n]["V(out)"][0]) for n in(N[1],N[4])]; print(g,vo,qm,qb)
F,ax=plt.subplots(1,2,figsize=(6.7,2.7))
for x,n,c,t,m,b,vv in zip(ax,(N[2],N[5]),(B,O),("MOSFET","BJT"),(1.8,5),(1.4,2.5),vo):
    r=R[n]; x.plot([0,m],[0,m],color=GR,ls="--",lw=1); x.plot(r.x,np.maximum(r["V(out)"],0),color=c,lw=2); x.set_title(t,fontsize=9.5,loc="left"); x.grid(color="#ececec"); x.tick_params(length=0); x.set_xlabel("Input (V)"); x.set_xlim(0,m); x.set_ylim(0,m); mark(x,b,vv,f"{vv:.2f} V",(6,-12),c); x.text(m*.42,m*.5,"output = input",color=GR,ha="right")
ax[0].set_ylabel("Output (V)"); p1=done(F,"l9d")
f=D2+"/"
with TP(4) as p:
    J=[p.submit(lt.alt,f+N[0]+".cir",("N1 W=20u","N1 W=40u"),name="c1"),p.submit(lt.alt,f+N[0]+".cir",("M1 vdd in out 0","M1 vdd in out out"),name="c2"),p.submit(lt.alt,f+N[3]+".cir",("RL out 0 10k","RL out 0 1k"),name="c3"),p.submit(lt.alt,f+N[1]+".cir",("M1 vdd in out 0","M1 vdd in out out"),name="c4"),p.submit(lt.alt,f+N[4]+".cir",("RL out 0 10k","RL out 0 1k"),name="c5")]
    print("EX",[db(j.result()) for j in J[:3]],J[3].result()["V(out)"][0],lt.op(J[4].result())["Q1"]["Ic"])
S=[P("Lessons 6 and 7 gave voltage gain, but a load resistor stole much of it. A follower has a gain just below 1 and yet is one of the most useful stages. It copies the voltage and can drive a load. Many op amps have one at the output."),
P("After this lesson you can calculate the gain, level shift and output resistance of a follower, and decide when an amplifier needs one. You need lessons 6 and 7."),
P("1. The circuit",h2),Table([[img(TMP+"/l9a.png",W*.47),img(TMP+"/l9b.png",W*.52)]],colWidths=[W*.48,W*.52],style=[("VALIGN",(0,0),(-1,-1),"TOP"),("LEFTPADDING",(0,0),(-1,-1),0),("RIGHTPADDING",(0,0),(-1,-1),0)]),P("The input goes to the gate or base. The output is the source or emitter, which a current source pulls down. Left: MOSFET source follower. Right: BJT emitter follower with a 10 kΩ source and a 10 kΩ load. The body of M1 goes to ground, as it must for an NMOS on a normal chip."),
P("2. How it works",h2),P("The current is fixed, so V_{GS} (or V_{BE}) is nearly fixed as well. If the input rises by 100 mV, the output must rise by nearly 100 mV to keep it so. The output follows, one V_{GS} or V_{BE} lower. This is the <b>level shift</b>."),
P("<b>Source follower.</b> The source moves but the body does not. That changes the threshold (lesson 4, exercise 6) and works against the signal. It is described by a second transconductance, g_{mb}:")]
S+=eq(r"$A_v=\dfrac{g_m}{g_m+g_{mb}+g_{ds}}\qquad\qquad R_{out}=\dfrac{1}{g_m+g_{mb}+g_{ds}}$")
S+=[P("<b>Emitter follower.</b> A BJT has no body effect and a large g_{m}. Looking into the emitter you see 1/g_{m}, plus the source resistance divided by β + 1:")]
S+=eq(r"$R_{out}\approx\dfrac{1}{g_m}+\dfrac{R_S}{\beta+1}\qquad\qquad A_v\approx\dfrac{R_L}{R_L+R_{out}}\qquad\qquad R_{in}\approx(\beta+1)(r_e+R_L)$")
S+=[P("Here r_{e} is short for 1/g_{m}. The BJT makes a load look β times larger to the source, and a source look β times smaller to the load. The MOSFET takes no DC input current at all."),
P("3. Worked example",h2),P("<b>MOSFET,</b> W/L = 20, 100 µA, gate at 1.4 V. Guess an output of 0.55 V. The threshold is then 0.5 + 0.45(√1.35 − √0.8) = 0.62 V. The overdrive is √(100/(85 × 20 × 1.125)) = 0.23 V. So the output is 1.4 − 0.62 − 0.23 = 0.55 V, and the guess was right.")]
S+=eq(r"$g_m=\dfrac{200\ \mathrm{\mu A}}{0.229\ \mathrm{V}}=0.875\ \mathrm{mS}\quad g_{mb}=0.169\ \mathrm{mS}\quad g_{ds}=0.009\ \mathrm{mS}\quad A_v=\dfrac{0.875}{1.053}=0.83\quad R_{out}=950\ \Omega$",11)
S+=[P("<b>BJT.</b> The output sits near 1.7 V, so RL takes 0.17 mA and I_{C} is about 0.67 mA. Then 1/g_{m} = 39 Ω and 10 kΩ/156 = 64 Ω. R_{out} is about 103 Ω and the gain is 10 000/10 103 = 0.99."),
P("4. Simulate it",h2)]+tab([["LTspice (each has a `.qsch` twin)","What it shows"],["`source_follower_op.asc`, `emitter_follower_op.asc`","Level shift, g_{m}, g_{mb}"],["`source_follower_gain.asc`, `emitter_follower_gain.asc`","Gain"],["`source_follower_dc.asc`, `emitter_follower_dc.asc`","Output against input"],["`amplifier_direct.asc`, `amplifier_with_follower.asc`","Lesson 6 stage driving 2 kΩ"]],(.68,.32))
S+=steps(["Run the two `_op` files. Compare the input and output voltages, and find `Gmb` for M1 in the log.","Run the two `_gain` files. The gain in the log is in dB, so −1.61 dB is 0.83.","Run the two `_dc` files and plot input and output together. The gap between the lines is the level shift.","Run the two `amplifier` files. The circuit below puts a follower between the lesson 6 amplifier and a 2 kΩ load."])
S+=[img(TMP+"/l9c.png",W*.85),shot(p1,head=SEE,cap="<b>Output against input.</b> The BJT line runs parallel to the dashed one. The MOSFET line is less steep because of the body effect.")]
S+=tab([["Quantity","By hand","Simulated"],["MOSFET output for 1.4 V in","0.55 V",f"{vo[0]:.2f} V"],["MOSFET gain","0.83",f"{g[0]:.3f}"],["BJT output for 2.5 V in","1.7 V",f"{vo[1]:.2f} V"],["BJT gain","0.99",f"{g[1]:.3f}"],["Amplifier into 2 kΩ, direct","0.68",f"{g[2]:.2f}"],["Amplifier into 2 kΩ, with follower","4.0",f"{g[3]:.2f}"]],(.46,.27,.27))
S+=[P("Without the follower, 18.7 kΩ of output resistance meets 2 kΩ and the gain drops from 7.0 to 0.68. With it, the gain is 7.0 × 0.83 × 2000/(2000 + 950) = 4.0. That is six times better, from a stage with no gain of its own."),
P("<b>The price.</b> The level shift uses up supply voltage. The output can never get closer to the supply than one V_{GS}. On 1.8 V that hurts, so low-voltage op amps often avoid followers."),
P("<b>If your result is different:</b> a MOSFET gain near 0.99 means the body is tied to the source. Its body pin must go to ground.")]
S+=ex(["Double W to 40 µm at the same current. Estimate the new MOSFET gain. Is it worth it?","What would the MOSFET gain be with the body tied to the source?","Change RL of the BJT follower to 1 kΩ. Estimate the gain. (I_{C} rises to about 2.1 mA.)","What resistance does the 10 kΩ source see at the base of Q1 with RL = 10 kΩ?","Let I1 pull down to a −5 V supply and use a 1 kΩ load to ground. How far below 0 V can the output go?","Why must a PNP or PMOS follower be added to pull a load down strongly? (See lesson 21.)"])
S+=[P("Key points",h2),P("A follower copies a voltage one V_{GS} or V_{BE} lower, with an output resistance near 1/g_{m}. The body effect limits the MOSFET version to about 0.83 here. Use a follower where a high-resistance output meets a low-resistance load.")]
A=["g_{m} grows by about √2, and so does g_{mb}. Their ratio stays, so the gain hardly changes: <b>0.83</b>. The output resistance does fall by about 30%.","Without g_{mb} it is 0.875/0.884 = <b>0.99</b>. On a normal chip this needs a PMOS, whose body can have its own well.","1/g_{m} = 12 Ω and 10 kΩ/156 = 64 Ω, so 1000/1076 = <b>0.93</b>.","156 × (39 Ω + 10 kΩ) = <b>about 1.6 MΩ</b>.","Once Q1 turns off, only the 0.5 mA of I1 is left to flow through RL. That gives <b>−0.5 V</b> and no lower, however negative the input goes.","An NPN can only push current out. Pulling is left to the fixed current source, which wastes power all the time. A <b>complementary pair</b> pushes and pulls."]
if __name__=="__main__": build(9,SL,"Source follower and emitter follower","Amplifiers. About 60 minutes.",S,A,[qs("all eight schematics and their `.cir` copies ran and gave the same results. The answers to exercises 1 to 3 were checked with extra runs."),QS])
