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
    // 9-bit subtract: {CO, sub_result} = {1'b0, REMAINER} + NEG_DIVISOR
    // Carry-select: two 4-bit ripple blocks computed in parallel, plus
    // a 1-bit top stage.  Shorter CO path than a 4-level prefix tree.
    // ------------------------------------------------------------------
    wire [8:0] a9, b9;
    assign a9 = {1'b0, REMAINER};
    assign b9 = NEG_DIVISOR;

    // Low nibble (bits 0..3), carry-in = 0
    wire [3:0] lo_sum;
    wire       lo_c4;
    assign {lo_c4, lo_sum} = a9[3:0] + b9[3:0];

    // High nibble (bits 4..7) for both carry-in assumptions
    wire [3:0] hi_sum0, hi_sum1;
    wire       hi_c8_0, hi_c8_1;
    assign {hi_c8_0, hi_sum0} = a9[7:4] + b9[7:4];
    assign {hi_c8_1, hi_sum1} = a9[7:4] + b9[7:4] + 4'd1;

    wire [3:0] hi_sum;
    wire       hi_c8;
    assign hi_sum = lo_c4 ? hi_sum1 : hi_sum0;
    assign hi_c8  = lo_c4 ? hi_c8_1 : hi_c8_0;

    // Top bit (bit 8)
    wire top_sum0, top_sum1;
    assign top_sum0 = a9[8] ^ b9[8];
    assign top_sum1 = a9[8] ^ b9[8] ^ 1'b1;

    wire [8:0] sub_result;
    wire       CO;
    assign sub_result = {hi_c8 ? top_sum1 : top_sum0, hi_sum, lo_sum};
    assign CO         = hi_c8 ? (a9[8] & b9[8]) | ((a9[8] ^ b9[8]) & 1'b1)
                              : (a9[8] & b9[8]);

    wire [8:0] mux_result;
    assign mux_result = CO ? sub_result : {1'b0,REMAINER};

    reg [3:0] cnt;
    reg start_cnt;

    wire load_op   = ~start_cnt & opn_valid & ~res_valid;
    wire last_beat = cnt[3];

    always @(posedge clk) begin
        if(rst) begin
            SR <= 0;
            dividend_save <= 0;
            divisor_save <= 0;

            cnt <= 0;
            start_cnt <= 1'b0;
        end
        else if(load_op) begin
            cnt <= 1;
            start_cnt <= 1'b1;
        
            dividend_save <= dividend;
            divisor_save <= divisor;

            SR[15:0] <= {7'b0,divident_abs,1'b0}; 
            NEG_DIVISOR <= (sign & divisor[7]) ? {1'b1,divisor} : ~{1'b0,divisor} + 1'b1; 
        end
        else if(start_cnt) begin
            if(last_beat) begin    
                cnt <= 0;
                start_cnt <= 1'b0;
                
                SR[15:8] <= mux_result[7:0];
                SR[0] <= CO;
            end
            else begin
                cnt <= cnt + 1;

                SR[15:0] <= {mux_result[6:0],SR[7:1],CO,1'b0}; 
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
