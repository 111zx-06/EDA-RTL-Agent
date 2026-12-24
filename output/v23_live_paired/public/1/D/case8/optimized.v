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

    wire [7:0] divident_abs;
    wire [7:0] remainer, quotient;

    assign divident_abs = (sign & dividend[7]) ? ~dividend + 1'b1 : dividend;

    // Precompute both polarities of the final remainder/quotient in parallel
    // with the subtractor so the late borrow only drives a final 2:1 select.
    wire [7:0] rem_neg  = ~REMAINER + 1'b1;
    wire [7:0] quo_neg  = ~QUOTIENT + 1'b1;
    wire       rem_sign = sign & dividend_save[7];
    wire       quo_sign = sign & (dividend_save[7] ^ divisor_save[7]);
    assign remainer = rem_sign ? rem_neg : REMAINER;
    assign quotient = quo_sign ? quo_neg : QUOTIENT;
    assign result = {remainer, quotient};

    // Single 9-bit subtract: {1'b0,REMAINER} + NEG_DIVISOR, carry-out = CO.
    wire CO;
    wire [8:0] sub_result;
    assign {CO, sub_result} = {1'b0, REMAINER} + NEG_DIVISOR;

    // Control-data decoupling: select between precomputed candidate results
    // using the late carry-out only at the final mux stage.
    wire [8:0] mux_result;
    assign mux_result = CO ? sub_result : {1'b0, REMAINER};

    reg [3:0] cnt;
    always @(posedge clk) begin
        if (rst) begin
            SR <= 0;
            dividend_save <= 0;
            divisor_save <= 0;
            cnt <= 0;
        end
        else if (cnt == 4'd0) begin
            if (opn_valid & ~res_valid) begin
                cnt <= 4'd1;
                dividend_save <= dividend;
                divisor_save <= divisor;
                SR[15:0] <= {7'b0, divident_abs, 1'b0};
                NEG_DIVISOR <= (sign & divisor[7]) ? {1'b1, divisor} : ~{1'b0, divisor} + 1'b1;
            end
        end
        else if (cnt[3]) begin
            cnt <= 4'd0;
            SR[15:8] <= mux_result[7:0];
            SR[0] <= CO;
        end
        else begin
            cnt <= cnt + 4'd1;
            SR[15:0] <= {mux_result[6:0], SR[7:1], CO, 1'b0};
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
