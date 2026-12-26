module probe72_04 (
    input wire [31:0] reference,
    input wire [31:0] sample,
    output wire [9:0] distance
);
    wire [7:0] r0 = reference[7:0];
    wire [7:0] r1 = reference[15:8];
    wire [7:0] r2 = reference[23:16];
    wire [7:0] r3 = reference[31:24];
    wire [7:0] s0 = sample[7:0];
    wire [7:0] s1 = sample[15:8];
    wire [7:0] s2 = sample[23:16];
    wire [7:0] s3 = sample[31:24];

    wire [7:0] d0 = (r0 >= s0) ? r0 - s0 : s0 - r0;
    wire [7:0] d1 = (r1 >= s1) ? r1 - s1 : s1 - r1;
    wire [7:0] d2 = (r2 >= s2) ? r2 - s2 : s2 - r2;
    wire [7:0] d3 = (r3 >= s3) ? r3 - s3 : s3 - r3;
    assign distance = d0 + d1 + d2 + d3;
endmodule
