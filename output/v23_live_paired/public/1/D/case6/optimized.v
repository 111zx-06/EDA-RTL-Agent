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
    reg [2:0] SP;

    wire sp_zero = (SP == 3'd0);
    wire sp_one  = (SP == 3'd1);
    wire sp_three = (SP == 3'd3);
    wire sp_full = SP[2];

    // Shared SP update datapath: push decrements, pop increments.
    wire [2:0] sp_next = RW ? (SP + 3'd1) : (SP - 3'd1);

    always @(posedge clk) begin
        if (EN) begin
            if (Rst) begin
                SP       <= 3'd4;
                EMPTY    <= 1'b1;
                dataOut  <= 4'h0;
                stack_mem[0] <= 4'h0;
                stack_mem[1] <= 4'h0;
                stack_mem[2] <= 4'h0;
                stack_mem[3] <= 4'h0;
            end else begin
                FULL    <= sp_zero;
                EMPTY   <= sp_full;
                dataOut <= 4'hx;

                if (!sp_zero && !RW) begin
                    stack_mem[0] <= dataIn;
                    stack_mem[1] <= stack_mem[0];
                    stack_mem[2] <= stack_mem[1];
                    stack_mem[3] <= stack_mem[2];
                    SP    <= sp_next;
                    FULL  <= sp_one;
                    EMPTY <= 1'b0;
                end else if (!sp_full && RW) begin
                    dataOut <= stack_mem[0];
                    stack_mem[0] <= stack_mem[1];
                    stack_mem[1] <= stack_mem[2];
                    stack_mem[2] <= stack_mem[3];
                    stack_mem[3] <= 4'h0;
                    SP    <= sp_next;
                    FULL  <= 1'b0;
                    EMPTY <= sp_three;
                end
            end
        end
    end
endmodule
