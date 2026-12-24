// 8-bit SAR logic: one bit per clock, "code" is valid when "done" is 1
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
