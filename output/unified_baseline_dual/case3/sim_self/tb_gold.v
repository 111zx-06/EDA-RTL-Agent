`timescale 1ps/1ps
module tb;
  reg [31:0] a;
  reg [31:0] b;
  wire [31:0] c;
  fixed_point_subtractor dut(.a(a), .b(b), .c(c));

  reg [31:0] rnd;
  // xorshift32：避免固定步长采样 LCG 的低位时锁定奇偶性。
  function [31:0] next_random(input [31:0] value);
    reg [31:0] x;
    begin
      x = value ^ (value << 13);
      x = x ^ (x >> 17);
      next_random = x ^ (x << 5);
    end
  endfunction

  integer k;
  task drive(input [31:0] a_value, b_value);
    begin a = a_value; b = b_value; #10; end
  endtask
  initial begin

    $dumpfile("gold.vcd");
    $dumpvars(1, dut);

    rnd = 32'hDEADBEEF;
    // 第一组为上一轮真实 SAT 反例：低 31 位的和截断为零。
    drive(32'hf7e20000, 32'h081e0000);
    drive(32'h081e0000, 32'hf7e20000);
    drive(32'hffffffff, 32'h00000001);
    drive(32'h00000001, 32'hffffffff);
    drive(32'h80000000, 32'h00000000);
    drive(32'h00000000, 32'h80000000);
    drive(32'h7fffffff, 32'h7fffffff);
    drive(32'hffffffff, 32'hffffffff);
    drive(32'h00000000, 32'h00000001);
    drive(32'h00000001, 32'h00000000);
    for (k = 0; k < 2000; k = k + 1) begin
      rnd = next_random(rnd); a = rnd;
      rnd = next_random(rnd); b = rnd; #10;
    end
    $finish;
  end
endmodule
