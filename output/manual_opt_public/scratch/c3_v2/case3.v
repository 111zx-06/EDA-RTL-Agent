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

    wire [W-1:0] b_eff  = same_sign ? (~mb) : mb;
    wire [W-1:0] p_xor  = ma ^ b_eff;
    wire [W-1:0] p_or   = ma | b_eff;
    wire [W-1:0] g_init = ma & b_eff;

    // Kogge-Stone + late-cin + 1-bit tree comparator + shared sum_nz
    wire [W-1:0] g [0:LOGW];
    wire [W-1:0] p [0:LOGW];
    assign g[0] = g_init;
    assign p[0] = p_or;

    genvar k, i;
    generate
        for (k = 0; k < LOGW; k = k + 1) begin : gen_ks
            localparam integer D = 1 << k;
            for (i = 0; i < W; i = i + 1) begin : gen_ks_bit
                if (i >= D) begin : gen_comb
                    assign g[k+1][i] = g[k][i] | (p[k][i] & g[k][i - D]);
                    assign p[k+1][i] = p[k][i] & p[k][i - D];
                end else begin : gen_pass
                    assign g[k+1][i] = g[k][i];
                    assign p[k+1][i] = p[k][i];
                end
            end
        end
    endgenerate

    wire [W-1:0] c_out = g[LOGW] | (p[LOGW] & {W{same_sign}});
    wire [W-1:0] carries;
    generate
        if (W == 1) begin : gen_c1
            assign carries = same_sign;
        end else begin : gen_cw
            assign carries = {c_out[W-2:0], same_sign};
        end
    endgenerate
    assign c[W-1:0] = p_xor ^ carries;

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

    wire sum_nz;
    generate
        if (W == 1) begin : gen_nz1
            assign sum_nz = p_xor[0];
        end else begin : gen_nzw
            assign sum_nz = |(p_xor ^ {p_or[W-2:0], 1'b0});
        end
    endgenerate

    wire gt = cg[LOGW][0];
    assign c[N-1] = same_sign ? sa : ((~(sa ^ gt)) & sum_nz);

endmodule
