`timescale 1ns/1ps
// Blind sequential circuit: enable-gated 4-entry circular queue with empty bypass,
// simultaneous full read/write handling, pointer wrap-around, and hold-on-disable.
module bypass_queue #(
    parameter W = 8
) (
    input  wire         clk,
    input  wire         rst_n,
    input  wire         en_i,
    input  wire         clr_i,
    input  wire         push_i,
    input  wire         pop_i,
    input  wire         bypass_en_i,
    input  wire [W-1:0] din_i,
    output reg  [W-1:0] dout_o,
    output reg          dout_vld_o,
    output wire         empty_o,
    output wire         full_o,
    output wire         almost_full_o,
    output reg  [2:0]   count_o,
    output reg          rw_conflict_o,
    output wire         observed
);
    // Fixed 4-entry storage slots so pointer widths remain invariant under W sweeps
    reg [W-1:0] slot0;
    reg [W-1:0] slot1;
    reg [W-1:0] slot2;
    reg [W-1:0] slot3;

    reg [1:0] wr_ptr;
    reg [1:0] rd_ptr;
    reg       last_was_bypass;
    // Compact shadow history for the observable summary: {wrapped, last_wr_ptr[0]}
    reg [1:0] obs_hist;

    // Shallow occupancy decode (count_o is 0..4, so bit2 implies full)
    assign empty_o       = ~(count_o[0] | count_o[1] | count_o[2]);
    assign full_o        = count_o[2];
    assign almost_full_o = count_o[2] | (count_o[1] & count_o[0]);

    // Balanced 2-level read mux across the four storage slots
    wire [W-1:0] head_lo = rd_ptr[0] ? slot1 : slot0;
    wire [W-1:0] head_hi = rd_ptr[0] ? slot3 : slot2;
    wire [W-1:0] head_data = rd_ptr[1] ? head_hi : head_lo;

    // Pointer increment with wrap folded into the 2-bit carry
    wire [1:0] wr_ptr_next_inc = wr_ptr + 2'd1;
    wire [1:0] rd_ptr_next_inc = rd_ptr + 2'd1;
    wire       wr_will_wrap    = wr_ptr[1] & wr_ptr[0];

    // Effective operation resolution (flattened to avoid full_o->can_pop->can_push chain)
    wire do_bypass = empty_o && push_i && pop_i && bypass_en_i;
    wire can_pop   = (!empty_o) && pop_i;
    wire can_push  = push_i && ((!full_o) || pop_i);
    wire sim_rw    = push_i && pop_i && full_o;
    wire overflow  = full_o && push_i && (!pop_i);
    wire underflow = empty_o && pop_i && (!push_i);

    // Next pointers, occupancy count, and output/conflict controls
    reg [1:0]   next_wr_ptr;
    reg [1:0]   next_rd_ptr;
    reg [2:0]   next_count;
    reg [W-1:0] next_dout;
    reg         next_vld;
    reg         next_conflict;
    reg [1:0]   next_obs_hist;

    always @(*) begin
        next_wr_ptr   = wr_ptr;
        next_rd_ptr   = rd_ptr;
        next_count    = count_o;
        next_dout     = dout_o;
        next_vld      = 1'b0;
        next_conflict = 1'b0;
        next_obs_hist = obs_hist;

        if (clr_i) begin
            next_wr_ptr   = 2'd0;
            next_rd_ptr   = 2'd0;
            next_count    = 3'd0;
            next_dout     = {W{1'b0}};
            next_vld      = 1'b0;
            next_conflict = 1'b0;
            next_obs_hist = 2'b00;
        end else if (do_bypass) begin
            // Empty-queue bypass forwards incoming data directly without mutating pointers
            next_dout     = din_i;
            next_vld      = 1'b1;
            next_conflict = 1'b0;
        end else begin
            if (can_pop) begin
                next_dout   = head_data;
                next_vld    = 1'b1;
                next_rd_ptr = rd_ptr_next_inc;
            end
            if (can_push) begin
                next_wr_ptr = wr_ptr_next_inc;
                if (wr_will_wrap) begin
                    next_obs_hist[1] = 1'b1;
                end
                next_obs_hist[0] = wr_ptr[0];
            end

            // Single add/sub selected by push/pop mismatch; avoids 4-way case decode
            if (can_push ^ can_pop) begin
                next_count = can_push ? (count_o + 3'd1) : (count_o - 3'd1);
            end else begin
                next_count = count_o;
            end

            if (sim_rw) begin
                // Full-queue simultaneous read and write rotates head/tail and flags conflict
                next_conflict = 1'b1;
            end else if (overflow) begin
                next_conflict = 1'b1;
            end else if (underflow) begin
                next_conflict = 1'b1;
            end
        end
    end

    // Storage write enables gated by overall enable, clear, and bypass
    wire write_en = en_i && (!clr_i) && (!do_bypass) && can_push;

    always @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin
            slot0           <= {W{1'b0}};
            slot1           <= {W{1'b0}};
            slot2           <= {W{1'b0}};
            slot3           <= {W{1'b0}};
            wr_ptr          <= 2'd0;
            rd_ptr          <= 2'd0;
            last_was_bypass <= 1'b0;
            obs_hist        <= 2'b00;
            count_o         <= 3'd0;
            dout_o          <= {W{1'b0}};
            dout_vld_o      <= 1'b0;
            rw_conflict_o   <= 1'b0;
        end else if (en_i) begin
            wr_ptr          <= next_wr_ptr;
            rd_ptr          <= next_rd_ptr;
            obs_hist        <= next_obs_hist;
            count_o         <= next_count;
            dout_o          <= next_dout;
            dout_vld_o      <= next_vld;
            rw_conflict_o   <= next_conflict;
            last_was_bypass <= (!clr_i) && do_bypass;

            if (clr_i) begin
                slot0       <= {W{1'b0}};
                slot1       <= {W{1'b0}};
                slot2       <= {W{1'b0}};
                slot3       <= {W{1'b0}};
            end else if (write_en) begin
                case (wr_ptr)
                    2'd0:    slot0 <= din_i;
                    2'd1:    slot1 <= din_i;
                    2'd2:    slot2 <= din_i;
                    default: slot3 <= din_i;
                endcase
            end
        end
    end

    // Combinational summary exposing empty/full/bypass/conflict/wrap/data changes
    assign observed = dout_vld_o ^ empty_o ^ full_o ^ almost_full_o ^ rw_conflict_o
                    ^ last_was_bypass ^ obs_hist[1] ^ obs_hist[0] ^ dout_o[0];
endmodule
