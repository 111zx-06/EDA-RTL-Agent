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
    // Late-control decode: flat, shallow sum-of-products for round_up.
    // Kept 4-state faithful: illegal rnd_mode_i yields 1'bx.
    // ------------------------------------------------------------------
    wire sticky_any = |round_sticky_bits_i;
    wire rne_up     = (round_sticky_bits_i == 2'b11) |
                      ((round_sticky_bits_i == 2'b10) & abs_value_i[0]);
    wire rdn_up     = sticky_any &  sign_i;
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

    // ------------------------------------------------------------------
    // Data-path precompute: both +0 and +1 results in parallel, so the
    // wide increment carry chain does not wait on the late mode decode.
    // ------------------------------------------------------------------
    wire [DAT_WIDTH-1:0] sum_plus0 = abs_value_i;
    wire [DAT_WIDTH-1:0] sum_plus1 = abs_value_i + {{(DAT_WIDTH-1){1'b0}}, 1'b1};

    // Explicit 2-state invalid flag: illegal rnd_mode_i must poison the
    // whole result (Gold: abs_value_i + 1'bx == all-x), not just the
    // bits where the +0/+1 candidates differ.
    wire is_invalid = (rnd_mode_i != FRM_RNE) && (rnd_mode_i != FRM_RTZ) &&
                      (rnd_mode_i != FRM_RDN) && (rnd_mode_i != FRM_RUP) &&
                      (rnd_mode_i != FRM_RMM);

    // Final late select (single mux layer).
    assign abs_rounded_o = is_invalid ? {DAT_WIDTH{1'bx}}
                                      : (round_up ? sum_plus1 : sum_plus0);

    assign exact_zero_o = (abs_value_i == {DAT_WIDTH{1'b0}}) &&
                          (round_sticky_bits_i == 2'b00);

    assign sign_o = (exact_zero_o && effective_subtraction_i) ? (rnd_mode_i == FRM_RDN)
                                                              : sign_i;

endmodule
