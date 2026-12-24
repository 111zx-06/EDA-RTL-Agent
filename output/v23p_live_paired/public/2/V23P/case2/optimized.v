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

    // ------------------------------------------------------------------
    // Late narrow control decode (flat, shallow).
    // ------------------------------------------------------------------
    wire sticky_any = |round_sticky_bits_i;
    wire is_rne = (rnd_mode_i == FRM_RNE);
    wire is_rtz = (rnd_mode_i == FRM_RTZ);
    wire is_rdn = (rnd_mode_i == FRM_RDN);
    wire is_rup = (rnd_mode_i == FRM_RUP);
    wire is_rmm = (rnd_mode_i == FRM_RMM);
    wire is_valid_mode = is_rne | is_rtz | is_rdn | is_rup | is_rmm;

    // RNE: round up on 2'b10 with lsb, or on 2'b11.
    wire rne_up = (round_sticky_bits_i == 2'b11) |
                  ((round_sticky_bits_i == 2'b10) & abs_value_i[0]);

    wire round_up_known = (is_rne & rne_up) |
                          (is_rdn & sticky_any & sign_i) |
                          (is_rup & sticky_any & ~sign_i) |
                          (is_rmm & round_sticky_bits_i[1]);

    // ------------------------------------------------------------------
    // Carry-free incrementer: +1 flips the trailing run of ones and the
    // first zero above it.  The carry into bit i is the AND of all lower
    // bits, computed with a prefix-OR on the inverted vector (no ripple).
    // ------------------------------------------------------------------
    wire [DAT_WIDTH-1:0] inv = ~abs_value_i;
    // prefix_or[i] = |inv[i-1:0]  (i.e. some lower bit is zero)
    wire [DAT_WIDTH-1:0] prefix_or;
    assign prefix_or[0] = 1'b0;
    genvar gi;
    generate
        for (gi = 1; gi < DAT_WIDTH; gi = gi + 1) begin : g_prefix
            assign prefix_or[gi] = prefix_or[gi-1] | inv[gi-1];
        end
    endgenerate

    // carry_in[i] = &abs_value_i[i-1:0] = ~prefix_or[i]
    wire [DAT_WIDTH-1:0] carry_in = ~prefix_or;
    wire [DAT_WIDTH-1:0] cand1    = abs_value_i ^ carry_in;

    // ------------------------------------------------------------------
    // Final late select between +0 and +1 candidates.
    // Preserve Gold 4-state quirk: an unknown round_up (invalid rnd_mode_i)
    // poisons the entire sum, not just the differing bits.
    // ------------------------------------------------------------------
    wire [DAT_WIDTH-1:0] rounded_known = round_up_known ? cand1 : abs_value_i;
    assign abs_rounded_o = is_valid_mode ? rounded_known : {DAT_WIDTH{1'bx}};

    // ------------------------------------------------------------------
    // Zero / sign outputs (unchanged semantics).
    // ------------------------------------------------------------------
    assign exact_zero_o = (abs_value_i == {DAT_WIDTH{1'b0}}) &&
                          (round_sticky_bits_i == 2'b00);

    assign sign_o = (exact_zero_o && effective_subtraction_i) ? is_rdn
                                                              : sign_i;

endmodule
