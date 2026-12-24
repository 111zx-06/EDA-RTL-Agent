`timescale 1ns/1ps
// Blind sequential circuit: 4-requester protocol arbiter with lock, burst hold,
// downstream backpressure, aging starvation promotion, and round-robin rotation.
module protocol_arbiter (
    input  wire       clk,
    input  wire       rst_n,
    input  wire       req_0,
    input  wire       req_1,
    input  wire       req_2,
    input  wire       req_3,
    input  wire       lock_0,
    input  wire       lock_1,
    input  wire       lock_2,
    input  wire       lock_3,
    input  wire       burst_0,
    input  wire       burst_1,
    input  wire       burst_2,
    input  wire       burst_3,
    input  wire       ready_i,
    input  wire       prio_en_i,
    output reg  [3:0] grant_o,
    output reg  [1:0] grant_id_o,
    output reg        grant_vld_o,
    output reg        locked_o,
    output wire       observed
);
    reg [1:0] rr_ptr;
    reg [1:0] burst_cnt;
    reg [2:0] age_0;
    reg [2:0] age_1;
    reg [2:0] age_2;
    reg [2:0] age_3;

    wire [3:0] req_vec   = {req_3, req_2, req_1, req_0};
    wire [3:0] lock_vec  = {lock_3, lock_2, lock_1, lock_0};
    wire [3:0] burst_vec = {burst_3, burst_2, burst_1, burst_0};

    // Active grant lock / burst retention condition
    wire cur_req_active = (grant_o & req_vec) != 4'b0000;
    wire cur_lock_held  = (grant_o & lock_vec) != 4'b0000;
    wire cur_burst_held = (burst_cnt != 2'd0) && ((grant_o & burst_vec) != 4'b0000);
    wire hold_owner     = grant_vld_o && cur_req_active && (cur_lock_held || cur_burst_held);

    // Starvation flags when aging promotion is enabled
    wire starv_0 = prio_en_i && req_0 && (age_0 >= 3'd5);
    wire starv_1 = prio_en_i && req_1 && (age_1 >= 3'd5);
    wire starv_2 = prio_en_i && req_2 && (age_2 >= 3'd5);
    wire starv_3 = prio_en_i && req_3 && (age_3 >= 3'd5);
    wire any_starv = starv_0 | starv_1 | starv_2 | starv_3;

    // Candidate selection: starvation priority, then round-robin scan
    reg [3:0] rr_grant;
    reg [1:0] rr_id;
    reg       rr_valid;

    always @(*) begin
        rr_grant = 4'b0000;
        rr_id    = 2'd0;
        rr_valid = 1'b0;
        case (rr_ptr)
            2'd0: begin
                if      (req_0) begin rr_grant = 4'b0001; rr_id = 2'd0; rr_valid = 1'b1; end
                else if (req_1) begin rr_grant = 4'b0010; rr_id = 2'd1; rr_valid = 1'b1; end
                else if (req_2) begin rr_grant = 4'b0100; rr_id = 2'd2; rr_valid = 1'b1; end
                else if (req_3) begin rr_grant = 4'b1000; rr_id = 2'd3; rr_valid = 1'b1; end
            end
            2'd1: begin
                if      (req_1) begin rr_grant = 4'b0010; rr_id = 2'd1; rr_valid = 1'b1; end
                else if (req_2) begin rr_grant = 4'b0100; rr_id = 2'd2; rr_valid = 1'b1; end
                else if (req_3) begin rr_grant = 4'b1000; rr_id = 2'd3; rr_valid = 1'b1; end
                else if (req_0) begin rr_grant = 4'b0001; rr_id = 2'd0; rr_valid = 1'b1; end
            end
            2'd2: begin
                if      (req_2) begin rr_grant = 4'b0100; rr_id = 2'd2; rr_valid = 1'b1; end
                else if (req_3) begin rr_grant = 4'b1000; rr_id = 2'd3; rr_valid = 1'b1; end
                else if (req_0) begin rr_grant = 4'b0001; rr_id = 2'd0; rr_valid = 1'b1; end
                else if (req_1) begin rr_grant = 4'b0010; rr_id = 2'd1; rr_valid = 1'b1; end
            end
            default: begin
                if      (req_3) begin rr_grant = 4'b1000; rr_id = 2'd3; rr_valid = 1'b1; end
                else if (req_0) begin rr_grant = 4'b0001; rr_id = 2'd0; rr_valid = 1'b1; end
                else if (req_1) begin rr_grant = 4'b0010; rr_id = 2'd1; rr_valid = 1'b1; end
                else if (req_2) begin rr_grant = 4'b0100; rr_id = 2'd2; rr_valid = 1'b1; end
            end
        endcase
    end

    reg [3:0] starv_grant;
    reg [1:0] starv_id;

    always @(*) begin
        if      (starv_0) begin starv_grant = 4'b0001; starv_id = 2'd0; end
        else if (starv_1) begin starv_grant = 4'b0010; starv_id = 2'd1; end
        else if (starv_2) begin starv_grant = 4'b0100; starv_id = 2'd2; end
        else              begin starv_grant = 4'b1000; starv_id = 2'd3; end
    end

    reg [3:0] next_grant;
    reg [1:0] next_id;
    reg       next_vld;
    reg       next_locked;

    always @(*) begin
        if (hold_owner) begin
            next_grant  = grant_o;
            next_id     = grant_id_o;
            next_vld    = 1'b1;
            next_locked = cur_lock_held;
        end else if (any_starv) begin
            next_grant  = starv_grant;
            next_id     = starv_id;
            next_vld    = 1'b1;
            next_locked = (starv_grant & lock_vec) != 4'b0000;
        end else begin
            next_grant  = rr_grant;
            next_id     = rr_id;
            next_vld    = rr_valid;
            next_locked = (rr_grant & lock_vec) != 4'b0000;
        end
    end

    wire next_burst_en = (next_grant & burst_vec) != 4'b0000;

    // Aging counter helper logic (saturating increment when waiting, clear when granted)
    wire [2:0] age_0_inc = (age_0 == 3'd7) ? 3'd7 : (age_0 + 3'd1);
    wire [2:0] age_1_inc = (age_1 == 3'd7) ? 3'd7 : (age_1 + 3'd1);
    wire [2:0] age_2_inc = (age_2 == 3'd7) ? 3'd7 : (age_2 + 3'd1);
    wire [2:0] age_3_inc = (age_3 == 3'd7) ? 3'd7 : (age_3 + 3'd1);

    always @(posedge clk) begin
        if (!rst_n) begin
            grant_o     <= 4'b0000;
            grant_id_o  <= 2'd0;
            grant_vld_o <= 1'b0;
            locked_o    <= 1'b0;
            rr_ptr      <= 2'd0;
            burst_cnt   <= 2'd0;
            age_0       <= 3'd0;
            age_1       <= 3'd0;
            age_2       <= 3'd0;
            age_3       <= 3'd0;
        end else if (ready_i) begin
            grant_o     <= next_grant;
            grant_id_o  <= next_id;
            grant_vld_o <= next_vld;
            locked_o    <= next_locked;

            if (next_vld) begin
                if (hold_owner) begin
                    if (burst_cnt != 2'd0)
                        burst_cnt <= burst_cnt - 2'd1;
                end else begin
                    rr_ptr    <= next_id + 2'd1;
                    burst_cnt <= next_burst_en ? 2'd2 : 2'd0;
                end
            end else begin
                burst_cnt <= 2'd0;
            end

            // Update starvation ages
            if (next_vld && next_grant[0])      age_0 <= 3'd0;
            else if (req_0)                     age_0 <= age_0_inc;
            else                                age_0 <= 3'd0;

            if (next_vld && next_grant[1])      age_1 <= 3'd0;
            else if (req_1)                     age_1 <= age_1_inc;
            else                                age_1 <= 3'd0;

            if (next_vld && next_grant[2])      age_2 <= 3'd0;
            else if (req_2)                     age_2 <= age_2_inc;
            else                                age_2 <= 3'd0;

            if (next_vld && next_grant[3])      age_3 <= 3'd0;
            else if (req_3)                     age_3 <= age_3_inc;
            else                                age_3 <= 3'd0;
        end else begin
            // Backpressure holds current grant state, ages continue tracking waiting ports
            if (req_0 && !(grant_vld_o && grant_o[0])) age_0 <= age_0_inc;
            if (req_1 && !(grant_vld_o && grant_o[1])) age_1 <= age_1_inc;
            if (req_2 && !(grant_vld_o && grant_o[2])) age_2 <= age_2_inc;
            if (req_3 && !(grant_vld_o && grant_o[3])) age_3 <= age_3_inc;
        end
    end

    assign observed = grant_vld_o ^ locked_o ^ (|grant_o) ^ grant_id_o[0];
endmodule
