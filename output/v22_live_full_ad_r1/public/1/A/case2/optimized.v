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

    localparam FRM_RNE = 3'b000;
    localparam FRM_RTZ = 3'b001;
    localparam FRM_RDN = 3'b010;
    localparam FRM_RUP = 3'b011;
    localparam FRM_RMM = 3'b100;

    // Split width for carry-select increment (tunable, default 12)
    localparam integer OPT_BLK = 6;

    // Shared sticky reduction
    wire sticky_any = |round_sticky_bits_i;

    // Explicit 2-state invalid-mode flag (undefined modes -> all-X result)
    wire is_invalid = (rnd_mode_i != FRM_RNE) && (rnd_mode_i != FRM_RTZ) &&
                      (rnd_mode_i != FRM_RDN) && (rnd_mode_i != FRM_RUP) &&
                      (rnd_mode_i != FRM_RMM);

    // Compact mode decode
    reg round_up;
    always @(*) begin
        case (rnd_mode_i)
            FRM_RNE: round_up = round_sticky_bits_i[1] &
                                (round_sticky_bits_i[0] | abs_value_i[0]);
            FRM_RTZ: round_up = 1'b0;
            FRM_RDN: round_up = sticky_any & sign_i;
            FRM_RUP: round_up = sticky_any & ~sign_i;
            FRM_RMM: round_up = round_sticky_bits_i[1];
            default: round_up = 1'b0;
        endcase
    end

    // Carry-select increment: precompute +0/+1 for low and high chunks
    // Low chunk: bits [OPT_BLK-1:0]
    wire [OPT_BLK-1:0] low_val  = abs_value_i[OPT_BLK-1:0];
    wire [OPT_BLK-1:0] low_inc  = low_val + {{(OPT_BLK-1){1'b0}}, 1'b1};
    wire               low_cout = &low_val; // carry out of low chunk when +1

    // High chunk: bits [DAT_WIDTH-1:OPT_BLK]
    localparam integer HI_W = DAT_WIDTH - OPT_BLK;
    wire [HI_W-1:0] hi_val = abs_value_i[DAT_WIDTH-1:OPT_BLK];
    wire [HI_W-1:0] hi_inc = hi_val + {{(HI_W-1){1'b0}}, 1'b1};

    // Select based on late round_up and low-chunk carry
    wire [OPT_BLK-1:0] low_sel = round_up ? low_inc : low_val;
    wire               hi_carry = round_up & low_cout;
    wire [HI_W-1:0]    hi_sel  = hi_carry ? hi_inc : hi_val;

    wire [DAT_WIDTH-1:0] fast_result = {hi_sel, low_sel};

    assign abs_rounded_o = is_invalid ? {DAT_WIDTH{1'bx}} : fast_result;

    assign exact_zero_o = (abs_value_i == {DAT_WIDTH{1'b0}}) && (round_sticky_bits_i == 2'b00);

    assign sign_o = (exact_zero_o && effective_subtraction_i) ? (rnd_mode_i == FRM_RDN)
                                                              : sign_i;

endmodule
