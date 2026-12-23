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

localparam integer HALF = STG_WIDTH / 2;

reg stage1;
reg stage2;
reg stage3;

wire [STG_WIDTH-1:0] a1;
wire [STG_WIDTH-1:0] b1;
wire [STG_WIDTH-1:0] a2;
wire [STG_WIDTH-1:0] b2;
wire [STG_WIDTH-1:0] a3;
wire [STG_WIDTH-1:0] b3;
wire [STG_WIDTH-1:0] a4;
wire [STG_WIDTH-1:0] b4;

reg [STG_WIDTH-1:0] a2_ff1;
reg [STG_WIDTH-1:0] b2_ff1;

reg [STG_WIDTH-1:0] a3_ff1;
reg [STG_WIDTH-1:0] b3_ff1;
reg [STG_WIDTH-1:0] a3_ff2;
reg [STG_WIDTH-1:0] b3_ff2;

reg [STG_WIDTH-1:0] a4_ff1;
reg [STG_WIDTH-1:0] b4_ff1;
reg [STG_WIDTH-1:0] a4_ff2;
reg [STG_WIDTH-1:0] b4_ff2;
reg [STG_WIDTH-1:0] a4_ff3;
reg [STG_WIDTH-1:0] b4_ff3;

reg c1;
reg c2;
reg c3;
reg c4;

reg [STG_WIDTH-1:0] s1;
reg [STG_WIDTH-1:0] s2;
reg [STG_WIDTH-1:0] s3;
reg [STG_WIDTH-1:0] s4;

reg [STG_WIDTH-1:0] s1_ff1;
reg [STG_WIDTH-1:0] s1_ff2;
reg [STG_WIDTH-1:0] s1_ff3;

reg [STG_WIDTH-1:0] s2_ff1;
reg [STG_WIDTH-1:0] s2_ff2;

reg [STG_WIDTH-1:0] s3_ff1;

assign a1 = adda[STG_WIDTH-1:0];
assign b1 = addb[STG_WIDTH-1:0];
assign a2 = adda[STG_WIDTH*2-1:16];
assign b2 = addb[STG_WIDTH*2-1:16];
assign a3 = adda[STG_WIDTH*3-1:32];
assign b3 = addb[STG_WIDTH*3-1:32];
assign a4 = adda[STG_WIDTH*4-1:48];
assign b4 = addb[STG_WIDTH*4-1:48];

// ---- carry-select adders (2-level split, shared low half) ----
wire [HALF:0]   lo1;
wire [STG_WIDTH-HALF:0] hi1_0, hi1_1;
wire [STG_WIDTH:0] sum1;
assign lo1   = {1'b0, a1[HALF-1:0]} + {1'b0, b1[HALF-1:0]};
assign hi1_0 = {1'b0, a1[STG_WIDTH-1:HALF]} + {1'b0, b1[STG_WIDTH-1:HALF]};
assign hi1_1 = {1'b0, a1[STG_WIDTH-1:HALF]} + {1'b0, b1[STG_WIDTH-1:HALF]} + 1'b1;
assign sum1  = {lo1[HALF] ? hi1_1 : hi1_0, lo1[HALF-1:0]};

wire [HALF:0]   lo2;
wire [STG_WIDTH-HALF:0] hi2_0, hi2_1;
wire [STG_WIDTH:0] sum2;
assign lo2   = {1'b0, a2_ff1[HALF-1:0]} + {1'b0, b2_ff1[HALF-1:0]} + c1;
assign hi2_0 = {1'b0, a2_ff1[STG_WIDTH-1:HALF]} + {1'b0, b2_ff1[STG_WIDTH-1:HALF]};
assign hi2_1 = {1'b0, a2_ff1[STG_WIDTH-1:HALF]} + {1'b0, b2_ff1[STG_WIDTH-1:HALF]} + 1'b1;
assign sum2  = {lo2[HALF] ? hi2_1 : hi2_0, lo2[HALF-1:0]};

wire [HALF:0]   lo3;
wire [STG_WIDTH-HALF:0] hi3_0, hi3_1;
wire [STG_WIDTH:0] sum3;
assign lo3   = {1'b0, a3_ff2[HALF-1:0]} + {1'b0, b3_ff2[HALF-1:0]} + c2;
assign hi3_0 = {1'b0, a3_ff2[STG_WIDTH-1:HALF]} + {1'b0, b3_ff2[STG_WIDTH-1:HALF]};
assign hi3_1 = {1'b0, a3_ff2[STG_WIDTH-1:HALF]} + {1'b0, b3_ff2[STG_WIDTH-1:HALF]} + 1'b1;
assign sum3  = {lo3[HALF] ? hi3_1 : hi3_0, lo3[HALF-1:0]};

wire [HALF:0]   lo4;
wire [STG_WIDTH-HALF:0] hi4_0, hi4_1;
wire [STG_WIDTH:0] sum4;
assign lo4   = {1'b0, a4_ff3[HALF-1:0]} + {1'b0, b4_ff3[HALF-1:0]} + c3;
assign hi4_0 = {1'b0, a4_ff3[STG_WIDTH-1:HALF]} + {1'b0, b4_ff3[STG_WIDTH-1:HALF]};
assign hi4_1 = {1'b0, a4_ff3[STG_WIDTH-1:HALF]} + {1'b0, b4_ff3[STG_WIDTH-1:HALF]} + 1'b1;
assign sum4  = {lo4[HALF] ? hi4_1 : hi4_0, lo4[HALF-1:0]};

// ---- valid pipeline (reset preserved) ----
always @(posedge clk, negedge rst_n) begin
    if (!rst_n) begin
        stage1 <= 1'b0;
        stage2 <= 1'b0;
        stage3 <= 1'b0;
        o_en <= 1'b0;
    end
    else begin
        stage1 <= i_en;
        stage2 <= stage1;
        stage3 <= stage2;
        o_en <= stage3;
    end
end

// ---- internal operand delay lines ----
always @(posedge clk, negedge rst_n) begin
    if (!rst_n) begin
        a2_ff1 <= 'd0;
        b2_ff1 <= 'd0;
        a3_ff1 <= 'd0;
        b3_ff1 <= 'd0;
        a3_ff2 <= 'd0;
        b3_ff2 <= 'd0;
        a4_ff1 <= 'd0;
        b4_ff1 <= 'd0;
        a4_ff2 <= 'd0;
        b4_ff2 <= 'd0;
        a4_ff3 <= 'd0;
        b4_ff3 <= 'd0;
    end
    else begin
        a2_ff1 <= a2;
        b2_ff1 <= b2;
        a3_ff1 <= a3;
        b3_ff1 <= b3;
        a3_ff2 <= a3_ff1;
        b3_ff2 <= b3_ff1;
        a4_ff1 <= a4;
        b4_ff1 <= b4;
        a4_ff2 <= a4_ff1;
        b4_ff2 <= b4_ff1;
        a4_ff3 <= a4_ff2;
        b4_ff3 <= b4_ff2;
    end
end

// ---- internal sum delay lines ----
always @(posedge clk, negedge rst_n) begin
    if (!rst_n) begin
        s1_ff1 <= 'd0;
        s1_ff2 <= 'd0;
        s1_ff3 <= 'd0;
        s2_ff1 <= 'd0;
        s2_ff2 <= 'd0;
        s3_ff1 <= 'd0;
    end
    else begin
        s1_ff1 <= s1;
        s1_ff2 <= s1_ff1;
        s1_ff3 <= s1_ff2;
        s2_ff1 <= s2;
        s2_ff2 <= s2_ff1;
        s3_ff1 <= s3;
    end
end

// ---- stage accumulators ----
always @(posedge clk, negedge rst_n) begin
    if (!rst_n) begin
        c1 <= 1'b0;
        s1 <= 'd0;
    end
    else if (i_en) begin
        {c1, s1} <= sum1;
    end
end

always @(posedge clk, negedge rst_n) begin
    if (!rst_n) begin
        c2 <= 1'b0;
        s2 <= 'd0;
    end
    else if (stage1) begin
        {c2, s2} <= sum2;
    end
end

always @(posedge clk, negedge rst_n) begin
    if (!rst_n) begin
        c3 <= 1'b0;
        s3 <= 'd0;
    end
    else if (stage2) begin
        {c3, s3} <= sum3;
    end
end

always @(posedge clk, negedge rst_n) begin
    if (!rst_n) begin
        c4 <= 1'b0;
        s4 <= 'd0;
    end
    else if (stage3) begin
        {c4, s4} <= sum4;
    end
end

assign result = {c4, s4, s3_ff1, s2_ff2, s1_ff3};

endmodule
