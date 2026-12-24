module barrel_shifter (in, ctrl, out);
  input  [7:0] in;
  input  [2:0] ctrl;
  output [7:0] out;

  // Flat 8:1 mux per output bit: out[i] = in[i+ctrl] if in range, else 0.
  // Equivalent to the original 4/2/1-bit right-shift mux cascade.
  genvar i;
  generate
    for (i = 0; i < 8; i = i + 1) begin : g_bit
      wire [7:0] tap;
      genvar k;
      for (k = 0; k < 8; k = k + 1) begin : g_tap
        if (i + k <= 7) begin : g_in
          assign tap[k] = in[i + k];
        end else begin : g_zero
          assign tap[k] = 1'b0;
        end
      end
      assign out[i] = tap[ctrl];
    end
  endgenerate

endmodule
