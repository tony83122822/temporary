from cppb import *
import matplotlib.pyplot as plt
SL="qspice-sar-adc"; D=outdir(48,SL); f=D+"/sar8.cpp"
s=Sch("8-bit SAR ADC: the analog part"); m,p=block(s,0,0,224,336,"sar8",[("clk","clk"),("vin","vin"),("vdac","vdac")],[(f"b{k}",f"b{k}") for k in range(7,-1,-1)]+[("vout","vout")])
X=640; ys=[48+32*i for i in range(8)]                 # b7 on top
# ladder drawn as a column: node k at (X,yk)
q=[96*(7-k)+48 for k in range(8)]
for k in range(8):
    y=q[k]; r=s.put("res",f"RB{k}","B",(X-112,y),"20k","R90",show="20 kΩ" if k==7 else ""); a,b_=sorted((r["A"],r["B"])); s.w((X-160,y),a); s.net((X-160,y),f"b{k}","left"); s.w(b_,(X,y))
    if k: r=s.put("res",f"RS{k-1}","A",(X,y+8),"10k",show="10 kΩ" if k==7 else ""); s.w((X,y),r["A"]); s.w(r["B"],(X,q[k-1]))
r=s.put("res","RT","A",(X,q[0]+16),"20k",show="20 kΩ"); s.w((X,q[0]),r["A"]); s.gnd(r["B"])
s.w((X,q[7]),(X+144,q[7])); s.net((X+144,q[7]),"vdac","right"); c=s.put("cap","CL","A",(X+112,q[7]+32),"5p",show="5 pF"); s.w((X+112,q[7]),c["A"]); s.gnd(c["B"])
v=s.add("voltage","VCLK",-240,416,"PULSE(0 1.8 0.5u 1n 1n 0.5u 1u)",show="1 MHz"); s.net(v["+"],"clk","up"); s.gnd(v["-"]); v=s.add("voltage","VIN",0,416,"SIN(0.9 0.85 5k)",show="5 kHz sine"); s.net(v["+"],"vin","up"); s.gnd(v["-"])
s.d(".tran 0 220u"); fig(s,TMP+"/l48a.png",[m],p,6.4); analog(s,D+"/sar8_analog")
out,W1=test(D,"sar8","1"); print(out); o2,_=test(D,"sar8","1000"); print(o2); Cd=_ 
import os; K=np.loadtxt(TMP+"/cpp/sar8_codes.csv",delimiter=","); test(D,"sar8","1")
F,(a1,a2)=plt.subplots(1,2,figsize=(6.6,2.7)); t=W1[:,0]*1e6
for a in(a1,a2): a.grid(True,color="#ececec"); a.set_xlabel("Time (µs)")
a1.plot(t,W1[:,1],color="#999",lw=1,label="V(vin)"); a1.plot(t,W1[:,3],color=B,lw=1.2,label="V(vout)"); a1.legend(frameon=False,loc="upper right",fontsize=8); a1.set_ylim(0,2.2); a1.set_ylabel("Volts")
k=(t>9)&(t<19); a2.plot(t[k],W1[k,2],color=O,label="V(vdac)"); h=np.interp(9.5,t,W1[:,1]); a2.axhline(h,color="#666",lw=1,ls="--",label="held input"); a2.legend(frameon=False,fontsize=8); fg=done(F,"l48b")
S=[P("Lesson 41 wrote the logic of a SAR converter in Verilog and tested it alone. Here the same logic runs as a C++ block together with a real resistor DAC. This is how chip designers check that the digital and the analog half fit together, before the logic is built from gates."),
P("After this lesson you can put a state machine in a C++ block, react to a clock, and let the block and the circuit work in a loop. You need lessons 39, 41 and 47."),
P("1. The circuit",h2),P("The block holds the sample and hold, the comparator and the logic. Its eight bits drive the R-2R ladder of lesson 39, now with eight bits. The ladder voltage `vdac` goes back into the block."),
img(TMP+"/l48a.png",W*.93),Spacer(1,6),P("Nets with the same name are connected. CL stands for the input capacitance of the comparator."),
P("2. How it works",h2),P("The block does something only when the clock rises. It compares the clock with its value at the last point. A conversion takes nine clock periods: one to take the sample and guess bit 7, and eight to decide the bits.")]+listing(part(f,"   if(clk && !inst->last)","   b7 ="))+[
P("The line `inst->code &= ~(1 << bit)` clears one bit, and `inst->code |= 1 << (bit - 1)` sets the next one. Then come eight simple lines that copy the bits to the outputs."),
P("The clock comes from outside, so the block uses `Trunc()` to catch its edges. It must save and restore all nine outputs. "),
P("3. Worked example",h2),P("The reference is 1.8 V, so one step (LSB) is 1.8 V/256 = 7.03 mV. Which code belongs to 1.0 V? 1.0/0.00703 = 142.2, so the code is <b>142</b> and `vout` shows 142 × 7.03 mV = 0.998 V."),
P("How fast can it run? The ladder has an output resistance of 10 kΩ, so its time constant is 10 kΩ × 5 pF = 50 ns. It must settle to half an LSB of a full step:")]+eq(r"$t=\tau\,\ln(2\times 256)=50\ ns\times 6.24=312\ ns$")+[P("One clock period of 1 µs is enough."),
P("4. Simulate it",h2),tab([["File","What it is"],["`sar8.cpp`","The C++ block"],["`sar8_analog.qsch`","Ladder, clock and input, without the block"],["`test_sar8.cpp`, `qhost.h`","Test program for WSL"]],(.4,.6))]+steps([
"Open `sar8_analog.qsch`. Draw the block `sar8` as in lesson 46. Add the inputs `clk`, `vin` and `vdac`, then the outputs `b7` to `b0` and `vout`, <b>in this order</b>.","Set the data type Boolean for `clk` and `b7` to `b0`. Set float (64 bit double) for `vin`, `vdac` and `vout`.","Set the instance parameters of the block: `VHIGH=1.8` for the reference of the DAC, `ROUT=1` so that the outputs do not disturb the ladder, and `REF=0.9` for the clock threshold.","Connect every port to the net with the same name. Compile `sar8.cpp` and run.","Plot `V(vin)` and `V(vout)`. In a second pane plot `V(vdac)` and zoom in to one conversion."])+wsl("sar8","1",out)+[
shot(fg,"Left: the output follows the sine in steps, one conversion late. Right: one conversion. The DAC closes in on the held input.",head=SEE),
P("The test program first converts 256 DC voltages, one in the middle of each code. All 256 codes are right. Then it converts the sine. In QSPICE, 24 conversions of the sine gave no wrong code. Set ROUT to its default of 1000 Ω, and "+re.search(r"(\d+) wrong",o2)[1]+" of the 256 codes are wrong, by up to 2 LSB."),
P("<b>If your result is different:</b> if `vout` stays at 0, the block does not see the clock. Check REF and the data type of `clk`. If all codes are 1.8 times too high, VHIGH is still 1 V. If the codes jump around, the bits are connected in the wrong order.")]
S+=ex(["How many conversions per second does this ADC make?","What does the ADC give for an input of 0.5 V?","Why does ROUT = 1 kΩ make wrong codes? Look at the ladder.","How large can CL be at a clock of 1 MHz? Then try 25 pF.","The comparator inside the block is perfect. How would you add an offset of 10 mV, and what happens to the codes?"])+[P("Key points",h2),P("A C++ block can hold a whole state machine. It looks for the rising edge by comparing the clock with its last value. The analog loop around it shows errors that a test of the logic alone cannot show, such as slow settling and output resistance."),P("QSPICE can also turn Verilog into a block, through <b>Verilog Interface</b> in the same menu. Then the file `sar.v` of lesson 41 could be used almost directly.")]
A=["Nine clocks per conversion: 1 MHz/9 = <b>111 000 per second</b>.","0.5/0.00703 = 71.1: code <b>71</b>, and `vout` is 0.499 V.","It adds 1 kΩ to each 20 kΩ branch, but not to the 10 kΩ resistors. The ratio is no longer 2 to 1, so the <b>weights of the bits are wrong</b>.","1 µs/6.24 = 160 ns, and 160 ns/10 kΩ = <b>16 pF</b>. With 25 pF the test program finds 8 wrong codes, by up to 2 LSB.","Compare with `vdac + 0.010`. 10 mV is 1.4 LSB, so all codes <b>shift down by 1 or 2</b>. The spacing between them stays the same."]
if __name__=="__main__": build(48,SL,"A SAR ADC with C++ logic","Mixed-mode simulation with C++. About 75 minutes.",S,A,[gpp("The codes, the plots and the answer to exercise 4 come from the test program."),NOTQ])
