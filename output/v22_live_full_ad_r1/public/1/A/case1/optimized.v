module barrel_shifter (in, ctrl, out);
  input  [7:0] in;
  input  [2:0] ctrl;
  output [7:0] out;

  // Logical right shift of `in` by ctrl[2:0] (0..7).
  // Written as a flat per-bit 8:1 selection with zero padding so that
  // constant-zero branches collapse into simple gating and the ctrl
  // decode is shared across all output bits.
  wire [15:0] padded = {8'b0, in};

  genvar i;
  generate
    for (i = 0; i < 8; i = i + 1) begin : g_out
      assign out[i] = padded[i + ctrl];
    end
  endgenerate

endmodule
