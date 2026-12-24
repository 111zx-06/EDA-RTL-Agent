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

    // Shallow occupancy predicates (occ is 0..4)
    wire occ_zero  = (occ == 3'd0);
    wire occ_one   = (occ == 3'd1);
    wire occ_three = (occ == 3'd3);
    wire occ_four  = (occ == 3'd4);
    wire occ_lt4   = ~occ_four;
    wire occ_gt0   = ~occ_zero;

    // Write/read qualification (shallow)
    wire do_wr = wr_en & (rd_en | occ_lt4);
    wire do_rd = rd_en & occ_gt0;

    // Pre-decoded one-hot write enables (balanced, avoids indexed-write mux cascade)
    wire we0 = do_wr & (wptr == 2'd0);
    wire we1 = do_wr & (wptr == 2'd1);
    wire we2 = do_wr & (wptr == 2'd2);
    wire we3 = do_wr & (wptr == 2'd3);

    // Balanced 4:1 read mux on rptr
    wire [3:0] rd_data = (rptr == 2'd0) ? mem[0] :
                         (rptr == 2'd1) ? mem[1] :
                         (rptr == 2'd2) ? mem[2] : mem[3];

    // Next-state helpers
    wire [2:0] occ_inc = occ + 3'd1;
    wire [2:0] occ_dec = occ - 3'd1;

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
                // Default: non-read cycle drives explicit 4'hx
                dout <= 4'hx;

                // Memory write (one-hot decoded enables)
                if (we0) mem[0] <= din;
                if (we1) mem[1] <= din;
                if (we2) mem[2] <= din;
                if (we3) mem[3] <= din;
                if (do_wr) wptr <= wptr + 2'd1;

                // Memory read (balanced mux)
                if (do_rd) begin
                    dout <= rd_data;
                    rptr <= rptr + 2'd1;
                end

                // Occupancy update
                if (do_wr && !do_rd) begin
                    occ <= occ_inc;
                end else if (do_rd && !do_wr) begin
                    occ <= occ_dec;
                end else if (do_wr && do_rd) begin
                    if (occ_zero) occ <= 3'd1;
                end

                // Flag updates (preserve exact original semantics)
                if (wr_en && !rd_en && occ_lt4) begin
                    empty_o <= 1'b0;
                    full_o  <= occ_three;
                end else if (rd_en && !wr_en && occ_gt0) begin
                    empty_o <= occ_one;
                    full_o  <= 1'b0;
                end else if (wr_en && rd_en) begin
                    if (occ_zero) begin
                        empty_o <= 1'b0;
                        full_o  <= 1'b0;
                    end else begin
                        empty_o <= occ_zero;   // original quirk: always 0 here
                        full_o  <= occ_four;
                    end
                end else begin
                    empty_o <= occ_zero;
                    full_o  <= occ_four;
                end
            end
        end
    end
endmodule
