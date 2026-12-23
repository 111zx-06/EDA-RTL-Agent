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
wire a_sign = a[N-1];
wire b_sign = b[N-1];

// Unified carry generation for both sum and difference
wire [N-2:0] sum = a_mag + b_mag;
wire [N-2:0] diff = a_mag - b_mag;

// Compare a_mag > b_mag using borrow-out of subtraction
wire a_gt_b = (a_mag > b_mag);

// Zero detection for sum
wire sum_zero = ~(|sum);

// Sign selection logic
wire same_sign = (a_sign == b_sign);
wire a_pos_b_neg = (a_sign == 0) && (b_sign == 1);
wire a_neg_b_pos = (a_sign == 1) && (b_sign == 0);

// Magnitude result selection using XOR-gated mux-free structure
wire [N-2:0] mag_result;
wire result_sign;

// Case 1: same sign -> diff, sign = a_sign
// Case 2: a positive, b negative -> sum if a>b else sum, sign = 0 if a>b else (sum_zero ? 0 : 1)
// Case 3: a negative, b positive -> sum if a>b else sum, sign = (sum_zero ? 0 : 1) if a>b else 0

wire use_sum = ~same_sign;
wire [N-2:0] mag_sel = use_sum ? sum : diff;

// Sign computation with XOR-gated logic
wire sign_case1 = a_sign;
wire sign_case2 = a_pos_b_neg ? (a_gt_b ? 1'b0 : (sum_zero ? 1'b0 : 1'b1)) : 1'b0;
wire sign_case3 = a_neg_b_pos ? (a_gt_b ? (sum_zero ? 1'b0 : 1'b1) : 1'b0) : 1'b0;

assign result_sign = same_sign ? sign_case1 : (a_pos_b_neg ? sign_case2 : sign_case3);

assign c = {result_sign, mag_sel};

endmodule
