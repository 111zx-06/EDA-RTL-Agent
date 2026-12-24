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

    // ---- Input absolute value (first beat only) ----
    wire [7:0] divident_abs;
    assign divident_abs = (sign & dividend[7]) ? (~dividend + 8'd1) : dividend;

    // ---- Output conditional negation: precompute both, select late ----
    wire [7:0] rem_neg  = ~REMAINER + 8'd1;
    wire [7:0] quo_neg  = ~QUOTIENT + 8'd1;
    wire       rem_sign = sign & dividend_save[7];
    wire       quo_sign = sign & (dividend_save[7] ^ divisor_save[7]);
    wire [7:0] remainer = rem_sign ? rem_neg : REMAINER;
    wire [7:0] quotient = quo_sign ? quo_neg : QUOTIENT;
    assign result = {remainer, quotient};

    // ---- Carry-select 9-bit subtract: {1'b0,REMAINER} + NEG_DIVISOR ----
    // Low 4 bits
    wire [4:0] sub_lo;
    assign sub_lo = {1'b0, REMAINER[3:0]} + {1'b0, NEG_DIVISOR[3:0]};
    // High 5 bits, precomputed for carry-in 0 and 1
    wire [5:0] sub_hi0;
    wire [5:0] sub_hi1;
    assign sub_hi0 = {1'b0, REMAINER[7:4]} + {1'b0, NEG_DIVISOR[7:4]};
    assign sub_hi1 = {1'b0, REMAINER[7:4]} + {1'b0, NEG_DIVISOR[7:4]} + 6'd1;
    wire [5:0] sub_hi = sub_lo[4] ? sub_hi1 : sub_hi0;

    wire       CO         = sub_hi[4];
    wire [7:0] sub_result = {sub_hi[3:0], sub_lo[3:0]};
    wire [7:0] mux_result = CO ? sub_result : REMAINER;

    // cnt == 0 : idle; cnt == 1..8 : iteration count; cnt == 8 : final beat
    reg [3:0] cnt;
    wire start_cnt = (cnt != 4'd0);

    always @(posedge clk) begin
        if (rst) begin
            SR <= 16'b0;
            dividend_save <= 8'b0;
            divisor_save <= 8'b0;
            cnt <= 4'd0;
        end
        else if (~start_cnt & opn_valid & ~res_valid) begin
            cnt <= 4'd1;
            dividend_save <= dividend;
            divisor_save <= divisor;
            SR <= {7'b0, divident_abs, 1'b0};
            NEG_DIVISOR <= (sign & divisor[7]) ? {1'b1, divisor} : ~{1'b0, divisor} + 1'b1;
        end
        else if (start_cnt) begin
            if (cnt[3]) begin
                cnt <= 4'd0;
                SR[15:8] <= mux_result;
                SR[0] <= CO;
            end
            else begin
                cnt <= cnt + 4'd1;
                SR <= {mux_result[6:0], SR[7:1], CO, 1'b0};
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
