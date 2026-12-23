module div_16bit (
    input  logic [15:0] A,
    input  logic [7:0]  B,
    output logic [15:0] result,
    output logic [15:0] odd
);
    // Exact 9-stage strict-'>' Compare-Subtract Fusion using 8-bit Brent-Kung prefix tree
    // (11 prefix nodes, minimal area). Preserves B == 0 -> (0, 0).
    function automatic logic [8:0] div_stage_bk(
        input logic [8:0] x,
        input logic [7:0] nb
    );
        logic [7:0] p_xor, g0, p0;
        logic [7:0] g, p;
        logic [7:0] c_sub, diff, rem_out;
        logic       gt;
        begin
            p_xor = x[7:0] ^ nb;
            p0    = x[7:0] | nb;
            g0    = x[7:0] & nb;

            g = g0; p = p0;
            // Up-sweep: pairs (1,0), (3,2), (5,4), (7,6)
            g[1] = g[1] | (p[1] & g[0]); p[1] = p[1] & p[0];
            g[3] = g[3] | (p[3] & g[2]); p[3] = p[3] & p[2];
            g[5] = g[5] | (p[5] & g[4]); p[5] = p[5] & p[4];
            g[7] = g[7] | (p[7] & g[6]); p[7] = p[7] & p[6];
            // Level 2: (3,1), (7,5)
            g[3] = g[3] | (p[3] & g[1]); p[3] = p[3] & p[1];
            g[7] = g[7] | (p[7] & g[5]); p[7] = p[7] & p[5];
            // Level 3: (7,3)
            g[7] = g[7] | (p[7] & g[3]); p[7] = p[7] & p[3];
            // Down-sweep: (5,3)
            g[5] = g[5] | (p[5] & g[3]); p[5] = p[5] & p[3];
            // Down-sweep: (2,1), (4,3), (6,5)
            g[2] = g[2] | (p[2] & g[1]); p[2] = p[2] & p[1];
            g[4] = g[4] | (p[4] & g[3]); p[4] = p[4] & p[3];
            g[6] = g[6] | (p[6] & g[5]); p[6] = p[6] & p[5];

            gt      = x[8] | g[7];
            c_sub   = {g[6:0] | p[6:0], 1'b1};
            diff    = p_xor ^ c_sub;
            rem_out = gt ? diff : x[7:0];
            div_stage_bk = {gt, rem_out};
        end
    endfunction

    logic [7:0] nb;
    logic       b_nonzero;
    logic [8:0] st8, st7, st6, st5, st4, st3, st2, st1, st0;

    assign nb        = ~B;
    assign b_nonzero = |B;

    assign st8 = div_stage_bk({1'b0, A[15:8]}, nb);
    assign st7 = div_stage_bk({st8[7:0], A[7]}, nb);
    assign st6 = div_stage_bk({st7[7:0], A[6]}, nb);
    assign st5 = div_stage_bk({st6[7:0], A[5]}, nb);
    assign st4 = div_stage_bk({st5[7:0], A[4]}, nb);
    assign st3 = div_stage_bk({st4[7:0], A[3]}, nb);
    assign st2 = div_stage_bk({st3[7:0], A[2]}, nb);
    assign st1 = div_stage_bk({st2[7:0], A[1]}, nb);
    assign st0 = div_stage_bk({st1[7:0], A[0]}, nb);

    assign result = b_nonzero
        ? {7'd0, st8[8], st7[8], st6[8], st5[8], st4[8], st3[8], st2[8], st1[8], st0[8]}
        : 16'd0;
    assign odd    = b_nonzero ? {8'd0, st0[7:0]} : 16'd0;

endmodule
