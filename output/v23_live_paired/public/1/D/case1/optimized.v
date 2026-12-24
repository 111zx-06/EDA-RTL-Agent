module barrel_shifter (in, ctrl, out);
  input  [7:0] in;
  input  [2:0] ctrl;
  output [7:0] out;

  // Logarithmic barrel shifter: out = in >> ctrl, zero-filled.
  // Stage 0: shift by 1 if ctrl[0]
  // Stage 1: shift by 2 if ctrl[1]
  // Stage 2: shift by 4 if ctrl[2]
  wire [7:0] s0, s1, s2;

  assign s0 = ctrl[0] ? {1'b0, in[7:1]} : in;
  assign s1 = ctrl[1] ? {2'b00, s0[7:2]} : s0;
  assign s2 = ctrl[2] ? {4'b0000, s1[7:4]} : s1;

  assign out = s2;

endmodule
