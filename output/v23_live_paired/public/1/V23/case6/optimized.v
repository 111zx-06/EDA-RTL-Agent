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

    // Precomputed next-state helpers (blocking semantics preserved)
    reg [2:0] sp_dec;
    reg [2:0] sp_inc;
    reg       full_n;
    reg       empty_n;
    reg       do_push;
    reg       do_pop;

    always @ (posedge clk) begin
        if (EN == 0) begin
            // hold
        end else if (Rst == 1) begin
            SP      = 3'd4;
            EMPTY   = 1'b1;
            dataOut = 4'h0;
            for (i = 0; i < 4; i = i + 1) begin
                stack_mem[i] = 4'h0;
            end
        end else begin
            // Rst == 0
            full_n  = (SP == 3'd0);
            empty_n = SP[2];
            FULL    = full_n;
            EMPTY   = empty_n;
            dataOut = 4'hx;

            do_push = (~full_n) & (~RW);
            do_pop  = (~empty_n) & RW;

            if (do_push) begin
                sp_dec = SP - 3'd1;
                SP     = sp_dec;
                FULL   = (sp_dec == 3'd0);
                EMPTY  = sp_dec[2];
                stack_mem[sp_dec] = dataIn;
            end else if (do_pop) begin
                dataOut = stack_mem[SP];
                stack_mem[SP] = 4'h0;
                sp_inc = SP + 3'd1;
                SP     = sp_inc;
                FULL   = (sp_inc == 3'd0);
                EMPTY  = sp_inc[2];
            end
        end
    end
endmodule
