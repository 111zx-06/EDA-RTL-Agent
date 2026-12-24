`timescale 1ns/1ps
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

    // Shared occupancy decode (single comparator network)
    wire occ_is0 = (occ == 3'd0);
    wire occ_is1 = (occ == 3'd1);
    wire occ_is3 = (occ == 3'd3);
    wire occ_is4 = (occ == 3'd4);
    wire occ_lt4 = ~occ[2];              // occ < 4 for 3-bit occ
    wire occ_gt0 = ~occ_is0;

    wire do_wr_solo = wr_en & ~rd_en & occ_lt4;
    wire do_rd_solo = rd_en & ~wr_en & occ_gt0;
    wire do_both    = wr_en & rd_en;
    wire do_both_nz = do_both & occ_gt0;
    wire do_both_z  = do_both & occ_is0;

    wire mem_we = do_wr_solo | do_both;  // write whenever wr_en and (solo space or both)
    wire mem_re = do_rd_solo | do_both_nz; // read mem when solo read or both with data

    wire [3:0] mem_rdata = mem[rptr];
    wire [3:0] dout_next = mem_re ? mem_rdata : 4'hx;

    always @(posedge clk_rb) begin
        if (ce) begin
            if (clr) begin
                wptr    <= 2'd0;
                rptr    <= 2'd0;
                occ     <= 3'd0;
                empty_o <= 1'b1;
                // full_o intentionally unreset
                dout    <= 4'h0;
                mem[0]  <= 4'h0;
                mem[1]  <= 4'h0;
                mem[2]  <= 4'h0;
                mem[3]  <= 4'h0;
            end else begin
                dout <= dout_next;

                if (mem_we)
                    mem[wptr] <= din;

                if (do_wr_solo) begin
                    wptr    <= wptr + 2'd1;
                    occ     <= occ + 3'd1;
                    empty_o <= 1'b0;
                    full_o  <= occ_is3;
                end else if (do_rd_solo) begin
                    rptr    <= rptr + 2'd1;
                    occ     <= occ - 3'd1;
                    empty_o <= occ_is1;
                    full_o  <= 1'b0;
                end else if (do_both_z) begin
                    wptr    <= wptr + 2'd1;
                    occ     <= 3'd1;
                    empty_o <= 1'b0;
                    full_o  <= 1'b0;
                end else if (do_both_nz) begin
                    wptr    <= wptr + 2'd1;
                    rptr    <= rptr + 2'd1;
                    empty_o <= occ_is0;
                    full_o  <= occ_is4;
                end else begin
                    empty_o <= occ_is0;
                    full_o  <= occ_is4;
                end
            end
        end
    end
endmodule
