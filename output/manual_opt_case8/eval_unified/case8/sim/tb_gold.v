`timescale 1ps/1ps
module tb;
  reg clk;
  reg rst;
  reg [7:0] dividend;
  reg [7:0] divisor;
  reg sign;
  reg opn_valid;
  wire res_valid;
  reg res_ready;
  wire [15:0] result;
  verified_radix2_div dut(
    .clk(clk),
    .rst(rst),
    .dividend(dividend),
    .divisor(divisor),
    .sign(sign),
    .opn_valid(opn_valid),
    .res_valid(res_valid),
    .res_ready(res_ready),
    .result(result)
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
  task transact(input [7:0] a_value, b_value, input signed_mode, input integer stall);
    begin
      dividend = a_value; divisor = b_value; sign = signed_mode;
      opn_valid = 1; res_ready = 0; tick;
      opn_valid = 0;
      // 固定拍数，不能读取各自 DUT 的 res_valid 来决定后续输入。
      // 原版有足够时间完成迭代，随后再按预定的反压长度消费结果。
      repeat (12 + stall) tick;
      res_ready = 1; tick;
      res_ready = 0; tick;
    end
  endtask
  initial begin

    $dumpfile("gold.vcd");
    $dumpvars(1, dut);

    rnd = 32'hDEADBEEF;
    clk = 0; rst = 1;
    dividend = 0; divisor = 1; sign = 0; opn_valid = 0; res_ready = 0;
    repeat (2) tick;
    rst = 0;
    transact(8'd17, 8'd2, 0, 0);
    transact(8'hff, 8'd0, 0, 3);
    transact(8'h80, 8'hff, 1, 7);
    transact(8'h80, 8'h02, 1, 2);
    transact(8'h7f, 8'hfe, 1, 1);
    transact(8'h00, 8'hff, 0, 0);
    for (k = 0; k < 40; k = k + 1) begin
      rnd = next_random(rnd);
      transact(rnd[7:0], rnd[15:8], rnd[16], k % 4);
    end
    $finish;
  end
endmodule
