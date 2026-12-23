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
    // 24-FF Shift-Register Stack: minimal factored sp_next + decoupled tos0..3
    reg [3:0] tos0, tos1, tos2, tos3;
    reg [2:0] SP;

    always @(*) EMPTY = SP[2];

    wire not_full = |SP;
    wire push_ok  = not_full & (~RW);
    wire pop_ok   = (~SP[2]) & RW;
    wire sp_act   = push_ok | pop_ok;

    wire [2:0] sp_next;
    assign sp_next[0] = SP[0] ^ sp_act;
    assign sp_next[1] = SP[1] ^ ((push_ok & (~SP[0])) | (pop_ok & SP[0]));
    assign sp_next[2] = SP[2] ^ ((push_ok & (~SP[1]) & (~SP[0])) | (pop_ok & SP[1] & SP[0]));

    always @(posedge clk) begin
        if (EN) begin
            if (Rst) begin
                SP      <= 3'd4;
                dataOut <= 4'h0;
            end else begin
                SP      <= sp_next;
                FULL    <= ~(|sp_next);
                dataOut <= pop_ok ? tos0 : 4'hx;
            end
            if (push_ok) begin
                tos0 <= dataIn;
                tos1 <= tos0;
                tos2 <= tos1;
                tos3 <= tos2;
            end else if (RW) begin
                tos0 <= tos1;
                tos1 <= tos2;
                tos2 <= tos3;
            end
        end
    end
endmodule
