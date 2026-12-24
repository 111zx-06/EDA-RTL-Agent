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
    // Split point for carry-select adder (low half / high half)
    localparam integer OPT_SPLIT = (W + 1) / 2;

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
    reg         ovf_s2;
    reg         sub_s2;

    wire pipe_en = !stall_i;

    // Stage 1 registers: valid bit reset; data regs masked by vld_s1 (no reset needed)
    always @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin
            vld_s1 <= 1'b0;
        end else if (pipe_en) begin
            vld_s1 <= in_vld;
        end
    end

    always @(posedge clk) begin
        if (pipe_en && in_vld) begin
            rmode_s1 <= round_mode_i;
            sub_s1   <= sub_mode_i;
            sat_s1   <= sat_en_i;
            a_s1     <= op_a;
            b_s1     <= op_b;
        end
    end

    // Stage 2 combinational: carry-select add/sub with folded overflow detection
    wire [W:0] a_ext = {1'b0, a_s1};
    wire [W:0] b_ext = {1'b0, b_s1};
    wire [W:0] b_eff = sub_s1 ? ~b_ext : b_ext;
    wire       cin   = sub_s1;

    // Low half sum (with carry-in)
    wire [OPT_SPLIT-1:0] lo_a = a_ext[OPT_SPLIT-1:0];
    wire [OPT_SPLIT-1:0] lo_b = b_eff[OPT_SPLIT-1:0];
    wire [OPT_SPLIT:0]   lo_sum = {1'b0, lo_a} + {1'b0, lo_b} + {{OPT_SPLIT{1'b0}}, cin};
    wire                 lo_cout = lo_sum[OPT_SPLIT];

    // High half: precompute both carry-in variants in parallel
    wire [W-OPT_SPLIT:0] hi_a = a_ext[W:OPT_SPLIT];
    wire [W-OPT_SPLIT:0] hi_b = b_eff[W:OPT_SPLIT];
    wire [W-OPT_SPLIT+1:0] hi_sum0 = {1'b0, hi_a} + {1'b0, hi_b};
    wire [W-OPT_SPLIT+1:0] hi_sum1 = {1'b0, hi_a} + {1'b0, hi_b} + {{(W-OPT_SPLIT+1){1'b0}}, 1'b1};
    wire [W-OPT_SPLIT+1:0] hi_sum  = lo_cout ? hi_sum1 : hi_sum0;

    wire [W:0] sum_comb = {hi_sum[W-OPT_SPLIT:0], lo_sum[OPT_SPLIT-1:0]};

    // Overflow detection (matches Gold semantics exactly)
    wire ovf_add = (a_s1[W-1] == b_s1[W-1]) && (sum_comb[W-1] != a_s1[W-1]);
    wire ovf_sub = (a_s1[W-1] != b_s1[W-1]) && (sum_comb[W-1] != a_s1[W-1]);
    wire ovf_comb = sub_s1 ? ovf_sub : ovf_add;

    // Stage 2 registers: valid bit reset; data regs masked by vld_s2 (no reset needed)
    always @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin
            vld_s2 <= 1'b0;
        end else if (pipe_en) begin
            vld_s2 <= vld_s1;
        end
    end

    always @(posedge clk) begin
        if (pipe_en && vld_s1) begin
            rmode_s2 <= rmode_s1;
            sat_s2   <= sat_s1;
            raw_s2   <= sum_comb;
            ovf_s2   <= ovf_comb;
            sub_s2   <= sub_s1;
        end
    end

    // Stage 3: rounding + saturation, restructured as flat mux tree
    wire [W-1:0] trunc_half = raw_s2[W:1];
    wire         round_bit  = raw_s2[0];
    wire         sticky_inc = rmode_s2 & round_bit;
    wire [W:0]   rounded_w  = {1'b0, trunc_half} + {{W{1'b0}}, sticky_inc};

    wire         carry_s2     = raw_s2[W];
    wire         unsigned_ovf = carry_s2 & (~sub_s2);
    wire         raw_borrow   = sub_s2 & carry_s2;

    wire [W-1:0] max_val     = {W{1'b1}};
    wire [W-1:0] min_val     = {W{1'b0}};
    wire [W-1:0] full_sum_lo = raw_s2[W-1:0];

    wire         round_sat   = rmode_s2 & sat_s2 & rounded_w[W];
    wire         sat_borrow  = (~rmode_s2) & sat_s2 & raw_borrow;
    wire         sat_ovf     = (~rmode_s2) & sat_s2 & (~raw_borrow) & unsigned_ovf;

    wire [W-1:0] final_data =
        round_sat  ? max_val :
        sat_borrow ? min_val :
        sat_ovf    ? max_val :
        rmode_s2   ? rounded_w[W-1:0] :
                     full_sum_lo;

    wire final_sat = round_sat | sat_borrow | sat_ovf;
    wire final_ovf = unsigned_ovf | raw_borrow | ovf_s2;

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
