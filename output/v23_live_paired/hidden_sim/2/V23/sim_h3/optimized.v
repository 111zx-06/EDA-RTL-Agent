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

    // Occupancy decode (occ always in 0..4)
    wire occ_zero  = ~(occ[0] | occ[1] | occ[2]);
    wire occ_one   = occ[0] & ~occ[1] & ~occ[2];
    wire occ_three = occ[0] &  occ[1] & ~occ[2];
    wire occ_four  = occ[2];
    wire occ_lt4   = ~occ[2];
    wire occ_gt0   = occ[0] | occ[1] | occ[2];

    // Shared +/-1 adder: op = 1 -> inc, op = 0 -> dec
    wire       op_inc = wr_en & ~rd_en;
    wire       op_dec = rd_en & ~wr_en;
    wire [2:0] occ_step = op_inc ? 3'd1 : (op_dec ? 3'd7 : 3'd0);
    wire [2:0] occ_next = occ + occ_step;

    // Branch enables
    wire do_wr_only = wr_en & ~rd_en & occ_lt4;
    wire do_rd_only = rd_en & ~wr_en & occ_gt0;
    wire do_both    = wr_en & rd_en;
    wire do_both_empty    = do_both & occ_zero;
    wire do_both_nonempty = do_both & ~occ_zero;

    always @(posedge clk_rb) begin
        if (ce) begin
            if (clr) begin
                wptr    <= 2'd0;
                rptr    <= 2'd0;
                occ     <= 3'd0;
                empty_o <= 1'b1;
                // full_o intentionally unreset (quirk preserved)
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
                    occ       <= occ_next;
                    empty_o   <= 1'b0;
                    full_o    <= occ_three;
                end else if (do_rd_only) begin
                    dout      <= mem[rptr];
                    rptr      <= rptr + 2'd1;
                    occ       <= occ_next;
                    empty_o   <= occ_one;
                    full_o    <= 1'b0;
                end else if (do_both_empty) begin
                    mem[wptr] <= din;
                    wptr      <= wptr + 2'd1;
                    occ       <= 3'd1;
                    empty_o   <= 1'b0;
                    full_o    <= 1'b0;
                end else if (do_both_nonempty) begin
                    mem[wptr] <= din;
                    dout      <= mem[rptr];
                    wptr      <= wptr + 2'd1;
                    rptr      <= rptr + 2'd1;
                    occ       <= occ;
                    empty_o   <= 1'b0;
                    full_o    <= occ_four;
                end else begin
                    empty_o <= occ_zero;
                    full_o  <= occ_four;
                end
            end
        end
    end
endmodule
