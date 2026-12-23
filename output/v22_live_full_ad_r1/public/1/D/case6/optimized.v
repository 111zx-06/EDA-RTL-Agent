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

    // Shift-register stack: slot0 is top-of-stack (SP==0 means FULL).
    // SP counts free slots: 4 = empty, 0 = full.
    reg [3:0] slot0, slot1, slot2, slot3;
    reg [2:0] SP;

    wire sp_is_zero = (SP == 3'd0);
    wire sp_is_four = SP[2];

    always @(posedge clk) begin
        if (EN == 1'b0) begin
            // hold
        end else if (Rst == 1'b1) begin
            SP      <= 3'd4;
            EMPTY   <= 1'b1;
            dataOut <= 4'h0;
            slot0   <= 4'h0;
            slot1   <= 4'h0;
            slot2   <= 4'h0;
            slot3   <= 4'h0;
        end else begin
            FULL    <= sp_is_zero;
            EMPTY   <= sp_is_four;
            dataOut <= 4'hx;

            if (!sp_is_zero && RW == 1'b0) begin
                // Push: shift existing contents down one slot, insert dataIn at top.
                slot3 <= slot2;
                slot2 <= slot1;
                slot1 <= slot0;
                slot0 <= dataIn;
                SP    <= SP - 3'd1;
                FULL  <= ((SP - 3'd1) == 3'd0);
                EMPTY <= (SP - 3'd1) >> 2;
            end else if (!sp_is_four && RW == 1'b1) begin
                // Pop: output top, shift contents up, clear vacated bottom slot.
                dataOut <= slot0;
                slot0   <= slot1;
                slot1   <= slot2;
                slot2   <= slot3;
                slot3   <= 4'h0;
                SP      <= SP + 3'd1;
                FULL    <= ((SP + 3'd1) == 3'd0);
                EMPTY   <= (SP + 3'd1) >> 2;
            end
        end
    end
endmodule
