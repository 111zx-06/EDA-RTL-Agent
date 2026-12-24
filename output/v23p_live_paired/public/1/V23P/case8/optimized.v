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
    // 9-bit subtractor: {1'b0,REMAINER} + NEG_DIVISOR
    // Carry-select with 3-bit blocks (3 blocks)
    // ------------------------------------------------------------------
    wire [8:0] a_op = {1'b0, REMAINER};
    wire [8:0] b_op = NEG_DIVISOR;

    wire [8:0] p0 = a_op ^ b_op;          // propagate
    wire [8:0] g0 = a_op & b_op;          // generate

    // Block 0: bits [2:0], carry-in fixed 0
    wire [2:0] s0_0;
    wire       c0_0, c0_1, c0_2;
    assign s0_0[0] = p0[0];
    assign c0_0    = g0[0];
    assign s0_0[1] = p0[1] ^ c0_0;
    assign c0_1    = g0[1] | (p0[1] & c0_0);
    assign s0_0[2] = p0[2] ^ c0_1;
    assign c0_2    = g0[2] | (p0[2] & c0_1);

    // Block 1: bits [5:3], speculative carry-in 0 and 1
    wire [2:0] s1_0, s1_1;
    wire       c1_0a, c1_0b, c1_0;
    wire       c1_1a, c1_1b, c1_1;
    assign s1_0[0] = p0[3];
    assign c1_0a   = g0[3];
    assign s1_0[1] = p0[4] ^ c1_0a;
    assign c1_0b   = g0[4] | (p0[4] & c1_0a);
    assign s1_0[2] = p0[5] ^ c1_0b;
    assign c1_0    = g0[5] | (p0[5] & c1_0b);

    assign s1_1[0] = p0[3] ^ 1'b1;
    assign c1_1a   = g0[3] | p0[3];
    assign s1_1[1] = p0[4] ^ c1_1a;
    assign c1_1b   = g0[4] | (p0[4] & c1_1a);
    assign s1_1[2] = p0[5] ^ c1_1b;
    assign c1_1    = g0[5] | (p0[5] & c1_1b);

    // Block 2: bits [8:6], speculative carry-in 0 and 1
    wire [2:0] s2_0, s2_1;
    wire       c2_0a, c2_0b, c2_0;
    wire       c2_1a, c2_1b, c2_1;
    assign s2_0[0] = p0[6];
    assign c2_0a   = g0[6];
    assign s2_0[1] = p0[7] ^ c2_0a;
    assign c2_0b   = g0[7] | (p0[7] & c2_0a);
    assign s2_0[2] = p0[8] ^ c2_0b;
    assign c2_0    = g0[8] | (p0[8] & c2_0b);

    assign s2_1[0] = p0[6] ^ 1'b1;
    assign c2_1a   = g0[6] | p0[6];
    assign s2_1[1] = p0[7] ^ c2_1a;
    assign c2_1b   = g0[7] | (p0[7] & c2_1a);
    assign s2_1[2] = p0[8] ^ c2_1b;
    assign c2_1    = g0[8] | (p0[8] & c2_1b);

    // Select block results based on carry from previous block
    wire [2:0] s1 = c0_2 ? s1_1 : s1_0;
    wire       c1 = c0_2 ? c1_1 : c1_0;
    wire [2:0] s2 = c1   ? s2_1 : s2_0;
    wire       c2 = c1   ? c2_1 : c2_0;

    wire [8:0] sub_result = {s2, s1, s0_0};
    wire CO = c2;

    wire [8:0] mux_result;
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
