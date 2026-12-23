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
    // Sklansky (p0 = R | N) + ripple-OR cond_neg8 + no rst on sign regs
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

    // 8-bit Sklansky (p0 = R | N)
    wire [7:0] x0 = REMAINER ^ neg_div_lo;
    wire [7:0] g0 = REMAINER & neg_div_lo;
    wire [7:0] p0 = REMAINER | neg_div_lo;
    wire [7:0] g1, p1, g2, p2, g3;

    assign g1[0] = g0[0]; assign p1[0] = p0[0];
    assign g1[1] = g0[1] | (p0[1] & g0[0]); assign p1[1] = p0[1] & p0[0];
    assign g1[2] = g0[2]; assign p1[2] = p0[2];
    assign g1[3] = g0[3] | (p0[3] & g0[2]); assign p1[3] = p0[3] & p0[2];
    assign g1[4] = g0[4]; assign p1[4] = p0[4];
    assign g1[5] = g0[5] | (p0[5] & g0[4]); assign p1[5] = p0[5] & p0[4];
    assign g1[6] = g0[6]; assign p1[6] = p0[6];
    assign g1[7] = g0[7] | (p0[7] & g0[6]); assign p1[7] = p0[7] & p0[6];

    assign g2[1:0] = g1[1:0]; assign p2[1:0] = p1[1:0];
    assign g2[2]   = g1[2] | (p1[2] & g1[1]); assign p2[2] = p1[2] & p1[1];
    assign g2[3]   = g1[3] | (p1[3] & g1[1]); assign p2[3] = p1[3] & p1[1];
    assign g2[5:4] = g1[5:4]; assign p2[5:4] = p1[5:4];
    assign g2[6]   = g1[6] | (p1[6] & g1[5]); assign p2[6] = p1[6] & p1[5];
    assign g2[7]   = g1[7] | (p1[7] & g1[5]); assign p2[7] = p1[7] & p1[5];

    assign g3[3:0] = g2[3:0];
    assign g3[4]   = g2[4] | (p2[4] & g2[3]);
    assign g3[5]   = g2[5] | (p2[5] & g2[3]);
    assign g3[6]   = g2[6] | (p2[6] & g2[3]);
    assign g3[7]   = g2[7] | (p2[7] & g2[3]);

    wire       CO      = g3[7];
    wire [7:0] sum8    = x0 ^ {g3[6:0], 1'b0};
    wire [7:0] mux_rem = CO ? sum8 : REMAINER;

    always @(posedge clk) begin
        if (rst) begin
            SR    <= 16'd0;
            state <= 4'b0000;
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
