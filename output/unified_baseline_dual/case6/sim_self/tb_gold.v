`timescale 1ps/1ps
module tb;
  reg [3:0] dataIn;
  reg RW;
  reg EN;
  reg Rst;
  reg clk;
  wire EMPTY;
  wire FULL;
  wire [3:0] dataOut;
  LIFObuffer dut(
    .dataIn(dataIn),
    .RW(RW),
    .EN(EN),
    .Rst(Rst),
    .clk(clk),
    .EMPTY(EMPTY),
    .FULL(FULL),
    .dataOut(dataOut)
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

  integer n, k;
  task operate(input enable, reset, read_op, input [3:0] data);
    begin EN = enable; Rst = reset; RW = read_op; dataIn = data; tick; end
  endtask
  initial begin

    $dumpfile("gold.vcd");
    $dumpvars(1, dut);

    rnd = 32'hDEADBEEF;
    clk = 0;
    repeat (2) operate(1, 1, 0, 0);
    operate(0, 0, 0, 4'ha); // 禁用时的入栈必须无效
    operate(1, 0, 0, 4'h9); // 首次入栈写 SP-1
    operate(0, 0, 1, 0);
    operate(1, 0, 1, 0);
    operate(1, 0, 1, 0); // 空栈继续弹出
    repeat (4) begin
      rnd = next_random(rnd);
      operate(1, 0, 0, rnd[3:0]);
    end
    operate(1, 0, 0, 4'hf); // 满栈继续写
    operate(0, 1, 1, 0); // 禁用时复位也不改变原版状态
    repeat (5) operate(1, 0, 1, 0);
    operate(1, 0, 0, 4'h5);
    operate(1, 1, 0, 0); // 非空时复位
    for (n = 0; n < 40; n = n + 1) begin
      for (k = 0; k < 4; k = k + 1) begin
        rnd = next_random(rnd);
        operate(1, 0, 0, rnd[3:0]);
      end
      repeat (4) operate(1, 0, 1, 0);
    end
    $finish;
  end
endmodule
