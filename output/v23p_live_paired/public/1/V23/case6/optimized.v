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

    // Shared control predicates (hoisted out of data muxes)
    wire sp_full  = (SP == 3'd0);
    wire sp_empty = SP[2];
    wire do_push  = (RW == 1'b0) && !sp_full;
    wire do_pop   = (RW == 1'b1) && !sp_empty;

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
                FULL = sp_full;
                EMPTY = sp_empty;
                dataOut = 4'hx;

                if (do_push) begin
                    // Push: shift existing entries up, write dataIn at SP
                    SP = SP - 1'b1;
                    FULL = (SP == 3'd0);
                    EMPTY = SP[2];
                    stack_mem[3] = (SP == 3'd3) ? dataIn : stack_mem[3];
                    stack_mem[2] = (SP == 3'd2) ? dataIn : stack_mem[2];
                    stack_mem[1] = (SP == 3'd1) ? dataIn : stack_mem[1];
                    stack_mem[0] = (SP == 3'd0) ? dataIn : stack_mem[0];
                end else if (do_pop) begin
                    // Pop: read top, clear it, shift remaining entries down
                    dataOut = stack_mem[SP];
                    stack_mem[SP] = 0;
                    SP = SP + 1;
                    FULL = (SP == 3'd0);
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
