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

    reg [3:0] stack0;
    reg [3:0] stack1;
    reg [3:0] stack2;
    reg [3:0] stack3;
    reg [2:0] count;

    always @ (posedge clk) begin
        if (EN) begin
            if (Rst) begin
                count   = 3'd4;
                EMPTY   = 1'b1;
                dataOut = 4'h0;
                stack0  = 4'h0;
                stack1  = 4'h0;
                stack2  = 4'h0;
                stack3  = 4'h0;
            end else begin
                FULL    = (count == 3'd0);
                EMPTY   = count[2];
                dataOut = 4'hx;

                if (!FULL && !RW) begin
                    // Push: shift existing entries down and insert at top.
                    stack3 = stack2;
                    stack2 = stack1;
                    stack1 = stack0;
                    stack0 = dataIn;
                    count  = count - 3'd1;
                    FULL   = (count == 3'd0);
                    EMPTY  = count[2];
                end else if (!EMPTY && RW) begin
                    // Pop: read top, clear it, and shift remaining entries up.
                    dataOut = stack0;
                    stack0  = stack1;
                    stack1  = stack2;
                    stack2  = stack3;
                    stack3  = 4'h0;
                    count   = count + 3'd1;
                    FULL    = (count == 3'd0);
                    EMPTY   = count[2];
                end
            end
        end
    end
endmodule
