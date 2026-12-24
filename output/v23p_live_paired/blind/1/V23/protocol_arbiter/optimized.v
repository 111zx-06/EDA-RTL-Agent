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
    wire cur_req_active = |(grant_o & req_vec);
    wire cur_lock_held  = |(grant_o & lock_vec);
    wire cur_burst_held = (burst_cnt != 2'd0) && (|(grant_o & burst_vec));
    wire hold_owner     = grant_vld_o && cur_req_active && (cur_lock_held || cur_burst_held);

    // Starvation flags when aging promotion is enabled
    wire starv_0 = prio_en_i && req_0 && (age_0 >= 3'd5);
    wire starv_1 = prio_en_i && req_1 && (age_1 >= 3'd5);
    wire starv_2 = prio_en_i && req_2 && (age_2 >= 3'd5);
    wire starv_3 = prio_en_i && req_3 && (age_3 >= 3'd5);
    wire any_starv = starv_0 | starv_1 | starv_2 | starv_3;

    // ---- Round-robin candidate selection as a balanced mux tree ----
    // For each pointer value, the rotated request vector and its priority grant.
    // Rotated order for ptr p: p, p+1, p+2, p+3 (mod 4).
    // Compute the "first set bit" grant for each rotation in parallel, then
    // select by rr_ptr with a 2-level mux tree.
    wire [3:0] rot0 = {req_3, req_2, req_1, req_0}; // ptr 0: 0,1,2,3
    wire [3:0] rot1 = {req_0, req_3, req_2, req_1}; // ptr 1: 1,2,3,0
    wire [3:0] rot2 = {req_1, req_0, req_3, req_2}; // ptr 2: 2,3,0,1
    wire [3:0] rot3 = {req_2, req_1, req_0, req_3}; // ptr 3: 3,0,1,2

    // Priority-encode each rotation (bit0 = highest priority in that rotation)
    function [3:0] prio4;
        input [3:0] r;
        begin
            prio4[0] = r[0];
            prio4[1] = r[1] & ~r[0];
            prio4[2] = r[2] & ~r[0] & ~r[1];
            prio4[3] = r[3] & ~r[0] & ~r[1] & ~r[2];
        end
    endfunction

    wire [3:0] p0 = prio4(rot0);
    wire [3:0] p1 = prio4(rot1);
    wire [3:0] p2 = prio4(rot2);
    wire [3:0] p3 = prio4(rot3);

    // Map rotated priority bit back to physical requester index
    // ptr0: bit i -> id i ; ptr1: bit i -> id (i+1)&3 ; ptr2: (i+2)&3 ; ptr3: (i+3)&3
    wire [3:0] g0 = p0;
    wire [3:0] g1 = {p1[2], p1[1], p1[0], p1[3]};
    wire [3:0] g2 = {p2[1], p2[0], p2[3], p2[2]};
    wire [3:0] g3 = {p3[0], p3[3], p3[2], p3[1]};

    // 2-level mux tree over rr_ptr
    wire [3:0] rr_grant_lo = rr_ptr[0] ? g1 : g0;
    wire [3:0] rr_grant_hi = rr_ptr[0] ? g3 : g2;
    wire [3:0] rr_grant    = rr_ptr[1] ? rr_grant_hi : rr_grant_lo;

    // One-hot to binary id
    wire [1:0] rr_id = { rr_grant[3] | rr_grant[2], rr_grant[3] | rr_grant[1] };
    wire       rr_valid = |rr_grant;

    // ---- Starvation priority selection (balanced) ----
    wire [3:0] starv_grant;
    assign starv_grant[0] = starv_0;
    assign starv_grant[1] = starv_1 & ~starv_0;
    assign starv_grant[2] = starv_2 & ~starv_0 & ~starv_1;
    assign starv_grant[3] = starv_3 & ~starv_0 & ~starv_1 & ~starv_2;
    wire [1:0] starv_id = { starv_grant[3] | starv_grant[2], starv_grant[3] | starv_grant[1] };

    // ---- Next-state selection ----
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
            next_locked = |(starv_grant & lock_vec);
        end else begin
            next_grant  = rr_grant;
            next_id     = rr_id;
            next_vld    = rr_valid;
            next_locked = |(rr_grant & lock_vec);
        end
    end

    wire next_burst_en = |(next_grant & burst_vec);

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
