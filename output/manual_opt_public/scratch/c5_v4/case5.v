`timescale 1ns/1ns

module verified_accu(
    input               clk         ,
    input               rst_n       ,
    input       [7:0]   data_in     ,
    input               valid_in    ,

    output  reg         valid_out   ,
    output  reg [9:0]   data_out
);
    // 5+3 CSel for [7:0] + direct 2-bit inc for [9:8] (smaller duplicate!)
    reg  [1:0] count;
    wire       add_cnt = (~valid_out) | valid_in;
    wire       is_add  = count[1] | count[0];

    wire [5:0] lo  = {1'b0, data_out[4:0]} + {1'b0, data_in[4:0]};
    wire [3:0] h0  = {1'b0, data_out[7:5]} + {1'b0, data_in[7:5]};
    wire [3:0] h1  = {1'b0, data_out[7:5]} + {1'b0, data_in[7:5]} + 4'd1;
    wire       c8  = lo[5] ? h1[3] : h0[3];
    wire [1:0] top = {data_out[9] ^ (data_out[8] & c8), data_out[8] ^ c8};
    wire [9:0] sum = {top, lo[5] ? h1[2:0] : h0[2:0], lo[4:0]};

    always @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin
            count     <= 2'd0;
            valid_out <= 1'b0;
            data_out  <= 10'd0;
        end else begin
            count[0]  <= add_cnt & (~count[0]);
            count[1]  <= count[1] ^ count[0];
            valid_out <= count[1] & count[0];
            if (is_add) begin
                data_out <= sum;
            end else if (add_cnt) begin
                data_out <= {2'b00, data_in};
            end
        end
    end

endmodule
