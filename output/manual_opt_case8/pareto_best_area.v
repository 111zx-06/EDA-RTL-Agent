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

    // Compact prefix-OR conditional 2's-complement negator (Best-Area Pareto anchor)
    function automatic [7:0] cond_neg8(input [7:0] x, input en);
        reg [6:0] por;
        begin
            por[0] = x[0];
            por[1] = por[0] | x[1];
            por[2] = por[1] | x[2];
            por[3] = por[2] | x[3];
            por[4] = por[3] | x[4];
            por[5] = por[4] | x[5];
            por[6] = por[5] | x[6];
            cond_neg8 = {x[7:1] ^ (por & {7{en}}), x[0]};
        end
    endfunction

    reg        rem_sign_r;
    reg        quo_sign_r;
    reg [15:0] SR;
    reg [7:0]  neg_div_lo;
    reg [3:0]  state;

    // Merged 4-bit FSM (30 FFs total vs 33 in Gold)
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

    // 8-bit adder (prunes redundant NEG_DIVISOR[8]; preserves divisor==0)
    wire       CO;
    wire [7:0] sum8;
    assign {CO, sum8} = REMAINER + neg_div_lo;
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
