`timescale 1ps/1ps
module tb;
  reg clk;
  reg rst_n;
  reg i_en;
  reg [63:0] adda;
  reg [63:0] addb;
  wire [64:0] result;
  wire o_en;
  verified_adder_64bit dut(
    .clk(clk),
    .rst_n(rst_n),
    .i_en(i_en),
    .adda(adda),
    .addb(addb),
    .result(result),
    .o_en(o_en)
  );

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


  task tick;
    begin
      #5; clk = 1'b1;
      #5; clk = 1'b0;
    end
  endtask

  integer k;
  task drive(input [63:0] a_value, b_value, input valid);
    begin adda = a_value; addb = b_value; i_en = valid; tick; end
  endtask
  initial begin

    $dumpfile("gold.vcd");
    $dumpvars(1, dut);

    clk = 0; rst_n = 0; i_en = 0; adda = 0; addb = 0;
    rnd = 32'hDEADBEEF;
    repeat (2) tick;
    rst_n = 1;
    // 覆盖低位、跨 16/32/48 位进位，以及第 65 位进位。
    drive(64'd1, 64'd1, 1);
    drive(64'h0000_0000_0000_ffff, 64'd1, 1);
    drive(64'h0000_0000_ffff_ffff, 64'd1, 1);
    drive(64'h0000_ffff_ffff_ffff, 64'd1, 1);
    drive(64'hffff_ffff_ffff_ffff, 64'd1, 1);
    repeat (4) drive(64'b0, 64'b0, 0);
    for (k = 0; k < 200; k = k + 1) begin
      rnd = next_random(rnd); adda[31:0] = rnd;
      rnd = next_random(rnd); adda[63:32] = rnd;
      rnd = next_random(rnd); addb[31:0] = rnd;
      rnd = next_random(rnd); addb[63:32] = rnd;
      rnd = next_random(rnd); i_en = rnd[1:0] != 0;
      tick;
    end
    // 排空：最后一笔输入也必须进入比较，不以 valid 决定停止时间。
    repeat (4) drive(64'b0, 64'b0, 0);
    rst_n = 0; repeat (2) tick; rst_n = 1;
    drive(64'hffff_ffff_ffff_ffff, 64'hffff_ffff_ffff_ffff, 1);
    repeat (4) drive(64'b0, 64'b0, 0);
    $finish;
  end
endmodule
