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
    integer i;

    // Balanced (prefix-style) 3-bit increment / decrement of SP.
    // p/g terms are computed in parallel so the carry resolves in 2 levels.
    wire [2:0] sp_inc;
    wire [2:0] sp_dec;

    // increment: SP + 1
    wire p0_i = SP[0];
    wire p1_i = SP[1];
    wire g0_i = SP[0];
    wire g1_i = SP[1] & SP[0];
    assign sp_inc[0] = ~SP[0];
    assign sp_inc[1] = SP[1] ^ g0_i;
    assign sp_inc[2] = SP[2] ^ g1_i;

    // decrement: SP - 1  (borrow chain, same prefix structure)
    wire b0_d = ~SP[0];
    wire b1_d = (~SP[1]) & (~SP[0]);
    assign sp_dec[0] = ~SP[0];
    assign sp_dec[1] = SP[1] ^ b0_d;
    assign sp_dec[2] = SP[2] ^ b1_d;

    always @ (posedge clk) begin
        if (EN == 0) begin
            // Do nothing if EN is 0
        end else begin
            if (Rst == 1) begin
                SP = 3'd4;
                EMPTY = SP[2];
                dataOut = 4'h0;
                for (i = 0; i < 4; i = i + 1) begin
                    stack_mem[i] = 0;
                end
            end else if (Rst == 0) begin
                FULL = SP ? 0 : 1;
                EMPTY = SP[2];
                dataOut = 4'hx;

                if (FULL == 1'b0 && RW == 1'b0) begin
                    SP = sp_dec;
                    FULL = SP ? 0 : 1;
                    EMPTY = SP[2];
                    stack_mem[SP] = dataIn;
                end else if (EMPTY == 1'b0 && RW == 1'b1) begin
                    dataOut = stack_mem[SP];
                    stack_mem[SP] = 0;
                    SP = sp_inc;
                    FULL = SP ? 0 : 1;
                    EMPTY = SP[2];
                end else begin
                    // Do nothing if neither condition is met
                end
            end else begin
                // Do nothing if neither condition is met
            end
        end
    end
endmodule
