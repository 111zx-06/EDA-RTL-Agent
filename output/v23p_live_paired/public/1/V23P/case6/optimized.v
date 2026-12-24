module LIFObuffer (
    input [3:0] dataIn,
    input RW,
    input EN,
    input Rst,
    input clk,
    output reg EMPTY,
    output reg FULL,
    output reg [3:0] dataOut
);

    reg [3:0] stack_mem[0:3];
    reg [3:0] top_data;
    reg [2:0] count;
    integer i;

    wire [2:0] count_minus_one = count - 3'd1;
    wire [2:0] count_plus_one  = count + 3'd1;

    always @(posedge clk) begin
        if (EN) begin
            if (Rst) begin
                count = 3'd4;
                EMPTY = 1'b1;
                dataOut = 4'h0;
                top_data = 4'h0;
                for (i = 0; i < 4; i = i + 1) begin
                    stack_mem[i] = 4'h0;
                end
            end else if (Rst == 1'b0) begin
                FULL = (count == 3'd0);
                EMPTY = count[2];
                dataOut = 4'hx;

                if (!FULL && !RW) begin
                    // Push: shift existing entries down, insert new top
                    stack_mem[3] = stack_mem[2];
                    stack_mem[2] = stack_mem[1];
                    stack_mem[1] = stack_mem[0];
                    stack_mem[0] = top_data;
                    top_data = dataIn;
                    count = count_minus_one;
                    FULL = (count == 3'd0);
                    EMPTY = count[2];
                end else if (!EMPTY && RW) begin
                    // Pop: output top, shift entries up, clear vacated slot
                    dataOut = top_data;
                    top_data = stack_mem[0];
                    stack_mem[0] = stack_mem[1];
                    stack_mem[1] = stack_mem[2];
                    stack_mem[2] = stack_mem[3];
                    stack_mem[3] = 4'h0;
                    count = count_plus_one;
                    FULL = (count == 3'd0);
                    EMPTY = count[2];
                end
            end
        end
    end
endmodule
