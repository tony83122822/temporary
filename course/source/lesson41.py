import sys,subprocess,shutil,glob
from tpl import *; from dig import *; import lt,numpy as np
from reportlab.platypus import Preformatted
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib import colors
SL="sar-adc"; D2=outdir(41,SL)
SAR='''// 8-bit SAR logic: one bit per clock, "code" is valid when "done" is 1
module sar(input clk, input start, input cmp,
           output reg [7:0] code, output reg done);
  reg [7:0] mask;                              // a single 1 marks the bit under test
  initial begin code = 0; mask = 0; done = 0; end
  always @(posedge clk)
    if (start) begin
      mask <= 8'b1000_0000;                    // begin with the largest bit
      code <= 8'b1000_0000;
      done <= 0;
    end else if (mask != 0) begin
      code <= (cmp ? code : code & ~mask)      // keep the bit or clear it
              | (mask >> 1);                   // and try the next one
      mask <= mask >> 1;
      done <= mask[0];
    end
endmodule
'''
TB='''// Test bench with an ideal DAC and comparator
`timescale 1ns/1ps
module sar_tb;
  parameter real VREF = 1.8;
  parameter real OFFSET = 0.0;                 // comparator offset in volts
  reg clk = 0, start = 0; real vin; wire [7:0] code; wire done;
  wire real vdac = VREF * code / 256.0;
  wire cmp = (vin + OFFSET >= vdac);
  integer k, n, errors, worst, c, diff, b, f[0:7];
  sar dut(.clk(clk), .start(start), .cmp(cmp), .code(code), .done(done));
  always #25 clk = ~clk;                       // 20 MHz

  task convert(input real v);
    begin
      vin = v; @(negedge clk) start = 1; @(negedge clk) start = 0;
      n = 1; while (!done) begin @(negedge clk); n = n + 1; end
    end
  endtask

  initial begin
    errors = 0; worst = 0;                     // 1. the middle of every step
    for (k = 0; k < 256; k = k + 1) begin
      convert(VREF * (k + 0.5) / 256.0);
      c = code; diff = (c > k) ? c - k : k - c;
      if (diff != 0) errors = errors + 1;
      if (diff > worst) worst = diff;
    end
    if (errors == 0) $display("PASS: all 256 codes are right, %0d clocks each", n);
    else $display("FAIL: %0d wrong codes, largest error %0d LSB", errors, worst);

    $display("Search for 1.000 V:");           // 2. one conversion, step by step
    for (b = 0; b < 8; b = b + 1) begin
      case (b) 0: f[b]=$fopen("bit0.txt"); 1: f[b]=$fopen("bit1.txt"); 2: f[b]=$fopen("bit2.txt"); 3: f[b]=$fopen("bit3.txt");
               4: f[b]=$fopen("bit4.txt"); 5: f[b]=$fopen("bit5.txt"); 6: f[b]=$fopen("bit6.txt"); default: f[b]=$fopen("bit7.txt"); endcase
      $fdisplay(f[b], "0 0.0");
    end
    vin = 1.0; @(negedge clk) start = 1; @(negedge clk) start = 0;
    for (k = 0; k < 9; k = k + 1) begin
      if (k < 8) $display("  try %b = %3d  DAC %0.3f V  %s", code, code, vdac, cmp ? "keep" : "clear");
      else $display("  result %b = %0d", code, code);
      for (b = 0; b < 8; b = b + 1) begin      // waveform files for LTspice
        $fdisplay(f[b], "%0.1fn %0.1f", 50.0 * k + 1, code[b] ? 1.8 : 0.0);
        $fdisplay(f[b], "%0.1fn %0.1f", 50.0 * k + 50, code[b] ? 1.8 : 0.0);
      end
      @(negedge clk);
    end
    for (b = 0; b < 8; b = b + 1) $fclose(f[b]);
    $finish;
  end
endmodule
'''
open(D2+"/sar.v","w").write(SAR); open(D2+"/sar_tb.v","w").write(TB)
def lad(title,*d,cl="0.2p"):
    s=Sch(title); y=112; X=[144+144*i for i in range(8)]
    c=s.put("res","RT","A",(16,y+48),"20k",show="2R"); s.gnd(c["B"]); s.w((16,y+48),(16,y)); s.w((16,y),(X[0],y))
    for i,x in enumerate(X):
        q=s.put("res",f"RB{i}","A",(x,y+48),"20k",show="2R"); s.w((x,y),(x,y+48)); v=s.put("voltage",f"VB{i}","+",(x,q["B"][1]+32),f"PWL file=bit{i}.txt",show=f"bit{i}.txt"); s.w(q["B"],v["+"]); s.gnd(v["-"])
        if i<7: h=s.put("res",f"R{i}","B",(x+32,y),"10k","R90",show="R"); a,b=sorted((h["A"],h["B"])); s.w((x,y),a); s.w(b,(X[i+1],y))
    e=X[7]+96; s.w((X[7],y),(e,y)); s.net((e,y),"dac","up"); s.w((e,y),(e,y+48)); cap(s,"CL",e,y+48,cl); src(s,"VIN",e+128,y+48,"in","1.0","1.0 V")
    s.d(*d); return s
c=lad("Lesson 41: the DAC during one SAR conversion",".tran 0 450n 0 0.5n",".meas tran final FIND V(dac) AT=440n"); N=["sar_dac"]; c.save(D2+"/sar_dac"); c.fig(TMP+"/l41a.png",6.9,fs=8)
if __name__!="__main__": raise SystemExit
w="/tmp/w/sar"; shutil.rmtree(w,ignore_errors=True); os.makedirs(w); [shutil.copy(f"{D2}/{n}",w) for n in("sar.v","sar_tb.v")]
sh=lambda c:subprocess.run(c,shell=True,cwd=w,capture_output=True,text=True)
o=sh("iverilog -g2012 -o sar_test sar.v sar_tb.v && vvp sar_test"); print(o.stdout,o.stderr[-800:])
for f in glob.glob(w+"/bit*.txt"): shutil.copy(f,D2); shutil.copy(f,lt.W)
off=sh("iverilog -g2012 -Psar_tb.OFFSET=0.02 -o o1 sar.v sar_tb.v && vvp o1").stdout.split("\n")[0]
bad=sh("sed 's/code & ~mask/code/' sar.v > bad.v && iverilog -g2012 -o o2 bad.v sar_tb.v && vvp o2").stdout.split("\n")[0]; print(off,bad)
R=lt.both(D2,N)[N[0]]; print(R.m,1.8*142/256)

CS=ParagraphStyle("cs",fontName="LM",fontSize=8,leading=10.6,backColor=colors.HexColor("#f5f6f8"),borderPadding=6,spaceBefore=8,spaceAfter=12)
F,x=fig("s",h=2.7); T=R.x*1e9; x.axhline(1.0,color=O,lw=1.5); x.text(446,1.03,"input 1.0 V",color=O,ha="right"); x.plot(T,R["V(dac)"],color=B,lw=1.9)
for k,(l,d) in enumerate((("128","keep"),("192","clear"),("160","clear"),("144","clear"),("136","keep"),("140","keep"),("142","keep"),("143","clear"))): x.text(50*k+27,.62,l,ha="center",fontsize=8.5); x.text(50*k+27,.52,d,ha="center",fontsize=8,color=G if d=="keep" else GR)
x.text(425,.62,"142",ha="center",fontsize=8.5,fontweight="bold"); x.set_xlim(0,450); x.set_ylim(.45,1.45); x.set_xticks(range(0,451,50)); x.set_xlabel("Time (ns)"); x.set_ylabel("V(dac) (V)"); p1=done(F,"l41p")
S=[P("Think of a number between 0 and 255. I can find it with eight questions: is it at least 128? Is it at least 192? A SAR converter does this with a voltage. SAR stands for successive approximation register. It is the most common converter in microcontrollers and sensors, because it needs only one comparator and very little power."),
P("After this lesson you can write the control logic in Verilog, follow a conversion step by step, and calculate the speed of the converter. You need lessons 34, 38 and 39."),
P("1. The circuit",h2),P("Three blocks work in a loop. The <b>logic</b> proposes a code. The <b>DAC</b> of lesson 39 turns it into a voltage. The <b>comparator</b> of lesson 38 says whether the input is higher. A sample and hold (lesson 36) keeps the input still. This is the logic, in `sar.v`:"),Preformatted(SAR.rstrip(),CS),
P("2. How it works",h2),P("The register `mask` contains a single 1, which marks the bit under test. It moves one place to the right with every clock."),
P("At each clock the logic looks at `cmp`. If the input is at least as high as the DAC voltage, the tested bit is <b>kept</b>. If not, `code &amp; ~mask` <b>clears</b> it. The part `| (mask &gt;&gt; 1)` sets the next bit in the same clock. Every step halves the range that is left."),
P("After the last bit the mask is empty. `done` becomes 1 and the code waits to be read.")]
S+=eq(r"$\mathrm{code}=\left\lfloor\frac{V_{IN}}{V_{REF}}\,2^N\right\rfloor\qquad\qquad f_S=\frac{f_{CLK}}{N+1}$".replace("\\\\","\\"),13)
S+=[P("The formula for the speed counts N clocks for the bits and one for the start, when the input is sampled."),
P("3. Worked example",h2),P("VREF = 1.8 V and 8 bits give 1 LSB = 1.8/256 = 7.03 mV. For VIN = 1.0 V: 1.0/1.8 × 256 = 142.2, so the code is <b>142</b> = 1000 1110."),
P("With a 20 MHz clock, one conversion takes 9 × 50 ns = 450 ns. That is <b>2.2 million samples per second</b>. A flash converter needs one clock instead of nine, but 255 comparators instead of one."),
P("4. Simulate it",h2),P("A. The logic, on Windows or in WSL",h3),P("Copy the circuits folder of this lesson to a place without spaces in its path. Open a terminal there and type:"),
Preformatted("iverilog -g2012 -o sar_test sar.v sar_tb.v\nvvp sar_test",CS),
P("The test bench contains an ideal DAC and comparator. It tries all 256 codes and then shows one search:"),Preformatted("\n".join(o.stdout.rstrip().split("\n")[:11]),CS),
P("It also writes the files `bit0.txt` to `bit7.txt` for the next step. They are already in the folder."),
P("B. A real DAC, in LTspice",h3),img(TMP+"/l41a.png",W),P("The eight sources play back the bits of the logic. R is 10 kΩ and 2R is 20 kΩ. CL is the input capacitance of the comparator.")]
S+=files([("sar_dac","The DAC during the search for 1.0 V")])
S+=steps(["Run `sar_dac.asc` with the eight text files in the same folder. Plot `V(dac)` and `V(in)`.","Follow the steps with the printed table. Each clock takes 50 ns."])
S+=[shot(p1,head=SEE,cap="<b>The search.</b> The DAC voltage jumps around the input, and the steps get smaller each time.")]
S+=tab([["Quantity","By hand","Simulated"],["Code for 1.0 V","142","142"],["Clocks per conversion","9","9"],["DAC voltage at the end","142 × 1.8/256 = 0.9984 V",f"{R.m['final']:.4f} V"]],(.36,.36,.28))
S+=[P("The result is 1.6 mV below the input. That is less than one LSB, as it should be."),
P("<b>If your result is different:</b> if the last voltage is 0, LTspice did not find the text files. If the test bench never ends, `done` is not set, so check the line with `mask[0]`.")]
S+=ex(["Do the search by hand for VIN = 0.5 V. What is the code?","A SAR converter has 12 bits and must take 1 million samples per second. What clock does it need?","The DAC has τ = 2 ns. It must settle to half an LSB of 8 bits before the comparator decides. How long does that take?","In `sar.v`, replace `code &amp; ~mask` by `code`. What does the converter do now? Run the test bench.","The comparator has an offset of 20 mV. How large is the error of the code? Run the test bench with `-Psar_tb.OFFSET=0.02` after `-g2012`.","The input changes during the conversion. Which block prevents an error, and what happens without it?"])
S+=[P("Key points",h2),P("A SAR converter searches the code from the largest bit to the smallest, one bit per clock. It needs one comparator, one DAC and a little logic. Its accuracy is the accuracy of the DAC, and a comparator offset only shifts the result.")]
A=["0.5/1.8 × 256 = 71.1, so <b>71</b> = 0100 0111. The search is 128 clear, 64 keep, 96 clear, 80 clear, 72 clear, 68 keep, 70 keep, 71 keep.","13 clocks per sample: <b>13 MHz</b>.","e^{−t/τ} = 1/512, so t = 6.2τ = <b>12.5 ns</b>. The comparator and the logic need the rest of the clock period.","It never clears a bit, so the result is <b>always 255</b>. The test bench finds 255 wrong codes.","20 mV/7.03 mV = 2.8 LSB, so the code is <b>3 too high</b>. All codes shift by the same amount, which is an offset and easy to correct.","The <b>sample and hold</b>. Without it, an early decision may be wrong for the later input. The search cannot go back, so a large error can remain."]
if __name__=="__main__": build(41,SL,"The SAR converter in Verilog","Mixed-signal circuits. About 90 minutes.",S,A,["<b>Icarus Verilog (Linux):</b> the test bench passed for all 256 codes. Exercises 4 and 5 were run too and gave the results in the answers.",qs("the schematic and its `.cir` copy ran with the eight waveform files and gave the same results."),QS])
