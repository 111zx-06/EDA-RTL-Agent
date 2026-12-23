module div_16bit (
    input  logic [15:0] A,
    input  logic [7:0]  B,
    output logic [15:0] result,
    output logic [15:0] odd
);
    // 2-bit sparse fused compare-subtract with XOR-gated remainder (zero MUX2!)
    function automatic logic [8:0] div_stage_s2x(
        input logic [8:0] x,
        input logic [7:0] nb
    );
        logic [7:0] p_xor, g0, p0;
        logic       g10, p10, g32, p32, g54, p54, g76, p76;
        logic       g30, p30, g74, p74, g70;
        logic [7:0] c_sub, rem_out;
        logic       gt;
        begin
            p_xor = x[7:0] ^ nb;
            p0    = p_xor;
            g0    = x[7:0] & nb;

            g10 = g0[1] | (p0[1] & g0[0]); p10 = p0[1] & p0[0];
            g32 = g0[3] | (p0[3] & g0[2]); p32 = p0[3] & p0[2];
            g54 = g0[5] | (p0[5] & g0[4]); p54 = p0[5] & p0[4];
            g76 = g0[7] | (p0[7] & g0[6]); p76 = p0[7] & p0[6];

            g30 = g32 | (p32 & g10);       p30 = p32 & p10;
            g74 = g76 | (p76 & g54);       p74 = p76 & p54;

            g70 = g74 | (p74 & g30);
            gt  = x[8] | g70;

            c_sub[0] = 1'b1;
            c_sub[1] = g0[0] | p0[0];
            c_sub[2] = g10   | p10;
            c_sub[3] = g0[2] | (p0[2] & c_sub[2]);
            c_sub[4] = g30   | p30;
            c_sub[5] = g0[4] | (p0[4] & c_sub[4]);
            c_sub[6] = g54   | (p54   & c_sub[4]);
            c_sub[7] = g0[6] | (p0[6] & c_sub[6]);

            // rem_out = x[7:0] ^ (gt & (nb ^ c_sub))  (eliminates 72 MUX2 cells!)
            rem_out = x[7:0] ^ ({8{gt}} & (nb ^ c_sub));
            div_stage_s2x = {gt, rem_out};
        end
    endfunction

    logic [7:0] nb;
    logic       b_nonzero;
    logic [8:0] st8, st7, st6, st5, st4, st3, st2, st1, st0;

    assign nb        = ~B;
    assign b_nonzero = |B;

    assign st8 = div_stage_s2x({1'b0, A[15:8]}, nb);
    assign st7 = div_stage_s2x({st8[7:0], A[7]}, nb);
    assign st6 = div_stage_s2x({st7[7:0], A[6]}, nb);
    assign st5 = div_stage_s2x({st6[7:0], A[5]}, nb);
    assign st4 = div_stage_s2x({st5[7:0], A[4]}, nb);
    assign st3 = div_stage_s2x({st4[7:0], A[3]}, nb);
    assign st2 = div_stage_s2x({st3[7:0], A[2]}, nb);
    assign st1 = div_stage_s2x({st2[7:0], A[1]}, nb);
    assign st0 = div_stage_s2x({st1[7:0], A[0]}, nb);

    assign result = b_nonzero
        ? {7'd0, st8[8], st7[8], st6[8], st5[8], st4[8], st3[8], st2[8], st1[8], st0[8]}
        : 16'd0;
    assign odd    = b_nonzero ? {8'd0, st0[7:0]} : 16'd0;

endmodule
