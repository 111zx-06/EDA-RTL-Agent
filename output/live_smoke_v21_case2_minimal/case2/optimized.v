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

    // Precompute the incremented value in parallel with the late control decode.
    wire [DAT_WIDTH-1:0] abs_value_plus1 = abs_value_i + {{(DAT_WIDTH-1){1'b0}}, 1'b1};

    // Flat, balanced round_up decode (preserves default 1'bx quirk).
    wire sticky_any = |round_sticky_bits_i;
    wire rne_up     = round_sticky_bits_i[1] & (round_sticky_bits_i[0] | abs_value_i[0]);
    wire rdn_up     = sticky_any & sign_i;
    wire rup_up     = sticky_any & ~sign_i;
    wire rmm_up     = round_sticky_bits_i[1];

    reg round_up;
    always @(*) begin
        case (rnd_mode_i)
            FRM_RNE: round_up = rne_up;
            FRM_RTZ: round_up = 1'b0;
            FRM_RDN: round_up = rdn_up;
            FRM_RUP: round_up = rup_up;
            FRM_RMM: round_up = rmm_up;
            default: round_up = 1'bx;
        endcase
    end

    // Late 1-bit control selects between precomputed data-path results.
    // Preserve 4-state propagation: an unknown round_up must yield all-x.
    wire round_up_unknown = (rnd_mode_i != FRM_RNE) && (rnd_mode_i != FRM_RTZ) &&
                            (rnd_mode_i != FRM_RDN) && (rnd_mode_i != FRM_RUP) &&
                            (rnd_mode_i != FRM_RMM);
    assign abs_rounded_o = round_up_unknown ? {DAT_WIDTH{1'bx}}
                                            : (round_up ? abs_value_plus1 : abs_value_i);

    assign exact_zero_o = (abs_value_i == {DAT_WIDTH{1'b0}}) && (round_sticky_bits_i == 2'b00);

    assign sign_o = (exact_zero_o && effective_subtraction_i) ? (rnd_mode_i == FRM_RDN)
                                                              : sign_i;

endmodule
