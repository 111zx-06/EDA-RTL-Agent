module miter (
    input [15:0] A,
    input [ 7:0] B
);
    logic [15:0] gold_result;
    logic [15:0] gold_odd;
    logic [15:0] gate_result;
    logic [15:0] gate_odd;

    gold u_gold (
        .A     (A),
        .B     (B),
        .result(gold_result),
        .odd   (gold_odd)
    );

    gate u_gate (
        .A     (A),
        .B     (B),
        .result(gate_result),
        .odd   (gate_odd)
    );

    // No `assume (B != 0)`: divide-by-zero behavior must match official Gold exactly.
    always_comb begin
        assert (gold_result == gate_result);
        assert (gold_odd == gate_odd);
    end
endmodule
