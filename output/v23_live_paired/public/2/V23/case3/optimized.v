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

wire [N-2:0] sum  = am + bm;
wire [N-2:0] diff = am - bm;
wire         gt   = (am > bm);
wire         sum_zero = (sum == {(N-1){1'b0}});

wire same_sign = (a[N-1] == b[N-1]);
wire a_pos_b_neg = (a[N-1] == 1'b0) && (b[N-1] == 1'b1);

// Magnitude selection
wire [N-2:0] mag = same_sign ? diff : sum;

// Sign selection
// same_sign: sign = a[N-1]
// a_pos_b_neg: gt ? 0 : (sum_zero ? 0 : 1)
// else (a_neg_b_pos): gt ? (sum_zero ? 0 : 1) : 0
wire sign_apbn = gt ? 1'b0 : (sum_zero ? 1'b0 : 1'b1);
wire sign_anbp = gt ? (sum_zero ? 1'b0 : 1'b1) : 1'b0;

wire sign = same_sign   ? a[N-1] :
            a_pos_b_neg ? sign_apbn :
                          sign_anbp;

assign c = {sign, mag};

endmodule
