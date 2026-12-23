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

// ---------------------------------------------------------------------------
// Carry-select style adders: for stages 2..4 the late-arriving carry-in is
// decoupled from the prefix tree by precomputing both cin=0 and cin=1
// results in parallel and selecting with a final 2:1 mux.
// ---------------------------------------------------------------------------
wire [STG_WIDTH:0] sum1;
wire [STG_WIDTH:0] sum2_c0, sum2_c1, sum2;
wire [STG_WIDTH:0] sum3_c0, sum3_c1, sum3;
wire [STG_WIDTH:0] sum4_c0, sum4_c1, sum4;

prefix_adder #(.W(STG_WIDTH)) u_add1 (.a(a1),     .b(b1),     .cin(1'b0), .res(sum1));

prefix_adder #(.W(STG_WIDTH)) u_add2_c0 (.a(a2_ff1), .b(b2_ff1), .cin(1'b0), .res(sum2_c0));
prefix_adder #(.W(STG_WIDTH)) u_add2_c1 (.a(a2_ff1), .b(b2_ff1), .cin(1'b1), .res(sum2_c1));
assign sum2 = c1 ? sum2_c1 : sum2_c0;

prefix_adder #(.W(STG_WIDTH)) u_add3_c0 (.a(a3_ff2), .b(b3_ff2), .cin(1'b0), .res(sum3_c0));
prefix_adder #(.W(STG_WIDTH)) u_add3_c1 (.a(a3_ff2), .b(b3_ff2), .cin(1'b1), .res(sum3_c1));
assign sum3 = c2 ? sum3_c1 : sum3_c0;

prefix_adder #(.W(STG_WIDTH)) u_add4_c0 (.a(a4_ff3), .b(b4_ff3), .cin(1'b0), .res(sum4_c0));
prefix_adder #(.W(STG_WIDTH)) u_add4_c1 (.a(a4_ff3), .b(b4_ff3), .cin(1'b1), .res(sum4_c1));
assign sum4 = c3 ? sum4_c1 : sum4_c0;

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

// Internal a/b delay-chain registers: no reset needed (only consumed by
// stage-enabled adders whose results are captured in reset-protected regs).
always @(posedge clk) begin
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

always @(posedge clk, negedge rst_n) begin
    if (!rst_n) begin
        c1 <= 1'b0;
        s1 <= 'd0;
    end
    else if (i_en) begin
        {c1, s1} <= sum1;
    end
    else begin
        c1 <= c1;
        s1 <= s1;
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
    else begin
        c2 <= c2;
        s2 <= s2;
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
    else begin
        c3 <= c3;
        s3 <= s3;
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
    else begin
        c4 <= c4;
        s4 <= s4;
    end
end

assign result = {c4, s4, s3_ff1, s2_ff2, s1_ff3};

endmodule

// ---------------------------------------------------------------------------
// Brent-Kung style sparse parallel-prefix adder (generate-based, parameterized).
// ---------------------------------------------------------------------------
module prefix_adder
#(
    parameter W = 16
)
(
    input  [W-1:0] a,
    input  [W-1:0] b,
    input          cin,
    output [W:0]   res
);

localparam integer LEVELS = (W <= 1) ? 0 : $clog2(W);

wire [W-1:0] p = a ^ b;
wire [W-1:0] g = a & b;

wire [W-1:0] gp [0:LEVELS];
wire [W-1:0] gg [0:LEVELS];

assign gp[0] = p;
assign gg[0] = {g[W-1:1], g[0] | (p[0] & cin)};

genvar lvl, idx;
generate
    for (lvl = 0; lvl < LEVELS; lvl = lvl + 1) begin : g_lvl
        localparam integer STEP = 1 << lvl;
        localparam integer SPAN = STEP * 2;
        for (idx = 0; idx < W; idx = idx + 1) begin : g_bit
            if ((idx % SPAN) >= STEP) begin : g_comb
                localparam integer BASE = (idx / SPAN) * SPAN + STEP - 1;
                assign gp[lvl+1][idx] = gp[lvl][idx] & gp[lvl][BASE];
                assign gg[lvl+1][idx] = gg[lvl][idx] | (gp[lvl][idx] & gg[lvl][BASE]);
            end
            else begin : g_pass
                assign gp[lvl+1][idx] = gp[lvl][idx];
                assign gg[lvl+1][idx] = gg[lvl][idx];
            end
        end
    end
endgenerate

wire [W-1:0] c;
assign c[0] = cin;
generate
    for (idx = 1; idx < W; idx = idx + 1) begin : g_carry
        assign c[idx] = gg[LEVELS][idx-1];
    end
endgenerate

assign res = {gg[LEVELS][W-1], p ^ c};

endmodule
