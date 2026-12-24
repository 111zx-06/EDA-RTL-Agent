`timescale 1ns/1ps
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
            sat_s1 <= 1'b0;
            op_s1  <= 3'd0;
            a_s1   <= 8'd0;
            b_s1   <= 8'd0;
        end else if (advance) begin
            vld_s1 <= in_vld_i;
            clr_s1 <= clr_acc_i;
            if (in_vld_i) begin
                sat_s1 <= sat_en_i;
                op_s1  <= opcode_i;
                a_s1   <= op_a_i;
                b_s1   <= op_b_i;
            end
        end
    end

    // Compact 4x4 unsigned partial-product multiplier on low nibbles
    wire [3:0] mul_a = a_s1[3:0];
    wire [3:0] mul_b = b_s1[3:0];
    wire [7:0] pp0 = mul_b[0] ? {4'b0000, mul_a}       : 8'd0;
    wire [7:0] pp1 = mul_b[1] ? {3'b000, mul_a, 1'b0}  : 8'd0;
    wire [7:0] pp2 = mul_b[2] ? {2'b00, mul_a, 2'b00}  : 8'd0;
    wire [7:0] pp3 = mul_b[3] ? {1'b0, mul_a, 3'b000}  : 8'd0;
    // Balanced reduction tree
    wire [7:0] pp01 = pp0 + pp1;
    wire [7:0] pp23 = pp2 + pp3;
    wire [7:0] prod_lo = pp01 + pp23;

    // Shared 12-bit adder with explicit carry-out
    reg  [11:0] add_a;
    reg  [11:0] add_b;
    reg         add_sub;
    reg         is_mac_op;
    reg         is_sub_op;
    reg         use_acc;

    always @(*) begin
        add_a     = 12'd0;
        add_b     = 12'd0;
        add_sub   = 1'b0;
        is_mac_op = 1'b0;
        is_sub_op = 1'b0;
        use_acc   = 1'b0;

        case (op_s1)
            3'b000: begin
                add_a = {4'b0000, a_s1};
                add_b = {4'b0000, b_s1};
            end
            3'b001: begin
                add_a     = {4'b0000, a_s1};
                add_b     = {4'b0000, b_s1};
                add_sub   = 1'b1;
                is_sub_op = 1'b1;
            end
            3'b010: begin
                add_a = {4'b0000, (a_s1 ^ b_s1)};
                add_b = 12'd0;
            end
            3'b011: begin
                add_a = {4'b0000, (a_s1 & b_s1)};
                add_b = 12'd0;
            end
            3'b100: begin
                add_a = {4'b0000, prod_lo};
                add_b = 12'd0;
            end
            3'b101: begin
                add_a     = acc_o;
                add_b     = {4'b0000, prod_lo};
                is_mac_op = 1'b1;
                use_acc   = 1'b1;
            end
            3'b110: begin
                add_a     = acc_o;
                add_b     = {4'b0000, a_s1};
                is_mac_op = 1'b1;
                use_acc   = 1'b1;
            end
            default: begin
                add_a     = acc_o;
                add_b     = {4'b0000, b_s1};
                add_sub   = 1'b1;
                is_mac_op = 1'b1;
                is_sub_op = 1'b1;
                use_acc   = 1'b1;
            end
        endcase
    end

    wire [12:0] add_b_eff = add_sub ? (~{1'b0, add_b} + 13'd1) : {1'b0, add_b};
    wire [12:0] alu_wide  = {1'b0, add_a} + add_b_eff;

    // Saturation and flag generation
    reg [11:0] res_clamped;
    reg [11:0] acc_clamped;
    reg        sat_comb;
    reg        carry_comb;

    always @(*) begin
        res_clamped = alu_wide[11:0];
        acc_clamped = alu_wide[11:0];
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

    wire zero_comb = (res_clamped == 12'd0);
    wire neg_comb  = res_clamped[11];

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

    assign observed = out_vld_o ^ carry_o ^ zero_o ^ neg_o ^ sat_o ^ res_o[0];
endmodule
