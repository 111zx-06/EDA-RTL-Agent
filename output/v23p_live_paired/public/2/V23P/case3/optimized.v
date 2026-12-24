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

wire [W-1:0] a_mag = a[W-1:0];
wire [W-1:0] b_mag = b[W-1:0];

wire same_sign = (a[N-1] == b[N-1]);

// ---------------------------------------------------------------------------
// Shared parallel-prefix (Kogge-Stone) carry network.
// One prefix tree serves both the magnitude sum (a_mag + b_mag) and the
// magnitude difference (a_mag - b_mag = a_mag + ~b_mag + 1).
// ---------------------------------------------------------------------------
wire [W-1:0] p_sum  = a_mag ^ b_mag;
wire [W-1:0] g_sum  = a_mag & b_mag;

wire [W-1:0] p_diff = a_mag ^ ~b_mag;
wire [W-1:0] g_diff = a_mag & ~b_mag;

// Prefix levels: log2(W) stages, each doubling the covered span.
localparam integer LVL = (W <= 1) ? 0 : $clog2(W);

wire [W-1:0] gs [0:LVL];
wire [W-1:0] ps [0:LVL];
wire [W-1:0] gd [0:LVL];
wire [W-1:0] pd [0:LVL];

assign gs[0] = g_sum;
assign ps[0] = p_sum;
assign gd[0] = g_diff;
assign pd[0] = p_diff;

genvar l, i;
generate
	for (l = 0; l < LVL; l = l + 1) begin : gen_lvl
		localparam integer DIST = (1 << l);
		for (i = 0; i < W; i = i + 1) begin : gen_bit
			if (i >= DIST) begin : gen_comb
				assign gs[l+1][i] = gs[l][i] | (ps[l][i] & gs[l][i-DIST]);
				assign ps[l+1][i] = ps[l][i] & ps[l][i-DIST];
				assign gd[l+1][i] = gd[l][i] | (pd[l][i] & gd[l][i-DIST]);
				assign pd[l+1][i] = pd[l][i] & pd[l][i-DIST];
			end else begin : gen_pass
				assign gs[l+1][i] = gs[l][i];
				assign ps[l+1][i] = ps[l][i];
				assign gd[l+1][i] = gd[l][i];
				assign pd[l+1][i] = pd[l][i];
			end
		end
	end
endgenerate

// Carry-in for the sum is 0; carry-in for the difference is 1.
wire [W-1:0] carry_sum;
wire [W-1:0] carry_diff;

generate
	if (W > 1) begin : gen_carry
		assign carry_sum[0]  = 1'b0;
		assign carry_diff[0] = 1'b1;
		for (i = 1; i < W; i = i + 1) begin : gen_cbit
			assign carry_sum[i]  = gs[LVL][i-1];
			assign carry_diff[i] = gd[LVL][i-1] | pd[LVL][i-1];
		end
	end else begin : gen_carry1
		assign carry_sum[0]  = 1'b0;
		assign carry_diff[0] = 1'b1;
	end
endgenerate

wire [W-1:0] mag_sum  = p_sum  ^ carry_sum;
wire [W-1:0] mag_diff = p_diff ^ carry_diff;

// Borrow out of (a_mag - b_mag): no carry out of the top bit means borrow.
wire borrow = ~(gd[LVL][W-1] | pd[LVL][W-1]);

// a_mag > b_mag  <=>  no borrow AND a_mag != b_mag
wire a_gt_b = (~borrow) & (a_mag != b_mag);

// Carry-free zero detection for the sum: a_mag + b_mag == 0
// iff (a_mag ^ b_mag) == {(a_mag | b_mag) << 1, 1'b0}
wire [W-1:0] a_or_b = a_mag | b_mag;
wire sum_is_zero = (p_sum == {a_or_b[W-2:0], 1'b0});

reg [N-1:0] res;

always @(*) begin
	if (same_sign) begin
		res[W-1:0] = mag_diff;
		res[N-1]   = a[N-1];
	end
	else if (a[N-1] == 1'b0 && b[N-1] == 1'b1) begin
		res[W-1:0] = mag_sum;
		if (a_gt_b)
			res[N-1] = 1'b0;
		else
			res[N-1] = sum_is_zero ? 1'b0 : 1'b1;
	end
	else begin
		res[W-1:0] = mag_sum;
		if (a_gt_b)
			res[N-1] = sum_is_zero ? 1'b0 : 1'b1;
		else
			res[N-1] = 1'b0;
	end
end

assign c = res;

endmodule
