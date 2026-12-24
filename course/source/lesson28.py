from tpl import *; from dig import *; import lt,cj,json,numpy as np
from concurrent.futures import ThreadPoolExecutor as TP
SL="nand-and-nor"; D2=outdir(28,SL)
PA,PB="PULSE(0 1.8 5n 0.05n 0.05n 5n 10n)","PULSE(0 1.8 10n 0.05n 0.05n 10n 20n)"
def mk(title,kind,*d,a=PA,b=PB,wp="5.67u",wn="4u",cl="50f"):
    s=Sch(title); nd=kind=="nand"; P=lambda n,pin,at,rot:s.put("pmos",n,pin,at,f"P1 W={wp} L=1u",rot,show=sz(wp)); Nn=lambda n,pin,at,rot="R0":s.put("nmos4",n,pin,at,f"N1 W={wn} L=1u",rot,show=sz(wn))
    if nd:
        p=P("MPA","S",(240,48),"M180"); q=P("MPB","S",(432,48),"M180"); s.w((240,48),(432,48)); s.net((336,48),"vdd","up"); s.w(p["D"],(240,176)); s.w(q["D"],(432,176)); s.w((240,176),(592,176)); m=Nn("MNA","D",(336,208)); n=Nn("MNB","D",(336,336)); s.w((336,176),m["D"]); s.w(m["S"],n["D"]); s.net((336,320),"m","right"); s.gnd(n["S"])
        for z,t in((p,"a"),(q,"b"),(m,"a"),(n,"b")): g=z["G"]; s.w(g,(g[0]-32,g[1])); s.net((g[0]-32,g[1]),t,"left")
        for z in(m,n): x,y=z["B"]; s.w((x,y),(x+32,y)); s.net((x+32,y),"0") if 0 else s.flags.append(((x+32,y),"0"))
    else:
        p=P("MPA","S",(336,48),"M180"); q=s.put("pmos4","MPB","S",(336,176),f"P1 W={wp} L=1u","M180",show=sz(wp)); s.net((336,48),"vdd","up"); s.w(p["D"],q["S"]); s.net((336,160),"m","left"); x,y=q["B"]; s.w((x,y),(x+24,y)); s.net((x+24,y),"vdd","right"); q.show=q.nm=""; s.w(q["D"],(336,304)); s.w((240,304),(592,304))
        m=s.put("nmos","MNA","D",(240,336),f"N1 W={wn} L=1u",show=sz(wn)); n=s.put("nmos","MNB","D",(432,336),f"N1 W={wn} L=1u",show=sz(wn)); s.w((240,304),m["D"]); s.w((432,304),n["D"]); s.gnd(m["S"]); s.gnd(n["S"])
        for z,t in((p,"a"),(q,"b"),(m,"a"),(n,"b")): g=z["G"]; s.w(g,(g[0]-32,g[1])); s.net((g[0]-32,g[1]),t,"left")
    y=176 if nd else 304; s.w((560,y),(560,y+32)); cap(s,"CL",560,y+32,cl); s.net((592,y),"out"); src(s,"VDD",720,80,"vdd","1.8","1.8 V"); src(s,"VA",720,224,"a",a,"input a"); src(s,"VB",720,368,"b",b,"input b"); s.d(*d,N1,P1); return s
def dl(a,b,ed): return (f".meas tran {a} TRIG V({ed[0]}) VAL=0.9 {ed[1]}=1 TARG V(out) VAL=0.9 {ed[2]}=1",)
TR=(".tran 0 42n 0 10p",)
N=["nand2","nor2","nand2_worst","nor2_worst"]
STEP="PULSE(0 1.8 1n 0.02n 0.02n 5n 10n)"
DM=(".tran 0 11n 0 5p",".meas tran tphl TRIG V(a) VAL=0.9 RISE=1 TARG V(out) VAL=0.9 FALL=1",".meas tran tplh TRIG V(a) VAL=0.9 FALL=1 TARG V(out) VAL=0.9 RISE=1")
C=[mk("CMOS NAND gate","nand",*TR),mk("CMOS NOR gate","nor",*TR,wp="11.34u",wn="2u"),mk("CMOS NAND gate, delay","nand",*DM,a=STEP,b="1.8"),mk("CMOS NOR gate, delay","nor",*DM,a=STEP,b="0",wp="11.34u",wn="2u")]
def xor(a,b): return "$ 1 0.000005 10.2 50 5 50 5e-11\n"+"\n".join([f"L 96 112 48 112 0 {a} false 5 0",f"L 96 304 48 304 0 {b} false 5 0","M 704 208 768 208 0 2.5","151 192 208 304 208 0 2 0 5","151 384 128 496 128 0 2 0 5","151 384 288 496 288 0 2 0 5","151 592 208 704 208 0 2 0 5"]+["w %d %d %d %d 0"%w for w in((96,112,160,112),(160,112,384,112),(160,112,160,192),(160,192,192,192),(96,304,160,304),(160,304,384,304),(160,304,160,224),(160,224,192,224),(304,208,336,208),(336,208,336,144),(336,144,384,144),(336,208,336,272),(336,272,384,272),(496,128,544,128),(544,128,544,192),(544,192,592,192),(496,288,544,288),(544,288,544,224),(544,224,592,224))]+["x 40 90 60 90 4 16 A","x 40 282 60 282 4 16 B","x 96 370 300 370 4 16 Click\\sA\\sor\\sB\\sto\\schange\\sit"])+"\n"
open(D2+"/xor_from_nands_circuitjs.txt","w").write(xor(0,0))
for s,n in zip(C,N): s.save(f"{D2}/{n}")
C[0].fig(TMP+"/l28a.png",4.9); C[1].fig(TMP+"/l28b.png",4.9)
if __name__!="__main__": raise SystemExit
R=lt.both(D2,N)
for n in N[:2]: r=R[n]; print(n,[(a,b,round(float(np.interp(t*1e-9,r.x,r["V(out)"])),2)) for t,a,b in((4,0,0),(9,1,0),(14,0,1),(19,1,1))])
f=lambda k:f"{D2}/{N[k]}.cir"
def xx(a): return a[0],lt.alt(f(a[1]),*a[2],name=a[0]).m
with TP(3) as p: print(*p.map(xx,[("j1",2,[("W=4u","W=2u")]),("j2",3,[("W=11.34u","W=5.67u")]),("j3",2,[("@CL","CL * 100f")])]),sep="\n")

cache=TMP+"/l28.json"
if not os.path.exists(cache): json.dump(cj.run({f"x{a}{b}":(xor(a,b),[2]) for a in(0,1) for b in(0,1)},ms=2500,shots=TMP),open(cache,"w"))
J=json.load(open(cache)); XR={k:J[k]["S"][-1][1] for k in J}; print(XR)
PX=cj.pic("x10")
r=[R[n] for n in N[:2]]; F,ax=plt.subplots(3,1,figsize=(6.7,3.2),sharex=True)
q=r[0]; ax[0].plot(q.x*1e9,q["V(a)"],color=O,lw=1.8); ax[0].plot(q.x*1e9,q["V(b)"]-2.4,color=G,lw=1.8); ax[0].set_yticks([]); ax[0].text(.4,.5,"a",color=O); ax[0].text(.4,-1.9,"b",color=G)
for x,q,t in((ax[1],r[0],"NAND"),(ax[2],r[1],"NOR")): x.plot(q.x*1e9,q["V(out)"],color=B,lw=2); x.set_ylim(-.3,2.1); x.set_ylabel(t); x.set_yticks([0,1.8])
for x in ax: x.grid(color="#ececec",axis="x"); x.tick_params(length=0); x.set_xlim(0,40); x.set_xticks(range(0,41,5))
ax[2].set_xlabel("Time (ns)"); p1=done(F,"l28t"); m1,m2=R[N[2]].m,R[N[3]].m
S=[P("An inverter has one input. With two more transistors you get a gate with two inputs that can decide something. This lesson builds the two basic gates, NAND and NOR, and shows that NAND alone is enough to build everything else."),
P("After this lesson you can draw any simple CMOS gate from its truth table, size its transistors, and say why designers prefer NAND to NOR. You need lesson 27."),
P("1. The circuit",h2),Table([[img(TMP+"/l28a.png",W*.49),img(TMP+"/l28b.png",W*.49)]],colWidths=[W*.5]*2,style=[("VALIGN",(0,0),(-1,-1),"TOP")]),
P("<b>Left: NAND.</b> The two NMOS are in series, the two PMOS in parallel. <b>Right: NOR.</b> It is the other way round. The lower PMOS of the NOR gate is 11/1 as well, and its body goes to VDD."),
P("2. How it works",h2),
P("<b>NAND.</b> The output can only go low when both NMOS conduct, so when a <b>and</b> b are 1. If either input is 0, its PMOS pulls the output high. <b>NOR.</b> Here one NMOS is enough to pull the output low, so when a <b>or</b> b is 1.")]
S+=tab([["a","b","NAND","NOR"],["0","0","1","1"],["1","0","1","0"],["0","1","1","0"],["1","1","0","0"]],(.2,.2,.3,.3))
S+=[P("<b>The rule for any CMOS gate.</b> Build the NMOS network first: series means AND, parallel means OR. Then build the PMOS network as its mirror image: series becomes parallel and the reverse. For every input exactly one of the two networks conducts. The output is always inverted, so plain AND needs a NAND and an inverter."),
P("<b>Sizes.</b> Two transistors in series have twice the resistance. To keep the delay of the inverter, each must be twice as wide. The rule covers the worst case, when only one path conducts."),
P("3. Worked example",h2),P("We want both gates as strong as the inverter of lesson 27, with WN = 2 µm and WP = 5.67 µm.")]
S+=tab([["Gate","Each NMOS","Each PMOS","Total width","Width at one input"],["Inverter","2 µm","5.67 µm","7.7 µm","7.7 µm"],["NAND","2 × 2 = 4 µm","5.67 µm","19.3 µm","9.7 µm"],["NOR","2 µm","2 × 5.67 = 11.3 µm","26.7 µm","13.3 µm"]],(.16,.2,.24,.18,.22))
S+=[P("The NOR gate is 38% larger, and it loads the gate before it 38% more, all because it puts the slow PMOS in series. That is why libraries use NAND wherever they can."),
P("4. Simulate it",h2),P("A. LTspice or QSPICE",h3)]+files([(N[0],"NAND, all four input combinations"),(N[1],"NOR, all four input combinations"),(N[2],"NAND delay, input a switches"),(N[3],"NOR delay, input a switches")])
S+=steps(["Run `nand2.asc`. Plot `V(a)`, `V(b)` and `V(out)` and check the truth table.","Do the same with `nor2.asc`.","Run the two delay files and read `tphl` and `tplh` in the log (Ctrl+L)."])
S+=[P("B. circuitjs1: NAND builds everything",h3),img(PX,W*.62),P("<b>Four NAND gates make an XOR.</b> The output is 1 when the inputs differ. You will use XOR in the adder of lesson 31.")]
S+=steps([f"Open the {link(cj.link(xor(0,0)),'XOR circuit')}. If the link fails, choose File, Import From Text, and paste `xor_from_nands_circuitjs.txt`.","Click the letters L at A and B to change them to H. Follow the signals through all four gates."])
S+=[shot(p1,head=SEE,cap="<b>The same inputs into both gates.</b>")]
S+=tab([["Quantity","NAND","NOR"],["Delay, output falling",f"{m1['tphl']*1e9:.2f} ns",f"{m2['tphl']*1e9:.2f} ns"],["Delay, output rising",f"{m1['tplh']*1e9:.2f} ns",f"{m2['tplh']*1e9:.2f} ns"],["Total transistor width","19.3 µm","26.7 µm"]],(.4,.3,.3))
S+=[P("All four delays are close to 0.25 ns with a load of 50 fF. So the sizes do what we wanted. The price shows only in the last row."),
P("<b>If your result is different:</b> if the output of the NAND never reaches 0 V, the PMOS transistors are in series by mistake, or one NMOS is not connected. If you see short spikes when both inputs change at once, that is normal. They are called glitches.")]
S+=ex(["All NMOS in the NAND gate are made 2 µm wide instead of 4 µm. Which delay changes, and by how much?","How do you make an inverter from one NAND gate? Name two ways.","Draw or describe a three-input NAND. How wide must each NMOS be?","How do you build an OR gate from three NAND gates?","The gate has the function: out = NOT (a AND b OR c). Describe its NMOS network.","Why does nobody build a CMOS NOR gate with eight inputs?"])
S+=[P("Key points",h2),P("Series NMOS make NAND, parallel NMOS make NOR, and the PMOS network is always the mirror image. Series transistors must be wider. NAND is cheaper than NOR, and NAND alone can build any logic.")]
A=["Only the <b>falling</b> edge, because it goes through the NMOS. The simulation gives 0.44 ns instead of 0.25 ns.","Connect <b>both inputs together</b>, or connect <b>one input to VDD</b>.","Three NMOS in series, three PMOS in parallel. Each NMOS must be 3 × 2 = <b>6 µm</b> wide, the PMOS stay at 5.67 µm.","<b>Invert both inputs</b> with one NAND each, then connect the results to the third NAND. NOT (NOT a AND NOT b) = a OR b.","<b>a and b in series, and c in parallel</b> to that pair. The PMOS network is a and b in parallel, in series with c. One gate with six transistors does it all.","It has <b>eight PMOS in series</b>. Each would have to be 8 × 5.67 = 45 µm wide. Designers use several smaller gates."]
if __name__=="__main__": build(28,SL,"NAND and NOR gates","Digital circuits. About 60 minutes.",S,A,["<b>circuitjs1:</b> the XOR circuit was opened on falstad.com with all four input combinations. All outputs were right.",qs("all four schematics and their `.cir` copies ran and gave the same results. The answer to exercise 1 was checked with an extra run."),QS])
