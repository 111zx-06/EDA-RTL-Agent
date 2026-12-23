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
    // 2+3+3 Carry-Select (3-bit max carry chain!) + late-CO + balanced cond_neg8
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

    // 2+3+3 Carry-Select 8-bit adder
    wire [2:0] b0   = {1'b0, REMAINER[1:0]} + {1'b0, neg_div_lo[1:0]};
    wire [3:0] b1_0 = {1'b0, REMAINER[4:2]} + {1'b0, neg_div_lo[4:2]};
    wire [3:0] b1_1 = {1'b0, REMAINER[4:2]} + {1'b0, neg_div_lo[4:2]} + 4'd1;
    wire [3:0] b2_0 = {1'b0, REMAINER[7:5]} + {1'b0, neg_div_lo[7:5]};
    wire [3:0] b2_1 = {1'b0, REMAINER[7:5]} + {1'b0, neg_div_lo[7:5]} + 4'd1;

    wire       c1   = b0[2];
    wire       c2   = c1 ? b1_1[3] : b1_0[3];
    wire       CO   = c2 ? b2_1[3] : b2_0[3];
    wire [7:0] sum8 = {c2 ? b2_1[2:0] : b2_0[2:0], c1 ? b1_1[2:0] : b1_0[2:0], b0[1:0]};

    wire [7:0] sr_hi_c0 = rst     ? 8'd0 :
                          load_en ? {7'd0, divident_abs[7]} :
                          running ? (last_cyc ? REMAINER : {REMAINER[6:0], SR[7]}) :
                          REMAINER;
    wire [7:0] sr_hi_c1 = last_cyc ? sum8 : {sum8[6:0], SR[7]};
    wire       use_c1   = (~rst) & running & CO;
    wire [7:0] sr_hi_nxt = use_c1 ? sr_hi_c1 : sr_hi_c0;

    wire [7:0] sr_lo_nxt = rst     ? 8'd0 :
                           load_en ? {divident_abs[6:0], 1'b0} :
                           running ? (last_cyc ? {SR[7:1], CO} : {SR[6:1], CO, 1'b0}) :
                           QUOTIENT;

    always @(posedge clk) begin
        SR <= {sr_hi_nxt, sr_lo_nxt};
        if (rst) begin
            state <= 4'b0000;
        end else if (load_en) begin
            state      <= 4'b1000;
            rem_sign_r <= dividend[7];
            quo_sign_r <= dividend[7] ^ divisor[7];
            neg_div_lo <= neg_div_next;
        end else if (running) begin
            state <= last_cyc ? 4'b0001 : (state + 4'd1);
        end else if (done_st && res_ready) begin
            state <= 4'b0000;
        end
    end
endmodule
