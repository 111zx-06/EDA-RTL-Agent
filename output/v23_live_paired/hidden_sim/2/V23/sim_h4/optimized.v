`timescale 1ns/1ps
// Iterative subtraction GCD unit with valid/ready handshake, zero-input edge
// behavior and live output invert control.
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

    // Single shared subtractor: diff = reg_a - reg_b, borrow = (reg_a < reg_b).
    wire [8:0] sub_ab  = {1'b0, reg_a} - {1'b0, reg_b};
    wire [7:0] diff_ab = sub_ab[7:0];
    wire       a_ge_b  = ~sub_ab[8];

    // reg_b - reg_a is the two's-complement negation of the same difference.
    wire [7:0] diff_ba = (~diff_ab) + 8'd1;

    wire b_zero = (reg_b == 8'd0);
    wire a_zero = (reg_a == 8'd0);
    wire done_now = busy & (b_zero | a_zero | (step_cnt == 4'd12));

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
