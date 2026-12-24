`timescale 1ns/1ps
// Blind sequential circuit: parameterized multi-stage fixed-point arithmetic pipeline.
// Supports stall hold, rounding mode selection, optional saturation, and per-stage valid bits.
module pipeline_arithmetic #(
    parameter W = 12
) (
    input  wire         clk,
    input  wire         rst_n,
    input  wire         in_vld,
    input  wire         stall_i,
    input  wire         round_mode_i,
    input  wire         sub_mode_i,
    input  wire         sat_en_i,
    input  wire [W-1:0] op_a,
    input  wire [W-1:0] op_b,
    output reg          out_vld,
    output reg  [W-1:0] out_data,
    output reg          sat_flag,
    output reg          ovf_flag,
    output wire         observed
);
    // Stage 1: input registration and control alignment
    reg         vld_s1;
    reg         rmode_s1;
    reg         sub_s1;
    reg         sat_s1;
    reg [W-1:0] a_s1;
    reg [W-1:0] b_s1;

    // Stage 2: widened add/sub result before rounding and clamping
    reg         vld_s2;
    reg         rmode_s2;
    reg         sat_s2;
    reg [W:0]   raw_s2;
    reg         carry_s2;
    reg         sign_a_s2;
    reg         sign_b_s2;
    reg         sub_s2;

    // Stage 1 combinational next values
    wire pipe_en = !stall_i;

    always @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin
            vld_s1   <= 1'b0;
            rmode_s1 <= 1'b0;
            sub_s1   <= 1'b0;
            sat_s1   <= 1'b0;
            a_s1     <= {W{1'b0}};
            b_s1     <= {W{1'b0}};
        end else if (pipe_en) begin
            vld_s1 <= in_vld;
            if (in_vld) begin
                rmode_s1 <= round_mode_i;
                sub_s1   <= sub_mode_i;
                sat_s1   <= sat_en_i;
                a_s1     <= op_a;
                b_s1     <= op_b;
            end
        end
    end

    // Stage 2: fixed-point add/sub with explicit guard/carry bit
    wire [W:0] a_ext = {1'b0, a_s1};
    wire [W:0] b_ext = {1'b0, b_s1};
    reg  [W:0] sum_comb;
    reg        ovf_comb;

    always @(*) begin
        if (sub_s1) begin
            sum_comb = a_ext - b_ext;
            ovf_comb = (a_s1[W-1] != b_s1[W-1]) && (sum_comb[W-1] != a_s1[W-1]);
        end else begin
            sum_comb = a_ext + b_ext;
            ovf_comb = (a_s1[W-1] == b_s1[W-1]) && (sum_comb[W-1] != a_s1[W-1]);
        end
    end

    always @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin
            vld_s2    <= 1'b0;
            rmode_s2  <= 1'b0;
            sat_s2    <= 1'b0;
            raw_s2    <= {(W + 1){1'b0}};
            carry_s2  <= 1'b0;
            sign_a_s2 <= 1'b0;
            sign_b_s2 <= 1'b0;
            sub_s2    <= 1'b0;
        end else if (pipe_en) begin
            vld_s2 <= vld_s1;
            if (vld_s1) begin
                rmode_s2  <= rmode_s1;
                sat_s2    <= sat_s1;
                raw_s2    <= sum_comb;
                carry_s2  <= sum_comb[W];
                sign_a_s2 <= a_s1[W-1];
                sign_b_s2 <= b_s1[W-1];
                sub_s2    <= sub_s1;
            end
        end
    end

    // Stage 3: optional fixed-point rounding (divide-by-2 with round-half-up)
    wire [W-1:0] trunc_half = raw_s2[W:1];
    wire         round_bit  = raw_s2[0];
    wire         sticky_inc = rmode_s2 & round_bit;
    wire [W:0]   rounded_w  = {1'b0, trunc_half} + {{W{1'b0}}, sticky_inc};

    wire         unsigned_ovf = carry_s2 & (~sub_s2);
    wire         signed_ovf_c = sub_s2
                              ? ((sign_a_s2 != sign_b_s2) && (raw_s2[W-1] != sign_a_s2))
                              : ((sign_a_s2 == sign_b_s2) && (raw_s2[W-1] != sign_a_s2));
    wire         raw_borrow   = sub_s2 & carry_s2;

    reg [W-1:0] final_data;
    reg         final_sat;
    reg         final_ovf;

    wire [W-1:0] max_val = {W{1'b1}};
    wire [W-1:0] min_val = {W{1'b0}};
    wire [W-1:0] full_sum_lo = raw_s2[W-1:0];

    always @(*) begin
        final_data = full_sum_lo;
        final_sat  = 1'b0;
        final_ovf  = unsigned_ovf | raw_borrow | signed_ovf_c;

        if (rmode_s2) begin
            // Rounded scaled output path
            if (sat_s2 && rounded_w[W]) begin
                final_data = max_val;
                final_sat  = 1'b1;
            end else begin
                final_data = rounded_w[W-1:0];
                final_sat  = 1'b0;
            end
        end else if (sat_s2) begin
            // Unscaled saturating output path
            if (raw_borrow) begin
                final_data = min_val;
                final_sat  = 1'b1;
            end else if (unsigned_ovf) begin
                final_data = max_val;
                final_sat  = 1'b1;
            end else begin
                final_data = full_sum_lo;
                final_sat  = 1'b0;
            end
        end else begin
            final_data = full_sum_lo;
            final_sat  = 1'b0;
        end
    end

    always @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin
            out_vld  <= 1'b0;
            out_data <= {W{1'b0}};
            sat_flag <= 1'b0;
            ovf_flag <= 1'b0;
        end else if (pipe_en) begin
            out_vld <= vld_s2;
            if (vld_s2) begin
                out_data <= final_data;
                sat_flag <= final_sat;
                ovf_flag <= final_ovf;
            end
        end
    end

    // Lightweight combinational observability summary
    assign observed = out_vld ^ sat_flag ^ ovf_flag ^ out_data[0] ^ out_data[W-1];
endmodule
