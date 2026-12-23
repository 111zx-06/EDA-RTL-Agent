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

    // Decode round_up in a shallow, balanced form.
    wire sticky_any = |round_sticky_bits_i;
    wire is_rne = (rnd_mode_i == FRM_RNE);
    wire is_rtz = (rnd_mode_i == FRM_RTZ);
    wire is_rdn = (rnd_mode_i == FRM_RDN);
    wire is_rup = (rnd_mode_i == FRM_RUP);
    wire is_rmm = (rnd_mode_i == FRM_RMM);

    wire rne_up = (round_sticky_bits_i == 2'b11) |
                  ((round_sticky_bits_i == 2'b10) & abs_value_i[0]);
    wire rdn_up = sticky_any & sign_i;
    wire rup_up = sticky_any & ~sign_i;
    wire rmm_up = round_sticky_bits_i[1];

    wire round_up = (is_rne & rne_up) |
                    (is_rdn & rdn_up) |
                    (is_rup & rup_up) |
                    (is_rmm & rmm_up) |
                    (~(is_rne | is_rtz | is_rdn | is_rup | is_rmm) & 1'bx);

    // Add the 1-bit round_up directly so an unknown round_up yields all-X,
    // matching the Gold adder semantics.
    assign abs_rounded_o = abs_value_i + {{(DAT_WIDTH-1){1'b0}}, round_up};

    assign exact_zero_o = (abs_value_i == {DAT_WIDTH{1'b0}}) && (round_sticky_bits_i == 2'b00);

    assign sign_o = (exact_zero_o && effective_subtraction_i) ? is_rdn
                                                              : sign_i;

endmodule
