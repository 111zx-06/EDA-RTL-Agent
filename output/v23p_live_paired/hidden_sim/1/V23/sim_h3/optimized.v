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

    // Single-level occupancy decode (shared, 2-state)
    wire occ_eq0 = ~(occ[2] | occ[1] | occ[0]);
    wire occ_eq1 = ~occ[2] & ~occ[1] &  occ[0];
    wire occ_eq3 = ~occ[2] &  occ[1] &  occ[0];
    wire occ_eq4 =  occ[2] & ~occ[1] & ~occ[0];
    wire occ_lt4 = ~occ[2];            // occ < 4
    wire occ_gt0 =  occ[2] | occ[1] | occ[0];

    // Mutually-exclusive operation decode
    wire do_wr_only = wr_en & ~rd_en & occ_lt4;
    wire do_rd_only = rd_en & ~wr_en & occ_gt0;
    wire do_both    = wr_en & rd_en;
    wire do_both_e  = do_both & occ_eq0;
    wire do_both_n  = do_both & occ_gt0;

    // Data-path enables
    wire mem_we   = do_wr_only | do_both;
    wire rptr_inc = do_rd_only | do_both_n;
    wire wptr_inc = do_wr_only | do_both;
    wire occ_inc  = do_wr_only | do_both_e;
    wire occ_dec  = do_rd_only;
    wire dout_rd  = do_rd_only | do_both_n;

    // Balanced next-occupancy: precompute +1/-1 in parallel, select late
    wire [2:0] occ_p1 = occ + 3'd1;
    wire [2:0] occ_m1 = occ - 3'd1;
    wire [2:0] occ_next = occ_inc ? occ_p1 :
                          occ_dec ? occ_m1 : occ;

    // Shallow 2-level next status flags
    wire empty_next = do_wr_only ? 1'b0 :
                      do_rd_only ? occ_eq1 :
                      do_both_e  ? 1'b0 :
                      do_both_n  ? occ_eq0 :
                                   occ_eq0;

    wire full_next  = do_wr_only ? occ_eq3 :
                      do_rd_only ? 1'b0 :
                      do_both_e  ? 1'b0 :
                      do_both_n  ? occ_eq4 :
                                   occ_eq4;

    // Precomputed read data
    wire [3:0] rd_data = mem[rptr];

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
                if (mem_we)   mem[wptr] <= din;
                if (wptr_inc) wptr      <= wptr + 2'd1;
                if (rptr_inc) rptr      <= rptr + 2'd1;
                if (occ_inc | occ_dec) occ <= occ_next;

                dout    <= dout_rd ? rd_data : 4'hx;
                empty_o <= empty_next;
                full_o  <= full_next;
            end
        end
    end
endmodule
