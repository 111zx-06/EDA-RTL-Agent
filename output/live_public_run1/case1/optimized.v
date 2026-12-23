module barrel_shifter (in, ctrl, out);
  input  [7:0] in;
  input  [2:0] ctrl;
  output [7:0] out;

  // Logical right shift by ctrl (0..7): zero-fill on the MSB side,
  // identical to the original 4/2/1-bit mux cascade for all 4-state inputs.
  assign out = in >> ctrl;

endmodule
