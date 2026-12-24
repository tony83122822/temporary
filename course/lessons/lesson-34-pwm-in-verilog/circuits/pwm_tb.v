// Test bench: checks every duty value, then writes a waveform file for LTspice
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
