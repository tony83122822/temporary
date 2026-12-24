from tpl import *; from sch import Sch; import lt,numpy as np,subprocess,shutil,glob
SL="pwm-in-verilog"; D2=outdir(34,SL)
PWM='''// 8-bit pulse-width modulator: out is high for "duty" of every 256 clocks
module pwm(input clk, input [7:0] duty, output reg out);
  reg [7:0] count = 0;
  initial out = 0;
  always @(posedge clk) begin
    count <= count + 1;          // 8 bits, so 255 + 1 = 0
    out   <= (count < duty);
  end
endmodule
'''
TB='''// Test bench: checks every duty value, then writes a waveform file for LTspice
`timescale 1ns/1ps
module pwm_tb;
  reg clk = 0; reg [7:0] duty; wire out;
  integer d, i, high, errors, f, k;
  pwm dut(.clk(clk), .duty(duty), .out(out));
  always #19.53125 clk = ~clk;                 // 25.6 MHz, so 256 clocks = 10 us

  initial begin
    errors = 0;
    for (d = 0; d < 256; d = d + 1) begin      // 1. count the high clocks
      duty = d; repeat (256) @(negedge clk);   //    let the old value run out
      high = 0;
      for (i = 0; i < 256; i = i + 1) begin @(negedge clk); high = high + out; end
      if (high !== d) begin errors = errors + 1; $display("ERROR duty=%0d high=%0d", d, high); end
      if (d == 64 || d == 128 || d == 192) $display("duty=%0d: high for %0d of 256 clocks", d, high);
    end
    if (errors == 0) $display("PASS: all 256 duty values are right"); else $display("FAIL: %0d errors", errors);
    for (k = 1; k < 4; k = k + 1) begin        // 2. waveform files
      duty = 64 * k; repeat (256) @(negedge clk);
      case (k) 1: f = $fopen("pwm_64.txt"); 2: f = $fopen("pwm_128.txt"); default: f = $fopen("pwm_192.txt"); endcase
      record(f, 100);
      $fclose(f);
    end
    $finish;
  end

  task record(input integer f, input integer periods);
    integer n; reg last; real t0;
    begin
      t0 = $realtime; last = out; $fdisplay(f, "0 %0.1f", out ? 1.8 : 0.0);
      for (n = 0; n < periods * 256; n = n + 1) begin
        @(negedge clk);
        if (out !== last) begin
          $fdisplay(f, "%0.2fn %0.1f", $realtime - t0, last ? 1.8 : 0.0);
          $fdisplay(f, "%0.2fn %0.1f", $realtime - t0 + 1.0, out ? 1.8 : 0.0);
          last = out;
        end
      end
    end
  endtask
endmodule
'''
open(D2+"/pwm.v","w").write(PWM); open(D2+"/pwm_tb.v","w").write(TB)
s=Sch("PWM output through an RC low-pass filter")
for i,k in enumerate((64,128,192)):
    y=80+i*176; v=s.put("voltage",f"V{k}","+",(64,y+32),f"PWL file=pwm_{k}.txt",show=f"pwm_{k}.txt"); s.w(v["+"],(64,y)); s.gnd(v["-"]); s.net((64,y),f"p{k}","up"); r=s.put("res",f"R{k}","B",(224,y),"10k",rot="R90",show="10 kΩ"); s.w((64,y),r["B"]); c=s.put("cap",f"C{k}","A",(368,y+32),"10n",show="10 nF"); s.w(r["A"],(368,y),c["A"]); s.gnd(c["B"]); s.w((368,y),(432,y)); s.net((432,y),f"out{k}")
s.d(".tran 0 1m 0 50n",*[f".meas tran a{k} AVG V(out{k}) FROM=0.9m TO=1m" for k in(64,128,192)],*[f".meas tran r{k} PP V(out{k}) FROM=0.9m TO=1m" for k in(64,128,192)]); s.save(D2+"/pwm_filter"); s.fig(TMP+"/l34a.png",4.0)
if __name__!="__main__": raise SystemExit
w="/tmp/w/pwm"; shutil.rmtree(w,ignore_errors=True); os.makedirs(w); [shutil.copy(f"{D2}/{n}",w) for n in("pwm.v","pwm_tb.v")]
o=subprocess.run("iverilog -g2012 -o pwm_test pwm.v pwm_tb.v && vvp pwm_test",shell=True,cwd=w,capture_output=True,text=True); print(o.stdout,o.stderr[-800:])
for f in glob.glob(w+"/pwm_*.txt"): shutil.copy(f,D2); shutil.copy(f,lt.W); print(f,sum(1 for _ in open(f)),open(f).read()[:70].split("\n"))
R=lt.both(D2,["pwm_filter"])["pwm_filter"]; print(R.m)
mu=subprocess.run("sed 's/count < duty/count <= duty/' pwm.v > bad.v && iverilog -g2012 -o bad bad.v pwm_tb.v && vvp bad",shell=True,cwd=w,capture_output=True,text=True).stdout.split("\n"); print(mu[:2],[l for l in mu if "FAIL" in l]); m=R.m
m2=lt.alt(D2+"/pwm_filter.cir",("10n","100n"),("0 1m 0","0 9.5m 0"),name="p1") if 0 else None
from reportlab.platypus import Preformatted
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib import colors
CS=ParagraphStyle("cs",fontName="LM",fontSize=8,leading=10.8,backColor=colors.HexColor("#f5f6f8"),borderPadding=6,spaceBefore=8,spaceAfter=12)
F,ax=plt.subplots(1,2,figsize=(6.9,2.6)); t=R.x*1e6
for k,c in((64,B),(128,O),(192,G)): ax[1].plot(t,R[f"V(out{k})"],color=c,lw=1.6); ax[1].text(985,m[f"a{k}"]+.06,f"duty {k}",color=c,ha="right"); ax[0].plot(t,R[f"V(p{k})"]/1.8*.7+{64:0,128:1,192:2}[k],color=c,lw=1.8)
ax[0].set_xlim(0,40); ax[0].set_yticks([.35,1.35,2.35],["64","128","192"]); ax[0].set_ylabel("Duty value"); ax[0].set_title("PWM output, first 40 µs",fontsize=9); ax[1].set_xlim(0,1000); ax[1].set_ylim(0,1.8); ax[1].set_ylabel("V(out) (V)"); ax[1].set_title("After the filter",fontsize=9)
for x in ax: x.grid(color="#ececec"); x.tick_params(length=0); x.set_xlabel("Time (µs)")
p1=done(F,"l34p")
S=[P("Nobody draws a million gates by hand. Digital circuits are written as text in a hardware description language, and a program turns the text into gates. In this lesson you write your first circuit in Verilog, test it automatically, and use its output in an analog simulation."),
P("After this lesson you can read simple Verilog, write a test bench, and turn a number into a voltage with one wire and an RC filter. You need lessons 1 and 33."),
P("1. The circuit",h2),P("A <b>pulse-width modulator</b>, or PWM, sends a signal that is only 0 or 1. The number <i>duty</i> decides how long it is 1 in each period. Light dimmers and motor drives work this way. This is all the code, in `pwm.v`:"),Preformatted(PWM.rstrip(),CS),
P("2. How it works",h2),P("<b>module</b> is a block with inputs and outputs. `[7:0]` means a bundle of 8 wires, so <i>duty</i> goes from 0 to 255. <b>reg</b> is a value that is remembered."),
P("<b>always @(posedge clk)</b> means: do this at every rising clock edge. The program that makes the gates builds a flip-flop from lesson 32 for each bit that is set here. The line `count + 1` becomes an adder, and `count &lt; duty` becomes a comparator."),
P("<b>The arrow `&lt;=`</b> sets all values at the same moment, just as real flip-flops do. The order of the lines does not matter. Verilog looks like a program, but it describes parts that all work at once."),
P("<b>From number to voltage.</b> The average of the PWM signal is proportional to <i>duty</i>. A low-pass filter keeps the average and removes most of the switching:")]
S+=eq(r"$V_{avg}=V_{DD}\\cdot\\dfrac{duty}{256}\\qquad\\qquad\\Delta V\\approx\\dfrac{V_{DD}\\,T}{RC}\\,D(1-D)\\qquad\\qquad D=\\dfrac{duty}{256}$".replace("\\\\","\\"),11.5)
S+=[P("T is the period of the PWM signal, and ΔV is the ripple that remains, from peak to peak."),
P("3. Worked example",h2),P("The clock is 25.6 MHz, so one period is 256/25.6 MHz = 10 µs. With R = 10 kΩ and C = 10 nF, RC is 100 µs. For <i>duty</i> = 128 the average is 1.8 V/2 = 0.9 V, and the ripple is 1.8 V × 10/100 × 0.25 = 45 mV."),
P("4. Simulate it",h2),P("A. The Verilog code, on Windows or in WSL",h3),P("Icarus Verilog is free. In WSL (Ubuntu) one line installs it. There is also an installer for Windows. Copy the circuits folder of this lesson to a place without spaces in its path, open a terminal there, and type:"),
Preformatted("sudo apt install iverilog                    # WSL, only once\niverilog -g2012 -o pwm_test pwm.v pwm_tb.v\nvvp pwm_test",CS),
P("The file `pwm_tb.v` is the <b>test bench</b>. It makes the clock, tries all 256 values of <i>duty</i>, and counts how long the output is high. You should see:"),Preformatted("\n".join(o.stdout.strip().split("\n")[:4]),CS),
P("It also writes three waveform files: `pwm_64.txt`, `pwm_128.txt` and `pwm_192.txt`. They are already in the folder, so you can go on without installing anything."),
P("B. The analog part, in LTspice",h3),img(TMP+"/l34a.png",W*.5),P("The voltage sources read the files that the Verilog simulation wrote. This is how digital and analog simulators work together.")]
S+=files([(N_,d) for N_,d in(("pwm_filter","The three signals through RC filters"),)])
S+=steps(["Run `pwm_filter.asc`. The three text files must be in the same folder. Plot `V(p128)` and `V(out128)`.","Open the log with Ctrl+L. It shows the average and the ripple of each output."])
S+=[shot(p1,head=SEE,cap="<b>Left:</b> three duty values. <b>Right:</b> the filter turns them into three voltages.")]
S+=tab([["duty","Average by hand","Simulated","Ripple by hand","Simulated"]]+[[str(k),f"{1.8*k/256:.3f} V",f"{m[f'a{k}']:.3f} V",f"{180*k/256*(1-k/256):.0f} mV",f"{m[f'r{k}']*1e3:.0f} mV"] for k in(64,128,192)],(.14,.23,.2,.23,.2))
S+=[P("You have just built a digital-to-analog converter from one wire, one resistor and one capacitor. It is slow, because the filter needs about 0.5 ms to settle. Faster converters follow in lesson 39."),
P("<b>If your result is different:</b> if LTspice reports a missing file, the text files are not next to the schematic. If `vvp` prints FAIL, compare `pwm.v` with the listing above.")]
S+=ex(["What average voltage does <i>duty</i> = 200 give?","In `pwm.v`, change `count &lt; duty` to `count &lt;= duty` and run the test bench again. What does it print, and why?","Why can this PWM never be high all the time? What would you change?","You want ten times less ripple. Name two ways, and the price of each.","The clock stays at 25.6 MHz but you need 10 bits instead of 8. What happens to the PWM frequency?","How many flip-flops does the module need?"])
S+=[P("Key points",h2),P("Verilog describes flip-flops and the logic between them. Every module needs a test bench that checks itself. PWM turns a number into a time, and a filter turns the time into a voltage.")]
A=["1.8 V × 200/256 = <b>1.41 V</b>.","<b>ERROR</b> for every value, and FAIL with 256 errors. The output is high for one clock too many. Small mistakes like this are the reason for automatic tests.","The largest value is 255, so it is low for at least one of 256 clocks. Make <i>duty</i> <b>9 bits wide</b>, so that 256 is possible.","Make <b>RC ten times larger</b>: the output then settles ten times slower. Or make the <b>PWM frequency ten times higher</b>: that needs a faster clock and more power.","One period needs 1024 clocks instead of 256, so the frequency falls from 100 kHz to <b>25 kHz</b>. More bits cost speed.","<b>9</b>: eight for <i>count</i> and one for <i>out</i>."]
if __name__=="__main__": build(34,SL,"A pulse-width modulator in Verilog","Digital circuits. About 75 minutes.",S,A,["<b>Icarus Verilog (Linux):</b> the test bench passed for all 256 values. The wrong version from exercise 2 was run too, and it failed as described. The Windows installer was not tried.",qs("the schematic and its `.cir` copy ran with the three waveform files and gave the same results."),QS])
