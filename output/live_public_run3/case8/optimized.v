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
    wire [8:0] divisor_abs;
    wire [7:0] remainer, quotient;

    assign divident_abs = (sign & dividend[7]) ? ~dividend + 1'b1 : dividend;
    assign remainer = (sign & dividend_save[7]) ? ~REMAINER + 1'b1 : REMAINER;
    assign quotient = sign & (dividend_save[7] ^ divisor_save[7]) ? ~QUOTIENT + 1'b1 : QUOTIENT;
    assign result = {remainer,quotient};

    wire CO;
    wire [8:0] sub_result;
    wire [8:0] mux_result;

    // Parallel-prefix (Brent-Kung) 9-bit adder for {CO,sub_result} = {1'b0,REMAINER} + NEG_DIVISOR
    wire [8:0] a, b;
    assign a = {1'b0, REMAINER};
    assign b = NEG_DIVISOR;

    wire [8:0] p, g;
    assign p = a ^ b;
    assign g = a & b;

    // Brent-Kung prefix tree for 9 bits
    wire [8:0] g1, p1;
    wire [8:0] g2, p2;
    wire [8:0] g3, p3;
    wire [8:0] g4, p4;

    // Level 1: combine adjacent bits
    genvar i;
    generate
        for (i = 0; i < 9; i = i + 1) begin : level1
            if (i == 0) begin
                assign g1[i] = g[i];
                assign p1[i] = p[i];
            end else begin
                assign g1[i] = g[i] | (p[i] & g[i-1]);
                assign p1[i] = p[i] & p[i-1];
            end
        end
    endgenerate

    // Level 2: combine with distance 2
    generate
        for (i = 0; i < 9; i = i + 1) begin : level2
            if (i < 2) begin
                assign g2[i] = g1[i];
                assign p2[i] = p1[i];
            end else begin
                assign g2[i] = g1[i] | (p1[i] & g1[i-2]);
                assign p2[i] = p1[i] & p1[i-2];
            end
        end
    endgenerate

    // Level 3: combine with distance 4
    generate
        for (i = 0; i < 9; i = i + 1) begin : level3
            if (i < 4) begin
                assign g3[i] = g2[i];
                assign p3[i] = p2[i];
            end else begin
                assign g3[i] = g2[i] | (p2[i] & g2[i-4]);
                assign p3[i] = p2[i] & p2[i-4];
            end
        end
    endgenerate

    // Level 4: combine with distance 8 (only bit 8 needs it)
    generate
        for (i = 0; i < 9; i = i + 1) begin : level4
            if (i < 8) begin
                assign g4[i] = g3[i];
                assign p4[i] = p3[i];
            end else begin
                assign g4[i] = g3[i] | (p3[i] & g3[i-8]);
                assign p4[i] = p3[i] & p3[i-8];
            end
        end
    endgenerate

    // Carry out and sum
    wire [8:0] carry_in;
    assign carry_in[0] = 1'b0;
    generate
        for (i = 1; i < 9; i = i + 1) begin : carry_gen
            assign carry_in[i] = g4[i-1];
        end
    endgenerate

    assign sub_result = p ^ carry_in;
    assign CO = g4[8];

    assign mux_result = CO ? sub_result : {1'b0,REMAINER};

    reg [3:0] cnt;
    reg start_cnt;
    always @(posedge clk) begin
        if(rst) begin
            SR <= 0;
            dividend_save <= 0;
            divisor_save <= 0;

            cnt <= 0;
            start_cnt <= 1'b0;
        end
        else if(~start_cnt & opn_valid & ~res_valid) begin
            cnt <= 1;
            start_cnt <= 1'b1;
        
            dividend_save <= dividend;
            divisor_save <= divisor;

            SR[15:0] <= {7'b0,divident_abs,1'b0}; 
            NEG_DIVISOR <= (sign & divisor[7]) ? {1'b1,divisor} : ~{1'b0,divisor} + 1'b1; 
        end
        else if(start_cnt) begin
            if(cnt[3]) begin    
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
