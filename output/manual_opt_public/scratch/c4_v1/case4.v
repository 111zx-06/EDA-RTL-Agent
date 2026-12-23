module div_16bit (
    input  logic [15:0] A,
    input  logic [7:0]  B,
    output logic [15:0] result,
    output logic [15:0] odd
);
    // Exact 9-stage strict-'>' Compare-Subtract Fusion using 8-bit Sklansky prefix tree
    // (12 prefix nodes, 3 levels per stage). Preserves B == 0 -> (0, 0).
    function automatic logic [8:0] div_stage_sklansky(
        input logic [8:0] x,
        input logic [7:0] nb
    );
        logic [7:0] p_xor, g0, p0;
        logic [7:0] g1, p1, g2, p2, g3, p3;
        logic [7:0] c_sub, diff, rem_out;
        logic       gt;
        begin
            p_xor = x[7:0] ^ nb;
            p0    = x[7:0] | nb;
            g0    = x[7:0] & nb;

            // Level 1: pairs (1,0), (3,2), (5,4), (7,6)
            g1 = g0; p1 = p0;
            g1[1] = g0[1] | (p0[1] & g0[0]); p1[1] = p0[1] & p0[0];
            g1[3] = g0[3] | (p0[3] & g0[2]); p1[3] = p0[3] & p0[2];
            g1[5] = g0[5] | (p0[5] & g0[4]); p1[5] = p0[5] & p0[4];
            g1[7] = g0[7] | (p0[7] & g0[6]); p1[7] = p0[7] & p0[6];

            // Level 2: groups of 4
            g2 = g1; p2 = p1;
            g2[2] = g1[2] | (p1[2] & g1[1]); p2[2] = p1[2] & p1[1];
            g2[3] = g1[3] | (p1[3] & g1[1]); p2[3] = p1[3] & p1[1];
            g2[6] = g1[6] | (p1[6] & g1[5]); p2[6] = p1[6] & p1[5];
            g2[7] = g1[7] | (p1[7] & g1[5]); p2[7] = p1[7] & p1[5];

            // Level 3: combine upper 4 with group 3
            g3 = g2; p3 = p2;
            g3[4] = g2[4] | (p2[4] & g2[3]); p3[4] = p2[4] & p2[3];
            g3[5] = g2[5] | (p2[5] & g2[3]); p3[5] = p2[5] & p2[3];
            g3[6] = g2[6] | (p2[6] & g2[3]); p3[6] = p2[6] & p2[3];
            g3[7] = g2[7] | (p2[7] & g2[3]); p3[7] = p2[7] & p2[3];

            // Strict comparison: x > {1'b0, B} <=> x[8] | cout(x[7:0] + ~B + 0)
            gt      = x[8] | g3[7];
            // Difference: (x[7:0] + ~B + 1)[7:0]
            c_sub   = {g3[6:0] | p3[6:0], 1'b1};
            diff    = p_xor ^ c_sub;
            rem_out = gt ? diff : x[7:0];
            div_stage_sklansky = {gt, rem_out};
        end
    endfunction

    logic [7:0] nb;
    logic       b_nonzero;
    logic [8:0] st8, st7, st6, st5, st4, st3, st2, st1, st0;

    assign nb        = ~B;
    assign b_nonzero = |B;

    assign st8 = div_stage_sklansky({1'b0, A[15:8]}, nb);
    assign st7 = div_stage_sklansky({st8[7:0], A[7]}, nb);
    assign st6 = div_stage_sklansky({st7[7:0], A[6]}, nb);
    assign st5 = div_stage_sklansky({st6[7:0], A[5]}, nb);
    assign st4 = div_stage_sklansky({st5[7:0], A[4]}, nb);
    assign st3 = div_stage_sklansky({st4[7:0], A[3]}, nb);
    assign st2 = div_stage_sklansky({st3[7:0], A[2]}, nb);
    assign st1 = div_stage_sklansky({st2[7:0], A[1]}, nb);
    assign st0 = div_stage_sklansky({st1[7:0], A[0]}, nb);

    assign result = b_nonzero
        ? {7'd0, st8[8], st7[8], st6[8], st5[8], st4[8], st3[8], st2[8], st1[8], st0[8]}
        : 16'd0;
    assign odd    = b_nonzero ? {8'd0, st0[7:0]} : 16'd0;

endmodule
