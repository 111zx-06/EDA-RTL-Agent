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
    // 270-FF 4x16: 7+9 CSel on gated slice 0, compact 10+6 CSel on ungated slices 1..3 + splitinc + spread
    localparam integer LO0  = (STG_WIDTH >= 16) ? 7  : (STG_WIDTH / 2);
    localparam integer HI0  = STG_WIDTH - LO0;
    localparam integer LO1  = (STG_WIDTH >= 16) ? 10 : (STG_WIDTH / 2);
    localparam integer HI1  = STG_WIDTH - LO1;
    localparam integer HALF = STG_WIDTH / 2;
    localparam integer REM  = STG_WIDTH - HALF;

    genvar s_idx;
    wire [STG_WIDTH:0] pre [0:3];

    wire [STG_WIDTH-1:0] x0 = adda[STG_WIDTH-1:0];
    wire [STG_WIDTH-1:0] y0 = addb[STG_WIDTH-1:0];
    wire [LO0:0] l0  = {1'b0, x0[LO0-1:0]} + {1'b0, y0[LO0-1:0]};
    wire [HI0:0] h00 = {1'b0, x0[STG_WIDTH-1:LO0]} + {1'b0, y0[STG_WIDTH-1:LO0]};
    wire [HI0:0] h01 = {1'b0, x0[STG_WIDTH-1:LO0]} + {1'b0, y0[STG_WIDTH-1:LO0]} + {{HI0{1'b0}}, 1'b1};
    assign pre[0] = {l0[LO0] ? h01 : h00, l0[LO0-1:0]};

    generate
        for (s_idx = 1; s_idx < 4; s_idx = s_idx + 1) begin : gen_add
            wire [STG_WIDTH-1:0] x = adda[(s_idx+1)*STG_WIDTH-1 : s_idx*STG_WIDTH];
            wire [STG_WIDTH-1:0] y = addb[(s_idx+1)*STG_WIDTH-1 : s_idx*STG_WIDTH];
            wire [LO1:0] lo  = {1'b0, x[LO1-1:0]} + {1'b0, y[LO1-1:0]};
            wire [HI1:0] hi0 = {1'b0, x[STG_WIDTH-1:LO1]} + {1'b0, y[STG_WIDTH-1:LO1]};
            wire [HI1:0] hi1 = {1'b0, x[STG_WIDTH-1:LO1]} + {1'b0, y[STG_WIDTH-1:LO1]} + {{HI1{1'b0}}, 1'b1};
            assign pre[s_idx] = {lo[LO1] ? hi1 : hi0, lo[LO1-1:0]};
        end
    endgenerate

    reg stage1, stage2, stage3;
    reg [STG_WIDTH:0]   p1_1, p2_1, p3_1, p4_1;
    reg [STG_WIDTH-1:0] s1_2;
    reg [STG_WIDTH:0]   s2_2, p3_2, p4_2;
    reg [STG_WIDTH-1:0] s1_3, s2_3;
    reg [STG_WIDTH:0]   s3_3, p4_3;
    reg [STG_WIDTH-1:0] s1_4, s2_4, s3_4;
    reg [STG_WIDTH:0]   s4_4;

    wire [STG_WIDTH:0] inc_in  [0:2];
    wire               inc_cin [0:2];
    wire [STG_WIDTH:0] inc_out [0:2];
    assign inc_in[0] = p2_1; assign inc_cin[0] = p1_1[STG_WIDTH];
    assign inc_in[1] = p3_2; assign inc_cin[1] = s2_2[STG_WIDTH];
    assign inc_in[2] = p4_3; assign inc_cin[2] = s3_3[STG_WIDTH];

    generate
        for (s_idx = 0; s_idx < 3; s_idx = s_idx + 1) begin : gen_inc
            wire [HALF-1:0] lo_in = inc_in[s_idx][HALF-1:0];
            wire [REM-1:0]  hi_in = inc_in[s_idx][STG_WIDTH-1:HALF];
            wire            c_in  = inc_in[s_idx][STG_WIDTH];
            wire            cin   = inc_cin[s_idx];

            wire [HALF:0] lo_res = {1'b0, lo_in} + {{HALF{1'b0}}, cin};
            wire [REM:0]  hi_res = {1'b0, hi_in} + {{REM{1'b0}}, lo_res[HALF]};
            assign inc_out[s_idx] = {c_in | hi_res[REM], hi_res[REM-1:0], lo_res[HALF-1:0]};
        end
    endgenerate

    always @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin
            stage1 <= 1'b0; stage2 <= 1'b0; stage3 <= 1'b0; o_en <= 1'b0;
        end else begin
            stage1 <= i_en; stage2 <= stage1; stage3 <= stage2; o_en <= stage3;
        end
    end

    always @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin
            p1_1 <= 0; p2_1 <= 0; p3_1 <= 0; p4_1 <= 0;
            s1_2 <= 0; s2_2 <= 0; p3_2 <= 0; p4_2 <= 0;
            s1_3 <= 0; s2_3 <= 0; s3_3 <= 0; p4_3 <= 0;
            s1_4 <= 0; s2_4 <= 0; s3_4 <= 0; s4_4 <= 0;
        end else begin
            if (i_en)   p1_1 <= pre[0];
            p2_1 <= pre[1];
            p3_1 <= pre[2];
            p4_1 <= pre[3];

            s1_2 <= p1_1[STG_WIDTH-1:0];
            if (stage1) s2_2 <= inc_out[0];
            p3_2 <= p3_1;
            p4_2 <= p4_1;

            s1_3 <= s1_2;
            s2_3 <= s2_2[STG_WIDTH-1:0];
            if (stage2) s3_3 <= inc_out[1];
            p4_3 <= p4_2;

            s1_4 <= s1_3;
            s2_4 <= s2_3;
            s3_4 <= s3_3[STG_WIDTH-1:0];
            if (stage3) s4_4 <= inc_out[2];
        end
    end

    assign result = {s4_4, s3_4, s2_4, s1_4};
endmodule
