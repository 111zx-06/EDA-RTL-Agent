module verified_adder_64bit
#(
    parameter DATA_WIDTH = 64,
    parameter STG_WIDTH = 16
)
(
    input clk,
    input rst_n,
    input i_en,
    input [DATA_WIDTH-1:0] adda,
    input [DATA_WIDTH-1:0] addb,
    output [DATA_WIDTH:0] result,
    output reg o_en
);
    localparam integer rtlo_W = STG_WIDTH;
    // Widths are local to a lane, including when module parameters change.
    localparam integer rtlo_L = (rtlo_W >= 6) ? (rtlo_W / 3) : 1;
    localparam integer rtlo_H = (rtlo_W >= 6) ? (rtlo_W - 2*rtlo_L) : 1;
    localparam integer rtlo_K = (rtlo_W >= 4) ? (rtlo_W / 2 + 1) : 1;

    reg [2:0] rtlo_valid;
    reg [4*rtlo_W:0] rtlo_result;
    assign result = rtlo_result;
    wire [rtlo_W-1:0] a1 = adda[STG_WIDTH-1:0];
    wire [rtlo_W-1:0] b1 = addb[STG_WIDTH-1:0];
    wire [rtlo_W:0] rtlo_pre_0;
    generate if (rtlo_W >= 6) begin : rtlo_add_0
        wire [rtlo_L:0] lo = a1[rtlo_L-1:0] + b1[rtlo_L-1:0];
        wire [rtlo_L:0] m0 = a1[2*rtlo_L-1:rtlo_L] + b1[2*rtlo_L-1:rtlo_L];
        wire [rtlo_L:0] m1 = a1[2*rtlo_L-1:rtlo_L] + b1[2*rtlo_L-1:rtlo_L] + 1'b1;
        wire [rtlo_H:0] h0 = a1[rtlo_W-1:2*rtlo_L] + b1[rtlo_W-1:2*rtlo_L];
        wire [rtlo_H:0] h1 = a1[rtlo_W-1:2*rtlo_L] + b1[rtlo_W-1:2*rtlo_L] + 1'b1;
        wire mc = lo[rtlo_L] ? m1[rtlo_L] : m0[rtlo_L];
        assign rtlo_pre_0 = {mc ? h1 : h0, lo[rtlo_L] ? m1[rtlo_L-1:0] : m0[rtlo_L-1:0], lo[rtlo_L-1:0]};
    end else begin : rtlo_add_p_0
        assign rtlo_pre_0 = {1'b0, a1} + {1'b0, b1};
    end endgenerate
    wire [rtlo_W-1:0] a2 = adda[STG_WIDTH*2-1:16];
    wire [rtlo_W-1:0] b2 = addb[STG_WIDTH*2-1:16];
    wire [rtlo_W:0] rtlo_pre_1;
    generate if (rtlo_W >= 6) begin : rtlo_add_1
        wire [rtlo_L:0] lo = a2[rtlo_L-1:0] + b2[rtlo_L-1:0];
        wire [rtlo_L:0] m0 = a2[2*rtlo_L-1:rtlo_L] + b2[2*rtlo_L-1:rtlo_L];
        wire [rtlo_L:0] m1 = a2[2*rtlo_L-1:rtlo_L] + b2[2*rtlo_L-1:rtlo_L] + 1'b1;
        wire [rtlo_H:0] h0 = a2[rtlo_W-1:2*rtlo_L] + b2[rtlo_W-1:2*rtlo_L];
        wire [rtlo_H:0] h1 = a2[rtlo_W-1:2*rtlo_L] + b2[rtlo_W-1:2*rtlo_L] + 1'b1;
        wire mc = lo[rtlo_L] ? m1[rtlo_L] : m0[rtlo_L];
        assign rtlo_pre_1 = {mc ? h1 : h0, lo[rtlo_L] ? m1[rtlo_L-1:0] : m0[rtlo_L-1:0], lo[rtlo_L-1:0]};
    end else begin : rtlo_add_p_1
        assign rtlo_pre_1 = {1'b0, a2} + {1'b0, b2};
    end endgenerate
    wire [rtlo_W-1:0] a3 = adda[STG_WIDTH*3-1:32];
    wire [rtlo_W-1:0] b3 = addb[STG_WIDTH*3-1:32];
    wire [rtlo_W:0] rtlo_pre_2;
    generate if (rtlo_W >= 6) begin : rtlo_add_2
        wire [rtlo_L:0] lo = a3[rtlo_L-1:0] + b3[rtlo_L-1:0];
        wire [rtlo_L:0] m0 = a3[2*rtlo_L-1:rtlo_L] + b3[2*rtlo_L-1:rtlo_L];
        wire [rtlo_L:0] m1 = a3[2*rtlo_L-1:rtlo_L] + b3[2*rtlo_L-1:rtlo_L] + 1'b1;
        wire [rtlo_H:0] h0 = a3[rtlo_W-1:2*rtlo_L] + b3[rtlo_W-1:2*rtlo_L];
        wire [rtlo_H:0] h1 = a3[rtlo_W-1:2*rtlo_L] + b3[rtlo_W-1:2*rtlo_L] + 1'b1;
        wire mc = lo[rtlo_L] ? m1[rtlo_L] : m0[rtlo_L];
        assign rtlo_pre_2 = {mc ? h1 : h0, lo[rtlo_L] ? m1[rtlo_L-1:0] : m0[rtlo_L-1:0], lo[rtlo_L-1:0]};
    end else begin : rtlo_add_p_2
        assign rtlo_pre_2 = {1'b0, a3} + {1'b0, b3};
    end endgenerate
    wire [rtlo_W-1:0] a4 = adda[STG_WIDTH*4-1:48];
    wire [rtlo_W-1:0] b4 = addb[STG_WIDTH*4-1:48];
    wire [rtlo_W:0] rtlo_pre_3;
    generate if (rtlo_W >= 6) begin : rtlo_add_3
        wire [rtlo_L:0] lo = a4[rtlo_L-1:0] + b4[rtlo_L-1:0];
        wire [rtlo_L:0] m0 = a4[2*rtlo_L-1:rtlo_L] + b4[2*rtlo_L-1:rtlo_L];
        wire [rtlo_L:0] m1 = a4[2*rtlo_L-1:rtlo_L] + b4[2*rtlo_L-1:rtlo_L] + 1'b1;
        wire [rtlo_H:0] h0 = a4[rtlo_W-1:2*rtlo_L] + b4[rtlo_W-1:2*rtlo_L];
        wire [rtlo_H:0] h1 = a4[rtlo_W-1:2*rtlo_L] + b4[rtlo_W-1:2*rtlo_L] + 1'b1;
        wire mc = lo[rtlo_L] ? m1[rtlo_L] : m0[rtlo_L];
        assign rtlo_pre_3 = {mc ? h1 : h0, lo[rtlo_L] ? m1[rtlo_L-1:0] : m0[rtlo_L-1:0], lo[rtlo_L-1:0]};
    end else begin : rtlo_add_p_3
        assign rtlo_pre_3 = {1'b0, a4} + {1'b0, b4};
    end endgenerate

    // Stage 1: low result with carry, then aligned future lane sums.
    reg [1*rtlo_W:0] rtlo_low_0;
    reg [rtlo_W:0] rtlo_p_0_1;
    reg [rtlo_W:0] rtlo_p_0_2;
    reg [rtlo_W:0] rtlo_p_0_3;

    // Stage 2: low result with carry, then aligned future lane sums.
    reg [2*rtlo_W:0] rtlo_low_1;
    reg [rtlo_W:0] rtlo_p_1_2;
    reg [rtlo_W:0] rtlo_p_1_3;

    // Stage 3: low result with carry, then aligned future lane sums.
    reg [3*rtlo_W:0] rtlo_low_2;
    reg [rtlo_W:0] rtlo_p_2_3;
    wire [rtlo_W:0] rtlo_sum_1;
    generate if (rtlo_W >= 6) begin : rtlo_inc_1
        wire [rtlo_K-1:0] lo = rtlo_p_0_1[rtlo_K-1:0];
        wire [rtlo_W-rtlo_K-1:0] hi = rtlo_p_0_1[rtlo_W-1:rtlo_K];
        wire lo_all = &lo;
        wire inc_lo = rtlo_low_0[1*rtlo_W];
        wire inc_hi = rtlo_low_0[1*rtlo_W] & lo_all;
        assign rtlo_sum_1 = {rtlo_p_0_1[rtlo_W] | (inc_hi & (&hi)), inc_hi ? (hi + 1'b1) : hi, inc_lo ? (lo + 1'b1) : lo};
    end else begin : rtlo_inc_p_1
        assign rtlo_sum_1 = rtlo_p_0_1 + rtlo_low_0[1*rtlo_W];
    end endgenerate
    wire [rtlo_W:0] rtlo_sum_2;
    generate if (rtlo_W >= 6) begin : rtlo_inc_2
        wire [rtlo_K-1:0] lo = rtlo_p_1_2[rtlo_K-1:0];
        wire [rtlo_W-rtlo_K-1:0] hi = rtlo_p_1_2[rtlo_W-1:rtlo_K];
        wire lo_all = &lo;
        wire inc_lo = rtlo_low_1[2*rtlo_W];
        wire inc_hi = rtlo_low_1[2*rtlo_W] & lo_all;
        assign rtlo_sum_2 = {rtlo_p_1_2[rtlo_W] | (inc_hi & (&hi)), inc_hi ? (hi + 1'b1) : hi, inc_lo ? (lo + 1'b1) : lo};
    end else begin : rtlo_inc_p_2
        assign rtlo_sum_2 = rtlo_p_1_2 + rtlo_low_1[2*rtlo_W];
    end endgenerate
    wire [rtlo_W:0] rtlo_sum_3;
    generate if (rtlo_W >= 6) begin : rtlo_inc_3
        wire [rtlo_K-1:0] lo = rtlo_p_2_3[rtlo_K-1:0];
        wire [rtlo_W-rtlo_K-1:0] hi = rtlo_p_2_3[rtlo_W-1:rtlo_K];
        wire lo_all = &lo;
        wire inc_lo = rtlo_low_2[3*rtlo_W];
        wire inc_hi = rtlo_low_2[3*rtlo_W] & lo_all;
        assign rtlo_sum_3 = {rtlo_p_2_3[rtlo_W] | (inc_hi & (&hi)), inc_hi ? (hi + 1'b1) : hi, inc_lo ? (lo + 1'b1) : lo};
    end else begin : rtlo_inc_p_3
        assign rtlo_sum_3 = rtlo_p_2_3 + rtlo_low_2[3*rtlo_W];
    end endgenerate
    always @(posedge clk) begin
        rtlo_p_0_1 <= rtlo_pre_1;
        rtlo_p_0_2 <= rtlo_pre_2;
        rtlo_p_0_3 <= rtlo_pre_3;
        rtlo_low_0 <= rtlo_pre_0;
        rtlo_p_1_2 <= rtlo_p_0_2;
        rtlo_p_1_3 <= rtlo_p_0_3;
        rtlo_p_2_3 <= rtlo_p_1_3;
        rtlo_low_1 <= {rtlo_sum_1, rtlo_low_0[1*rtlo_W-1:0]};
        rtlo_low_2 <= {rtlo_sum_2, rtlo_low_1[2*rtlo_W-1:0]};
    end

    // Commit an entire transaction only when its delayed enable arrives.
    always @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin
            rtlo_valid <= 'd0;
            o_en <= 1'b0;
            rtlo_result <= 'd0;
        end else begin
            rtlo_valid <= (rtlo_valid << 1) | i_en;
            o_en <= rtlo_valid[2];
            if (rtlo_valid[2]) rtlo_result <= {rtlo_sum_3, rtlo_low_2[3*rtlo_W-1:0]};
        end
    end
endmodule
