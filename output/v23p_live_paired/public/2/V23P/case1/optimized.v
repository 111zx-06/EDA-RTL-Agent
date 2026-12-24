module barrel_shifter (in, ctrl, out);
  input  [7:0] in;
  input  [2:0] ctrl;
  output [7:0] out;

  wire [7:0] s1, s2;

  // Stage 1: shift by 1 (ctrl[0]) -- fine stage first, zero-fill folded into mux data
  assign s1 = ctrl[0] ? {1'b0, in[7:1]} : in;

  // Stage 2: shift by 2 (ctrl[1])
  assign s2 = ctrl[1] ? {2'b00, s1[7:2]} : s1;

  // Stage 3: shift by 4 (ctrl[2])
  assign out = ctrl[2] ? {4'b0000, s2[7:4]} : s2;

endmodule
