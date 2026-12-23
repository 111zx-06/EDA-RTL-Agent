`timescale 1ns/1ps
// Iterative GCD unit: carry-select subtractor (4-bit blocks with parallel
// precomputation) and pruned state (busy derived; step_cnt width trimmed).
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
    reg [7:0] reg_a;
    reg [7:0] reg_b;
    reg [3:0] step_cnt;

    reg busy;

    assign req_ready = (~busy) & (~resp_valid);

    // Carry-select subtractor: compute both borrow-in cases per 4-bit block.
    wire [3:0] lo0 = reg_a[3:0] - reg_b[3:0];
    wire       lo_c0 = (reg_a[3:0] < reg_b[3:0]);

    wire [3:0] hi0_c0 = reg_a[7:4] - reg_b[7:4];
    wire [3:0] hi0_c1 = reg_a[7:4] - reg_b[7:4] - 4'd1;

    wire [7:0] diff_ab = {lo_c0 ? hi0_c1 : hi0_c0, lo0};

    // a >= b is exactly the borrow-out of a - b.
    wire a_ge_b = (reg_a[7:4] > reg_b[7:4]) |
                  ((reg_a[7:4] == reg_b[7:4]) & ~lo_c0);

    // b - a = -(a - b), computed as two's complement of the shared difference.
    wire [7:0] diff_ba = ~diff_ab + 8'd1;

    wire b_zero = ~(|reg_b);
    wire a_zero = ~(|reg_a);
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
