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
// Parallel-prefix (Sklansky) carry network for STG_WIDTH-bit add with cin.
// Produces {cout, sum} equivalent to {1'b0, a} + {1'b0, b} + cin.
// Implemented with generate blocks so all loop bounds are elaboration-time
// constants (Yosys cannot call functions with non-constant arguments).
// ---------------------------------------------------------------------------
localparam integer OPT_LVL = (STG_WIDTH <= 1) ? 0 : $clog2(STG_WIDTH);

wire [STG_WIDTH:0] sum1;
wire [STG_WIDTH:0] sum2;
wire [STG_WIDTH:0] sum3;
wire [STG_WIDTH:0] sum4;

genvar gi, gj, gk, gl;

generate
    for (gi = 0; gi < 4; gi = gi + 1) begin : g_add
        wire [STG_WIDTH-1:0] opa;
        wire [STG_WIDTH-1:0] opb;
        wire                 cin;
        wire [STG_WIDTH-1:0] p;
        wire [STG_WIDTH-1:0] g0;
        wire [STG_WIDTH-1:0] c;
        wire [STG_WIDTH-1:0] s;
        wire [STG_WIDTH:0]   sum;

        if (gi == 0) begin : g_op0
            assign opa = a1;
            assign opb = b1;
            assign cin = 1'b0;
        end
        else if (gi == 1) begin : g_op1
            assign opa = a2_ff1;
            assign opb = b2_ff1;
            assign cin = c1;
        end
        else if (gi == 2) begin : g_op2
            assign opa = a3_ff2;
            assign opb = b3_ff2;
            assign cin = c2;
        end
        else begin : g_op3
            assign opa = a4_ff3;
            assign opb = b4_ff3;
            assign cin = c3;
        end

        assign p  = opa ^ opb;
        assign g0 = (opa & opb) | {{(STG_WIDTH-1){1'b0}}, (p[0] & cin)};

        // Sklansky prefix tree: level l combines blocks of size 2^l.
        // All per-level nets are declared in this scope (no hierarchical refs).
        wire [STG_WIDTH-1:0] gp_lvl [0:OPT_LVL];
        wire [STG_WIDTH-1:0] gg_lvl [0:OPT_LVL];

        assign gp_lvl[0] = p;
        assign gg_lvl[0] = g0;

        for (gl = 0; gl < OPT_LVL; gl = gl + 1) begin : g_lvl
            localparam integer STEP = (1 << gl);
            for (gj = 0; gj < STG_WIDTH; gj = gj + 1) begin : g_bit
                if (((gj / STEP) % 2) == 1) begin : g_comb
                    localparam integer SRC = (gj / STEP) * STEP - 1;
                    assign gp_lvl[gl+1][gj] = gp_lvl[gl][gj] & gp_lvl[gl][SRC];
                    assign gg_lvl[gl+1][gj] = gg_lvl[gl][gj] | (gp_lvl[gl][gj] & gg_lvl[gl][SRC]);
                end
                else begin : g_pass
                    assign gp_lvl[gl+1][gj] = gp_lvl[gl][gj];
                    assign gg_lvl[gl+1][gj] = gg_lvl[gl][gj];
                end
            end
        end

        // Final prefix results (or raw p/g0 when OPT_LVL == 0).
        for (gk = 0; gk < STG_WIDTH; gk = gk + 1) begin : g_carry
            if (OPT_LVL == 0) begin : g_nolvl
                assign c[gk] = (gk == 0) ? cin : g0[gk-1];
            end
            else begin : g_haslvl
                assign c[gk] = (gk == 0) ? cin : gg_lvl[OPT_LVL][gk-1];
            end
        end

        assign s = p ^ c;

        if (OPT_LVL == 0) begin : g_cout0
            assign sum = {g0[STG_WIDTH-1], s};
        end
        else begin : g_coutn
            assign sum = {gg_lvl[OPT_LVL][STG_WIDTH-1], s};
        end

        if (gi == 0) begin : g_res0
            assign sum1 = sum;
        end
        else if (gi == 1) begin : g_res1
            assign sum2 = sum;
        end
        else if (gi == 2) begin : g_res2
            assign sum3 = sum;
        end
        else begin : g_res3
            assign sum4 = sum;
        end
    end
endgenerate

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
