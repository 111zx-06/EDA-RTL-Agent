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
assign a2 = adda[STG_WIDTH*2-1:STG_WIDTH];
assign b2 = addb[STG_WIDTH*2-1:STG_WIDTH];
assign a3 = adda[STG_WIDTH*3-1:STG_WIDTH*2];
assign b3 = addb[STG_WIDTH*3-1:STG_WIDTH*2];
assign a4 = adda[STG_WIDTH*4-1:STG_WIDTH*3];
assign b4 = addb[STG_WIDTH*4-1:STG_WIDTH*3];

// ---------------------------------------------------------------------------
// Parallel-prefix (Kogge-Stone) adder helper: computes {cout, sum} for
// a + b + cin using a balanced log-depth prefix tree.
// ---------------------------------------------------------------------------
function automatic [STG_WIDTH:0] prefix_add;
    input [STG_WIDTH-1:0] a;
    input [STG_WIDTH-1:0] b;
    input                 cin;
    reg   [STG_WIDTH-1:0] p;
    reg   [STG_WIDTH-1:0] g;
    reg   [STG_WIDTH-1:0] gp;
    reg   [STG_WIDTH-1:0] gg;
    reg   [STG_WIDTH-1:0] c;
    reg   [STG_WIDTH-1:0] sum;
    integer i;
    integer stride;
    begin
        p = a ^ b;
        g = a & b;

        gp = p;
        gg = g;

        // Kogge-Stone up-sweep: log2(STG_WIDTH) levels
        for (i = 0; i < 8; i = i + 1) begin
            stride = 1 << i;
            if (stride < STG_WIDTH) begin
                begin : ks
                    integer j;
                    for (j = STG_WIDTH - 1; j >= 0; j = j - 1) begin
                        if (j >= stride) begin
                            gg[j] = gg[j] | (gp[j] & gg[j - stride]);
                            gp[j] = gp[j] & gp[j - stride];
                        end
                    end
                end
            end
        end

        // Carry into each bit: c[0] = cin, c[i] = gg[i-1] | (gp[i-1] & cin)
        c[0] = cin;
        for (i = 1; i < STG_WIDTH; i = i + 1) begin
            c[i] = gg[i-1] | (gp[i-1] & cin);
        end

        sum = p ^ c;
        prefix_add = {gg[STG_WIDTH-1] | (gp[STG_WIDTH-1] & cin), sum};
    end
endfunction

// ---------------------------------------------------------------------------
// Control pipeline (reset-protected, externally observable o_en)
// ---------------------------------------------------------------------------
always @(posedge clk, negedge rst_n) begin
    if (!rst_n) begin
        stage1 <= 1'b0;
        stage2 <= 1'b0;
        stage3 <= 1'b0;
        o_en   <= 1'b0;
    end
    else begin
        stage1 <= i_en;
        stage2 <= stage1;
        stage3 <= stage2;
        o_en   <= stage3;
    end
end

// ---------------------------------------------------------------------------
// Operand staging registers: internal, strictly masked by stage enables
// before reaching any observable output -> plain DFF (no async reset).
// ---------------------------------------------------------------------------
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

// ---------------------------------------------------------------------------
// Sum staging registers: s1_ff3, s2_ff2, s3_ff1 are directly observable
// through result -> keep async reset. s1_ff1/s1_ff2/s2_ff1 are internal
// staging masked by stage enables -> plain DFF.
// ---------------------------------------------------------------------------
always @(posedge clk, negedge rst_n) begin
    if (!rst_n) begin
        s1_ff1 <= 'd0;
        s1_ff2 <= 'd0;
        s2_ff1 <= 'd0;
    end
    else begin
        s1_ff1 <= s1;
        s1_ff2 <= s1_ff1;
        s2_ff1 <= s2;
    end
end

always @(posedge clk, negedge rst_n) begin
    if (!rst_n) begin
        s1_ff3 <= 'd0;
        s2_ff2 <= 'd0;
        s3_ff1 <= 'd0;
    end
    else begin
        s1_ff3 <= s1_ff2;
        s2_ff2 <= s2_ff1;
        s3_ff1 <= s3;
    end
end

// ---------------------------------------------------------------------------
// Stage adders: hoist enable predicate out of the data path.
// ---------------------------------------------------------------------------
always @(posedge clk, negedge rst_n) begin
    if (!rst_n) begin
        c1 <= 1'b0;
        s1 <= 'd0;
    end
    else if (i_en) begin
        {c1, s1} <= prefix_add(a1, b1, 1'b0);
    end
end

always @(posedge clk, negedge rst_n) begin
    if (!rst_n) begin
        c2 <= 1'b0;
        s2 <= 'd0;
    end
    else if (stage1) begin
        {c2, s2} <= prefix_add(a2_ff1, b2_ff1, c1);
    end
end

always @(posedge clk, negedge rst_n) begin
    if (!rst_n) begin
        c3 <= 1'b0;
        s3 <= 'd0;
    end
    else if (stage2) begin
        {c3, s3} <= prefix_add(a3_ff2, b3_ff2, c2);
    end
end

always @(posedge clk, negedge rst_n) begin
    if (!rst_n) begin
        c4 <= 1'b0;
        s4 <= 'd0;
    end
    else if (stage3) begin
        {c4, s4} <= prefix_add(a4_ff3, b4_ff3, c3);
    end
end

assign result = {c4, s4, s3_ff1, s2_ff2, s1_ff3};

endmodule
