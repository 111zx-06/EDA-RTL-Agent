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

reg [N-1:0] res;

// Shared magnitude datapath (W bits)
wire [W-1:0] a_mag = a[W-1:0];
wire [W-1:0] b_mag = b[W-1:0];

// Same-sign branch: difference of magnitudes
wire [W-1:0] diff = a_mag - b_mag;

// Mixed-sign branch: sum of magnitudes (shared by both mixed-sign cases)
wire [W-1:0] sum  = a_mag + b_mag;

// Carry-free zero detect on the sum: sum == 0  <=>  (a^b) == {(a|b)<<1, 1'b0}
wire [W-1:0] p_or  = a_mag | b_mag;
wire [W-1:0] p_xor = a_mag ^ b_mag;
wire         sum_is_zero = (p_xor == {p_or[W-2:0], 1'b0});

// Magnitude comparison a_mag > b_mag, folded into the subtractor borrow:
// a - b borrows (i.e. a < b) when the carry-out of a + ~b + 1 is 0.
wire [W:0]   cmp_ext = {1'b0, a_mag} + {1'b0, ~b_mag} + {{W{1'b0}}, 1'b1};
wire         a_ge_b  = cmp_ext[W];
wire         a_gt_b  = a_ge_b & (a_mag != b_mag);

wire a_neg = a[N-1];
wire b_neg = b[N-1];

always @(*) begin
	if (a_neg == b_neg) begin
		// both negative or both positive
		res[W-1:0] = diff;
		res[N-1]   = a_neg;
	end
	else if (a_neg == 1'b0 && b_neg == 1'b1) begin
		// a positive, b negative
		res[W-1:0] = sum;
		if (a_gt_b)
			res[N-1] = 1'b0;
		else
			res[N-1] = ~sum_is_zero;
	end
	else begin
		// a negative, b positive
		res[W-1:0] = sum;
		if (a_gt_b)
			res[N-1] = ~sum_is_zero;
		else
			res[N-1] = 1'b0;
	end
end

assign c = res;

endmodule
