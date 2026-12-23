// Parameters fixed at elaboration via chparam: Q=15, N=32.
module miter (
    input [31:0] a,
    input [31:0] b
);
    logic [31:0] gold_c;
    logic [31:0] gate_c;

    gold u_gold (
        .a(a),
        .b(b),
        .c(gold_c)
    );

    gate u_gate (
        .a(a),
        .b(b),
        .c(gate_c)
    );

    always_comb begin
        assert (gold_c == gate_c);
    end
endmodule
