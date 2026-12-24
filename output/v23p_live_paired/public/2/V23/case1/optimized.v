module barrel_shifter (in, ctrl, out);
  input  [7:0] in;
  input  [2:0] ctrl;
  output [7:0] out;

  wire [7:0] s0, s1, s2, s3;
  wire [7:0] lo, hi;
  wire [7:0] m01, m23;

  // Pre-shifted candidates (constant wiring, zero logic)
  assign s0 = in;
  assign s1 = {1'b0, in[7:1]};
  assign s2 = {2'b00, in[7:2]};
  assign s3 = {3'b000, in[7:3]};

  // Stage A: 4:1 select on ctrl[1:0] built from 2:1 muxes
  genvar i;
  generate
    for (i = 0; i < 8; i = i + 1) begin : g_stageA
      mux2X1 u_m01 (.in0(s0[i]), .in1(s1[i]), .sel(ctrl[0]), .out(m01[i]));
      mux2X1 u_m23 (.in0(s2[i]), .in1(s3[i]), .sel(ctrl[0]), .out(m23[i]));
      mux2X1 u_lo  (.in0(m01[i]), .in1(m23[i]), .sel(ctrl[1]), .out(lo[i]));
    end
  endgenerate

  // Stage B: shift-by-4 select on ctrl[2]
  assign hi = {4'b0000, lo[7:4]};

  generate
    for (i = 0; i < 8; i = i + 1) begin : g_stageB
      mux2X1 u_out (.in0(lo[i]), .in1(hi[i]), .sel(ctrl[2]), .out(out[i]));
    end
  endgenerate

endmodule

module mux2X1( in0,in1,sel,out);
input in0,in1;
input sel;
output out;
assign out=(sel)?in1:in0;
endmodule
