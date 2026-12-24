module pwm(input clk, input [7:0] duty, output reg out);
  reg [7:0] n; initial begin n=0; out=0; end
  always @(posedge clk) begin n <= n + 1; out <= (n < duty); end
endmodule
