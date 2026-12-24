module fixed_point_subtractor #(
	parameter Q = 15,
	parameter N = 32
	)
	(
    input [N-1:0] a,
    input [N-1:0] b,
    output [N-1:0] c
    );

wire [N-2:0] amag = a[N-2:0];
wire [N-2:0] bmag = b[N-2:0];

wire [N-2:0] sum  = amag + bmag;
wire [N-2:0] diff = amag - bmag;
wire         gt   = (amag > bmag);
wire         sum_zero = ~(|sum);

wire same_sign = (a[N-1] == b[N-1]);

// Sign bit per original branch semantics:
//  same sign            -> a[N-1]
//  a=0, b=1 (a pos,b neg)-> 0 if gt else (sum_zero ? 0 : 1)
//  a=1, b=0 (a neg,b pos)-> (sum_zero ? 0 : 1) if gt else 0
wire sign_ab = (~a[N-1]) & b[N-1];
wire sign_ba = a[N-1] & (~b[N-1]);

wire sign_ab_val = gt ? 1'b0 : (sum_zero ? 1'b0 : 1'b1);
wire sign_ba_val = gt ? (sum_zero ? 1'b0 : 1'b1) : 1'b0;

wire sign_bit = same_sign ? a[N-1] :
                sign_ab   ? sign_ab_val :
                            sign_ba_val;

wire [N-2:0] mag = same_sign ? diff : sum;

assign c = {sign_bit, mag};

endmodule
