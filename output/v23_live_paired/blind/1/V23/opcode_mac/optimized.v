`timescale 1ns/1ps
// Blind sequential circuit: multi-opcode ALU with compact 4x4 partial-product
// multiply-accumulate, saturation, carry/zero/neg flags, clear, and hold control.
module opcode_mac (
    input  wire        clk,
    input  wire        rst_n,
    input  wire        en_i,
    input  wire        stall_i,
    input  wire        clr_acc_i,
    input  wire        in_vld_i,
    input  wire        sat_en_i,
    input  wire [2:0]  opcode_i,
    input  wire [7:0]  op_a_i,
    input  wire [7:0]  op_b_i,
    output reg  [11:0] acc_o,
    output reg  [11:0] res_o,
    output reg         out_vld_o,
    output reg         carry_o,
    output reg         zero_o,
    output reg         neg_o,
    output reg         sat_o,
    output wire        observed
);
    // Stage 1 capture registers
    reg        vld_s1;
    reg        clr_s1;
    reg        sat_s1;
    reg [2:0]  op_s1;
    reg [7:0]  a_s1;
    reg [7:0]  b_s1;

    wire advance = en_i && (!stall_i);

    always @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin
            vld_s1 <= 1'b0;
            clr_s1 <= 1'b0;
        end else if (advance) begin
            vld_s1 <= in_vld_i;
            clr_s1 <= clr_acc_i;
        end
    end

    // Payload registers: only consumed when vld_s1 is set, so no reset needed.
    always @(posedge clk) begin
        if (advance && in_vld_i) begin
            sat_s1 <= sat_en_i;
            op_s1  <= opcode_i;
            a_s1   <= op_a_i;
            b_s1   <= op_b_i;
        end
    end

    // Compact 4x4 unsigned partial-product multiplier on low nibbles
    wire [3:0] mul_a = a_s1[3:0];
    wire [3:0] mul_b = b_s1[3:0];
    wire [7:0] pp0 = mul_b[0] ? {4'b0000, mul_a}       : 8'd0;
    wire [7:0] pp1 = mul_b[1] ? {3'b000, mul_a, 1'b0}  : 8'd0;
    wire [7:0] pp2 = mul_b[2] ? {2'b00, mul_a, 2'b00}  : 8'd0;
    wire [7:0] pp3 = mul_b[3] ? {1'b0, mul_a, 3'b000}  : 8'd0;
    wire [7:0] prod_lo = (pp0 + pp1) + (pp2 + pp3);

    // ALU operand extensions
    wire [12:0] a_ext   = {5'b00000, a_s1};
    wire [12:0] b_ext   = {5'b00000, b_s1};
    wire [12:0] acc_ext = {1'b0, acc_o};
    wire [12:0] prd_ext = {5'b00000, prod_lo};

    // Shared adder/subtractor: one 13-bit add/sub datapath
    reg  [12:0] add_lhs;
    reg  [12:0] add_rhs;
    reg         add_sub;
    reg         is_mac_op;
    reg         is_sub_op;
    reg  [12:0] alu_wide;
    reg  [12:0] next_acc_wide;

    always @(*) begin
        add_lhs       = a_ext;
        add_rhs       = b_ext;
        add_sub       = 1'b0;
        is_mac_op     = 1'b0;
        is_sub_op     = 1'b0;
        alu_wide      = 13'd0;
        next_acc_wide = acc_ext;

        case (op_s1)
            3'b000: begin
                add_lhs = a_ext;
                add_rhs = b_ext;
                add_sub = 1'b0;
            end
            3'b001: begin
                add_lhs   = a_ext;
                add_rhs   = b_ext;
                add_sub   = 1'b1;
                is_sub_op = 1'b1;
            end
            3'b010: begin
                alu_wide = {5'b00000, (a_s1 ^ b_s1)};
            end
            3'b011: begin
                alu_wide = {5'b00000, (a_s1 & b_s1)};
            end
            3'b100: begin
                alu_wide = prd_ext;
            end
            3'b101: begin
                add_lhs   = acc_ext;
                add_rhs   = prd_ext;
                add_sub   = 1'b0;
                is_mac_op = 1'b1;
            end
            3'b110: begin
                add_lhs   = acc_ext;
                add_rhs   = a_ext;
                add_sub   = 1'b0;
                is_mac_op = 1'b1;
            end
            default: begin
                add_lhs   = acc_ext;
                add_rhs   = b_ext;
                add_sub   = 1'b1;
                is_mac_op = 1'b1;
                is_sub_op = 1'b1;
            end
        endcase

        if (op_s1 == 3'b000 || op_s1 == 3'b001 || op_s1 == 3'b101 ||
            op_s1 == 3'b110 || op_s1 == 3'b111) begin
            alu_wide = add_sub ? (add_lhs - add_rhs) : (add_lhs + add_rhs);
            if (is_mac_op)
                next_acc_wide = alu_wide;
        end
    end

    // Saturation and flag generation
    reg [11:0] res_clamped;
    reg [11:0] acc_clamped;
    reg        sat_comb;
    reg        carry_comb;

    always @(*) begin
        res_clamped = alu_wide[11:0];
        acc_clamped = next_acc_wide[11:0];
        sat_comb    = 1'b0;
        carry_comb  = alu_wide[12];

        if (sat_s1) begin
            if (is_sub_op && alu_wide[12]) begin
                res_clamped = 12'h000;
                sat_comb    = 1'b1;
                if (is_mac_op)
                    acc_clamped = 12'h000;
            end else if ((!is_sub_op) && alu_wide[12]) begin
                res_clamped = 12'hFFF;
                sat_comb    = 1'b1;
                if (is_mac_op)
                    acc_clamped = 12'hFFF;
            end
        end
    end

    // Balanced zero detection
    wire [5:0] z_pair = res_clamped[11:0] | {res_clamped[10:0], 1'b0};
    wire [2:0] z_quad = z_pair[5:0] | {z_pair[4:0], 1'b0};
    wire       zero_comb = ~(|res_clamped);
    wire       neg_comb  = res_clamped[11];

    always @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin
            acc_o     <= 12'd0;
            res_o     <= 12'd0;
            out_vld_o <= 1'b0;
            carry_o   <= 1'b0;
            zero_o    <= 1'b1;
            neg_o     <= 1'b0;
            sat_o     <= 1'b0;
        end else if (advance) begin
            out_vld_o <= vld_s1;
            if (clr_s1) begin
                acc_o   <= 12'd0;
                res_o   <= 12'd0;
                carry_o <= 1'b0;
                zero_o  <= 1'b1;
                neg_o   <= 1'b0;
                sat_o   <= 1'b0;
            end else if (vld_s1) begin
                res_o   <= res_clamped;
                carry_o <= carry_comb;
                zero_o  <= zero_comb;
                neg_o   <= neg_comb;
                sat_o   <= sat_comb;
                if (is_mac_op) begin
                    acc_o <= acc_clamped;
                end
            end
        end
    end

    // Lightweight combinational observability port
    assign observed = out_vld_o ^ carry_o ^ zero_o ^ neg_o ^ sat_o ^ res_o[0];
endmodule
