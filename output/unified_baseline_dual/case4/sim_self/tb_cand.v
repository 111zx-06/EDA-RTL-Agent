`timescale 1ps/1ps
module tb;
  reg [15:0] A;
  reg [7:0] B;
  wire [15:0] result;
  wire [15:0] odd;
  div_16bit dut(.A(A), .B(B), .result(result), .odd(odd));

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
  task drive(input [15:0] dividend, input [7:0] divisor);
    begin A = dividend; B = divisor; #10; end
  endtask
  initial begin

    $dumpfile("cand.vcd");
    $dumpvars(1, dut);

    rnd = 32'hDEADBEEF;
    drive(16'h0000, 8'd0);
    drive(16'hffff, 8'd0);
    for (k = 1; k < 256; k = k + 1) begin
      // 分别覆盖全宽等号附近和第一级高字节比较等号。
      drive(k-1, k[7:0]);
      drive(k, k[7:0]);
      drive(k+1, k[7:0]);
      drive({k[7:0], 8'h00}, k[7:0]);
      drive({k[7:0], 8'hff}, k[7:0]);
      drive(16'hffff, k[7:0]);
    end
    for (k = 0; k < 2000; k = k + 1) begin
      rnd = next_random(rnd);
      drive(rnd[15:0], rnd[27:24] == 0 ? 8'd0 : rnd[23:16]);
    end
    $finish;
  end
endmodule
