`timescale 1ps/1ps
module tb;
  reg [23:0] abs_value_i;
  reg sign_i;
  reg [1:0] round_sticky_bits_i;
  reg [2:0] rnd_mode_i;
  reg effective_subtraction_i;
  wire [23:0] abs_rounded_o;
  wire sign_o;
  wire exact_zero_o;
  fp_rounding dut(
    .abs_value_i(abs_value_i),
    .sign_i(sign_i),
    .round_sticky_bits_i(round_sticky_bits_i),
    .rnd_mode_i(rnd_mode_i),
    .effective_subtraction_i(effective_subtraction_i),
    .abs_rounded_o(abs_rounded_o),
    .sign_o(sign_o),
    .exact_zero_o(exact_zero_o)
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

  integer mode_id, sticky_bits, flags, corner, k;
  task drive(input [23:0] mag, input [2:0] mode_sel,
             input [1:0] sticky, input sign_bit, input subtract);
    begin
      abs_value_i = mag; rnd_mode_i = mode_sel;
      round_sticky_bits_i = sticky; sign_i = sign_bit;
      effective_subtraction_i = subtract; #10;
    end
  endtask
  initial begin

    $dumpfile("gold.vcd");
    $dumpvars(1, dut);

    rnd = 32'hDEADBEEF;
    // 零、偶/奇 tie、最高位与舍入进位溢出；交叉全部合法模式和标志。
    for (mode_id = 0; mode_id < 5; mode_id = mode_id + 1)
      for (sticky_bits = 0; sticky_bits < 4; sticky_bits = sticky_bits + 1)
        for (flags = 0; flags < 4; flags = flags + 1)
          for (corner = 0; corner < 6; corner = corner + 1)
            case (corner)
              0: drive(24'h000000, mode_id[2:0], sticky_bits[1:0], flags[0], flags[1]);
              1: drive(24'h000001, mode_id[2:0], sticky_bits[1:0], flags[0], flags[1]);
              2: drive(24'h000002, mode_id[2:0], sticky_bits[1:0], flags[0], flags[1]);
              3: drive(24'h7fffff, mode_id[2:0], sticky_bits[1:0], flags[0], flags[1]);
              4: drive(24'hfffffe, mode_id[2:0], sticky_bits[1:0], flags[0], flags[1]);
              5: drive(24'hffffff, mode_id[2:0], sticky_bits[1:0], flags[0], flags[1]);
            endcase
    // 保持原 bench 的合法模式输入域；非法模式的 X 契约另行确认。
    for (k = 0; k < 2000; k = k + 1) begin
      rnd = next_random(rnd);
      drive(rnd[23:0], rnd[29:27] % 3'd5, rnd[26:25], rnd[24], rnd[30]);
    end
    $finish;
  end
endmodule
