module barrel_shifter (in, ctrl, out);
  input  [7:0] in;
  input  [2:0] ctrl;
  output [7:0] out;

  // Full 8-way one-hot decode of ctrl[2:0] with zero-fill AND-OR reduction.
  wire [7:0] m;
  assign m[0] = (~ctrl[2]) & (~ctrl[1]) & (~ctrl[0]);
  assign m[1] = (~ctrl[2]) & (~ctrl[1]) &   ctrl[0];
  assign m[2] = (~ctrl[2]) &   ctrl[1]  & (~ctrl[0]);
  assign m[3] = (~ctrl[2]) &   ctrl[1]  &   ctrl[0];
  assign m[4] =   ctrl[2]  & (~ctrl[1]) & (~ctrl[0]);
  assign m[5] =   ctrl[2]  & (~ctrl[1]) &   ctrl[0];
  assign m[6] =   ctrl[2]  &   ctrl[1]  & (~ctrl[0]);
  assign m[7] =   ctrl[2]  &   ctrl[1]  &   ctrl[0];

  genvar k;
  generate
    for (k = 0; k < 8; k = k + 1) begin : gen_out
      assign out[k] = |(in[7:k] & m[7-k:0]);
    end
  endgenerate

endmodule
