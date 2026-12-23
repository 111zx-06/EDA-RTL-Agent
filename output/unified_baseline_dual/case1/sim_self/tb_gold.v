`timescale 1ps/1ps
module tb;
  reg [7:0] in;
  reg [2:0] ctrl;
  wire [7:0] out;
  barrel_shifter dut(.in(in), .ctrl(ctrl), .out(out));
  integer a, shift;
  initial begin

    $dumpfile("gold.vcd");
    $dumpvars(1, dut);

    // 输入空间只有 256×8，直接穷举。
    for (a = 0; a < 256; a = a + 1)
      for (shift = 0; shift < 8; shift = shift + 1) begin
        in = a[7:0]; ctrl = shift[2:0]; #10;
      end
    $finish;
  end
endmodule
