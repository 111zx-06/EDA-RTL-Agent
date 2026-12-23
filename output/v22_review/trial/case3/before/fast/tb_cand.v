`timescale 1ps/1ps
module auto_tb;
  reg [31:0] a;
  reg [31:0] b;
  wire [31:0] c;
  fixed_point_subtractor dut (
    .a(a),
    .b(b),
    .c(c)
  );

  reg [31:0] rnd;
  function [31:0] next_random(input [31:0] value);
    reg [31:0] x;
    begin
      x = value ^ (value << 13);
      x = x ^ (x >> 17);
      next_random = x ^ (x << 5);
    end
  endfunction

  integer k;
  initial begin
    $dumpfile("cand.vcd");
    $dumpvars(1, dut);
    rnd = 32'hDEADBEEF;
    a = 32'd0;
    b = 32'd0;
    #10;
    a = {32{1'b1}};
    b = {32{1'b1}};
    #10;
    a = {1'b1, {31{1'b0}}};
    b = {1'b1, {31{1'b0}}};
    #10;
    a = {1'b0, {31{1'b1}}};
    b = {1'b0, {31{1'b1}}};
    #10;
    a = 32'd1;
    b = 32'd1;
    #10;
    a = 32'd2;
    b = 32'd2;
    #10;
    a = {32{1'b0}} | (32'd1 << (32 / 2));
    b = {32{1'b0}} | (32'd1 << (32 / 2));
    #10;
    a = ({16{2'b01}});
    b = ({16{2'b01}});
    #10;
    a = ({16{2'b10}});
    b = ({16{2'b10}});
    #10;
    a = (32'd1 << 0); #10;
    a = (32'd1 << 1); #10;
    a = (32'd1 << 16); #10;
    a = (32'd1 << 30); #10;
    a = (32'd1 << 31); #10;
    b = (32'd1 << 0); #10;
    b = (32'd1 << 1); #10;
    b = (32'd1 << 16); #10;
    b = (32'd1 << 30); #10;
    b = (32'd1 << 31); #10;
    for (k = 0; k < 64; k = k + 1) begin
      rnd = next_random(rnd);
      a = rnd[31:0];
      rnd = next_random(rnd);
      b = rnd[31:0];
      #10;
    end
    $finish;
  end
endmodule
