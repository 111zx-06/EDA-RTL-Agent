module fixed_point_subtractor #(
	parameter Q = 15,
	parameter N = 32
	)
	(
    input [N-1:0] a,
    input [N-1:0] b,
    output [N-1:0] c
    );

localparam integer W = N - 1;

wire [W-1:0] am = a[W-1:0];
wire [W-1:0] bm = b[W-1:0];

wire same_sign   = (a[N-1] == b[N-1]);
wire a_neg_b_pos = (a[N-1] == 1'b0) && (b[N-1] == 1'b1);

// Single shared adder/subtractor:
//   same_sign -> diff = am - bm  (mode=1, cin=1)
//   mixed     -> sum  = am + bm  (mode=0, cin=0)
wire mode = same_sign;
wire [W-1:0] bx = bm ^ {W{mode}};
wire cin = mode;

// ---- Kogge-Stone parallel-prefix carry network (log2 depth, low fanout) ----
wire [W-1:0] g0 = am & bx;
wire [W-1:0] p0 = am ^ bx;

localparam integer LV = (W <= 2) ? 1 :
                        (W <= 4) ? 2 :
                        (W <= 8) ? 3 :
                        (W <= 16) ? 4 :
                        (W <= 32) ? 5 : 6;

wire [W-1:0] g [0:LV];
wire [W-1:0] p [0:LV];

assign g[0] = g0;
assign p[0] = p0;

genvar lvl, i;
generate
	for (lvl = 0; lvl < LV; lvl = lvl + 1) begin : gen_lvl
		localparam integer DIST = (1 << lvl);
		for (i = 0; i < W; i = i + 1) begin : gen_bit
			if (i >= DIST) begin : gen_comb
				assign g[lvl+1][i] = g[lvl][i] | (p[lvl][i] & g[lvl][i-DIST]);
				assign p[lvl+1][i] = p[lvl][i] & p[lvl][i-DIST];
			end else begin : gen_pass
				assign g[lvl+1][i] = g[lvl][i];
				assign p[lvl+1][i] = p[lvl][i];
			end
		end
	end
endgenerate

// Carry into bit i.
wire [W-1:0] carry;
assign carry[0] = cin;
generate
	for (i = 1; i < W; i = i + 1) begin : gen_carry
		assign carry[i] = g[LV][i-1] | (p[LV][i-1] & cin);
	end
endgenerate

// Sum/difference bits.
wire [W-1:0] sum = p0 ^ carry;

// Carry-out of the W-bit adder (borrow indicator for subtraction).
wire cout = g[LV][W-1] | (p[LV][W-1] & cin);

// Unsigned magnitude comparison am > bm (needed by the mixed-sign branches).
wire a_gt_b = (am > bm);
wire sum_zero = ~(|sum);

// ---- Result assembly ----
reg [N-1:0] res;

always @(*) begin
	if (same_sign) begin
		res[W-1:0] = sum;
		res[N-1]   = a[N-1];
	end else if (a_neg_b_pos) begin
		if (a_gt_b) begin
			res[W-1:0] = sum;
			res[N-1]   = 1'b0;
		end else begin
			res[W-1:0] = sum;
			res[N-1]   = sum_zero ? 1'b0 : 1'b1;
		end
	end else begin
		if (a_gt_b) begin
			res[W-1:0] = sum;
			res[N-1]   = sum_zero ? 1'b0 : 1'b1;
		end else begin
			res[W-1:0] = sum;
			res[N-1]   = 1'b0;
		end
	end
end

assign c = res;

endmodule
