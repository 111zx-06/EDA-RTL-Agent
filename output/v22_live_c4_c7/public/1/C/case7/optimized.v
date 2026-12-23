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
    reg [2:0] rtlo_valid;
    reg [4*rtlo_W:0] rtlo_result;
    assign result = rtlo_result;

    wire [rtlo_W-1:0] a1 = adda[STG_WIDTH-1:0];
    wire [rtlo_W-1:0] b1 = addb[STG_WIDTH-1:0];
    wire [rtlo_W:0] rtlo_pre_0 = {1'b0, a1} + {1'b0, b1};
    wire [rtlo_W-1:0] a2 = adda[STG_WIDTH*2-1:16];
    wire [rtlo_W-1:0] b2 = addb[STG_WIDTH*2-1:16];
    wire [rtlo_W:0] rtlo_pre_1 = {1'b0, a2} + {1'b0, b2};
    wire [rtlo_W-1:0] a3 = adda[STG_WIDTH*3-1:32];
    wire [rtlo_W-1:0] b3 = addb[STG_WIDTH*3-1:32];
    wire [rtlo_W:0] rtlo_pre_2 = {1'b0, a3} + {1'b0, b3};
    wire [rtlo_W-1:0] a4 = adda[STG_WIDTH*4-1:48];
    wire [rtlo_W-1:0] b4 = addb[STG_WIDTH*4-1:48];
    wire [rtlo_W:0] rtlo_pre_3 = {1'b0, a4} + {1'b0, b4};

    // Stage 1: low result with carry, then aligned future lane sums.
    reg [1*rtlo_W:0] rtlo_low_0;
    reg [rtlo_W:0] rtlo_p_0_1;
    reg [rtlo_W:0] rtlo_p_0_2;
    reg [rtlo_W:0] rtlo_p_0_3;

    // Stage 2: low result with carry, then aligned future lane sums.
    reg [2*rtlo_W:0] rtlo_low_1;
    reg [rtlo_W:0] rtlo_p_1_2;
    reg [rtlo_W:0] rtlo_p_1_3;

    // Stage 3: low result with carry, then aligned future lane sum.
    reg [3*rtlo_W:0] rtlo_low_2;
    reg [rtlo_W:0] rtlo_p_2_3;

    // Carry-select increment: precompute +0 and +1 in parallel, select late carry.
    wire [rtlo_W:0] rtlo_inc_1_0 = rtlo_p_0_1;
    wire [rtlo_W:0] rtlo_inc_1_1 = rtlo_p_0_1 + {{rtlo_W{1'b0}}, 1'b1};
    wire [rtlo_W:0] rtlo_sum_1 = rtlo_low_0[1*rtlo_W] ? rtlo_inc_1_1 : rtlo_inc_1_0;

    wire [rtlo_W:0] rtlo_inc_2_0 = rtlo_p_1_2;
    wire [rtlo_W:0] rtlo_inc_2_1 = rtlo_p_1_2 + {{rtlo_W{1'b0}}, 1'b1};
    wire [rtlo_W:0] rtlo_sum_2 = rtlo_low_1[2*rtlo_W] ? rtlo_inc_2_1 : rtlo_inc_2_0;

    wire [rtlo_W:0] rtlo_inc_3_0 = rtlo_p_2_3;
    wire [rtlo_W:0] rtlo_inc_3_1 = rtlo_p_2_3 + {{rtlo_W{1'b0}}, 1'b1};
    wire [rtlo_W:0] rtlo_sum_3 = rtlo_low_2[3*rtlo_W] ? rtlo_inc_3_1 : rtlo_inc_3_0;

    // Internal pipeline registers: no reset (masked by rtlo_valid downstream).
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
