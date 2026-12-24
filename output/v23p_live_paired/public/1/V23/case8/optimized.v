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
    reg [8 :0] NEG_DIVISOR;        
    wire [7:0] REMAINER, QUOTIENT;
    assign REMAINER = SR[15:8];
    assign QUOTIENT = SR[7: 0];

    wire [7:0] divident_abs;
    wire [7:0] remainer, quotient;

    assign divident_abs = (sign & dividend[7]) ? ~dividend + 1'b1 : dividend;
    assign remainer = (sign & dividend_save[7]) ? ~REMAINER + 1'b1 : REMAINER;
    assign quotient = sign & (dividend_save[7] ^ divisor_save[7]) ? ~QUOTIENT + 1'b1 : QUOTIENT;
    assign result = {remainer,quotient};

    // ------------------------------------------------------------------
    // 9-bit add: {CO, sub_result} = {1'b0, REMAINER} + NEG_DIVISOR
    // Carry-select hybrid: low 4 bits ripple, high 5 bits computed for
    // both carry-in cases and selected by the low-half carry.
    // ------------------------------------------------------------------
    wire [8:0] a9, b9;
    assign a9 = {1'b0, REMAINER};
    assign b9 = NEG_DIVISOR;

    // Low 4 bits (bits 0..3) ripple
    wire [4:0] lo_sum;
    wire lo_c;
    assign lo_sum[0] = a9[0] ^ b9[0];
    assign lo_c      = a9[0] & b9[0];
    assign lo_sum[1] = a9[1] ^ b9[1] ^ lo_c;
    wire c1 = (a9[1] & b9[1]) | (lo_c & (a9[1] ^ b9[1]));
    assign lo_sum[2] = a9[2] ^ b9[2] ^ c1;
    wire c2 = (a9[2] & b9[2]) | (c1 & (a9[2] ^ b9[2]));
    assign lo_sum[3] = a9[3] ^ b9[3] ^ c2;
    wire c3 = (a9[3] & b9[3]) | (c2 & (a9[3] ^ b9[3]));
    assign lo_sum[4] = c3;

    // High 5 bits (bits 4..8) for carry-in 0 and 1
    wire [5:0] hi_sum0, hi_sum1;
    // carry-in = 0
    assign hi_sum0[0] = a9[4] ^ b9[4];
    wire h0_c0 = a9[4] & b9[4];
    assign hi_sum0[1] = a9[5] ^ b9[5] ^ h0_c0;
    wire h0_c1 = (a9[5] & b9[5]) | (h0_c0 & (a9[5] ^ b9[5]));
    assign hi_sum0[2] = a9[6] ^ b9[6] ^ h0_c1;
    wire h0_c2 = (a9[6] & b9[6]) | (h0_c1 & (a9[6] ^ b9[6]));
    assign hi_sum0[3] = a9[7] ^ b9[7] ^ h0_c2;
    wire h0_c3 = (a9[7] & b9[7]) | (h0_c2 & (a9[7] ^ b9[7]));
    assign hi_sum0[4] = a9[8] ^ b9[8] ^ h0_c3;
    assign hi_sum0[5] = (a9[8] & b9[8]) | (h0_c3 & (a9[8] ^ b9[8]));

    // carry-in = 1
    assign hi_sum1[0] = a9[4] ^ b9[4] ^ 1'b1;
    wire h1_c0 = (a9[4] & b9[4]) | (a9[4] ^ b9[4]);
    assign hi_sum1[1] = a9[5] ^ b9[5] ^ h1_c0;
    wire h1_c1 = (a9[5] & b9[5]) | (h1_c0 & (a9[5] ^ b9[5]));
    assign hi_sum1[2] = a9[6] ^ b9[6] ^ h1_c1;
    wire h1_c2 = (a9[6] & b9[6]) | (h1_c1 & (a9[6] ^ b9[6]));
    assign hi_sum1[3] = a9[7] ^ b9[7] ^ h1_c2;
    wire h1_c3 = (a9[7] & b9[7]) | (h1_c2 & (a9[7] ^ b9[7]));
    assign hi_sum1[4] = a9[8] ^ b9[8] ^ h1_c3;
    assign hi_sum1[5] = (a9[8] & b9[8]) | (h1_c3 & (a9[8] ^ b9[8]));

    wire [5:0] hi_sum = c3 ? hi_sum1 : hi_sum0;

    wire [8:0] sub_result;
    assign sub_result = {hi_sum[4:0], lo_sum[3:0]};
    wire CO = hi_sum[5];

    wire [8:0] mux_result;
    assign mux_result = CO ? sub_result : {1'b0,REMAINER};

    // cnt: 0 = idle, 1..7 = iterations, 8 = final beat
    reg [3:0] cnt;
    always @(posedge clk) begin
        if(rst) begin
            SR <= 0;
            dividend_save <= 0;
            divisor_save <= 0;
            cnt <= 0;
        end
        else if(cnt == 4'd0) begin
            if(opn_valid & ~res_valid) begin
                cnt <= 4'd1;
                dividend_save <= dividend;
                divisor_save <= divisor;
                SR[15:0] <= {7'b0,divident_abs,1'b0}; 
                NEG_DIVISOR <= (sign & divisor[7]) ? {1'b1,divisor} : ~{1'b0,divisor} + 1'b1; 
            end
        end
        else if(cnt[3]) begin
            cnt <= 4'd0;
            SR[15:8] <= mux_result[7:0];
            SR[0] <= CO;
        end
        else begin
            cnt <= cnt + 4'd1;
            SR[15:0] <= {mux_result[6:0],SR[7:1],CO,1'b0}; 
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
