module fixed_point_subtractor #(
    parameter Q = 15,
    parameter N = 32
) (
    input  [N-1:0] a,
    input  [N-1:0] b,
    output [N-1:0] c
);
    localparam integer W = N - 1;
    localparam integer LOGW = (W <= 1) ? 1 : $clog2(W);

    wire         sa        = a[N-1];
    wire         sb        = b[N-1];
    wire [W-1:0] ma        = a[W-1:0];
    wire [W-1:0] mb        = b[W-1:0];
    wire         same_sign = ~(sa ^ sb);

    wire [W-1:0] ab_xor = ma ^ mb;
    wire [W-1:0] p_xor  = ab_xor ^ {W{same_sign}};
    wire [W-1:0] g_init = ma & (~p_xor);
    wire [W-1:0] p_or   = ma | p_xor;

    // Fold cin = same_sign directly into bit 0!
    wire [W-1:0] g0_in;
    wire [W-1:0] p0_in;
    assign g0_in[0] = g_init[0] | (p_or[0] & same_sign);
    assign p0_in[0] = 1'b0;
    generate
        if (W > 1) begin : gen_gp_hi
            assign g0_in[W-1:1] = g_init[W-1:1];
            assign p0_in[W-1:1] = p_or[W-1:1];
        end
    endgenerate

    genvar k, i;
    localparam integer NB = (W + 1) / 2;
    localparam integer LOGB = (NB <= 1) ? 1 : $clog2(NB);
    wire [NB-1:0] bg [0:LOGB];
    wire [NB-1:0] bp [0:LOGB];
    generate
        for (i = 0; i < NB; i = i + 1) begin : gen_grp
            localparam integer LO = 2 * i;
            if (LO + 1 < W) begin : g2
                assign bg[0][i] = g0_in[LO+1] | (p0_in[LO+1] & g0_in[LO]);
                assign bp[0][i] = p0_in[LO+1] & p0_in[LO];
            end else begin : g1
                assign bg[0][i] = g0_in[LO];
                assign bp[0][i] = p0_in[LO];
            end
        end
        for (k = 0; k < LOGB; k = k + 1) begin : gen_bskl
            localparam integer S = 1 << k;
            localparam integer STEP = 2 * S;
            for (i = 0; i < NB; i = i + 1) begin : gen_bskl_i
                if ((i % STEP) >= S) begin : gc
                    localparam integer SRC = (i / STEP) * STEP + S - 1;
                    assign bg[k+1][i] = bg[k][i] | (bp[k][i] & bg[k][SRC]);
                    assign bp[k+1][i] = bp[k][i] & bp[k][SRC];
                end else begin : gp
                    assign bg[k+1][i] = bg[k][i];
                    assign bp[k+1][i] = bp[k][i];
                end
            end
        end
    endgenerate
    wire [W-1:0] c_out;
    generate
        for (i = 0; i < W; i = i + 1) begin : gen_exp
            if (i == 0) begin : ge0
                assign c_out[0] = g0_in[0];
            end else if ((i % 2) == 1) begin : ge_odd
                assign c_out[i] = bg[LOGB][i/2];
            end else begin : ge_ev
                assign c_out[i] = g0_in[i] | (p0_in[i] & bg[LOGB][i/2 - 1]);
            end
        end
    endgenerate

    assign c[0] = ab_xor[0];
    generate
        if (W > 1) begin : gen_sum_hi
            assign c[W-1:1] = p_xor[W-1:1] ^ c_out[W-2:0];
        end
    endgenerate

    wire [W-1:0] cg [0:LOGW];
    wire [W-1:0] cp [0:LOGW];
    assign cg[0] = ma & (~mb);
    assign cp[0] = ma | (~mb);
    generate
        for (k = 0; k < LOGW; k = k + 1) begin : gen_cmp
            localparam integer S = 1 << k;
            localparam integer STEP = 2 * S;
            for (i = 0; i < W; i = i + 1) begin : gen_cmp_bit
                if (((i % STEP) == 0) && ((i + S) < W)) begin : gen_cc
                    assign cg[k+1][i] = cg[k][i + S] | (cp[k][i + S] & cg[k][i]);
                    assign cp[k+1][i] = cp[k][i + S] & cp[k][i];
                end else begin : gen_cp
                    assign cg[k+1][i] = cg[k][i];
                    assign cp[k+1][i] = cp[k][i];
                end
            end
        end
    endgenerate
    wire gt = cg[LOGW][0];

    wire sum_nz;
    generate
        if (W == 1) begin : gen_nz1
            assign sum_nz = p_xor[0];
        end else begin : gen_nzw
            assign sum_nz = |(p_xor ^ {p_or[W-2:0], 1'b0});
        end
    endgenerate

    assign c[N-1] = same_sign ? sa : ((~(sa ^ gt)) & sum_nz);
endmodule
