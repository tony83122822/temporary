// 8-bit pulse-width modulator: out is high for "duty" of every 256 clocks
module pwm(input clk, input [7:0] duty, output reg out);
  reg [7:0] count = 0;
  initial out = 0;
  always @(posedge clk) begin
    count <= count + 1;          // 8 bits, so 255 + 1 = 0
    out   <= (count < duty);
  end
endmodule
