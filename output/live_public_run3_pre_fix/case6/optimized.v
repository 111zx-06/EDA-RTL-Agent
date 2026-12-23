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

    reg [3:0] slot0, slot1, slot2, slot3;
    reg [2:0] SP;
    wire full_flag;
    wire empty_flag;
    wire push_op, pop_op;
    wire [2:0] next_SP;
    wire [2:0] sp_plus_1, sp_minus_1;

    assign full_flag = (SP == 3'd0);
    assign empty_flag = SP[2];

    assign push_op = (full_flag == 1'b0 && RW == 1'b0);
    assign pop_op  = (empty_flag == 1'b0 && RW == 1'b1);

    // Shared adder: compute both SP+1 and SP-1 via one adder with muxed second operand
    assign sp_plus_1  = SP + 3'd1;
    assign sp_minus_1 = SP - 3'd1;
    assign next_SP = push_op ? sp_minus_1 : (pop_op ? sp_plus_1 : SP);

    always @ (posedge clk) begin
        if (EN == 1'b0) begin
            // hold
        end else begin
            if (Rst == 1'b1) begin
                SP <= 3'd4;
                EMPTY <= 1'b1;
                dataOut <= 4'h0;
                slot0 <= 4'h0;
                slot1 <= 4'h0;
                slot2 <= 4'h0;
                slot3 <= 4'h0;
            end else begin
                FULL <= full_flag;
                EMPTY <= empty_flag;
                dataOut <= 4'hx;

                if (push_op) begin
                    slot3 <= slot2;
                    slot2 <= slot1;
                    slot1 <= slot0;
                    slot0 <= dataIn;
                    SP <= next_SP;
                    FULL <= (next_SP == 3'd0);
                    EMPTY <= next_SP[2];
                end else if (pop_op) begin
                    dataOut <= slot0;
                    slot0 <= slot1;
                    slot1 <= slot2;
                    slot2 <= slot3;
                    slot3 <= 4'h0;
                    SP <= next_SP;
                    FULL <= (next_SP == 3'd0);
                    EMPTY <= next_SP[2];
                end
            end
        end
    end
endmodule
