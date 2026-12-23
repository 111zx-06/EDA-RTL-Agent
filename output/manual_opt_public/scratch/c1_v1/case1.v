module barrel_shifter (in, ctrl, out);
  input  [7:0] in;
  input  [2:0] ctrl;
  output [7:0] out;

  // Logical right shift by ctrl (0..7) with zero-fill on the MSB side.
  assign out = in >> ctrl;

endmodule
