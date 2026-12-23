`timescale 1ps/1ps
module tb;
  reg clk;
  reg rst_n;
  reg [7:0] data_in;
  reg valid_in;
  wire valid_out;
  wire [9:0] data_out;
  verified_accu dut(
    .clk(clk),
    .rst_n(rst_n),
    .data_in(data_in),
    .valid_in(valid_in),
    .valid_out(valid_out),
    .data_out(data_out)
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
  task drive(input [7:0] data, input valid);
    begin data_in = data; valid_in = valid; tick; end
  endtask
  initial begin

    $dumpfile("cand.vcd");
    $dumpvars(1, dut);

    rnd = 32'hDEADBEEF;
    clk = 0; rst_n = 0; data_in = 0; valid_in = 0;
    repeat (2) tick;
    rst_n = 1;
    drive(8'd7, 1);
    // 只在低电平期间打一段复位脉冲，能区分异步复位和同步复位。
    #1; rst_n = 0; #2; rst_n = 1; #1;
    repeat (4) drive(8'hff, 1);
    drive(8'ha5, 0); // valid_out 拉高后暂缓下一组
    drive(8'h5a, 1);
    for (k = 0; k < 800; k = k + 1) begin
      rnd = next_random(rnd);
      if (k == 400) begin
        rst_n = 0; repeat (2) tick; rst_n = 1;
      end
      drive(rnd[7:0], rnd[8]);
    end
    $finish;
  end
endmodule
