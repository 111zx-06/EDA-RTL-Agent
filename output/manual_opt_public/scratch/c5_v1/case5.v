`timescale 1ns/1ns

module verified_accu(
    input               clk         ,
    input               rst_n       ,
    input       [7:0]   data_in     ,
    input               valid_in    ,

    output  reg         valid_out   ,
    output  reg [9:0]   data_out
);
    // Removed dead data_out_reg, simplified reachable-state FSM (valid_out==1 => count==0),
    // pre-adder zero-masking, and 8+2 split sum (bits [9:8] only propagate carry-out c8).
    reg  [1:0] count;
    wire       add_cnt = (~valid_out) | valid_in;
    wire       acc_en  = count[1] | count[0];

    wire [9:0] acc_base = {10{acc_en}} & data_out;
    wire       c8;
    wire [7:0] sum_lo;
    assign {c8, sum_lo} = acc_base[7:0] + data_in;

    wire [9:0] next_sum = {
        acc_base[9] ^ (acc_base[8] & c8),
        acc_base[8] ^ c8,
        sum_lo
    };

    always @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin
            count     <= 2'd0;
            valid_out <= 1'b0;
            data_out  <= 10'd0;
        end else begin
            count[0]  <= add_cnt & (~count[0]);
            count[1]  <= count[1] ^ count[0];
            valid_out <= count[1] & count[0];
            if (add_cnt) begin
                data_out <= next_sum;
            end
        end
    end

endmodule
