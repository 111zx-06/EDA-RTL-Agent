module barrel_shifter (in, ctrl, out);
  input  [7:0] in;
  input  [2:0] ctrl;
  output [7:0] out;

  // Flat 8:1 selection per bit, built as a balanced 4:1 -> 2:1 tree.
  // out[i] = in[i + ctrl] for i + ctrl <= 7, else 0.
  // ctrl[2] selects between the low (shift 0..3) and high (shift 4..7) halves,
  // so the late control bit only drives the final 2:1 stage.
  genvar i;
  generate
    for (i = 0; i < 8; i = i + 1) begin : g_bit
      wire lo, hi;

      // shift amount 0..3 (ctrl[2] == 0)
      wire s0 = (i + 0 <= 7) ? in[i + 0] : 1'b0;
      wire s1 = (i + 1 <= 7) ? in[i + 1] : 1'b0;
      wire s2 = (i + 2 <= 7) ? in[i + 2] : 1'b0;
      wire s3 = (i + 3 <= 7) ? in[i + 3] : 1'b0;

      // shift amount 4..7 (ctrl[2] == 1)
      wire s4 = (i + 4 <= 7) ? in[i + 4] : 1'b0;
      wire s5 = (i + 5 <= 7) ? in[i + 5] : 1'b0;
      wire s6 = (i + 6 <= 7) ? in[i + 6] : 1'b0;
      wire s7 = (i + 7 <= 7) ? in[i + 7] : 1'b0;

      assign lo = ctrl[1] ? (ctrl[0] ? s3 : s2)
                          : (ctrl[0] ? s1 : s0);
      assign hi = ctrl[1] ? (ctrl[0] ? s7 : s6)
                          : (ctrl[0] ? s5 : s4);

      assign out[i] = ctrl[2] ? hi : lo;
    end
  endgenerate

endmodule
