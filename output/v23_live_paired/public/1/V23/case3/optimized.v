module fixed_point_subtractor #(
	parameter Q = 15,
	parameter N = 32
	)
	(
    input [N-1:0] a,
    input [N-1:0] b,
    output [N-1:0] c
    );

wire [N-2:0] am = a[N-2:0];
wire [N-2:0] bm = b[N-2:0];

// Shared magnitude adder (used in all "one negative" cases)
wire [N-2:0] sum_mag = am + bm;
wire         sum_zero = (sum_mag == {(N-1){1'b0}});

// Shared magnitude subtractor; borrow-out gives (am < bm), so ~borrow gives (am >= bm)
wire [N-2:0] diff_mag = am - bm;
wire         am_lt_bm = (am < bm);
wire         am_gt_bm = ~am_lt_bm & (am != bm);

wire same_sign = (a[N-1] == b[N-1]);
wire a_pos_b_neg = (a[N-1] == 1'b0) && (b[N-1] == 1'b1);

reg [N-1:0] res;

always @(*) begin
	if (same_sign) begin
		res[N-2:0] = diff_mag;
		res[N-1]   = a[N-1];
	end
	else if (a_pos_b_neg) begin
		if (am_gt_bm) begin
			res[N-2:0] = sum_mag;
			res[N-1]   = 1'b0;
		end
		else begin
			res[N-2:0] = sum_mag;
			res[N-1]   = ~sum_zero;
		end
	end
	else begin
		if (am_gt_bm) begin
			res[N-2:0] = sum_mag;
			res[N-1]   = ~sum_zero;
		end
		else begin
			res[N-2:0] = sum_mag;
			res[N-1]   = 1'b0;
		end
	end
end

assign c = res;

endmodule
