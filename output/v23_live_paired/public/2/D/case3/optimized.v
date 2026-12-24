module fixed_point_subtractor #(
	parameter Q = 15,
	parameter N = 32
	)
	(
    input [N-1:0] a,
    input [N-1:0] b,
    output [N-1:0] c
    );

wire [N-2:0] a_lo = a[N-2:0];
wire [N-2:0] b_lo = b[N-2:0];

// Shared magnitude adder (used by all "one negative" branches)
wire [N-1:0] mag_add = {1'b0, a_lo} + {1'b0, b_lo};
wire [N-2:0] sum_lo  = mag_add[N-2:0];
wire         sum_zero = (sum_lo == {(N-1){1'b0}});

// Shared magnitude subtractor (used by "both same sign" branch)
wire [N-1:0] mag_sub = {1'b0, a_lo} - {1'b0, b_lo};
wire [N-2:0] diff_lo = mag_sub[N-2:0];

// a_lo > b_lo  (unsigned comparison, matching Gold)
wire a_gt_b = (a_lo > b_lo);

wire same_sign = (a[N-1] == b[N-1]);

// Sign for the "one negative" case:
//   a>=0,b<0 : sign = 0 if a_lo > b_lo else (sum_zero ? 0 : 1)
//   a<0,b>=0 : sign = (sum_zero ? 0 : 1) if a_lo > b_lo else 0
wire a_pos_b_neg = (~a[N-1]) & b[N-1];
wire one_neg_sign = a_pos_b_neg ? (a_gt_b ? 1'b0 : ~sum_zero)
                                : (a_gt_b ? ~sum_zero : 1'b0);

wire [N-2:0] res_lo = same_sign ? diff_lo : sum_lo;
wire         res_msb = same_sign ? a[N-1] : one_neg_sign;

assign c = {res_msb, res_lo};

endmodule
