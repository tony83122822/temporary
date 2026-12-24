// 8-bit SAR logic. One clock per bit; code is valid when done is high.
module sar(input clk, input start, input cmp, output reg [7:0] code, output reg done);
  reg [7:0] mask;
  always @(posedge clk)
    if (start) begin mask <= 8'h80; code <= 8'h80; done <= 0; end
    else if (mask != 0) begin
      code <= (cmp ? code : code & ~mask) | (mask >> 1);
      mask <= mask >> 1;
      done <= (mask == 8'h01);
    end
  initial begin mask=0; code=0; done=0; end
endmodule
