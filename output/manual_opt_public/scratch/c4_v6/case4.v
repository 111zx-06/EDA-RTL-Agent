module div_16bit (
    input  logic [15:0] A,
    input  logic [7:0]  B,
    output logic [15:0] result,
    output logic [15:0] odd
);
    function automatic logic [8:0] div_stage(input logic [8:0] x, input logic [7:0] nb);
        logic [7:0] p_or, p_eq, g0, c_sub, rem_out, eq_p;
        logic [8:0] gt_c;
        logic gt;
        integer i;
        begin
            p_or = x[7:0] | nb;
            p_eq = x[7:0] ^ nb; // 1 iff x[i] == B[i]
            g0   = x[7:0] & nb;
            gt_c[0] = 1'b0;
            for (i = 0; i < 8; i = i + 1) gt_c[i+1] = g0[i] | (p_or[i] & gt_c[i]);
            gt = x[8] | gt_c[8];
            eq_p[0] = 1'b1;
            for (i = 0; i < 7; i = i + 1) eq_p[i+1] = eq_p[i] & p_eq[i];
            c_sub = gt_c[7:0] | eq_p;
            rem_out = x[7:0] ^ ({8{gt}} & (nb ^ c_sub));
            div_stage = {gt, rem_out};
        end
    endfunction
    logic [7:0] nb;
    assign nb = ~B;
    logic       b_nonzero;
    logic [8:0] st8, st7, st6, st5, st4, st3, st2, st1, st0;

    assign b_nonzero = |B;

    assign st8 = div_stage({1'b0, A[15:8]}, nb);
    assign st7 = div_stage({st8[7:0], A[7]}, nb);
    assign st6 = div_stage({st7[7:0], A[6]}, nb);
    assign st5 = div_stage({st6[7:0], A[5]}, nb);
    assign st4 = div_stage({st5[7:0], A[4]}, nb);
    assign st3 = div_stage({st4[7:0], A[3]}, nb);
    assign st2 = div_stage({st3[7:0], A[2]}, nb);
    assign st1 = div_stage({st2[7:0], A[1]}, nb);
    assign st0 = div_stage({st1[7:0], A[0]}, nb);

    assign result = b_nonzero
        ? {7'd0, st8[8], st7[8], st6[8], st5[8], st4[8], st3[8], st2[8], st1[8], st0[8]}
        : 16'd0;
    assign odd    = b_nonzero ? {8'd0, st0[7:0]} : 16'd0;
endmodule
