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

    // Split point for carry-select increment (tunable, must be < DAT_WIDTH)
    localparam integer OPT_SPLIT = (DAT_WIDTH > 8) ? (DAT_WIDTH / 2) : 1;

    reg round_up;

    always @(*) begin
        case (rnd_mode_i)
            FRM_RNE:
                case (round_sticky_bits_i)
                    2'b00,
                    2'b01: round_up = 1'b0;
                    2'b10: round_up = abs_value_i[0];
                    2'b11: round_up = 1'b1;
                endcase
            FRM_RTZ: round_up = 1'b0;
            FRM_RDN: round_up = (| round_sticky_bits_i) & sign_i;
            FRM_RUP: round_up = (| round_sticky_bits_i) & ~sign_i;
            FRM_RMM: round_up = round_sticky_bits_i[1];
            default:  round_up = 1'bx;
        endcase
    end

    // Carry-select increment: precompute low-half +1 and high-half +0/+1 in parallel,
    // then select with the late round_up control at the top.
    wire [OPT_SPLIT-1:0]        low_val  = abs_value_i[OPT_SPLIT-1:0];
    wire [DAT_WIDTH-OPT_SPLIT-1:0] high_val = abs_value_i[DAT_WIDTH-1:OPT_SPLIT];

    wire [OPT_SPLIT-1:0]        low_inc  = low_val + {{(OPT_SPLIT-1){1'b0}}, 1'b1};
    wire                        low_carry = &low_val; // carry out of low half when +1

    wire [DAT_WIDTH-OPT_SPLIT-1:0] high_inc = high_val + {{(DAT_WIDTH-OPT_SPLIT-1){1'b0}}, 1'b1};

    wire [OPT_SPLIT-1:0]        low_sel  = round_up ? low_inc : low_val;
    wire [DAT_WIDTH-OPT_SPLIT-1:0] high_sel = (round_up & low_carry) ? high_inc : high_val;

    // Explicit 2-state invalid flag for unsupported rounding modes (Gold yields all-x)
    wire is_invalid = (rnd_mode_i != FRM_RNE) && (rnd_mode_i != FRM_RTZ) &&
                      (rnd_mode_i != FRM_RDN) && (rnd_mode_i != FRM_RUP) &&
                      (rnd_mode_i != FRM_RMM);

    assign abs_rounded_o = is_invalid ? {DAT_WIDTH{1'bx}} : {high_sel, low_sel};

    assign exact_zero_o = (abs_value_i == 0) && (round_sticky_bits_i == 0);

    assign sign_o = (exact_zero_o && effective_subtraction_i) ? (rnd_mode_i == FRM_RDN)
                                                              : sign_i;

endmodule
