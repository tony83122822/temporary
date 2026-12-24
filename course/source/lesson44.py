import sys
from tpl import *; from models import *; import lt,numpy as np,shutil,glob
SL="capstone-sar-adc"; D2=outdir(44,SL)
CU="10f"
def lib():
    o=["* Blocks of the lesson 44 converter. All transistors are from the lessons named below.",N1,P1,"",
    "* Transmission gate (lesson 36): in and out are connected while s = 1.8 V",".subckt SAMPLER in out s sb vdd","M1 in s out 0 N1 W=10u L=0.2u","M2 in sb out vdd P1 W=10u L=0.2u",".ends","",
    "* CMOS inverter (lesson 27)",".subckt INV a y vdd","MP y a vdd vdd P1 W=28u L=0.2u","MN y a 0 0 N1 W=10u L=0.2u",".ends","",
    "* Capacitor DAC, 256 unit capacitors of CU. The inverters turn a 1 into 0 V, so a larger code lowers top.",".subckt CDAC top b7 b6 b5 b4 b3 b2 b1 b0 vdd"]
    for i in range(7,-1,-1): o+=[f"X{i} b{i} p{i} vdd INV",f"C{i} top p{i} {{{2**i}*{CU}}}"]
    o+=[f"CT top 0 {CU}",".ends","","* Clocked comparator (lesson 38)",".subckt COMPARATOR inp inn ck op on vdd","MT t ck 0 0 N1 W=20u L=0.2u","M1 x inp t 0 N1 W=10u L=0.2u","M2 y inn t 0 N1 W=10u L=0.2u","M3 on op x 0 N1 W=10u L=0.2u","M4 op on y 0 N1 W=10u L=0.2u","M5 on op vdd vdd P1 W=10u L=0.2u","M6 op on vdd vdd P1 W=10u L=0.2u"]
    o+=[f"M{7+k} {n} ck vdd vdd P1 W=5u L=0.2u" for k,n in enumerate(("on","op","x","y"))]+["C1 on 0 20f","C2 op 0 20f",".ends","",
    "* SAR logic: the same rules as sar.v in lesson 41, with one flip-flop per line A...",".subckt SARLOGIC cmp clk start b7 b6 b5 b4 b3 b2 b1 b0"]
    ff=lambda n,d,q:f"A{n} {d} 0 clk 0 0 0 {q} 0 DFLOP Vhigh=1.8 Vlow=0 Ref=0.9 Td=1n Trise=0.2n Tfall=0.2n"
    for i in range(7,-1,-1):
        prev=f"V(m{i+1})" if i<7 else "V(start)"
        o+=[f"BM{i} dm{i} 0 V=if(V(start)>0.9, {'1.8' if i==7 else '0'}, {'0' if i==7 else prev})",ff(f"M{i}",f"dm{i}",f"m{i}"),
            f"BB{i} db{i} 0 V=if(V(start)>0.9, {'1.8' if i==7 else '0'}, if(V(m{i})>0.9, V(cmp), "+("V(b7)))" if i==7 else f"if(V(m{i+1})>0.9, 1.8, V(b{i}))))"),ff(f"B{i}",f"db{i}",f"b{i}")]
    return "\n".join(o+[".ends",""])
open(D2+"/adc_blocks.lib","w").write(lib())
BT=[f"b{i}" for i in range(7,-1,-1)]
BL=dict(sampler=("SAMPLER",(-64,-48,64,48),dict(**{"in":(-64,0),"out":(64,0),"s":(-32,48),"sb":(32,48),"vdd":(0,-48)})),
 cdac=("CDAC",(-160,-48,160,48),{"top":(0,-48),**{b:(-144+32*k,48) for k,b in enumerate(BT)},"vdd":(160,0)}),
 comparator=("COMPARATOR",(-64,-64,64,64),dict(inp=(-64,-32),inn=(-64,32),ck=(0,64),op=(64,-32),on=(64,32),vdd=(0,-64))),
 sarlogic=("SARLOGIC",(-160,-64,160,64),{"cmp":(-160,-32),"clk":(-160,0),"start":(-160,32),**{b:(-112+32*k,-64) for k,b in enumerate(BT)}}))
for n,(v,r,p) in BL.items():
    o=["Version 4","SymbolType BLOCK","RECTANGLE Normal %d %d %d %d"%r,f"WINDOW 0 {r[0]} {r[1]-24} Left 2",f"WINDOW 3 0 0 Center 2",f"SYMATTR Prefix X",f"SYMATTR Value {v}"]
    for k,(q,(x,y)) in enumerate(p.items()): o+=[f"PIN {x} {y} "+("LEFT 8" if x==r[0] else "RIGHT 8" if x==r[2] else "TOP 8" if y==r[1] else "BOTTOM 8"),f"PINATTR PinName {q}",f"PINATTR SpiceOrder {k+1}"]
    open(f"{D2}/{n}.asy","w").write("\n".join(o)+"\n")
CLK="PULSE(0 1.8 10n 0.2n 0.2n 24.8n 50n)"; CKC="PULSE(0 1.8 35n 0.2n 0.2n 26.8n 50n)"; ST="PULSE(0 1.8 0 0.2n 0.2n 29.8n 450n)"
SM="PULSE(0 1.8 13n 0.2n 0.2n 17.8n 450n)"; SMB="PULSE(1.8 0 13n 0.2n 0.2n 17.8n 450n)"
CODE="V="+"+".join(f"{2**i}*(V(b{i})/1.8)" for i in range(7,-1,-1))
SRC=[("VDD","vdd","1.8"),("VCM","vcm","0.9"),("VCLK","clk",CLK),("VCKC","ckc",CKC),("VST","start",ST),("VS","smp",SM),("VSB","smpb",SMB)]
def top(vin,*d):
    I=[("X1","sampler",256,192,dict(zip(BL["sampler"][2],("in","top","smp","smpb","vdd")))),("X2","cdac",512,320,{"top":"top",**{b:b for b in BT},"vdd":"vdd"}),("X3","comparator",800,224,dict(inp="top",inn="vcm",ck="ckc",op="cmp",on="cmpb",vdd="vdd")),("X4","sarlogic",512,576,{"cmp":"cmp","clk":"clk","start":"start",**{b:b for b in BT}})]
    S=SRC+[("VIN","in",vin)]; c=["* Lesson 44: 8-bit SAR converter with transistor-level analog blocks",".include adc_blocks.lib"]
    a=["Version 4","SHEET 1 1700 1000"]; W=[(320,192,736,192),(512,192,512,272)]; F=[]
    for n,k,x,y,m in I:
        c.append(f"{n} "+" ".join(m[p] for p in BL[k][2])+" "+BL[k][0]); T=[f"SYMBOL {k} {x} {y} R0",f"SYMATTR InstName {n}"]; a.append(T)
        for p,(u,v) in BL[k][2].items():
            if not(m[p]=="top"): F.append((x+u,y+v,m[p]))
    F.append((400,192,"top"))
    for k,(n,net,v) in enumerate(S):
        c.append(f"{n} {net} 0 {v}"); x=64+192*(k%8); y=768; a.append([f"SYMBOL voltage {x} {y} R0",f"SYMATTR InstName {n}",f"SYMATTR Value {v}"]); F+=[(x,y+16,net),(x,y+96,"0")]
    c+=[f"BCODE code 0 {CODE}"]; a.append(["SYMBOL bv 1056 400 R0","SYMATTR InstName BCODE",f"SYMATTR Value {CODE}"]); F+=[(1056,416,"code"),(1056,496,"0")]
    out=a[:2]+[f"WIRE {p[0]} {p[1]} {p[2]} {p[3]}" for p in W]+[f"FLAG {x} {y} {n}" for x,y,n in F]+[l for t in a[2:] for l in t]
    out+=[f"TEXT 64 {920+24*k} Left 2 !{t}" for k,t in enumerate((".include adc_blocks.lib",)+d)]; c+=list(d)
    return "\n".join(out)+"\n","\n".join(c)+"\n.end\n"
def save(n,vin,*d): a,c=top(vin,*d); open(f"{D2}/{n}.asc","w").write(a); open(f"{D2}/{n}.cir","w").write(c)
save("adc_one_sample","1.0",".tran 0 460n 0 0.2n",".meas tran result FIND V(code) AT=455n")
FIN=7/(64*450e-9); save("adc_sine",f"SINE(0.9 0.85 {FIN:.2f})",".tran 0 28.808u 0 0.5n",".meas tran iavg AVG -I(VDD) FROM 0 TO 28.8u")
if __name__!="__main__": raise SystemExit
for f in glob.glob(D2+"/*.asy")+[D2+"/adc_blocks.lib"]: shutil.copy(f,lt.W)
N=["adc_one_sample","adc_sine"]; R=lt.both(D2,N); r,s=R[N[0]],R[N[1]]
for k in range(9): t=(10+50*k+45)*1e-9; print(k,[round(float(np.interp(t,r.x,r[f"V({n})"])),4) for n in("code","top","cmp")])
cs=np.array([round(float(np.interp((k+1)*450e-9+5e-9,s.x,s["V(code)"]))) for k in range(64)]); X=np.abs(np.fft.rfft(cs-cs.mean()))**2; SN=10*np.log10(X[7]/(X[1:].sum()-X[7])); EN=(SN-1.76-20*np.log10(.85/.9))/6.02; IA=s.m["iavg"]; print("SNDR",SN,"ENOB",(SN-1.76)/6.02,EN,"I",IA,"P",IA*1.8,cs[:10])
from matplotlib.patches import FancyBboxPatch
import json
F=plt.figure(figsize=(6.9,3.0)); x=F.add_axes([0,0,1,1]); x.set_xlim(0,100); x.set_ylim(0,44); x.axis("off")
def bx(a,b,w_,h_,t_,l_,c): x.add_patch(FancyBboxPatch((a,b),w_,h_,boxstyle="round,pad=0,rounding_size=1",fc=c,ec=I,lw=1)); x.text(a+w_/2,b+h_/2+1.3,t_,ha="center",va="center",fontsize=9.5,fontweight="bold"); x.text(a+w_/2,b+h_/2-2,l_,ha="center",va="center",fontsize=8,color="#555")
AR=lambda p,q:x.annotate("",q,p,arrowprops=dict(arrowstyle="-|>",color=I,lw=1.2,shrinkA=0,shrinkB=0)); LN=lambda *p:x.plot([a for a,_ in p],[b for _,b in p],color=I,lw=1.2)
AN,DG="#e8f0fc","#eef6ee"; bx(13,30,18,9,"Sampling switch","lesson 36",AN); bx(66,28,19,11,"Comparator","lesson 38",AN); bx(36,14,22,9,"Capacitor DAC","lessons 14 and 27",AN); bx(36,0.6,49,8,"SAR logic","lesson 41",DG)
AR((4,34.5),(13,34.5)); x.text(3.5,34.5,"in",ha="right",va="center",fontsize=9); LN((31,34.5),(66,34.5)); AR((60,34.5),(66,34.5)); AR((47,23),(47,34.5)); x.plot([47],[34.5],"o",color=I,ms=4); x.text(48.2,36,"top",fontsize=9,color=B,fontweight="bold"); AR((60,30.5),(66,30.5)); x.text(59.5,30.5,"vcm 0.9 V",ha="right",va="center",fontsize=8.5)
LN((85,33.5),(94,33.5),(94,4.6)); AR((94,4.6),(85,4.6)); x.text(95,20,"cmp",fontsize=9); AR((47,8.6),(47,14)); x.text(48.2,10.3,"8 bits",fontsize=8.5); AR((36,4.6),(20,4.6)); x.text(19,4.6,"code",ha="right",va="center",fontsize=9)
F.savefig(TMP+"/l44b.png",dpi=260); plt.close(F)
F,ax=plt.subplots(1,2,figsize=(6.9,2.8),gridspec_kw=dict(width_ratios=(1.2,1))); x=ax[0]; tt=r.x*1e9; x.plot(tt,r["V(top)"],color=B,lw=1.7); x.axhline(.9,color=O,lw=1.2); x.text(452,.91,"vcm",color=O,ha="right",fontsize=8.5,va="bottom"); x.set_xlim(0,460); x.set_ylim(.45,1.1); x.set_xlabel("Time (ns)"); x.set_ylabel("V(top) (V)"); x.set_title("One conversion of 1.0 V",fontsize=9)
x=ax[1]; al=json.load(open(TMP+"/l44_0.json"))+json.load(open(TMP+"/l44_128.json")); er=np.array(al)-np.arange(256); x.plot(range(256),er,".",color=B,ms=3); x.set_ylim(-3.5,2.5); x.set_xlabel("Expected code"); x.set_ylabel("Error (LSB)"); x.set_title("All 256 codes",fontsize=9)
for x in ax: x.grid(color="#ececec"); x.tick_params(length=0)
p1=done(F,"l44p")
F,x=fig("s",h=2.2); tk=(np.arange(64)*450+31)/1e3; x.plot(s.x*1e6,s["V(in)"],color=GR,lw=1,label="input"); x.plot(tk,(cs+.5)*1.8/256,"o",color=B,ms=3.2,label="output code × LSB"); x.set_xlim(0,28.8); x.set_ylim(0,2.35); x.set_xlabel("Time (µs)"); x.set_ylabel("Voltage (V)"); x.legend(frameon=False,ncol=2,loc="upper right",fontsize=8.5); p2=done(F,"l44s")
np1=int((er==0).sum())
S=[P("This is the last lesson. You put the blocks of the course together into a complete chip function: an 8-bit analog-to-digital converter with 2.2 million samples per second. All analog parts are made of transistors and capacitors. Take your time, and use it as a small project."),
P("After this lesson you can divide a specification among blocks, simulate a mixed-signal system, find where its errors come from, and improve it. You need lessons 36, 38 and 41."),
P("1. The circuit",h2),img(TMP+"/l44b.png",W*.95),
P("<b>The blue blocks are transistors, the green one is ideal logic.</b> The netlists of all blocks are in one text file, `adc_blocks.lib`. Open it in an editor. You know every part of it."),
P("2. How it works",h2),
P("Lesson 41 used a sample and hold, a DAC and a comparator. Here one set of capacitors does two of these jobs. It holds the input <b>and</b> works as the DAC. The capacitors have the sizes 128, 64, 32 … 1 times 10 fF, plus one more unit, together 2.56 pF.")]
S+=steps(["<b>Sample.</b> The switch connects the node `top` to the input. The code is 1000 0000 during this time.","<b>Hold.</b> The switch opens. The charge on `top` is now trapped.","<b>Search.</b> The logic changes the code. Inverters move the lower plates of the capacitors, and `top` follows. The comparator tells whether `top` is above 0.9 V."])
S+=[P("Moving a capacitor of the size 2<super>i</super> by 1.8 V shifts `top` by its share of the total capacitance. With the inverters, a larger code gives a lower voltage:")]
S+=eq(r"$V_{top}=V_{IN}-V_{REF}\left(\frac{\mathrm{code}}{256}-\frac{1}{2}\right)$",13.5)
S+=[P("The search brings `top` to 0.9 V. Then code/256 = VIN/VREF, which is what we want. The capacitor DAC uses no current when it stands still, and capacitors match better than resistors."),
P("3. Worked example",h2),P("A good designer first makes an <b>error budget</b>. 1 LSB is 1.8 V/256 = 7.03 mV. Each error should stay well below that:")]
S+=tab([["Source of error","Estimate","In LSB"],["Noise of sampling, √(kT/C) at 2.56 pF (lesson 36)","40 µV","0.006"],["Settling in 18 ns with τ below 0.5 ns","almost 0","0"],["Charge of the switch: 3 mV at 1 pF, now 2.56 pF","1.2 mV","0.2"],["Comparator pushes charge into `top` when it is clocked","6 mV (simulated)","0.9"],["Stray capacitance at `top`, about 25 fF of 2.56 pF: 1% of ±0.9 V","±9 mV at the ends","±1.3"]],(.58,.25,.17))
S+=[P("The last two are the largest. In the pushing effect, called <b>kickback</b>, the input transistor of the comparator takes charge from `top` as it turns on. The stray capacitance makes the steps of the DAC a little too small, so it is a gain error."),
P("4. Simulate it",h2)]
S+=tab([["LTspice file","What it shows"],["`adc_one_sample.asc`","One conversion of 1.0 V"],["`adc_sine.asc`","64 samples of a sine of 243 kHz"],["`adc_blocks.lib` and four `.asy` files","The blocks and their symbols. Keep them in the same folder."]],(.42,.58))
S+=steps(["Run `adc_one_sample.asc`. Plot `V(top)` and `V(vcm)`. Then add `V(clk)`, `V(ckc)` and `V(smp)` to see the timing.","Plot `V(code)`. It shows the code as a number: 141 V means the code 141.","Run `adc_sine.asc`. It takes some seconds. Plot `V(in)` and `V(code)`. Only the last value of each conversion counts.","Replace the voltage of VIN by your own values and compare the codes with VIN/1.8 × 256."])
S+=[P("This lesson needs LTspice, because the flip-flops of the logic are LTspice parts. QSPICE and circuitjs1 cannot read it."),
shot(p1,head=SEE,cap=f"<b>Left:</b> `top` starts at the input voltage and closes in on 0.9 V. <b>Right:</b> error for an input in the middle of each of the 256 steps. {np1} codes are right, and the others are 1 or 2 too low."),
shot(p2,cap="<b>A sine wave.</b> Each point is one conversion.")]
S+=tab([["Property","Target or estimate","Simulated"],["Code for 1.0 V","142","141"],["Largest code error","about 2 LSB","−2 LSB"],["Signal to noise and distortion, sine","49.4 dB (ideal 8 bits)",f"{SN:.0f} dB"],["Sampling rate","2.2 MHz","2.2 MHz"],["Power without the logic","",f"{IA*1.8e6:.0f} µW"]],(.45,.3,.25))
S+=[P("<b>Is this good?</b> Yes. The sine is as clean as from an ideal 8-bit converter. An offset and a gain error do not distort it, and a digital circuit can correct them. With 64 samples this is a short test, so do not trust the last decibel."),
P("A common way to compare converters is the energy per step: power/(2^{N} × sampling rate) = "+f"{IA*1.8/(256/450e-9)*1e15:.0f} fJ. The real chip would need more, because the logic, the clocks and the reference are ideal here."),
P("This circuit runs only in LTspice, because its logic uses LTspice’s own digital parts. Lesson 50 builds a similar ADC in ngspice, and lesson 48 one with C++ logic for QSPICE."),P("<b>If your result is different:</b> if LTspice cannot find a symbol, the `.asy` files are not in the same folder as the schematic. If the code is always 255 or 0, the comparator clock `ckc` is not 1.8 V during the second half of each clock period.")]
S+=ex(["In `adc_blocks.lib`, double all capacitors: replace 10f by 20f. Which errors get smaller, and what is the price?","Change VCM from 0.9 V to 0.894 V. What happens to the errors, and why?","Make the largest capacitor 2.3% too big: 131 units instead of 128. Where do you see an error?","In lesson 19 you built an op amp with a unity-gain frequency of 29 MHz. Can it drive this converter as a buffer? It has to settle within half an LSB in the 18 ns of the sampling time.","The converter should be twice as fast. Which times get shorter, and which block is the first to have a problem?","Project: replace one more ideal part by your own circuit. Good choices are the reference (lesson 25), the buffer (lesson 19) or one flip-flop (lesson 32)."])
S+=[P("Key points",h2),P("A system starts with an error budget. The capacitor array holds the input and is the DAC at the same time. Simulation shows which error dominates, and offset and gain errors are less serious than nonlinear ones."),
P("Where to go from here",h2),P("You have gone from an RC filter to a complete converter. The next step is a real chip process. The SkyWater 130 nm process has free transistor models and design rules, and the free tools Xschem, ngspice, Magic and KLayout run in WSL. Redraw the current mirror of lesson 11 there first, then draw its layout. Low-cost shared chip runs exist for small student designs.")]
A=["The stray capacitance and the charges stay the same, so <b>offset and gain error halve</b>. In the simulation all errors are 0 or −1. The price is twice the area and more power, and the source of the input must charge twice the capacitance.","The decision point is 6 mV lower, so all codes rise by almost 1 LSB. In the simulation the errors go from −1 at the low end to +1 at the high end, and the middle is right. The <b>offset is gone</b> and the gain error remains.","At the step from <b>127 to 128</b>, where the largest capacitor replaces all others. In the simulation the error jumps from +2 to −1 there, so about 3 codes are missing. This is the same place as in lesson 39.","τ = 1/(2π × 29 MHz) = 5.5 ns. Half an LSB needs 6.2τ = <b>34 ns</b>, so <b>no</b>. Give the sampling a full extra clock period, or build a faster op amp. The load of 2.56 pF is also larger than the 2 pF of lesson 19.","All times halve: 12.5 ns for the DAC to settle and 12.5 ns for the comparator. Inside the converter that is still enough. The <b>source that drives the input</b> has the first problem, with only 9 ns to settle.","There is no single answer. Compare your version with the ideal one: run the same input voltages and list the differences in LSB. <b>Change one thing at a time.</b>"]
if __name__=="__main__": build(44,SL,"Capstone: a complete SAR converter","Capstone project. About 3 hours or more.",S,A,["<b>LTspice 26.2.1 for Windows:</b> both schematics and their `.cir` copies ran and gave the same results. The 256 codes on the right of the first picture come from 256 separate conversions. Exercises 1, 2 and 3 were run with 32 input voltages each. It ran in batch mode through Wine on Linux, so the mouse steps in section 4 were not tried.","<b>Not simulated:</b> transistor mismatch, noise, the logic as transistors, and the changes in exercises 4 to 6."])
