`timescale 1ns/1ps
module verified_radix2_div(
    input wire clk,
    input wire rst,
    input wire [7:0] dividend,
    input wire [7:0] divisor,
    input wire sign,

    input wire opn_valid,
    output reg res_valid,
    input wire res_ready,
    output wire [15:0] result
);

    // Balanced 3-level prefix-OR conditional 2's-complement negator (eliminates MUX2 + bit-0 gate)
    function automatic [7:0] cond_neg8(input [7:0] x, input en);
        reg p10, p32, p54, p20, p30, p40, p50, p60;
        reg [6:0] mask;
        begin
            p10 = x[1] | x[0];
            p32 = x[3] | x[2];
            p54 = x[5] | x[4];
            p20 = x[2] | p10;
            p30 = p32  | p10;
            p40 = x[4] | p30;
            p50 = p54  | p30;
            p60 = x[6] | p50;
            mask = {p60, p50, p40, p30, p20, p10, x[0]} & {7{en}};
            cond_neg8 = {x[7:1] ^ mask, x[0]};
        end
    endfunction

    reg        rem_sign_r;
    reg        quo_sign_r;
    reg [15:0] SR;
    reg [7:0]  neg_div_lo;
    reg [3:0]  state;

    // Merged 4-bit FSM (30 FFs total vs 33 in Gold; merges start_cnt, cnt, res_valid):
    // 4'b0000 = IDLE, 4'b0001 = DONE (res_valid=1), 4'b1000..4'b1111 = RUN cycles 1..8
    wire       running  = state[3];
    wire       last_cyc = &state;
    wire       load_en  = (~state[3]) & (~state[0]) & opn_valid;
    wire       done_st  = (~state[3]) & state[0];
    always @(*) res_valid = done_st;

    wire [7:0] REMAINER = SR[15:8];
    wire [7:0] QUOTIENT = SR[7:0];

    wire [7:0] divident_abs = cond_neg8(dividend, sign & dividend[7]);
    wire [7:0] neg_div_next = cond_neg8(divisor, ~(sign & divisor[7]));
    wire [7:0] remainer     = cond_neg8(REMAINER, sign & rem_sign_r);
    wire [7:0] quotient     = cond_neg8(QUOTIENT, sign & quo_sign_r);
    assign result = {remainer, quotient};

    // 8-bit Kogge-Stone parallel-prefix adder (prunes redundant NEG_DIVISOR[8]; preserves divisor==0)
    wire [7:0] x0 = REMAINER ^ neg_div_lo;
    wire [7:0] g0 = REMAINER & neg_div_lo;
    wire [7:0] p0 = REMAINER | neg_div_lo;
    wire [7:0] g1, p1, g2, p2, g3;
    assign g1[0] = g0[0];
    assign p1[0] = p0[0];

    genvar i;
    generate
        for (i = 1; i < 8; i = i + 1) begin : gen_s1
            assign g1[i] = g0[i] | (p0[i] & g0[i-1]);
            assign p1[i] = p0[i] & p0[i-1];
        end
        for (i = 0; i < 8; i = i + 1) begin : gen_s2
            if (i < 2) begin : gen_p2
                assign g2[i] = g1[i];
                assign p2[i] = p1[i];
            end else begin : gen_c2
                assign g2[i] = g1[i] | (p1[i] & g1[i-2]);
                assign p2[i] = p1[i] & p1[i-2];
            end
        end
        for (i = 0; i < 8; i = i + 1) begin : gen_s3
            if (i < 4) begin : gen_p3
                assign g3[i] = g2[i];
            end else begin : gen_c3
                assign g3[i] = g2[i] | (p2[i] & g2[i-4]);
            end
        end
    endgenerate

    wire       CO      = g3[7];
    wire [7:0] sum8    = x0 ^ {g3[6:0], 1'b0};
    wire [7:0] mux_rem = CO ? sum8 : REMAINER;

    always @(posedge clk) begin
        if (rst) begin
            SR         <= 16'd0;
            rem_sign_r <= 1'b0;
            quo_sign_r <= 1'b0;
            state      <= 4'b0000;
        end else if (load_en) begin
            state      <= 4'b1000;
            rem_sign_r <= dividend[7];
            quo_sign_r <= dividend[7] ^ divisor[7];
            SR         <= {7'd0, divident_abs, 1'b0};
            neg_div_lo <= neg_div_next;
        end else if (running) begin
            if (last_cyc) begin
                state    <= 4'b0001;
                SR[15:8] <= mux_rem;
                SR[0]    <= CO;
            end else begin
                state    <= state + 4'd1;
                SR       <= {mux_rem[6:0], SR[7:1], CO, 1'b0};
            end
        end else if (done_st && res_ready) begin
            state <= 4'b0000;
        end
    end
endmodule
