module div_16bit (
    input  logic [15:0] A,
    input  logic [7:0]  B,
    output logic [15:0] result,
    output logic [15:0] odd
);
    // Exact 9-stage strict-'>' Compare-Subtract Fusion using 8-bit Kogge-Stone prefix tree
    // (17 prefix nodes, 3 levels, minimal fanout per stage). Preserves B == 0 -> (0, 0).
    function automatic logic [8:0] div_stage_ks(
        input logic [8:0] x,
        input logic [7:0] nb
    );
        logic [7:0] p_xor, g0, p0;
        logic [7:0] g1, p1, g2, p2, g3, p3;
        logic [7:0] c_sub, diff, rem_out;
        logic       gt;
        integer     i;
        begin
            p_xor = x[7:0] ^ nb;
            p0    = x[7:0] | nb;
            g0    = x[7:0] & nb;

            g1 = g0; p1 = p0;
            for (i = 1; i < 8; i = i + 1) begin
                g1[i] = g0[i] | (p0[i] & g0[i - 1]);
                p1[i] = p0[i] & p0[i - 1];
            end

            g2 = g1; p2 = p1;
            for (i = 2; i < 8; i = i + 1) begin
                g2[i] = g1[i] | (p1[i] & g1[i - 2]);
                p2[i] = p1[i] & p1[i - 2];
            end

            g3 = g2; p3 = p2;
            for (i = 4; i < 8; i = i + 1) begin
                g3[i] = g2[i] | (p2[i] & g2[i - 4]);
                p3[i] = p2[i] & p2[i - 4];
            end

            gt      = x[8] | g3[7];
            c_sub   = {g3[6:0] | p3[6:0], 1'b1};
            diff    = p_xor ^ c_sub;
            rem_out = gt ? diff : x[7:0];
            div_stage_ks = {gt, rem_out};
        end
    endfunction

    logic [7:0] nb;
    logic       b_nonzero;
    logic [8:0] st8, st7, st6, st5, st4, st3, st2, st1, st0;

    assign nb        = ~B;
    assign b_nonzero = |B;

    assign st8 = div_stage_ks({1'b0, A[15:8]}, nb);
    assign st7 = div_stage_ks({st8[7:0], A[7]}, nb);
    assign st6 = div_stage_ks({st7[7:0], A[6]}, nb);
    assign st5 = div_stage_ks({st6[7:0], A[5]}, nb);
    assign st4 = div_stage_ks({st5[7:0], A[4]}, nb);
    assign st3 = div_stage_ks({st4[7:0], A[3]}, nb);
    assign st2 = div_stage_ks({st3[7:0], A[2]}, nb);
    assign st1 = div_stage_ks({st2[7:0], A[1]}, nb);
    assign st0 = div_stage_ks({st1[7:0], A[0]}, nb);

    assign result = b_nonzero
        ? {7'd0, st8[8], st7[8], st6[8], st5[8], st4[8], st3[8], st2[8], st1[8], st0[8]}
        : 16'd0;
    assign odd    = b_nonzero ? {8'd0, st0[7:0]} : 16'd0;

endmodule
