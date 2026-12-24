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

    // Shared occupancy decode flags (computed once, reused across branches)
    wire occ_eq0 = (occ == 3'd0);
    wire occ_eq1 = (occ == 3'd1);
    wire occ_eq3 = (occ == 3'd3);
    wire occ_eq4 = (occ == 3'd4);
    wire occ_lt4 = ~occ[2];              // occ < 4  <=> bit2 == 0
    wire occ_gt0 = |occ;                 // occ > 0  <=> any bit set

    // One-hot operation decode
    wire do_wr_only = wr_en & ~rd_en & occ_lt4;
    wire do_rd_only = rd_en & ~wr_en & occ_gt0;
    wire do_both    = wr_en & rd_en;
    wire do_both_z  = do_both & occ_eq0;
    wire do_both_nz = do_both & ~occ_eq0;

    wire [2:0] occ_inc = occ + 3'd1;
    wire [2:0] occ_dec = occ - 3'd1;

    always @(posedge clk_rb) begin
        if (ce) begin
            if (clr) begin
                wptr    <= 2'd0;
                rptr    <= 2'd0;
                occ     <= 3'd0;
                empty_o <= 1'b1;
                // full_o intentionally left unreset (quirk preserved)
                dout    <= 4'h0;
                mem[0]  <= 4'h0;
                mem[1]  <= 4'h0;
                mem[2]  <= 4'h0;
                mem[3]  <= 4'h0;
            end else begin
                dout <= 4'hx;
                if (do_wr_only) begin
                    mem[wptr] <= din;
                    wptr      <= wptr + 2'd1;
                    occ       <= occ_inc;
                    empty_o   <= 1'b0;
                    full_o    <= occ_eq3;
                end else if (do_rd_only) begin
                    dout      <= mem[rptr];
                    rptr      <= rptr + 2'd1;
                    occ       <= occ_dec;
                    empty_o   <= occ_eq1;
                    full_o    <= 1'b0;
                end else if (do_both_z) begin
                    mem[wptr] <= din;
                    wptr      <= wptr + 2'd1;
                    occ       <= 3'd1;
                    empty_o   <= 1'b0;
                    full_o    <= 1'b0;
                end else if (do_both_nz) begin
                    mem[wptr] <= din;
                    dout      <= mem[rptr];
                    wptr      <= wptr + 2'd1;
                    rptr      <= rptr + 2'd1;
                    empty_o   <= 1'b0;
                    full_o    <= occ_eq4;
                end else begin
                    empty_o <= occ_eq0;
                    full_o  <= occ_eq4;
                end
            end
        end
    end
endmodule
