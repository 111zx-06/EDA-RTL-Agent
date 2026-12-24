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

    // 4x4 partial-product multiplier on low nibbles
    wire [3:0] mul_a = a_s1[3:0];
    wire [3:0] mul_b = b_s1[3:0];
    wire [7:0] pp0 = mul_b[0] ? {4'b0000, mul_a}       : 8'd0;
    wire [7:0] pp1 = mul_b[1] ? {3'b000, mul_a, 1'b0}  : 8'd0;
    wire [7:0] pp2 = mul_b[2] ? {2'b00, mul_a, 2'b00}  : 8'd0;
    wire [7:0] pp3 = mul_b[3] ? {1'b0, mul_a, 3'b000}  : 8'd0;
    wire [7:0] prod_lo = (pp0 + pp1) + (pp2 + pp3);

    // Shared 13-bit add/sub core
    wire [12:0] a_ext   = {5'b00000, a_s1};
    wire [12:0] b_ext   = {5'b00000, b_s1};
    wire [12:0] acc_ext = {1'b0, acc_o};
    wire [12:0] prd_ext = {5'b00000, prod_lo};

    reg [12:0] add_lhs;
    reg [12:0] add_rhs;
    reg        add_sub;
    reg        is_mac_op;
    reg        is_sub_op;
    reg        is_logic_op;
    reg [7:0]  logic_res;

    always @(*) begin
        add_lhs     = a_ext;
        add_rhs     = b_ext;
        add_sub     = 1'b0;
        is_mac_op   = 1'b0;
        is_sub_op   = 1'b0;
        is_logic_op = 1'b0;
        logic_res   = 8'd0;

        case (op_s1)
            3'b000: begin
                add_lhs = a_ext;
                add_rhs = b_ext;
            end
            3'b001: begin
                add_lhs   = a_ext;
                add_rhs   = b_ext;
                add_sub   = 1'b1;
                is_sub_op = 1'b1;
            end
            3'b010: begin
                is_logic_op = 1'b1;
                logic_res   = a_s1 ^ b_s1;
            end
            3'b011: begin
                is_logic_op = 1'b1;
                logic_res   = a_s1 & b_s1;
            end
            3'b100: begin
                add_lhs = prd_ext;
                add_rhs = 13'd0;
            end
            3'b101: begin
                add_lhs   = acc_ext;
                add_rhs   = prd_ext;
                is_mac_op = 1'b1;
            end
            3'b110: begin
                add_lhs   = acc_ext;
                add_rhs   = a_ext;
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
    end

    // Carry-select 13-bit add/sub: split into low 6 bits and high 7 bits.
    // For subtraction, add_sub=1 => add_lhs + ~add_rhs + 1.
    wire [12:0] rhs_eff = add_sub ? ~add_rhs : add_rhs;
    wire        cin     = add_sub;

    // Low 6-bit chunk
    wire [6:0]  lo_sum  = {1'b0, add_lhs[5:0]} + {1'b0, rhs_eff[5:0]} + {6'b0, cin};
    wire        lo_cout = lo_sum[6];

    // High 7-bit chunk precomputed for both carry-in values
    wire [7:0]  hi_sum0 = {1'b0, add_lhs[12:6]} + {1'b0, rhs_eff[12:6]};
    wire [7:0]  hi_sum1 = {1'b0, add_lhs[12:6]} + {1'b0, rhs_eff[12:6]} + 8'd1;
    wire [7:0]  hi_sum  = lo_cout ? hi_sum1 : hi_sum0;

    wire [12:0] add_result = {hi_sum[6:0], lo_sum[5:0]};
    wire [12:0] alu_wide   = is_logic_op ? {5'b00000, logic_res} : add_result;

    wire [12:0] next_acc_wide = is_mac_op ? alu_wide : acc_ext;

    // Saturation (parallel clamp mux, no serial dependency on zero detect)
    wire        sat_hit   = sat_s1 && alu_wide[12];
    wire [11:0] sat_val   = is_sub_op ? 12'h000 : 12'hFFF;
    wire [11:0] res_clamped = sat_hit ? sat_val : alu_wide[11:0];
    wire [11:0] acc_clamped = (sat_hit && is_mac_op) ? sat_val : next_acc_wide[11:0];
    wire        sat_comb    = sat_hit;
    wire        carry_comb  = alu_wide[12];

    // Balanced zero-detect on the clamped result
    wire zero_comb = ~(|res_clamped);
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
