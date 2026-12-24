`timescale 1ns/1ps
module pipe_mac_alu #(
    parameter W = 16
) (
    input  wire         clk_i,
    input  wire         arst_n,
    input  wire         in_vld,
    input  wire [1:0]   op_sel,
    input  wire         use_acc,
    input  wire [W-1:0] op_a,
    input  wire [W-1:0] op_b,
    output reg          out_vld,
    output reg  [W-1:0] out_sum,
    output reg          out_ovf
);
    // Stage 1 registers
    reg         vld_s1;
    reg [1:0]   op_s1;
    reg         acc_s1;
    reg [W-1:0] a_s1;
    reg [W-1:0] b_s1;

    // Stage 2 registers
    reg         vld_s2;
    reg         acc_s2;
    reg [W-1:0] res_s2;
    reg         ovf_s2;

    // Running accumulator register
    reg [W-1:0] acc_reg;

    // Stage 1: capture operands
    always @(posedge clk_i or negedge arst_n) begin
        if (!arst_n) begin
            vld_s1 <= 1'b0;
            op_s1  <= 2'd0;
            acc_s1 <= 1'b0;
            a_s1   <= {W{1'b0}};
            b_s1   <= {W{1'b0}};
        end else begin
            vld_s1 <= in_vld;
            if (in_vld) begin
                op_s1  <= op_sel;
                acc_s1 <= use_acc;
                a_s1   <= op_a;
                b_s1   <= op_b;
            end
        end
    end

    // Stage 2 combinational ALU: single shared adder with operand pre-muxing
    // op 00: a + b
    // op 01: a - b      = a + ~b + 1
    // op 10: (a^b) + 1
    // op 11: (a&b) + (a|b)
    reg [W-1:0] add_x;
    reg [W-1:0] add_y;
    reg         add_cin;
    always @(*) begin
        case (op_s1)
            2'b00: begin
                add_x   = a_s1;
                add_y   = b_s1;
                add_cin = 1'b0;
            end
            2'b01: begin
                add_x   = a_s1;
                add_y   = ~b_s1;
                add_cin = 1'b1;
            end
            2'b10: begin
                add_x   = a_s1 ^ b_s1;
                add_y   = {W{1'b0}};
                add_cin = 1'b1;
            end
            default: begin
                add_x   = a_s1 & b_s1;
                add_y   = a_s1 | b_s1;
                add_cin = 1'b0;
            end
        endcase
    end

    wire [W:0] alu_sum  = {1'b0, add_x} + {1'b0, add_y} + {{W{1'b0}}, add_cin};
    wire [W:0] alu_wide = (op_s1 == 2'b01) ? {~alu_sum[W], alu_sum[W-1:0]} : alu_sum;

    always @(posedge clk_i or negedge arst_n) begin
        if (!arst_n) begin
            vld_s2 <= 1'b0;
            acc_s2 <= 1'b0;
            res_s2 <= {W{1'b0}};
            ovf_s2 <= 1'b0;
        end else begin
            vld_s2 <= vld_s1;
            acc_s2 <= acc_s1;
            res_s2 <= alu_wide[W-1:0];
            ovf_s2 <= alu_wide[W];
        end
    end

    // Stage 3: optional accumulation & output register
    wire [W:0] acc_sum = {1'b0, acc_reg} + {1'b0, res_s2};

    always @(posedge clk_i or negedge arst_n) begin
        if (!arst_n) begin
            out_vld <= 1'b0;
            out_sum <= {W{1'b0}};
            out_ovf <= 1'b0;
            acc_reg <= {W{1'b0}};
        end else begin
            out_vld <= vld_s2;
            if (vld_s2) begin
                if (acc_s2) begin
                    acc_reg <= acc_sum[W-1:0];
                    out_sum <= acc_sum[W-1:0];
                    out_ovf <= ovf_s2 | acc_sum[W];
                end else begin
                    acc_reg <= res_s2;
                    out_sum <= res_s2;
                    out_ovf <= ovf_s2;
                end
            end
        end
    end
endmodule
