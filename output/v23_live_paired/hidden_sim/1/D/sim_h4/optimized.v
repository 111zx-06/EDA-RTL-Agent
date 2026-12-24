`timescale 1ns/1ps
// Iterative subtraction GCD unit with valid/ready handshake, zero-input edge
// behavior, and live output invert control.
module iter_gcd_unit (
    input  wire       clk,
    input  wire       rst,
    input  wire       req_valid,
    output wire       req_ready,
    input  wire [7:0] a_in,
    input  wire [7:0] b_in,
    input  wire       inv_out,
    output reg        resp_valid,
    input  wire       resp_ready,
    output wire [7:0] gcd_out
);
    reg       busy;
    reg [7:0] reg_a;
    reg [7:0] reg_b;
    reg [3:0] step_cnt;

    assign req_ready = (~busy) & (~resp_valid);

    wire b_zero = (reg_b == 8'd0);
    wire a_zero = (reg_a == 8'd0);
    wire done_now = busy & (b_zero | a_zero | (step_cnt == 4'd12));

    // ---- Shared subtract datapath: compute (reg_a - reg_b) and (reg_b - reg_a)
    // using one prefix-tree subtractor with operand swap selected by a_ge_b.
    // a_ge_b is derived from the same carry network (carry-out of a + ~b + 1).
    wire [7:0] b_inv = ~reg_b;
    wire [7:0] p0 = reg_a | b_inv;
    wire [7:0] g0 = reg_a & b_inv;

    // Sklansky-style 2-level prefix for 8-bit carry (cin = 1)
    // Level 1: group pairs
    wire [7:0] p1, g1;
    assign p1[0] = p0[0];
    assign g1[0] = g0[0];
    assign p1[1] = p0[1] & p0[0];
    assign g1[1] = g0[1] | (p0[1] & g0[0]);
    assign p1[2] = p0[2];
    assign g1[2] = g0[2];
    assign p1[3] = p0[3] & p0[2];
    assign g1[3] = g0[3] | (p0[3] & g0[2]);
    assign p1[4] = p0[4];
    assign g1[4] = g0[4];
    assign p1[5] = p0[5] & p0[4];
    assign g1[5] = g0[5] | (p0[5] & g0[4]);
    assign p1[6] = p0[6];
    assign g1[6] = g0[6];
    assign p1[7] = p0[7] & p0[6];
    assign g1[7] = g0[7] | (p0[7] & g0[6]);

    // Level 2: combine 2-bit groups into 4-bit and 8-bit prefixes
    wire [7:0] p2, g2;
    assign p2[0] = p1[0];
    assign g2[0] = g1[0];
    assign p2[1] = p1[1];
    assign g2[1] = g1[1];
    assign p2[2] = p1[2] & p1[1];
    assign g2[2] = g1[2] | (p1[2] & g1[1]);
    assign p2[3] = p1[3] & p1[1];
    assign g2[3] = g1[3] | (p1[3] & g1[1]);
    assign p2[4] = p1[4];
    assign g2[4] = g1[4];
    assign p2[5] = p1[5];
    assign g2[5] = g1[5];
    assign p2[6] = p1[6] & p1[5];
    assign g2[6] = g1[6] | (p1[6] & g1[5]);
    assign p2[7] = p1[7] & p1[5];
    assign g2[7] = g1[7] | (p1[7] & g1[5]);

    // Level 3: combine 4-bit groups into 8-bit prefixes
    wire [7:0] p3, g3;
    assign p3[0] = p2[0];
    assign g3[0] = g2[0];
    assign p3[1] = p2[1];
    assign g3[1] = g2[1];
    assign p3[2] = p2[2];
    assign g3[2] = g2[2];
    assign p3[3] = p2[3];
    assign g3[3] = g2[3];
    assign p3[4] = p2[4] & p2[3];
    assign g3[4] = g2[4] | (p2[4] & g2[3]);
    assign p3[5] = p2[5] & p2[3];
    assign g3[5] = g2[5] | (p2[5] & g2[3]);
    assign p3[6] = p2[6] & p2[3];
    assign g3[6] = g2[6] | (p2[6] & g2[3]);
    assign p3[7] = p2[7] & p2[3];
    assign g3[7] = g2[7] | (p2[7] & g2[3]);

    // Carry-in = 1 for subtraction (a + ~b + 1)
    wire [7:0] c;
    assign c[0] = 1'b1;
    assign c[1] = g3[0] | (p3[0] & 1'b1);
    assign c[2] = g3[1] | (p3[1] & 1'b1);
    assign c[3] = g3[2] | (p3[2] & 1'b1);
    assign c[4] = g3[3] | (p3[3] & 1'b1);
    assign c[5] = g3[4] | (p3[4] & 1'b1);
    assign c[6] = g3[5] | (p3[5] & 1'b1);
    assign c[7] = g3[6] | (p3[6] & 1'b1);
    wire cout = g3[7] | (p3[7] & 1'b1);

    // a_ge_b: carry-out of (a + ~b + 1) is 1 iff a >= b
    wire a_ge_b = cout;

    // Difference bits: sum = p0 ^ c (since a ^ ~b = ~(a ^ b) = p0 ^ g0 ... use a ^ b_inv ^ c)
    wire [7:0] diff_ab = (reg_a ^ b_inv) ^ c;

    // diff_ba = -(diff_ab) when a != b; but we need exact reg_b - reg_a.
    // Compute directly via negation: reg_b - reg_a = ~diff_ab + 1 when a_ge_b==0.
    // Use two's complement: diff_ba = ~diff_ab + 1.
    wire [7:0] diff_ba = (~diff_ab) + 8'd1;

    wire [7:0] raw_res = a_zero ? reg_b : reg_a;
    assign gcd_out = inv_out ? (~raw_res) : raw_res;

    always @(posedge clk) begin
        if (rst) begin
            busy       <= 1'b0;
            reg_a      <= 8'd0;
            reg_b      <= 8'd0;
            step_cnt   <= 4'd0;
            resp_valid <= 1'b0;
        end else begin
            if (req_valid && req_ready) begin
                busy       <= 1'b1;
                reg_a      <= a_in;
                reg_b      <= b_in;
                step_cnt   <= 4'd0;
                resp_valid <= 1'b0;
            end else if (busy) begin
                if (done_now) begin
                    busy       <= 1'b0;
                    resp_valid <= 1'b1;
                end else begin
                    step_cnt <= step_cnt + 4'd1;
                    if (a_ge_b) begin
                        reg_a <= diff_ab;
                    end else begin
                        reg_b <= diff_ba;
                    end
                end
            end else if (resp_valid && resp_ready) begin
                resp_valid <= 1'b0;
            end
        end
    end
endmodule
