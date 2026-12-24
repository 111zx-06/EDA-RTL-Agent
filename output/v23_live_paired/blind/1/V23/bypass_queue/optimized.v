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
    reg [1:0] last_wr_ptr;
    reg       last_was_bypass;
    reg       wrapped_flag;

    assign empty_o       = (count_o == 3'd0);
    assign full_o        = (count_o == 3'd4);
    assign almost_full_o = (count_o == 3'd3) || (count_o == 3'd4);

    // Combinational read mux across the four storage slots
    reg [W-1:0] head_data;
    always @(*) begin
        case (rd_ptr)
            2'd0:    head_data = slot0;
            2'd1:    head_data = slot1;
            2'd2:    head_data = slot2;
            default: head_data = slot3;
        endcase
    end

    // Pointer increment with wrap: XOR-based wrap for 2-bit pointers
    wire [1:0] wr_ptr_next_inc = wr_ptr + 2'd1;
    wire [1:0] rd_ptr_next_inc = rd_ptr + 2'd1;
    wire       wr_will_wrap    = (wr_ptr == 2'd3);

    // Effective operation resolution
    wire do_bypass = empty_o && push_i && pop_i && bypass_en_i;
    wire can_pop   = (!empty_o) && pop_i;
    wire can_push  = push_i && ((!full_o) || can_pop);
    wire sim_rw    = push_i && pop_i && full_o;
    wire overflow  = full_o && push_i && (!pop_i);
    wire underflow = empty_o && pop_i && (!push_i);

    // Direct next-count decode (avoids 3-bit adder on the critical path).
    // count_chg = can_push ^ can_pop; when changing, count moves +1 if can_push else -1.
    wire count_chg = can_push ^ can_pop;
    reg [2:0] count_sel;
    always @(*) begin
        case (count_o)
            3'd0:    count_sel = can_push ? 3'd1 : 3'd0;
            3'd1:    count_sel = can_push ? 3'd2 : 3'd0;
            3'd2:    count_sel = can_push ? 3'd3 : 3'd1;
            3'd3:    count_sel = can_push ? 3'd4 : 3'd2;
            default: count_sel = can_push ? 3'd4 : 3'd3;
        endcase
    end

    // Next pointers, occupancy count, and output/conflict controls
    reg [1:0]   next_wr_ptr;
    reg [1:0]   next_rd_ptr;
    reg [2:0]   next_count;
    reg [W-1:0] next_dout;
    reg         next_vld;
    reg         next_conflict;
    reg         next_wrapped;

    always @(*) begin
        next_wr_ptr   = wr_ptr;
        next_rd_ptr   = rd_ptr;
        next_count    = count_o;
        next_dout     = dout_o;
        next_vld      = 1'b0;
        next_conflict = 1'b0;
        next_wrapped  = wrapped_flag;

        if (clr_i) begin
            next_wr_ptr   = 2'd0;
            next_rd_ptr   = 2'd0;
            next_count    = 3'd0;
            next_dout     = {W{1'b0}};
            next_vld      = 1'b0;
            next_conflict = 1'b0;
            next_wrapped  = 1'b0;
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
                    next_wrapped = 1'b1;
                end
            end

            if (count_chg) begin
                next_count = count_sel;
            end

            // Conflict: mutually exclusive sim_rw / overflow / underflow
            next_conflict = sim_rw || overflow || underflow;
        end
    end

    // Storage write enables gated by overall enable, clear, and bypass
    wire write_en = en_i && (!clr_i) && (!do_bypass) && can_push;

    // One-hot slot write selects (precomputed to shorten slot D mux select path)
    wire we_slot0 = write_en && (wr_ptr == 2'd0);
    wire we_slot1 = write_en && (wr_ptr == 2'd1);
    wire we_slot2 = write_en && (wr_ptr == 2'd2);
    wire we_slot3 = write_en && (wr_ptr == 2'd3);

    always @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin
            slot0           <= {W{1'b0}};
            slot1           <= {W{1'b0}};
            slot2           <= {W{1'b0}};
            slot3           <= {W{1'b0}};
            wr_ptr          <= 2'd0;
            rd_ptr          <= 2'd0;
            last_wr_ptr     <= 2'd0;
            last_was_bypass <= 1'b0;
            wrapped_flag    <= 1'b0;
            count_o         <= 3'd0;
            dout_o          <= {W{1'b0}};
            dout_vld_o      <= 1'b0;
            rw_conflict_o   <= 1'b0;
        end else if (en_i) begin
            wr_ptr          <= next_wr_ptr;
            rd_ptr          <= next_rd_ptr;
            wrapped_flag    <= next_wrapped;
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
                last_wr_ptr <= 2'd0;
            end else begin
                if (write_en) begin
                    last_wr_ptr <= wr_ptr;
                end
                if (we_slot0) slot0 <= din_i;
                if (we_slot1) slot1 <= din_i;
                if (we_slot2) slot2 <= din_i;
                if (we_slot3) slot3 <= din_i;
            end
        end
    end

    // Combinational summary exposing empty/full/bypass/conflict/wrap/data changes
    assign observed = dout_vld_o ^ empty_o ^ full_o ^ almost_full_o ^ rw_conflict_o
                    ^ last_was_bypass ^ wrapped_flag ^ last_wr_ptr[0] ^ dout_o[0];
endmodule
