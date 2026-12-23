module fp_rounding #(
    parameter DAT_WIDTH = 24
) (
    input wire [DAT_WIDTH-1:0]  abs_value_i,
    input wire                  sign_i,
    input wire [1:0]            round_sticky_bits_i,
    input wire [2:0]            rnd_mode_i,
    input wire                  effective_subtraction_i,
    output wire [DAT_WIDTH-1:0] abs_rounded_o,
    output wire                 sign_o,
    output wire                 exact_zero_o
);
    localparam [2:0] FRM_RDN = 3'b010;
    localparam integer BLK = 12;
    localparam integer NUM_BLK = (DAT_WIDTH + BLK - 1) / BLK;

    wire any_sticky   = |round_sticky_bits_i;
    wire mode_invalid = rnd_mode_i[2] & (rnd_mode_i[1] | rnd_mode_i[0]);
    wire round_up_dir  = any_sticky & (sign_i ^ rnd_mode_i[0]);
    wire ru_lo_base    = (~rnd_mode_i[0]) & round_sticky_bits_i[1];
    wire round_up_lsb1 = rnd_mode_i[1] ? round_up_dir : ru_lo_base;
    wire round_up_bit0 = rnd_mode_i[1] ? round_up_dir : (ru_lo_base & (abs_value_i[0] | rnd_mode_i[2] | round_sticky_bits_i[0]));
    wire inc0 = abs_value_i[0] ^ round_up_bit0;
    wire [NUM_BLK-1:0]   blk_all1;
    wire [NUM_BLK-1:0]   blk_pre;
    wire [DAT_WIDTH-1:0] abs_plus1;

    genvar g;
    generate
        for (g = 0; g < NUM_BLK; g = g + 1) begin : gen_blk
            localparam integer LO = g * BLK;
            localparam integer HI = ((g + 1) * BLK > DAT_WIDTH) ? (DAT_WIDTH - 1) : ((g + 1) * BLK - 1);
            assign blk_all1[g] = &abs_value_i[HI:LO];
            if (g == 0) begin : gen_p0
                assign blk_pre[g] = 1'b1;
            end else begin : gen_pg
                assign blk_pre[g] = &blk_all1[g-1:0];
            end
            assign abs_plus1[HI:LO] = abs_value_i[HI:LO] + blk_pre[g];
        end
    endgenerate

    wire [DAT_WIDTH-1:0] inc_result;
    assign inc_result[0] = inc0;
    generate
        if (DAT_WIDTH > 1) begin : gen_hi
            assign inc_result[DAT_WIDTH-1:1] = round_up_lsb1 ? abs_plus1[DAT_WIDTH-1:1] : abs_value_i[DAT_WIDTH-1:1];
        end
    endgenerate

    assign abs_rounded_o = mode_invalid ? {DAT_WIDTH{1'bx}} : inc_result;
    assign exact_zero_o  = (~(|abs_value_i)) & (~any_sticky);
    assign sign_o        = (exact_zero_o & effective_subtraction_i) ? (rnd_mode_i == FRM_RDN) : sign_i;
endmodule
