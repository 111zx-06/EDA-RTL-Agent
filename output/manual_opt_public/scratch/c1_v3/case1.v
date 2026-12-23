module barrel_shifter (in, ctrl, out);
  input  [7:0] in;
  input  [2:0] ctrl;
  output [7:0] out;

  // 2-level barrel shifter: shared 2-bit one-hot decode for ctrl[1:0]
  // followed by final ctrl[2] mux / zero-mask stage.
  wire d0 = (~ctrl[1]) & (~ctrl[0]);
  wire d1 = (~ctrl[1]) &   ctrl[0];
  wire d2 =   ctrl[1]  & (~ctrl[0]);
  wire d3 =   ctrl[1]  &   ctrl[0];

  wire [10:0] in_ext = {3'b000, in};
  wire [7:0]  mid;

  genvar k;
  generate
    for (k = 0; k < 8; k = k + 1) begin : gen_l1
      assign mid[k] = (d0 & in_ext[k])
                    | (d1 & in_ext[k + 1])
                    | (d2 & in_ext[k + 2])
                    | (d3 & in_ext[k + 3]);
    end
  endgenerate

  assign out[3:0] = ctrl[2] ? mid[7:4] : mid[3:0];
  assign out[7:4] = {4{~ctrl[2]}} & mid[7:4];

endmodule
