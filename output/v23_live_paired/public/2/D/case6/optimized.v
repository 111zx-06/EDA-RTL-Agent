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

    // Shift-register stack: slot 0 is the top of stack.
    reg [3:0] stack_mem[0:3];
    // Occupancy count: 0 = full, 4 = empty (matches Gold SP encoding).
    reg [2:0] SP;

    // Combinational next-state helpers (blocking semantics of Gold preserved).
    reg [2:0] sp_n;
    reg [3:0] mem_n[0:3];
    reg       full_n;
    reg       empty_n;
    reg [3:0] dout_n;
    reg       do_push;
    reg       do_pop;
    integer   i;
    integer   j;

    always @(*) begin
        sp_n    = SP;
        full_n  = FULL;
        empty_n = EMPTY;
        dout_n  = dataOut;
        for (i = 0; i < 4; i = i + 1) begin
            mem_n[i] = stack_mem[i];
        end
        do_push = 1'b0;
        do_pop  = 1'b0;

        if (EN == 1'b0) begin
            // hold everything
        end else if (Rst == 1'b1) begin
            sp_n    = 3'd4;
            empty_n = 1'b1;          // SP[2] of 3'd4
            dout_n  = 4'h0;
            for (i = 0; i < 4; i = i + 1) begin
                mem_n[i] = 4'h0;
            end
        end else if (Rst == 1'b0) begin
            full_n  = (SP == 3'd0) ? 1'b1 : 1'b0;
            empty_n = SP[2];
            dout_n  = 4'hx;

            if (full_n == 1'b0 && RW == 1'b0) begin
                do_push = 1'b1;
                sp_n    = SP - 3'd1;
                full_n  = (sp_n == 3'd0) ? 1'b1 : 1'b0;
                empty_n = sp_n[2];
            end else if (empty_n == 1'b0 && RW == 1'b1) begin
                do_pop  = 1'b1;
                dout_n  = stack_mem[0];
                sp_n    = SP + 3'd1;
                full_n  = (sp_n == 3'd0) ? 1'b1 : 1'b0;
                empty_n = sp_n[2];
            end
        end

        // Shift-register data movement (no indexed write/read mux).
        if (do_push) begin
            mem_n[0] = dataIn;
            mem_n[1] = stack_mem[0];
            mem_n[2] = stack_mem[1];
            mem_n[3] = stack_mem[2];
        end else if (do_pop) begin
            mem_n[0] = stack_mem[1];
            mem_n[1] = stack_mem[2];
            mem_n[2] = stack_mem[3];
            mem_n[3] = 4'h0;
        end
    end

    always @(posedge clk) begin
        SP    <= sp_n;
        EMPTY <= empty_n;
        FULL  <= full_n;
        dataOut <= dout_n;
        for (j = 0; j < 4; j = j + 1) begin
            stack_mem[j] <= mem_n[j];
        end
    end
endmodule
