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

    // Flat, 2-level decode of the rounding decision (late control).
    wire sticky_any = |round_sticky_bits_i;
    wire is_rne = (rnd_mode_i == FRM_RNE);
    wire is_rtz = (rnd_mode_i == FRM_RTZ);
    wire is_rdn = (rnd_mode_i == FRM_RDN);
    wire is_rup = (rnd_mode_i == FRM_RUP);
    wire is_rmm = (rnd_mode_i == FRM_RMM);
    wire is_valid_mode = is_rne | is_rtz | is_rdn | is_rup | is_rmm;

    wire rne_up = (round_sticky_bits_i == 2'b11) |
                  ((round_sticky_bits_i == 2'b10) & abs_value_i[0]);

    wire round_up = (is_rne & rne_up) |
                    (is_rdn & sticky_any &  sign_i) |
                    (is_rup & sticky_any & ~sign_i) |
                    (is_rmm & round_sticky_bits_i[1]);

    // Precompute both candidate results in parallel so the late control
    // only drives a final 2:1 select instead of the carry chain.
    wire [DAT_WIDTH-1:0] inc_result = abs_value_i + {{(DAT_WIDTH-1){1'b0}}, 1'b1};

    wire [DAT_WIDTH-1:0] selected = round_up ? inc_result : abs_value_i;

    // Preserve original 4-state quirk: invalid mode yields 'x on the result.
    assign abs_rounded_o = is_valid_mode ? selected : {DAT_WIDTH{1'bx}};

    assign exact_zero_o = (abs_value_i == {DAT_WIDTH{1'b0}}) && (round_sticky_bits_i == 2'b00);

    assign sign_o = (exact_zero_o && effective_subtraction_i) ? is_rdn : sign_i;

endmodule
