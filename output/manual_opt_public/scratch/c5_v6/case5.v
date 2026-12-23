`timescale 1ns/1ns
module verified_accu(
    input               clk,
    input               rst_n,
    input       [7:0]   data_in,
    input               valid_in,
    output  reg         valid_out,
    output  reg [9:0]   data_out
);
    reg  [1:0] count;
    wire       add_cnt = (~valid_out) | valid_in;
    wire       is_add  = count[1] | count[0];
    wire       en_a    = is_add | (~add_cnt);
    wire [7:0] g0      = data_out[7:0] & data_in;
    wire [7:0] p0      = data_out[7:0] ^ data_in;
    wire [7:0] a_eff   = data_out[7:0] & {8{en_a}};
    wire [7:0] b_eff   = data_in       & {8{add_cnt}};
    wire [7:0] p_eff   = a_eff ^ b_eff;
    wire g10=g0[1]|(p0[1]&g0[0]); wire p10=p0[1]&p0[0];
    wire g32=g0[3]|(p0[3]&g0[2]); wire p32=p0[3]&p0[2];
    wire g54=g0[5]|(p0[5]&g0[4]); wire p54=p0[5]&p0[4];
    wire g76=g0[7]|(p0[7]&g0[6]); wire p76=p0[7]&p0[6];
    wire g30=g32|(p32&g10); wire p30=p32&p10;
    wire g74=g76|(p76&g54); wire p74=p76&p54;
    wire [8:1] c;
    assign c[1]=g0[0];
    assign c[2]=g10;
    assign c[3]=g0[2]|(p0[2]&g10);
    assign c[4]=g30;
    assign c[5]=g0[4]|(p0[4]&g30);
    assign c[6]=g54|(p54&g30);
    assign c[7]=g0[6]|(p0[6]&c[6]);
    assign c[8]=g74|(p74&g30);
    wire       c8_en   = is_add & c[8];
    wire [1:0] top_a   = data_out[9:8] & {2{en_a}};
    wire [1:0] top     = {top_a[1] ^ (top_a[0] & c8_en), top_a[0] ^ c8_en};
    wire [7:0] c_lo    = {({7{is_add}} & c[7:1]), 1'b0};
    wire [7:0] sum_lo  = p_eff ^ c_lo;
    always @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin
            count     <= 2'd0;
            valid_out <= 1'b0;
            data_out  <= 10'd0;
        end else begin
            count[0]  <= add_cnt & (~count[0]);
            count[1]  <= count[1] ^ count[0];
            valid_out <= count[1] & count[0];
            data_out  <= {top, sum_lo};
        end
    end
endmodule
