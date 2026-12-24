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

    // Shared sticky reduction (used by RDN/RUP and exact_zero).
    wire sticky_any = |round_sticky_bits_i;

    // Decode round_up as a compact boolean function of the mode and sticky bits.
    reg round_up;

    always @(*) begin
        case (rnd_mode_i)
            FRM_RNE: round_up = round_sticky_bits_i[1] &
                                (round_sticky_bits_i[0] | abs_value_i[0]);
            FRM_RTZ: round_up = 1'b0;
            FRM_RDN: round_up = sticky_any & sign_i;
            FRM_RUP: round_up = sticky_any & ~sign_i;
            FRM_RMM: round_up = round_sticky_bits_i[1];
            default: round_up = 1'bx;
        endcase
    end

    // ------------------------------------------------------------------
    // Parallel-prefix incrementer: compute abs_value_i + 1 with a
    // balanced carry tree instead of a serial ripple chain.
    // ------------------------------------------------------------------
    // Bit-level generate (g) and propagate (p) for the +1 increment:
    //   g[i] = abs_value_i[i]  (carry generated at bit i)
    //   p[i] = abs_value_i[i]  (carry propagated through bit i)
    // Since the increment carry-in is 1, carry into bit i is AND of all
    // lower bits (i.e. all lower bits are 1).
    wire [DAT_WIDTH-1:0] g = abs_value_i;
    wire [DAT_WIDTH-1:0] p = abs_value_i;

    // Sklansky-style prefix over the bit vector to obtain prefix ANDs.
    // prefix[i] = &abs_value_i[i:0]  (carry out of bit i)
    // We build it in log2 stages using a generate loop over power-of-two
    // strides; this is fully parameterized.
    reg [DAT_WIDTH-1:0] prefix;
    integer stage, idx, stride;
    always @(*) begin
        prefix = p;
        stride = 1;
        for (stage = 0; stage < 8; stage = stage + 1) begin
            if (stride < DAT_WIDTH) begin
                for (idx = 0; idx < DAT_WIDTH; idx = idx + 1) begin
                    if ((idx & stride) != 0) begin
                        // Combine with the block ending at (idx & ~(stride-1)) - 1
                        prefix[idx] = prefix[idx] &
                                      prefix[(idx & ~(stride - 1)) - 1];
                    end
                end
            end
            stride = stride << 1;
        end
    end

    // Carry into bit i is prefix[i-1] (with carry-in 1 at bit 0).
    wire [DAT_WIDTH-1:0] carry_in;
    assign carry_in[0] = 1'b1;
    genvar gi;
    generate
        for (gi = 1; gi < DAT_WIDTH; gi = gi + 1) begin : gen_carry
            assign carry_in[gi] = prefix[gi-1];
        end
    endgenerate

    // Sum bit i = abs_value_i[i] ^ carry_in[i].
    wire [DAT_WIDTH-1:0] abs_inc = abs_value_i ^ carry_in;

    // Invalid rounding mode must produce an all-x result, matching the Gold
    // adder's x-propagation behavior.
    wire is_invalid = (rnd_mode_i != FRM_RNE) && (rnd_mode_i != FRM_RTZ) &&
                      (rnd_mode_i != FRM_RDN) && (rnd_mode_i != FRM_RUP) &&
                      (rnd_mode_i != FRM_RMM);

    assign abs_rounded_o = is_invalid ? {DAT_WIDTH{1'bx}}
                                      : (round_up ? abs_inc : abs_value_i);

    assign exact_zero_o = (abs_value_i == {DAT_WIDTH{1'b0}}) && ~sticky_any;

    assign sign_o = (exact_zero_o && effective_subtraction_i) ? (rnd_mode_i == FRM_RDN)
                                                              : sign_i;

endmodule
