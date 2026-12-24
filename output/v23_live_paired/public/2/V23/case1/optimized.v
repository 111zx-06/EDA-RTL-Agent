module barrel_shifter (in, ctrl, out);
  input  [7:0] in;
  input  [2:0] ctrl;
  output [7:0] out;

  // Logical right shift of 8-bit input by ctrl[2:0] (0..7).
  // out[i] = in[i + ctrl] if (i + ctrl) < 8, else 0.
  // Implemented as a 3-stage logarithmic barrel shifter:
  //   stage 1: shift by 1 if ctrl[0]
  //   stage 2: shift by 2 if ctrl[1]
  //   stage 3: shift by 4 if ctrl[2]
  // This shares intermediate wires across all output bits, reducing
  // total mux count and ctrl fanout versus per-bit 8:1 mux trees.

  wire [7:0] s1;
  wire [7:0] s2;

  // Stage 1: shift right by 1 when ctrl[0] is set.
  assign s1[0] = ctrl[0] ? in[1] : in[0];
  assign s1[1] = ctrl[0] ? in[2] : in[1];
  assign s1[2] = ctrl[0] ? in[3] : in[2];
  assign s1[3] = ctrl[0] ? in[4] : in[3];
  assign s1[4] = ctrl[0] ? in[5] : in[4];
  assign s1[5] = ctrl[0] ? in[6] : in[5];
  assign s1[6] = ctrl[0] ? in[7] : in[6];
  assign s1[7] = ctrl[0] ? 1'b0  : in[7];

  // Stage 2: shift right by 2 when ctrl[1] is set.
  assign s2[0] = ctrl[1] ? s1[2] : s1[0];
  assign s2[1] = ctrl[1] ? s1[3] : s1[1];
  assign s2[2] = ctrl[1] ? s1[4] : s1[2];
  assign s2[3] = ctrl[1] ? s1[5] : s1[3];
  assign s2[4] = ctrl[1] ? s1[6] : s1[4];
  assign s2[5] = ctrl[1] ? s1[7] : s1[5];
  assign s2[6] = ctrl[1] ? 1'b0  : s1[6];
  assign s2[7] = ctrl[1] ? 1'b0  : s1[7];

  // Stage 3: shift right by 4 when ctrl[2] is set.
  assign out[0] = ctrl[2] ? s2[4] : s2[0];
  assign out[1] = ctrl[2] ? s2[5] : s2[1];
  assign out[2] = ctrl[2] ? s2[6] : s2[2];
  assign out[3] = ctrl[2] ? s2[7] : s2[3];
  assign out[4] = ctrl[2] ? 1'b0  : s2[4];
  assign out[5] = ctrl[2] ? 1'b0  : s2[5];
  assign out[6] = ctrl[2] ? 1'b0  : s2[6];
  assign out[7] = ctrl[2] ? 1'b0  : s2[7];

endmodule
