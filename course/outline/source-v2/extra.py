# Verilog + testbenches
import os
Z="/tmp/w/v2/zip"
pwm=open("/tmp/w/pwm.v").read(); sar=open("/tmp/w/sar.v").read()
tp="""`timescale 1ns/1ns
module tb; reg clk=0; reg [7:0] duty; wire out; integer hi,i;
 pwm p(clk,duty,out); always #5 clk=~clk;
 initial begin
  for(duty=64; duty!=0; duty=duty+64) begin
   repeat(260) @(negedge clk); hi=0;
   for(i=0;i<256;i=i+1) begin @(negedge clk); hi=hi+out; end
   $display("duty code %0d: high for %0d of 256 clocks",duty,hi);
  end $finish; end endmodule
"""
ts="""`timescale 1ns/1ns
module tb; reg clk=0,start=0; wire [7:0] code; wire done; real vin; integer i,bad=0;
 wire cmp = (vin >= code*1.8/256.0); sar u(clk,start,cmp,code,done); always #5 clk=~clk;
 task convert; begin @(negedge clk) start=1; @(negedge clk) start=0; while(!done) @(negedge clk); end endtask
 initial begin
  vin=1.0; convert; $display("1.0 V gives code %0d",code);
  for(i=0;i<256;i=i+1) begin vin=(i+0.5)*1.8/256.0; convert; if(code!==i) bad=bad+1; end
  $display("wrong codes: %0d of 256",bad); $finish; end endmodule
"""
for d in("windows","wsl"):
  nl="\r\n" if d=="windows" else "\n"
  for n,t in(("34_pwm.v",pwm),("41_sar.v",sar),*((("34_pwm_tb.v",tp),("41_sar_tb.v",ts)) if d=="wsl" else ())): open(f"{Z}/{d}/{n}","w",newline=nl).write(t)
open(f"{Z}/wsl/run_all.sh","w").write("""#!/bin/sh
# Runs every circuit in this folder and prints the measured values.
# First time only: sudo apt update && sudo apt install -y ngspice iverilog
cd "$(dirname "$0")" || exit 1
for f in *.cir; do
  echo "== $f"
  ngspice -b "$f" </dev/null 2>/dev/null | grep -E '^[a-z0-9_]+ +=' | grep -vE '^(kf|af)'
done
for n in 34_pwm 41_sar; do
  echo "== $n"
  iverilog -o "/tmp/$n" "${n}_tb.v" "$n.v" && "/tmp/$n" | grep -v finish
done
""")
