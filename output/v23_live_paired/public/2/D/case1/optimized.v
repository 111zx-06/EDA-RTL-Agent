module barrel_shifter (in, ctrl, out);
  input  [7:0] in;
  input  [2:0] ctrl;
  output [7:0] out;

  // 3-stage right shift: 4-bit (ctrl[2]), 2-bit (ctrl[1]), 1-bit (ctrl[0]).
  // Written as a single shift so synthesis can share the zero-fill and
  // rebalance the 2:1 mux cascade without flattening to wide muxes.
  assign out = in >> ctrl;

endmodule
