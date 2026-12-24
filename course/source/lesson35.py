from tpl import *; from dig import *; import lt,numpy as np
from concurrent.futures import ThreadPoolExecutor as TP
SL="sram-cell"; D2=outdir(35,SL)
def mk(title,mode,*d,wd="4u",showd=None):
    s=Sch(title)
    for n,x in(("1",256),("2",592)): inv(s,x,64,n,wp="1u",wn=wd,shown=showd)
    s.net((192,192),"qb","left"); s.w((256,192),(528,192)); s.net((336,192),"q","up"); s.w((592,192),(736,192)); s.net((656,192),"qb","up")
    for n,x,b in(("1",400,"bl"),("2",736,"blb")):
        m=s.put("nmos4","MA"+n,"D",(x,48),"N1 W=2u L=1u",show="2/1"); s.net((x,48),b,"up"); s.w(m["S"],(x,192)); g=m["G"]; s.w(g,(g[0]-16,g[1])); s.net((g[0]-16,g[1]),"wl","left"); b_=m["B"]; s.w(b_,(b_[0]+24,b_[1])); s.gnd((b_[0]+24,b_[1]))
    src(s,"VDD",928,96,"vdd","1.8","1.8 V"); src(s,"VWL",928,256,"wl","PULSE(0 1.8 5n 0.1n 0.1n 10n 100n)","word line")
    if mode=="read":
        for n,y,b in(("CBL",96,"bl"),("CBLB",256,"blb")): cap(s,n,1088,y,"200f"); s.net((1088,y),b,"up")
        ic=".ic V(q)=0 V(qb)=1.8 V(bl)=1.8 V(blb)=1.8"
    else:
        for n,y,b,v,h in(("VBL",96,"bl","0","0 V"),("VBLB",256,"blb","1.8","1.8 V")): src(s,n,1088,y,b,v,h)
        ic=".ic V(q)=1.8 V(qb)=0"
    s.d(ic,".options plotwinsize=0",".tran 0 20n 0 10p",*d,N1,P1); return s
N=["sram_read","sram_read_sizes","sram_write"]
C=[mk("SRAM cell, reading a 0","read",".meas tran qpeak MAX V(q) FROM=5n TO=15n",".meas tran blend FIND V(bl) AT=15n",".meas tran blbend FIND V(blb) AT=15n"),mk("SRAM cell, reading with three transistor sizes","read",".step param WD list 1u 2u 4u",".meas tran qpeak MAX V(q) FROM=5n TO=15n",wd="{WD}",showd="WD/1"),mk("SRAM cell, writing a 0","write",".meas tran tw TRIG V(wl) VAL=0.9 RISE=1 TARG V(qb) VAL=0.9 RISE=1")]
for s,n in zip(C,N): s.save(f"{D2}/{n}")
C[0].fig(TMP+"/l35a.png",6.9,fs=8.5)
if __name__!="__main__": raise SystemExit
R=lt.both(D2,N); print([R[n].m for n in N]); r=R[N[1]]; print([(float(r["V(q)"][z][r.x[z]>5e-9].max()),float(r["V(q)"][z][-1]),float(r["V(qb)"][z][-1])) for z in r.steps()]); r=R[N[2]]; print("write end",r["V(q)"][-1],r["V(qb)"][-1])
r=R[N[0]]; t=r.x*1e9; f=lambda k,a:float(np.interp(a,t,r[k])); print("bl",[(a,round(f("V(bl)",a),3)) for a in(5,6,7,8,10)],"I",(f("V(bl)",5.6)-f("V(bl)",6.6))*200e-15/1e-9*1e6,"t100mV",float(np.interp(-1.7,-r["V(bl)"][t>5],t[t>5]))-5.05)
def xx(a): q=lt.alt(f"{D2}/{N[a[1]]}.cir",*a[2],name=a[0]); return a[0],q.m,float(q["V(q)"][-1]),float(q["V(qb)"][-1])
with TP(3) as p: print(*p.map(xx,[("w1",2,[("P1 W=1u","P1 W=4u")]),("w2",2,[("P1 W=1u","P1 W=8u")]),("w3",2,[("P1 W=1u","P1 W=20u")]),("w4",0,[("N1 W=4u","N1 W=0.3u")]),("w5",0,[("N1 W=2u","N1 W=8u"),("N1 W=4u","N1 W=1u")]),("w6",0,[("200f","1p")])]),sep="\n")
r=R[N[0]]; w=R[N[2]]; F,ax=plt.subplots(1,2,figsize=(6.9,2.7),sharey=True)
for x,r_,L,ti in((ax[0],r,(("wl",GR,"word line"),("bl",O,"bl"),("blb",V,"blb"),("q",B,"q")),"Reading a 0"),(ax[1],w,(("wl",GR,"word line"),("q",B,"q"),("qb",G,"qb")),"Writing a 0")):
    for n,c,l in L: x.plot(r_.x*1e9,r_[f"V({n})"],color=c,lw=1.8,label=l,ls="--" if n=="wl" else "-")
    x.set_xlim(4,9); x.set_xlabel("Time (ns)"); x.set_title(ti,fontsize=9); x.grid(color="#ececec"); x.tick_params(length=0); x.legend(frameon=False,fontsize=8,loc="center right")
ax[0].set_ylabel("Voltage (V)"); p1=done(F,"l35p"); z=R[N[1]]; QP=[float(z["V(q)"][s][z.x[s]>5e-9].max()) for s in z.steps()]; m=R[N[0]].m
I_=(f("V(bl)",5.6)-f("V(bl)",6.6))*200; 
S=[P("Half of a modern processor is memory. The smallest fast memory cell needs only six transistors and stores one bit as long as the power is on. It is called SRAM, for static random-access memory. The design is a balancing act, because the same cell must be easy to write but hard to disturb."),
P("After this lesson you can explain how the cell stores, reads and writes a bit, and choose the transistor sizes. You need lessons 27 and 28."),
P("1. The circuit",h2),img(TMP+"/l35a.png",W),
P("Two inverters feed each other: the output of the first drives the second, and the node `qb` goes back to the first. This is the even ring of lesson 29, and it stores one bit in `q` and its opposite in `qb`. The transistors MA1 and MA2 connect the cell to two long wires, the <b>bit lines</b> `bl` and `blb`. The <b>word line</b> `wl` opens both of them. The two 200 fF capacitors are the bit lines, which are shared by hundreds of cells."),
P("2. How it works",h2),P("<b>Hold.</b> The word line is 0 and the cell is alone. Each inverter confirms the other."),
P("<b>Read.</b> First both bit lines are charged to VDD and released. Then the word line goes to 1. On the side that stores 0, a current flows from the bit line through MA1 and MN1 to ground, and the bit line falls. A sense amplifier sees which of the two lines falls. Lesson 38 builds one."),
P("<b>The danger while reading.</b> MA1 pulls the 0 in the cell up, and MN1 holds it down. If `q` rises too far, the cell flips and the bit is lost. So <b>MN must be stronger than MA</b>."),
P("<b>Write.</b> Strong drivers force one bit line to 0. Now MA1 must pull the stored 1 down against MP1. So <b>MA must be stronger than MP</b>. Together:")]
S+=eq(r"$\\mathrm{strength:}\\qquad MN>MA>MP\\qquad\\qquad\\mathrm{widths\\ here:}\\qquad 4:2:1$".replace("\\\\","\\"),12)
S+=[P("3. Worked example",h2),P("<b>How far does `q` rise during a read?</b> Set the current of MA1 (saturation) equal to that of MN1 (triode region). MA1 has a threshold of about 0.55 V here because of the body effect:")]
S+=eq(r"$\frac{1}{2}\cdot 340\,\mathrm{\mu A}\,(1.8-q-0.55)^2=680\,\mathrm{\mu A}\left(1.3\,q-\frac{q^2}{2}\right)\quad\Rightarrow\quad q\approx 0.22\,\mathrm{V}$",11.5)
S+=[P("That is safely below the switching point of the other inverter. The current is about 180 µA."),
P("<b>How fast is the read?</b> A sense amplifier needs about 100 mV. The time is 200 fF × 0.1 V/180 µA = 0.11 ns."),
P("4. Simulate it",h2)]+files([(N[0],"Read a 0"),(N[1],"The same with WN = 1, 2 and 4 µm"),(N[2],"Write a 0 over a 1")])
S+=steps(["Run `sram_read.asc`. Plot `V(wl)`, `V(bl)`, `V(blb)` and `V(q)`. Look at the bump on `q`.","Run `sram_read_sizes.asc` and compare the bumps.","Run `sram_write.asc` and plot `V(q)` and `V(qb)`. They change places."])
S+=[shot(p1,head=SEE,cap="<b>Left:</b> `bl` falls, and `q` rises a little but survives. <b>Right:</b> the bit line forces the cell to flip.")]
S+=tab([["Quantity","By hand","Simulated"],["Peak of `q` during a read, WN = 4 µm","0.22 V",f"{m['qpeak']:.2f} V"],["The same with WN = 2 µm / 1 µm","",f"{QP[1]:.2f} V / {QP[0]:.2f} V"],["Time until `bl` has fallen by 100 mV","0.11 ns",f"{float(np.interp(-1.7,-r['V(bl)'][t>5],t[t>5]))-5.05:.2f} ns"],["Time to write","",f"{R[N[2]].m['tw']*1e9:.2f} ns"]],(.5,.22,.28))
S+=[P("The peak is higher than by hand because the word line also couples into the cell through the gate of MA1. Even with WN = 1 µm our cell does not flip. But a memory has millions of cells with random mismatch (lesson 14), and the weakest one decides. So the margin must be large."),
P("<b>If your result is different:</b> if `q` starts at 1.8 V, the simulator chose the other stable state. The line `.ic` must set `q` and `qb`. If the cell flips before the word line rises, remove the word `uic` from the `.tran` line.")]
S+=ex(["A cache has 1 megabyte. How many transistors are in its cells?","The bit line is longer and has 1 pF. How long does the read take now?","MP1 and MP2 are made 20 µm wide. Does a write still work?","Why are both bit lines charged to VDD before a read, and not to 0 V?","The supply is lowered to save power. Which operation gets into trouble first, hold, read or write?","A DRAM cell has one transistor and one capacitor. Why is it cheaper, and what is its disadvantage?"])
S+=[P("Key points",h2),P("Two inverters in a loop store a bit. For a safe read the pull-down must beat the access transistor. For a write the access transistor must beat the pull-up. The bit lines are slow, so an amplifier reads a small difference.")]
A=["8 × 2^{20} × 6 = <b>50 million</b>.","Five times longer: <b>about 0.55 ns</b> for 100 mV.","<b>No.</b> In the simulation `q` stays at 1.8 V, because MA1 is too weak against such a PMOS. With 8 µm it still works, but slower.","The NMOS access transistor <b>pulls down well but pulls up badly</b>, and MN is the strongest transistor in the cell. With bit lines at 0 V a read would look like a write of zeros and could destroy the bit.","Usually <b>read or write</b>, because they depend on the balance between transistors. Holding still works at a much lower voltage. Memories are often put to sleep at a low voltage and woken up for access.","It has <b>one transistor instead of six</b>. But the charge leaks away, so every cell must be read and written again about every 64 ms, and each read destroys the charge."]
if __name__=="__main__": build(35,SL,"The SRAM cell","Digital circuits. About 60 minutes.",S,A,[qs("all three schematics and their `.cir` copies ran and gave the same results. The answer to exercise 3 was checked with extra runs."),QS])
