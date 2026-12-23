module barrel_shifter (in, ctrl, out);
  input  [7:0] in;
  input  [2:0] ctrl;
  output [7:0] out;

  // Reversed 1 -> 2 -> 4 shift stages with factored zero-masks on MSBs.
  wire [7:0] s1;
  wire [7:0] s2;

  // 1-bit shift right
  assign s1[6:0] = ctrl[0] ? in[7:1] : in[6:0];
  assign s1[7]   = (~ctrl[0]) & in[7];

  // 2-bit shift right
  assign s2[5:0] = ctrl[1] ? s1[7:2] : s1[5:0];
  assign s2[7:6] = {2{~ctrl[1]}} & s1[7:6];

  // 4-bit shift right
  assign out[3:0] = ctrl[2] ? s2[7:4] : s2[3:0];
  assign out[7:4] = {4{~ctrl[2]}} & s2[7:4];

endmodule
