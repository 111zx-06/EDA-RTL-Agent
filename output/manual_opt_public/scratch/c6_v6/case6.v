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
    reg [3:0] tos0, tos1, tos2, tos3;
    reg [2:0] cnt;

    always @(*) EMPTY = ~(|cnt);

    wire not_empty = |cnt;
    wire push_ok   = (~cnt[2]) & (~RW);
    wire pop_ok    = not_empty & RW;
    wire tos_en    = EN & ((~cnt[2]) | RW);

    wire [2:0] cnt_inc  = {cnt[2] | (cnt[1] & cnt[0]), cnt[1] ^ cnt[0], ~cnt[0]};
    wire [2:0] cnt_dec  = {1'b0, cnt[1] ^ (~cnt[0]), ~cnt[0]};
    wire [2:0] cnt_next = push_ok ? cnt_inc : (pop_ok ? cnt_dec : cnt);

    always @(posedge clk) begin
        if (EN) begin
            if (Rst) begin
                cnt     <= 3'd0;
                dataOut <= 4'h0;
            end else begin
                cnt     <= cnt_next;
                FULL    <= cnt_next[2];
                dataOut <= pop_ok ? tos0 : 4'hx;
            end
        end
    end

    always @(posedge clk) begin
        if (tos_en) begin
            tos0 <= RW ? tos1 : dataIn;
            tos1 <= RW ? tos2 : tos0;
            tos2 <= RW ? tos3 : tos1;
            tos3 <= tos2;
        end
    end
endmodule
