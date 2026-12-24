import sys
from tpl import *; from cjs import C; import cj,json,numpy as np
SL="flash-adc"; D2=outdir(40,SL)
def lab(s,x,y,n,left=False): s.add(f"207 {x} {y} {x+(-32 if left else 32)} {y} 4 {n}")
def flash(wave="3 20 2.05 2.05 0 0.5",speed="45",r3="1000",sc=True):
    """3-bit flash converter; VREF = 4 V"""
    s=C(speed=speed); Y={i:112+64*(7-i) for i in range(1,8)}; X=176
    s.add(f"R {X} {Y[7]-80} {X} {Y[7]-112} 0 0 40 4 0 0 0.5"); s.add(f"r {X} {Y[7]-80} {X} {Y[7]-16} 0 1000")
    for i in range(7,0,-1): s.add(f"r {X} {Y[i]-16} {X} {Y[i]+48} 0 {r3 if i==4 else 1000}")
    s.add(f"g {X} {Y[1]+48} {X} {Y[1]+64} 0"); s.text(X-110,Y[7]-90,"VREF")
    xi=240; vi=s.add(f"R {xi} {Y[7]-48} {xi} {Y[7]-80} 0 {wave}"); s.w((xi,Y[7]-48),(xi,Y[7]+16)); s.text(xi+20,Y[7]-60,"input")
    T=[]
    for i in range(7,0,-1):
        y=Y[i]; s.w((X,y-16),(304,y-16)); s.w((xi,y+16),(304,y+16))
        if i>1: s.w((xi,y+16),(xi,y+80))
        s.add(f"a 304 {y} 416 {y} 8 5 0 1000000 0 0 100000"); s.w((416,y),(448,y)); lab(s,448,y,f"T{i}")
    out=[]; gx=640
    def g(y,ins,n):
        s.add(f"154 {gx} {y} {gx+112} {y} 0 {len(ins)} 0 5")
        for k,i in enumerate(ins): lab(s,gx,y+16*(k-len(ins)//2),f"T{i}",True)
        out.append(s.M(gx+112,y)); s.text(gx+176,y+5,n)
    lab(s,gx+32,112,"T4",True); s.w((gx+32,112),(gx+112,112)); out.append(s.M(gx+112,112)); s.text(gx+176,117,"bit 2")
    g(224,(6,4,2),"bit 1"); g(384,(7,6,5,4,3,2,1),"bit 0")
    if sc: s.scope(vi,0)
    for k,e in enumerate(out if sc else []): s.scope(e,k+1)
    return str(s),[vi]+out
open(D2+"/flash_3bit_circuitjs.txt","w").write(flash()[0]); DC=lambda v:f"0 40 {v} 0 0 0.5"
open(D2+"/flash_3bit_dc_circuitjs.txt","w").write(flash(DC(1.7),sc=False)[0])
if __name__!="__main__": raise SystemExit
cache=TMP+"/l40.json"
if not os.path.exists(cache): json.dump(cj.run({"fl":flash(),"dc":flash(DC(1.7),sc=False),"r":flash(r3="1500")},ms=9000,shots=TMP),open(cache,"w"))
J=json.load(open(cache))
def dec(k):
    a=np.array(J[k]["S"]); return a[:,0],np.abs(a[:,1]),(a[:,2:]>2.5).astype(int)@[4,2,1]
t,v,c=dec("fl"); print(len(t),t[-1],v.min(),v.max(),sorted(set(c)),"wrong",np.mean(c!=np.clip(np.floor(v/.5+1e-9),0,7)))
def tr(k):
    t,v,c=dec(k); return [round(float((np.percentile(v[c==n],.5)+np.percentile(v[c==n-1],99.5))/2),2) for n in range(1,8)]
print(tr("fl"),tr("r"),dec("dc")[2][-1]); cj.pic("dc",box=(8,62,1850,1600))
t,v,c=dec("fl"); b=np.array(J["fl"]["S"])[:,2:]>2.5; k0=np.where((v[1:]<.01)&(v[:-1]>=.01))[0][0]; t0=t[k0]; m=(t>=t0)&(t<=t0+.025); T=(t[m]-t0)*1e3
F,ax=plt.subplots(1,2,figsize=(6.9,2.7),gridspec_kw=dict(width_ratios=(1.35,1))); x=ax[0]
x.plot(T,v[m]/4.1*1.3+3.7,color=GR,lw=1.8); x.text(-.6,4.2,"input",ha="right",color=GR,fontsize=8.5)
for k,(n,cl) in enumerate((("bit 2",B),("bit 1",O),("bit 0",G))): x.plot(T,b[m,k]*.75+2.4-1.2*k,color=cl,lw=1.7); x.text(-.6,2.6-1.2*k,n,ha="right",color=cl,fontsize=8.5)
e=np.where(np.diff(c[m]))[0]; e=[0]+[a for a,n in zip(e,list(e[1:])+[len(T)]) if n-a>50]+[len(T)-1]
for a,d in zip(e,e[1:]): x.text((T[a]+T[d])/2,-.75,str(c[m][(a+d)//2]),ha="center",fontsize=8.5)
x.set_yticks([]); x.set_ylim(-1,5.2); x.set_xlabel("Time (ms), with the output code"); x.spines["left"].set_visible(False)
x=ax[1]; q=np.linspace(0,4,2001); st=lambda th:np.searchsorted(th,q,side="right"); x.plot(q,st(tr("fl")),color=B,lw=1.8,label="equal resistors"); x.plot(q,st(tr("r")),color=O,lw=1.5,label="one is 1.5 kΩ"); x.set_xlabel("Input (V)"); x.set_ylabel("Output code"); x.legend(frameon=False,fontsize=8,loc="upper left"); x.grid(color="#ececec")
for x in ax: x.tick_params(length=0)
p1=done(F,"l40p"); ln=lambda d,s:link(cj.link(d),s); a_,r_=tr("fl"),tr("r")
S=[P("An analog-to-digital converter (ADC) turns a voltage into a number. The flash ADC is the fastest one: it compares the input with all possible levels at the same moment. Oscilloscopes use this idea for billions of samples per second."),
P("After this lesson you can explain thermometer code, calculate the thresholds, and say why nobody builds a 12-bit flash converter. You need lessons 31 and 38."),
P("1. The circuit",h2),img(TMP+"/cjp_dc.png",W*.9),
P("The picture shows an input of 1.7 V. T1, T2 and T3 are 1, and the output is 011, which is 3."),
P("2. How it works",h2),
P("<b>The ladder.</b> Eight equal resistors divide VREF into eight steps. The tap number k has the voltage k·VREF/8."),
P("<b>The comparators.</b> Each of the seven comparators compares the input with one tap. All those below the input say 1, and all those above say 0. Like the column of a thermometer, the ones reach up to the input voltage. This is the <b>thermometer code</b>."),
P("<b>The encoder.</b> The output is the number of ones. For three bits that is simple. Bit 2 is T4, because it is 1 from four upwards. An XOR gate with many inputs is 1 when the number of ones is odd. So bit 0 is the XOR of all seven outputs, and bit 1 is the XOR of T2, T4 and T6.")]
S+=eq(r"$V_k=\frac{k}{2^N}V_{REF}\qquad\qquad \mathrm{code}=\left\lfloor \frac{V_{IN}}{V_{REF}}\,2^N \right\rfloor\qquad\qquad \mathrm{comparators}=2^N-1$",12.5)
S+=[P("The strange brackets mean: round down. So even a perfect converter makes an error of up to 1 LSB, the <b>quantization error</b>."),
P("3. Worked example",h2),P("VREF = 4 V and 3 bits give 1 LSB = 4/8 = <b>0.5 V</b>. For an input of 1.7 V: 1.7/0.5 = 3.4, rounded down is <b>3</b>, or 011. The code stays 3 from 1.5 V to 2.0 V."),
P("<b>The price of speed.</b> Every additional bit doubles the number of comparators:")]
S+=tab([["Bits","Comparators","1 LSB with VREF = 1.8 V"],["3","7","225 mV"],["6","63","28 mV"],["8","255","7 mV"],["12","4095","0.44 mV"]],(.2,.3,.5))
S+=[P("And each comparator must be more accurate than half an LSB. With the offsets of lesson 14 this is hard already at 8 bits. Flash converters therefore have 4 to 8 bits."),
P("4. Simulate it",h2)]
S+=steps([f"Open the {ln(flash()[0],'flash converter with a triangle input')}. If the link fails, choose File, Import From Text, and paste `flash_3bit_circuitjs.txt`. The scopes show the input and the bits 2, 1 and 0.","Use the slider “Simulation Speed” to slow it down. Watch how the ones climb from T1 to T7 and go back.",f"Open the {ln(flash(DC(1.7),sc=False)[0],'version with a fixed input')} (`flash_3bit_dc_circuitjs.txt`). Double-click the input source to change its voltage.","Go back to the first circuit. Double-click the resistor between the taps of T4 and T3, the fifth from the top, and change it to 1.5k."])
S+=[shot(p1,head=SEE,cap="<b>Left:</b> one rise of the triangle passes all eight codes. <b>Right:</b> input against output, measured in the simulation. One wrong resistor makes one step wider and moves all others.")]
S+=tab([["Threshold of code","1","2","3","4","5","6","7"],["By hand"]+[f"{.5*k:.2f} V" for k in range(1,8)],["Simulated"]+[f"{q_:.2f} V" for q_ in a_],["One resistor 1.5 kΩ"]+[f"{q_:.2f} V" for q_ in r_]],(.23,)+(.11,)*7)
S+=[P(f"With the wrong resistor, code 3 is {r_[3]-r_[2]:.2f} V wide and all others only 0.47 V. This is DNL, as in lesson 39. But a flash converter can never skip backwards at a wrong resistor, because the taps are always in the right order."),
P("<b>If your result is different:</b> if all outputs are 0 or all are 1, the inputs of the comparators are swapped or VREF is missing.")]
S+=ex(["What is the output for 3.2 V?","How many comparators and how many resistors does a 6-bit flash converter need?","Calculate the thresholds of codes 3 and 4 when the resistor between them is 1.5 kΩ.","The comparator T4 is late, so T1, T2, T3 and T5 are 1 but T4 is 0. What number comes out of our encoder? What should it be?","A 7-bit converter can work in two steps: first 4 bits, then 3 bits for the rest. How many comparators does that need? How many does a 7-bit flash converter need?","Why does a flash converter load its input more than other converters do?"])
S+=[P("Key points",h2),P("A flash converter compares the input with all levels at once and counts the ones. It needs only one clock, but 2^{N} − 1 comparators. The resistors set the thresholds, and the comparator offsets limit the number of bits.")]
A=["3.2/0.5 = 6.4, so <b>6</b>, or 110.","<b>63</b> comparators and <b>64</b> resistors.","The current is 4 V/8.5 kΩ = 0.4706 mA. Code 3 starts at 3 kΩ × 0.4706 mA = <b>1.41 V</b> and code 4 at 4.5 kΩ × 0.4706 mA = <b>2.12 V</b>.","Bit 2 = T4 = 0, bit 1 = T2 xor T4 xor T6 = 1, bit 0 = XOR of four ones = 0. The output is <b>010 = 2</b> instead of 4 or 5. This is a <b>bubble</b>. Real encoders have extra logic against it.","15 + 7 = <b>22</b> instead of <b>127</b>. After the first step the result is turned back into a voltage by a DAC and subtracted from the input. This is the idea of the <b>pipeline ADC</b>. It needs a sample and hold.","The input is connected to <b>all comparators at once</b>, and each has an input capacitance. With 8 bits these are 255 transistors."]
wr=np.mean(c!=np.clip(np.floor(v/.5+1e-9),0,7))*100
if __name__=="__main__": build(40,SL,"The flash analog-to-digital converter","Mixed-signal circuits. About 60 minutes.",S,A,[f"<b>circuitjs1:</b> the circuit was opened on falstad.com. Over several periods of the triangle, the output code was right in {100-wr:.1f}% of all time steps. The rest are the one or two steps right at each change. The fixed input gave 3, and the version with 1.5 kΩ gave the thresholds in the table. The clicks in section 4 were not tried."])
