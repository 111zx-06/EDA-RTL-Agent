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
    // Eliminates redundant EMPTY FF (24 FFs) + NOR3 collapse for FULL next-state.
    // Note: verify against check_4state.ys (-set-init-undef) to confirm x-propagation safety.
    reg [3:0] stack_mem[0:3];
    reg [2:0] SP;

    always @(*) EMPTY = SP[2];

    wire do_push = (~Rst) & (|SP) & (~RW);
    wire do_pop  = (~Rst) & (~SP[2]) & RW;

    wire [2:0] sp_dec = {SP[2] ^ ((~SP[1]) & (~SP[0])), SP[1] ^ (~SP[0]), ~SP[0]};
    wire [2:0] sp_inc = {SP[2] ^ (  SP[1]  &   SP[0] ), SP[1] ^   SP[0],  ~SP[0]};
    wire [2:0] sp_next = do_push ? sp_dec : (do_pop ? sp_inc : SP);

    wire [3:0] push_slot;
    assign push_slot[0] = (SP == 3'd1);
    assign push_slot[1] = (SP == 3'd2);
    assign push_slot[2] = (SP == 3'd3);
    assign push_slot[3] = (SP == 3'd4);

    reg [3:0] pop_data;
    always @(*) begin
        case (SP[1:0])
            2'd0:    pop_data = stack_mem[0];
            2'd1:    pop_data = stack_mem[1];
            2'd2:    pop_data = stack_mem[2];
            default: pop_data = stack_mem[3];
        endcase
    end

    always @(posedge clk) begin
        if (EN) begin
            if (Rst) begin
                SP           <= 3'd4;
                dataOut      <= 4'h0;
                stack_mem[0] <= 4'h0;
                stack_mem[1] <= 4'h0;
                stack_mem[2] <= 4'h0;
                stack_mem[3] <= 4'h0;
            end else begin
                SP      <= sp_next;
                FULL    <= (~SP[2]) & (~SP[1]) & (~RW);
                dataOut <= do_pop ? pop_data : 4'hx;

                if (do_pop && (SP[1:0] == 2'd0))      stack_mem[0] <= 4'h0;
                else if (do_push && push_slot[0])     stack_mem[0] <= dataIn;

                if (do_pop && (SP[1:0] == 2'd1))      stack_mem[1] <= 4'h0;
                else if (do_push && push_slot[1])     stack_mem[1] <= dataIn;

                if (do_pop && (SP[1:0] == 2'd2))      stack_mem[2] <= 4'h0;
                else if (do_push && push_slot[2])     stack_mem[2] <= dataIn;

                if (do_pop && (SP[1:0] == 2'd3))      stack_mem[3] <= 4'h0;
                else if (do_push && push_slot[3])     stack_mem[3] <= dataIn;
            end
        end
    end

endmodule
