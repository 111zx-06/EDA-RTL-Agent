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
    // pre-adder zero-masking, and 8-bit Sklansky prefix adder + 2-bit increment.
    reg  [1:0] count;
    wire       add_cnt = (~valid_out) | valid_in;
    wire       acc_en  = count[1] | count[0];

    wire [9:0] acc_base = {10{acc_en}} & data_out;

    // 8-bit Sklansky parallel-prefix adder for acc_base[7:0] + data_in
    wire [7:0] p_xor = acc_base[7:0] ^ data_in;
    wire [7:0] g0    = acc_base[7:0] & data_in;
    wire [7:0] p0    = acc_base[7:0] | data_in;

    wire [7:0] g1, p1;
    assign g1[0] = g0[0];                     assign p1[0] = p0[0];
    assign g1[1] = g0[1] | (p0[1] & g0[0]);   assign p1[1] = p0[1] & p0[0];
    assign g1[2] = g0[2];                     assign p1[2] = p0[2];
    assign g1[3] = g0[3] | (p0[3] & g0[2]);   assign p1[3] = p0[3] & p0[2];
    assign g1[4] = g0[4];                     assign p1[4] = p0[4];
    assign g1[5] = g0[5] | (p0[5] & g0[4]);   assign p1[5] = p0[5] & p0[4];
    assign g1[6] = g0[6];                     assign p1[6] = p0[6];
    assign g1[7] = g0[7] | (p0[7] & g0[6]);   assign p1[7] = p0[7] & p0[6];

    wire [7:0] g2, p2;
    assign g2[0] = g1[0];                     assign p2[0] = p1[0];
    assign g2[1] = g1[1];                     assign p2[1] = p1[1];
    assign g2[2] = g1[2] | (p1[2] & g1[1]);   assign p2[2] = p1[2] & p1[1];
    assign g2[3] = g1[3] | (p1[3] & g1[1]);   assign p2[3] = p1[3] & p1[1];
    assign g2[4] = g1[4];                     assign p2[4] = p1[4];
    assign g2[5] = g1[5];                     assign p2[5] = p1[5];
    assign g2[6] = g1[6] | (p1[6] & g1[5]);   assign p2[6] = p1[6] & p1[5];
    assign g2[7] = g1[7] | (p1[7] & g1[5]);   assign p2[7] = p1[7] & p1[5];

    wire [7:0] g3;
    assign g3[3:0] = g2[3:0];
    assign g3[4]   = g2[4] | (p2[4] & g2[3]);
    assign g3[5]   = g2[5] | (p2[5] & g2[3]);
    assign g3[6]   = g2[6] | (p2[6] & g2[3]);
    assign g3[7]   = g2[7] | (p2[7] & g2[3]);

    wire [7:0] sum_lo = p_xor ^ {g3[6:0], 1'b0};
    wire       c8     = g3[7];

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
