module fixed_point_subtractor #(
	parameter Q = 15,
	parameter N = 32
	)
	(
    input [N-1:0] a,
    input [N-1:0] b,
    output [N-1:0] c
    );

wire [N-2:0] a_mag = a[N-2:0];
wire [N-2:0] b_mag = b[N-2:0];

wire sa = a[N-1];
wire sb = b[N-1];

// Shared arithmetic resources
wire [N-2:0] diff = a_mag - b_mag;
wire [N-2:0] sum  = a_mag + b_mag;
wire         sum_zero = (sum == {(N-1){1'b0}});
wire         a_gt_b   = (a_mag > b_mag);

// Branch decode
wire same_sign = (sa == sb);
wire a_pos_b_neg = (~sa) & sb;

// Magnitude selection
wire [N-2:0] mag = same_sign ? diff : sum;

// Sign selection
// same_sign:            sign = sa
// a_pos_b_neg & a>b:    sign = 0
// a_pos_b_neg & !(a>b): sign = sum_zero ? 0 : 1
// a_neg_b_pos & a>b:    sign = sum_zero ? 0 : 1
// a_neg_b_pos & !(a>b): sign = 0
wire sign_other = a_pos_b_neg ? (a_gt_b ? 1'b0 : ~sum_zero)
                              : (a_gt_b ? ~sum_zero : 1'b0);

wire sign = same_sign ? sa : sign_other;

assign c = {sign, mag};

endmodule
