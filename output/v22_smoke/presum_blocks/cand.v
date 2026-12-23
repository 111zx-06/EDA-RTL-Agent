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
    localparam integer rtlo_L = rtlo_W / 3;
    localparam integer rtlo_H = rtlo_W - 2*rtlo_L;
    localparam integer rtlo_K = rtlo_W / 2 + 1;
    function automatic [rtlo_W:0] rtlo_add(input [rtlo_W-1:0] a, b);
        reg [rtlo_L:0] lo, m0, m1;
        reg [rtlo_H:0] h0, h1;
        reg mc;
        begin
            lo = a[rtlo_L-1:0] + b[rtlo_L-1:0];
            m0 = a[2*rtlo_L-1:rtlo_L] + b[2*rtlo_L-1:rtlo_L];
            m1 = a[2*rtlo_L-1:rtlo_L] + b[2*rtlo_L-1:rtlo_L] + 1'b1;
            h0 = a[rtlo_W-1:2*rtlo_L] + b[rtlo_W-1:2*rtlo_L];
            h1 = a[rtlo_W-1:2*rtlo_L] + b[rtlo_W-1:2*rtlo_L] + 1'b1;
            mc = lo[rtlo_L] ? m1[rtlo_L] : m0[rtlo_L];
            rtlo_add = {mc ? h1 : h0, lo[rtlo_L] ? m1[rtlo_L-1:0] : m0[rtlo_L-1:0], lo[rtlo_L-1:0]};
        end
    endfunction
    function automatic [rtlo_W:0] rtlo_inc(input [rtlo_W:0] p, input c);
        reg [rtlo_K-1:0] lo;
        reg [rtlo_W-rtlo_K-1:0] hi;
        begin
            lo = p[rtlo_K-1:0];
            hi = p[rtlo_W-1:rtlo_K];
            rtlo_inc = {p[rtlo_W] | (c & (&lo) & (&hi)),
                        (c & (&lo)) ? (hi + 1'b1) : hi, c ? (lo + 1'b1) : lo};
        end
    endfunction

    reg [2:0] rtlo_valid;
    reg [4*rtlo_W:0] rtlo_result;
    assign result = rtlo_result;
    wire [rtlo_W-1:0] a1 = adda[STG_WIDTH-1:0];
    wire [rtlo_W-1:0] b1 = addb[STG_WIDTH-1:0];
    wire [rtlo_W:0] rtlo_pre_0 = rtlo_add(a1, b1);
    wire [rtlo_W-1:0] a2 = adda[STG_WIDTH*2-1:16];
    wire [rtlo_W-1:0] b2 = addb[STG_WIDTH*2-1:16];
    wire [rtlo_W:0] rtlo_pre_1 = rtlo_add(a2, b2);
    wire [rtlo_W-1:0] a3 = adda[STG_WIDTH*3-1:32];
    wire [rtlo_W-1:0] b3 = addb[STG_WIDTH*3-1:32];
    wire [rtlo_W:0] rtlo_pre_2 = rtlo_add(a3, b3);
    wire [rtlo_W-1:0] a4 = adda[STG_WIDTH*4-1:48];
    wire [rtlo_W-1:0] b4 = addb[STG_WIDTH*4-1:48];
    wire [rtlo_W:0] rtlo_pre_3 = rtlo_add(a4, b4);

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
    wire [rtlo_W:0] rtlo_sum_1 = rtlo_inc(rtlo_p_0_1, rtlo_low_0[1*rtlo_W]);
    wire [rtlo_W:0] rtlo_sum_2 = rtlo_inc(rtlo_p_1_2, rtlo_low_1[2*rtlo_W]);
    wire [rtlo_W:0] rtlo_sum_3 = rtlo_inc(rtlo_p_2_3, rtlo_low_2[3*rtlo_W]);
    always @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin
            rtlo_p_0_1 <= 'd0;
            rtlo_p_0_2 <= 'd0;
            rtlo_p_0_3 <= 'd0;
            rtlo_low_0 <= 'd0;
            rtlo_p_1_2 <= 'd0;
            rtlo_p_1_3 <= 'd0;
            rtlo_p_2_3 <= 'd0;
            rtlo_low_1 <= 'd0;
            rtlo_low_2 <= 'd0;
        end else begin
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
