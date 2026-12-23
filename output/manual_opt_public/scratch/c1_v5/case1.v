module barrel_shifter (in, ctrl, out);
  input  [7:0] in;
  input  [2:0] ctrl;
  output [7:0] out;

  // Stage order 2 -> 1 -> 4
  wire [7:0] s2 = ctrl[1] ? {2'b00, in[7:2]} : in;
  wire [7:0] s1 = ctrl[0] ? {1'b0, s2[7:1]} : s2;
  assign out    = ctrl[2] ? {4'b0000, s1[7:4]} : s1;
endmodule
