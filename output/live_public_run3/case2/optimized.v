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

    localparam integer OPT_BLK = 12;  // carry-select chunk width

    reg round_up;
    wire is_invalid;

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
            default:  round_up = 1'b0;  // placeholder; is_invalid overrides
        endcase
    end

    assign is_invalid = (rnd_mode_i != FRM_RNE) &&
                        (rnd_mode_i != FRM_RTZ) &&
                        (rnd_mode_i != FRM_RDN) &&
                        (rnd_mode_i != FRM_RUP) &&
                        (rnd_mode_i != FRM_RMM);

    // Carry-select precompute: split into OPT_BLK-bit chunks
    localparam integer NCHUNK = (DAT_WIDTH + OPT_BLK - 1) / OPT_BLK;

    wire [DAT_WIDTH-1:0] sum_p0 [0:NCHUNK-1]; // +0 (just abs_value_i)
    wire [DAT_WIDTH-1:0] sum_p1 [0:NCHUNK-1]; // +1
    wire [NCHUNK-1:0]    chunk_carry_in;
    wire [NCHUNK-1:0]    chunk_prop;
    wire [NCHUNK-1:0]    chunk_gen;
    wire [NCHUNK-1:0]    chunk_cout;

    genvar ci;
    generate
        for (ci = 0; ci < NCHUNK; ci = ci + 1) begin : gen_chunk
            localparam integer LO = ci * OPT_BLK;
            localparam integer HI = (ci == NCHUNK-1) ? (DAT_WIDTH-1) : (LO + OPT_BLK - 1);
            localparam integer W  = HI - LO + 1;

            wire [W-1:0] a_chunk = abs_value_i[HI:LO];
            wire [W-1:0] p1_chunk;
            wire         cout_chunk;

            // +1 within chunk
            assign p1_chunk = a_chunk + 1'b1;
            assign cout_chunk = &a_chunk;  // carry out if all ones

            assign sum_p0[ci][HI:LO] = a_chunk;
            assign sum_p1[ci][HI:LO] = p1_chunk;

            assign chunk_prop[ci] = &a_chunk;
            assign chunk_gen[ci]  = 1'b0;  // no internal carry generation for +1
            assign chunk_cout[ci] = cout_chunk;
        end
    endgenerate

    // Prefix propagate for carry-in to each chunk
    assign chunk_carry_in[0] = round_up;
    generate
        for (ci = 1; ci < NCHUNK; ci = ci + 1) begin : gen_carry
            assign chunk_carry_in[ci] = chunk_carry_in[ci-1] & chunk_prop[ci-1];
        end
    endgenerate

    // Final mux selection
    wire [DAT_WIDTH-1:0] abs_rounded_pre;
    generate
        for (ci = 0; ci < NCHUNK; ci = ci + 1) begin : gen_mux
            localparam integer LO = ci * OPT_BLK;
            localparam integer HI = (ci == NCHUNK-1) ? (DAT_WIDTH-1) : (LO + OPT_BLK - 1);
            assign abs_rounded_pre[HI:LO] = chunk_carry_in[ci] ? sum_p1[ci][HI:LO] : sum_p0[ci][HI:LO];
        end
    endgenerate

    assign abs_rounded_o = is_invalid ? {DAT_WIDTH{1'bx}} : abs_rounded_pre;

    assign exact_zero_o = (abs_value_i == 0) && (round_sticky_bits_i == 0);

    assign sign_o = (exact_zero_o && effective_subtraction_i) ? (rnd_mode_i == FRM_RDN)
                                                              : sign_i;

endmodule
