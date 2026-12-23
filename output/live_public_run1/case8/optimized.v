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

    wire neg_rem = sign & dividend_save[7];
    wire neg_quo = sign & (dividend_save[7] ^ divisor_save[7]);
    wire [7:0] neg_rem_val = ~REMAINER + 1'b1;
    wire [7:0] neg_quo_val = ~QUOTIENT + 1'b1;

    assign remainer = neg_rem ? neg_rem_val : REMAINER;
    assign quotient = neg_quo ? neg_quo_val : QUOTIENT;
    assign result = {remainer,quotient};

    wire CO;
    wire [8:0] sub_result;
    wire [8:0] mux_result;

    assign {CO,sub_result} = {1'b0,REMAINER} + NEG_DIVISOR;

    assign mux_result = CO ? sub_result : {1'b0,REMAINER};

    // state: 0 = idle, 1..8 = iteration count, 9 = done (state[3] marks last iteration)
    reg [3:0] state;

    always @(posedge clk) begin
        if(rst) begin
            SR <= 0;
            dividend_save <= 0;
            divisor_save <= 0;
            state <= 4'd0;
        end
        else if(state == 4'd0) begin
            if(opn_valid & ~res_valid) begin
                state <= 4'd1;

                dividend_save <= dividend;
                divisor_save <= divisor;

                SR[15:0] <= {7'b0,divident_abs,1'b0}; 
                NEG_DIVISOR <= (sign & divisor[7]) ? {1'b1,divisor} : ~{1'b0,divisor} + 1'b1; 
            end
        end
        else if(state[3]) begin    
            state <= 4'd0;

            SR[15:8] <= mux_result[7:0];
            SR[0] <= CO;
        end
        else begin
            state <= state + 4'd1;

            SR[15:0] <= {mux_result[6:0],SR[7:1],CO,1'b0}; 
        end
    end

    wire data_go;
    assign data_go = res_valid & res_ready;
    always @(posedge clk) begin
        res_valid <= rst     ? 1'b0 :
                     state[3] ? 1'b1 :
                     data_go ? 1'b0 : res_valid;
    end
endmodule
