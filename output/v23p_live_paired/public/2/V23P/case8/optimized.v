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

    reg [7:0] dividend_save, divisor_save;
    reg [15:0] SR;
    reg [8:0] NEG_DIVISOR;
    wire [7:0] REMAINER, QUOTIENT;
    assign REMAINER = SR[15:8];
    assign QUOTIENT = SR[7:0];

    // ---- shared 8-bit negate (two's complement) helper ----
    function [7:0] neg8;
        input [7:0] v;
        begin
            neg8 = ~v + 8'd1;
        end
    endfunction

    wire [7:0] divident_abs;
    assign divident_abs = (sign & dividend[7]) ? neg8(dividend) : dividend;

    // ---- shared sign-magnitude output fixup ----
    wire rem_neg, quo_neg;
    assign rem_neg = sign & dividend_save[7];
    assign quo_neg = sign & (dividend_save[7] ^ divisor_save[7]);

    wire [7:0] remainer, quotient;
    assign remainer = rem_neg ? neg8(REMAINER) : REMAINER;
    assign quotient = quo_neg ? neg8(QUOTIENT) : QUOTIENT;
    assign result = {remainer, quotient};

    // ---- 9-bit carry-select subtractor: {1'b0,REMAINER} + NEG_DIVISOR ----
    wire [8:0] a9, b9;
    assign a9 = {1'b0, REMAINER};
    assign b9 = NEG_DIVISOR;

    // Split into 3-bit blocks with carry-select to shorten critical path.
    // Block 0: bits [2:0], Block 1: bits [5:3], Block 2: bits [8:6]
    wire [2:0] p0, g0;
    assign p0 = a9[2:0] ^ b9[2:0];
    assign g0 = a9[2:0] & b9[2:0];

    // Block 0 carry-out (ripple within 3 bits)
    wire c0_1, c0_2, c0_3;
    assign c0_1 = g0[0];
    assign c0_2 = g0[1] | (p0[1] & c0_1);
    assign c0_3 = g0[2] | (p0[2] & c0_2);

    // Block 1: compute both carry-in=0 and carry-in=1 results
    wire [2:0] p1, g1;
    assign p1 = a9[5:3] ^ b9[5:3];
    assign g1 = a9[5:3] & b9[5:3];

    wire c1_0_1, c1_0_2, c1_0_3;
    assign c1_0_1 = g1[0];
    assign c1_0_2 = g1[1] | (p1[1] & c1_0_1);
    assign c1_0_3 = g1[2] | (p1[2] & c1_0_2);

    wire c1_1_1, c1_1_2, c1_1_3;
    assign c1_1_1 = g1[0] | p1[0];
    assign c1_1_2 = g1[1] | (p1[1] & c1_1_1);
    assign c1_1_3 = g1[2] | (p1[2] & c1_1_2);

    wire c1_out = c0_3 ? c1_1_3 : c1_0_3;

    // Block 2: compute both carry-in=0 and carry-in=1 results
    wire [2:0] p2, g2;
    assign p2 = a9[8:6] ^ b9[8:6];
    assign g2 = a9[8:6] & b9[8:6];

    wire c2_0_1, c2_0_2, c2_0_3;
    assign c2_0_1 = g2[0];
    assign c2_0_2 = g2[1] | (p2[1] & c2_0_1);
    assign c2_0_3 = g2[2] | (p2[2] & c2_0_2);

    wire c2_1_1, c2_1_2, c2_1_3;
    assign c2_1_1 = g2[0] | p2[0];
    assign c2_1_2 = g2[1] | (p2[1] & c2_1_1);
    assign c2_1_3 = g2[2] | (p2[2] & c2_1_2);

    wire c2_out = c1_out ? c2_1_3 : c2_0_3;

    // Select block results based on carry-in
    wire [2:0] s0, s1, s2;
    assign s0 = p0 ^ {c0_2, c0_1, 1'b0};
    assign s1 = p1 ^ {c0_3 ? c1_1_2 : c1_0_2, c0_3 ? c1_1_1 : c1_0_1, c0_3};
    assign s2 = p2 ^ {c1_out ? c2_1_2 : c2_0_2, c1_out ? c2_1_1 : c2_0_1, c1_out};

    wire [8:0] sub_result;
    assign sub_result = {s2, s1, s0};

    wire CO;
    assign CO = c2_out;

    wire [8:0] mux_result;
    assign mux_result = CO ? sub_result : {1'b0, REMAINER};

    reg [3:0] cnt;
    reg start_cnt;
    always @(posedge clk) begin
        if (rst) begin
            SR <= 0;
            dividend_save <= 0;
            divisor_save <= 0;

            cnt <= 0;
            start_cnt <= 1'b0;
        end
        else if (~start_cnt & opn_valid & ~res_valid) begin
            cnt <= 1;
            start_cnt <= 1'b1;

            dividend_save <= dividend;
            divisor_save <= divisor;

            SR[15:0] <= {7'b0, divident_abs, 1'b0};
            NEG_DIVISOR <= (sign & divisor[7]) ? {1'b1, divisor} : ~{1'b0, divisor} + 1'b1;
        end
        else if (start_cnt) begin
            if (cnt[3]) begin
                cnt <= 0;
                start_cnt <= 1'b0;

                SR[15:8] <= mux_result[7:0];
                SR[0] <= CO;
            end
            else begin
                cnt <= cnt + 1;

                SR[15:0] <= {mux_result[6:0], SR[7:1], CO, 1'b0};
            end
        end
    end

    wire data_go;
    assign data_go = res_valid & res_ready;
    always @(posedge clk) begin
        res_valid <= rst     ? 1'b0 :
                     cnt[3]  ? 1'b1 :
                     data_go ? 1'b0 : res_valid;
    end
endmodule
