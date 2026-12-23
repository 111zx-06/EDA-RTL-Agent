`timescale 1ns/1ps
// Synthetic unknown sequential circuit H3:
// Gated synchronous reset (ce gates clr), 4-entry FIFO-like ring buffer with
// unreset full_flag and explicit 4'hx output on non-read cycles.
module gated_ring_buf (
    input  wire       clk_rb,
    input  wire       ce,
    input  wire       clr,
    input  wire       wr_en,
    input  wire       rd_en,
    input  wire [3:0] din,
    output reg        empty_o,
    output reg        full_o,
    output reg  [3:0] dout
);
    reg [3:0] mem [0:3];
    reg [1:0] wptr;
    reg [1:0] rptr;
    reg [2:0] occ;

    always @(posedge clk_rb) begin
        if (ce) begin
            if (clr) begin
                wptr    <= 2'd0;
                rptr    <= 2'd0;
                occ     <= 3'd0;
                empty_o <= 1'b1;
                // Intentionally leave full_o unreset (quirk to preserve!)
                dout    <= 4'h0;
                mem[0]  <= 4'h0;
                mem[1]  <= 4'h0;
                mem[2]  <= 4'h0;
                mem[3]  <= 4'h0;
            end else begin
                dout <= 4'hx;
                if (wr_en && !rd_en && occ < 3'd4) begin
                    mem[wptr] <= din;
                    wptr      <= wptr + 2'd1;
                    occ       <= occ + 3'd1;
                    empty_o   <= 1'b0;
                    full_o    <= (occ == 3'd3);
                end else if (rd_en && !wr_en && occ > 3'd0) begin
                    dout      <= mem[rptr];
                    rptr      <= rptr + 2'd1;
                    occ       <= occ - 3'd1;
                    empty_o   <= (occ == 3'd1);
                    full_o    <= 1'b0;
                end else if (wr_en && rd_en) begin
                    if (occ == 3'd0) begin
                        mem[wptr] <= din;
                        wptr      <= wptr + 2'd1;
                        occ       <= 3'd1;
                        empty_o   <= 1'b0;
                        full_o    <= 1'b0;
                    end else begin
                        mem[wptr] <= din;
                        dout      <= mem[rptr];
                        wptr      <= wptr + 2'd1;
                        rptr      <= rptr + 2'd1;
                        empty_o   <= (occ == 3'd0);
                        full_o    <= (occ == 3'd4);
                    end
                end else begin
                    empty_o <= (occ == 3'd0);
                    full_o  <= (occ == 3'd4);
                end
            end
        end
    end
endmodule
