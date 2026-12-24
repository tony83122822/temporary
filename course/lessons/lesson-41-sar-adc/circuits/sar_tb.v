// Test bench with an ideal DAC and comparator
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
