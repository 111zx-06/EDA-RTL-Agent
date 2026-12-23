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
    // 270-FF Stage-4-Only Enable + 201 unreset DFF_X1 + 5+5+6 CSel Stage-1 adders + 9+7 split inc
    localparam integer B0   = STG_WIDTH / 3;
    localparam integer B1   = (STG_WIDTH * 2) / 3;
    localparam integer B2   = STG_WIDTH;
    localparam integer LO_W = (STG_WIDTH / 2) + 1;
    localparam integer HI_W = STG_WIDTH - LO_W;

    wire [STG_WIDTH-1:0] view_a [0:3], view_b [0:3];
    assign view_a[0] = adda[STG_WIDTH-1:0];
    assign view_b[0] = addb[STG_WIDTH-1:0];
    assign view_a[1] = adda[STG_WIDTH*2-1:16];
    assign view_b[1] = addb[STG_WIDTH*2-1:16];
    assign view_a[2] = adda[STG_WIDTH*3-1:32];
    assign view_b[2] = addb[STG_WIDTH*3-1:32];
    assign view_a[3] = adda[STG_WIDTH*4-1:48];
    assign view_b[3] = addb[STG_WIDTH*4-1:48];
    genvar s_idx;
    wire [STG_WIDTH:0] pre [0:3];
    generate
        for (s_idx = 0; s_idx < 4; s_idx = s_idx + 1) begin : gen_add
            wire [STG_WIDTH-1:0] x = view_a[s_idx];
            wire [STG_WIDTH-1:0] y = view_b[s_idx];
            wire [B0:0]    s0   = {1'b0, x[B0-1:0]}  + {1'b0, y[B0-1:0]};
            wire [B1-B0:0] s1_0 = {1'b0, x[B1-1:B0]} + {1'b0, y[B1-1:B0]};
            wire [B1-B0:0] s1_1 = {1'b0, x[B1-1:B0]} + {1'b0, y[B1-1:B0]} + 1'b1;
            wire [B2-B1:0] s2_0 = {1'b0, x[B2-1:B1]} + {1'b0, y[B2-1:B1]};
            wire [B2-B1:0] s2_1 = {1'b0, x[B2-1:B1]} + {1'b0, y[B2-1:B1]} + 1'b1;
            wire c1 = s0[B0];
            wire c2 = c1 ? s1_1[B1-B0] : s1_0[B1-B0];
            assign pre[s_idx] = {
                c2 ? s2_1 : s2_0,
                c1 ? s1_1[B1-B0-1:0] : s1_0[B1-B0-1:0],
                s0[B0-1:0]
            };
        end
    endgenerate

    reg stage1, stage2, stage3;
    reg [STG_WIDTH-1:0] s1_4, s2_4, s3_4;
    reg [STG_WIDTH:0]   s4_4;

    reg [STG_WIDTH:0]   p1_1, p2_1, p3_1, p4_1;
    reg [STG_WIDTH-1:0] s1_2;
    reg [STG_WIDTH:0]   s2_2, p3_2, p4_2;
    reg [STG_WIDTH-1:0] s1_3, s2_3;
    reg [STG_WIDTH:0]   s3_3, p4_3;

    wire [STG_WIDTH:0] inc_in  [0:2];
    wire               inc_cin [0:2];
    wire [STG_WIDTH:0] inc_out [0:2];
    assign inc_in[0] = p2_1; assign inc_cin[0] = p1_1[STG_WIDTH];
    assign inc_in[1] = p3_2; assign inc_cin[1] = s2_2[STG_WIDTH];
    assign inc_in[2] = p4_3; assign inc_cin[2] = s3_3[STG_WIDTH];

    generate
        for (s_idx = 0; s_idx < 3; s_idx = s_idx + 1) begin : gen_inc
            wire [LO_W-1:0] lo_in = inc_in[s_idx][LO_W-1:0];
            wire [HI_W-1:0] hi_in = inc_in[s_idx][STG_WIDTH-1:LO_W];
            wire            c_in  = inc_in[s_idx][STG_WIDTH];
            wire            cin   = inc_cin[s_idx];
            wire [LO_W:0] lo_res = {1'b0, lo_in} + {{LO_W{1'b0}}, cin};
            wire [HI_W:0] hi_res = {1'b0, hi_in} + {{HI_W{1'b0}}, lo_res[LO_W]};
            assign inc_out[s_idx] = {c_in | hi_res[HI_W], hi_res[HI_W-1:0], lo_res[LO_W-1:0]};
        end
    endgenerate

    always @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin
            stage1 <= 1'b0; stage2 <= 1'b0; stage3 <= 1'b0; o_en <= 1'b0;
            s1_4 <= 0; s2_4 <= 0; s3_4 <= 0; s4_4 <= 0;
        end else begin
            stage1 <= i_en; stage2 <= stage1; stage3 <= stage2; o_en <= stage3;
            if (stage3) begin
                s1_4 <= s1_3;
                s2_4 <= s2_3;
                s3_4 <= s3_3[STG_WIDTH-1:0];
                s4_4 <= inc_out[2];
            end
        end
    end

    always @(posedge clk) begin
        p1_1 <= pre[0]; p2_1 <= pre[1]; p3_1 <= pre[2]; p4_1 <= pre[3];
        s1_2 <= p1_1[STG_WIDTH-1:0]; s2_2 <= inc_out[0]; p3_2 <= p3_1; p4_2 <= p4_1;
        s1_3 <= s1_2; s2_3 <= s2_2[STG_WIDTH-1:0]; s3_3 <= inc_out[1]; p4_3 <= p4_2;
    end

    assign result = {s4_4, s3_4, s2_4, s1_4};
endmodule
