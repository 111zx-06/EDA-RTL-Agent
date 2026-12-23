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
    // 24-FF Shift-Register Stack, no tos reset, parallel prefix sp_inc/sp_dec + direct FULL
    reg [3:0] tos0, tos1, tos2, tos3;
    reg [2:0] SP;

    always @(*) EMPTY = SP[2];

    wire not_full = |SP;
    wire do_push  = (~Rst) & not_full & (~RW);
    wire do_pop   = (~Rst) & (~SP[2]) & RW;

    wire [2:0] sp_dec  = {SP[2] ^ ((~SP[1]) & (~SP[0])), SP[1] ^ (~SP[0]), ~SP[0]};
    wire [2:0] sp_inc  = {SP[2] ^ (  SP[1]  &   SP[0] ), SP[1] ^   SP[0],  ~SP[0]};
    wire [2:0] sp_next = do_push ? sp_dec : (do_pop ? sp_inc : SP);

    always @(posedge clk) begin
        if (EN) begin
            if (Rst) begin
                SP      <= 3'd4;
                dataOut <= 4'h0;
            end else begin
                SP      <= sp_next;
                FULL    <= ~(|sp_next);
                dataOut <= do_pop ? tos0 : 4'hx;
                if (do_push) begin
                    tos0 <= dataIn;
                    tos1 <= tos0;
                    tos2 <= tos1;
                    tos3 <= tos2;
                end else if (do_pop) begin
                    tos0 <= tos1;
                    tos1 <= tos2;
                    tos2 <= tos3;
                end
            end
        end
    end
endmodule
