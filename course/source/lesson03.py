from tpl import *; from sch import Sch; import lt,cj,numpy as np,json,sys
D2=f"{T}/lesson-03-op-amp-feedback/circuits"; os.makedirs(D2,exist_ok=True)
# ---- figures
s=Sch("ni"); u=s.add("opamp","U1",288,96,"",show=""); v=s.add("voltage","V1",96,144,"",show="input")
s.w(v["+"],u["P"]); s.w(u["O"],(544,136)); s.net((544,136),"out"); s.gnd(v["-"]); s.net((96,160),"in","up")
r2=s.put("res","R2","B",(320,240),"",rot="R90",show="2 kΩ"); r1=s.put("res","R1","A",(240,256),"",show="1 kΩ")
s.w(u["N"],(240,112),(240,256)); s.w((240,240),r2["B"]); s.w(r2["A"],(480,240),(480,136)); s.gnd(r1["B"]); s.net((240,208),"fb","left"); s.fig(TMP+"/l3a.png",5)
s=Sch("inv"); u=s.add("opamp","U1",336,112,"",show=""); v=s.add("voltage","V1",96,112,"",show="input")
r1=s.put("res","R1","B",(160,128),"",rot="R90",show="1 kΩ"); s.w(v["+"],r1["B"]); s.w(r1["A"],u["N"]); s.w(u["O"],(576,152)); s.net((576,152),"out"); s.gnd(v["-"]); s.net((96,128),"in","up")
r2=s.put("res","R2","B",(352,32),"",rot="R90",show="2 kΩ"); s.w((288,128),(288,32),r2["B"]); s.w(r2["A"],(512,32),(512,152)); s.w(u["P"],(304,176),(304,208)); s.gnd((304,208)); s.fig(TMP+"/l3b.png",5)
def mk(title,*d):
    s=Sch(title); v=s.add("voltage","V1",32,208,"AC 1",show="input"); e=s.put("e","E1","P",(192,160),"{A}",show="gain A"); rp=s.put("res","Rp","B",(272,144),"1k",rot="R90",show="",nm="Rp, 1 kΩ"); c=s.put("cap","Cp","A",(384,160),"15.915u",show="15.9 µF")
    f=s.put("e","E2","P",(464,160),"1",show="gain 1")
    s.w(v["+"],(32,160),e["P"]); s.gnd(v["-"]); s.net((32,160),"in","up"); s.w(e["+"],rp["B"]); s.w(rp["A"],(384,144),c["A"]); s.w((384,144),(448,144),(448,160),f["P"]); s.gnd(e["-"]); s.gnd(c["B"])
    s.w(f["N"],(464,224)); s.w((464,224),f["-"]); s.gnd(f["-"]); s.w(f["+"],(672,144)); s.net((672,144),"out")
    r2=s.put("res","R2","A",(624,176),"{R2}",show="2 kΩ"); r1=s.put("res","R1","A",(624,304),"1k",show="1 kΩ"); s.w((624,144),r2["A"]); s.w(r2["B"],r1["A"]); s.gnd(r1["B"]); s.w((624,288),(160,288),(160,208),e["N"]); s.net((160,288),"fb","left"); s.d(*d); return s
bw=mk("Closed-loop gain and bandwidth",".param A=100k",".step param R2 list 2k 10k 100k",".ac dec 100 1 10Meg",".meas ac gain FIND mag(V(out)) AT=1",".meas ac bw WHEN mag(V(out))=gain/sqrt(2) FALL=1")
er=mk("Gain error from a finite open-loop gain",".param R2=2k",".step param A list 100 1k 100k",".ac lin 2 0.01 0.02")
for s,n in((bw,"feedback_bandwidth"),(er,"feedback_gain_error")): s.save(f"{D2}/{n}")
bw.fig(TMP+"/l3c.png",6.2,fs=8.5,marks=[(140,96,560,268,"#eef4fc","op amp model")])
R={n:lt.run(f"{D2}/{n}.asc") for n in("feedback_bandwidth","feedback_gain_error")}; C={n:lt.run(f"{D2}/{n}.cir") for n in R}
r=R["feedback_bandwidth"]; res=[]; F,x=fig("a",h=2.45)
for sl,c,n in zip(r.steps(),(B,O,G),(3,11,101)):
    f=r.x[sl]; g=abs(r["V(out)"][sl]); k=np.where(g<g[0]/2**.5)[0][0]; res.append((g[0],np.interp(-g[0]/2**.5,-g[k-1:k+1],f[k-1:k+1]))); x.semilogx(f,20*np.log10(g),color=c,lw=2); x.text(1.5,20*np.log10(g[0])+3,f"gain {n}",color=c)
f=np.logspace(0,7,200); x.semilogx(f,20*np.log10(1e5/np.sqrt(1+(f/10)**2)),color=GR,lw=1.3,ls="--"); x.text(120,82,"op amp alone",color=GR)
x.set_ylim(-20,105); x.set_xlim(1,1e7); x.set_xticks([1,10,100,1e3,1e4,1e5,1e6,1e7],["1","10","100","1k","10k","100k","1M","10M"]); x.set_xlabel("Frequency (Hz)"); x.set_ylabel("Gain (dB)"); pb=done(F,"l3bw")
r=R["feedback_gain_error"]; ge=[abs(r["V(out)"][sl][0]) for sl in r.steps()]; print(res,ge,[abs(C["feedback_gain_error"]["V(out)"][s][0]) for s in C["feedback_gain_error"].steps()])
# ---- circuitjs1
def ni(a,f=1000): return f"""$ 1 0.000002 10.20027730826997 50 5 50 5e-11
v 96 272 96 176 0 1 {f} {a} 0 0 0.5
w 96 176 256 176 0
a 256 160 400 160 8 15 -15 1000000 0 0 100000
w 256 144 208 144 0
w 208 144 208 240 0
r 208 240 400 240 0 2000
w 400 240 400 160 0
r 208 240 208 336 0 1000
g 208 336 208 352 0 0
g 96 272 96 352 0 0
O 400 160 496 160 0 0
o 0 16 0 4098 10 0.1 0 2 0 3
o 10 16 0 4098 20 0.1 1 2 10 3
"""
def iv(a): return f"""$ 1 0.000002 10.20027730826997 50 5 50 5e-11
v 64 272 64 144 0 1 1000 {a} 0 0 0.5
r 64 144 208 144 0 1000
w 208 144 256 144 0
a 256 160 400 160 8 15 -15 1000000 0 0 100000
w 256 176 256 256 0
g 256 256 256 288 0 0
w 208 144 208 64 0
r 208 64 400 64 0 2000
w 400 64 400 160 0
g 64 272 64 288 0 0
O 400 160 496 160 0 0
o 0 16 0 4098 10 0.1 0 2 0 3
o 10 16 0 4098 20 0.1 1 2 10 3
"""
for n,t in(("noninverting",ni(3)),("inverting",iv(3))): open(f"{D2}/{n}_circuitjs.txt","w").write(t)
cache=TMP+"/l3.json"
if not os.path.exists(cache) or "-r" in sys.argv:
    json.dump(cj.run({"ni":(ni(3),[0,10]),"clip":(ni(6),[0,10]),"inv":(iv(3),[0,10])},ms=12000,shots=TMP),open(cache,"w"))
J=json.load(open(cache)); pk={}
for k in J: a=np.array(J[k]["S"]); pk[k]=(abs(a[:,1]).max(),a[:,2].min(),a[:,2].max(),len(a),a[np.argmax(a[:,1]),2])
print(pk)
F,ax=plt.subplots(1,2,figsize=(6.7,2.5),sharey=True)
for x,k,t in zip(ax,("ni","clip"),("3 V input","6 V input")):
    a=np.array(J[k]["S"]); t0=np.ceil(a[0,0]/1e-3)*1e-3; m=(a[:,0]>=t0)&(a[:,0]<t0+2e-3); x.plot((a[m,0]-t0)*1e3,a[m,1],color=GR,lw=1.6); x.plot((a[m,0]-t0)*1e3,a[m,2],color=B,lw=2); x.set_title(t,fontsize=9.5,loc="left"); x.grid(color="#ececec"); x.set_xlabel("Time (ms)"); x.tick_params(length=0)
ax[0].set_ylabel("Voltage (V)"); ax[0].set_ylim(-19,19); ax[0].text(.3,10,"output",color=B); ax[0].text(.55,2,"input",color=GR); ax[1].text(.02,16.2,"limit: 15 V",color=I); pc=done(F,"l3clip")
S=[P("An op amp has a huge gain that changes from part to part. Feedback turns it into an accurate amplifier whose gain is set by two resistors. The second half of this course opens up the op amp and builds one, so it pays to know first what is asked of it."),
P("After this lesson you can design inverting and non-inverting amplifiers, and predict their gain error and bandwidth. You need lessons 1 and 2."),
P("1. The circuit",h2),img(TMP+"/l3a.png",W*.72),P("<b>Non-inverting amplifier.</b> The input goes straight to the + pin. R1 and R2 send part of the output back to the − pin."),
P("2. How it works",h2),P("The op amp multiplies the difference between its two inputs by its open-loop gain A, often 100 000 or more. R1 and R2 return the fraction β (beta) of the output:")]
S+=eq(r"$V_{out}=A\,(V_{in}-V_{fb})\qquad\qquad V_{fb}=\beta V_{out}\qquad\qquad \beta=\dfrac{R_1}{R_1+R_2}$")
S+=[P("Suppose V_{fb} is too low. The output then rises, and pulls V_{fb} up until it almost meets V_{in}. That is negative feedback. Solving the two equations gives the closed-loop gain:")]
S+=eq(r"$\dfrac{V_{out}}{V_{in}}=\dfrac{A}{1+A\beta}\approx\dfrac{1}{\beta}=1+\dfrac{R_2}{R_1}\qquad \mathrm{when}\ A\beta\gg 1$")
S+=[P("A has dropped out. The product Aβ is called the <b>loop gain</b>. The gain falls short of the ideal value by about 1 part in Aβ, so a loop gain of 1000 means an error of about 0.1%."),
P("<b>Two working rules.</b> With large loop gain and no clipping, the two inputs sit at almost the same voltage. In addition, almost no current flows into them. These two rules solve most op amp circuits."),
KeepTogether([img(TMP+"/l3b.png",W*.72),P("<b>Inverting amplifier.</b> The + pin is grounded, so the feedback holds the − pin at 0 V too, a <b>virtual ground</b>. The input current V_{in}/R1 has nowhere to go except through R2:")]+eq(r"$\dfrac{V_{out}}{V_{in}}=-\dfrac{R_2}{R_1}$")),
P("<b>Bandwidth.</b> A falls with frequency, usually by 10 times per decade. The frequency where it reaches 1 is the gain-bandwidth product, GBW. The circuit stops following when the loop gain falls to 1, so more gain costs bandwidth:")]
S+=eq(r"$f_{-3\mathrm{dB}}\approx\beta\times GBW$")
S+=[P("3. Worked example",h2),P("Take R1 = 1 kΩ, R2 = 2 kΩ, A = 100 000 and GBW = 1 MHz. Then β = 1/3 and the ideal gain is 3."),
P("The loop gain is 100 000/3 = 33 000, so the gain error is only 0.003%. The bandwidth is 1 MHz/3 = 333 kHz. A 3 V input gives 9 V out. If the op amp can only reach ±15 V, inputs above 5 V will clip."),
P("4. Simulate it",h2),P("A. circuitjs1, in the browser",h3)]
S+=steps([f"Open the {link(cj.link(ni(3)),'non-inverting amplifier')}. If the link fails, choose File, Import From Text, and paste `noninverting_circuitjs.txt`.","Compare the two scope traces at the bottom. The output is three times the input and has the same sign.","Double-click the source and raise its peak voltage from 3 V to 6 V. The top and bottom of the output go flat at 15 V.",f"Open the {link(cj.link(iv(3)),'inverting amplifier')} (`inverting_circuitjs.txt`). Hold the mouse over the − pin wire: it stays at 0 V."])
S+=[P("B. LTspice or QSPICE",h3),P("The browser op amp is ideal in speed. To see bandwidth we need a model with a falling gain: E1 has gain A, Rp and Cp make it fall above 10 Hz, and E2 is a buffer that isolates them."),img(TMP+"/l3c.png",W*.88),Spacer(1,6)]
S+=tab([["LTspice","QSPICE","What it shows"],["`feedback_bandwidth.asc`","`feedback_bandwidth.qsch`","Gains of 3, 11 and 101"],["`feedback_gain_error.asc`","`feedback_gain_error.qsch`","A = 100, 1000 and 100 000"]],(.36,.36,.28))
S+=steps(["Run `feedback_bandwidth.asc` and plot `V(out)`. The log lists the gain and bandwidth of each run.","Run `feedback_gain_error.asc`. Plot `V(out)` and read the three levels. For a linear scale, right-click the left axis."])
S+=[P("5. What you should see",h2),shot(pc,"<b>Same amplifier, two input sizes.</b> With 6 V in, the ideal output would be 18 V, so it clips."),shot(pb,"<b>Gain against frequency.</b> Each curve meets the op amp's own curve and then follows it down.")]
S+=tab([["Quantity","Formula","Simulated"],["Peak output, 3 V in","9.00 V",f"{pk['ni'][2]:.2f} V"],["Inverting, 3 V in","−6.00 V",f"−{abs(pk['inv'][4]):.2f} V"]]+[[f"Bandwidth, gain {n}",f"{1000/n:.3g} kHz",f"{q[1]/1e3:.3g} kHz"] for n,q in zip((3,101),(res[0],res[2]))]+[[f"Gain with A = {n}",f"{3/(1+3/a):.4f}",f"{g:.4f}"] for n,a,g in zip(("100","1000"),(100,1000),ge)],(.4,.3,.3))
S+=[P("<b>If your result is different:</b> an output stuck near +15 V or −15 V usually means the + and − pins are swapped. That makes the feedback positive, and the op amp runs away from balance instead of toward it."),
KeepTogether([P("6. Exercises",h2),P("Calculate first, then check. Answers are on the last page.")]+steps(["Design a non-inverting gain of 10 with R1 = 1 kΩ. Find R2.","With GBW = 1 MHz, what bandwidth does that amplifier have?","You need a gain of 100 with less than 0.1% error. How large must A be?","What do you get if R2 = 0 and R1 is removed? Where is it useful?","An inverting amplifier has R1 = 1 kΩ and R2 = 10 kΩ. What resistance does the source see?","The limit is ±15 V and the gain is 3. What is the largest undistorted sine input, as a peak value?"])),
P("Key points",h2),P("Negative feedback trades raw gain for accuracy. The closed-loop gain is about 1/β, the error is about 1/(Aβ), and the bandwidth is about β × GBW. In lesson 18 the same loop gain decides whether the circuit is stable.")]
A=["10 = 1 + R2/R1, so R2 = <b>9 kΩ</b>.","β = 0.1, so 0.1 × 1 MHz = <b>100 kHz</b>.","The loop gain Aβ must exceed 1000 with β = 1/100, so A must exceed <b>100 000</b>.","The output follows the input with a <b>gain of 1</b>. This voltage follower takes almost no current from the source but can drive a load.","<b>1 kΩ</b>. The − pin is a virtual ground, so the source sees only R1. The non-inverting circuit loads its source far less.","15 V/3 = <b>5 V</b> peak."]
if __name__=="__main__": build(3,"op-amp-feedback","Op amp and negative feedback","Warm-up. About 60 minutes.",S,A,["<b>circuitjs1:</b> both links were opened on falstad.com. The 3 V and 6 V plots and the inverting result come from there.",qs("both schematics and their `.cir` copies ran without errors. The bandwidth and gain error results come from those runs."),QS])
