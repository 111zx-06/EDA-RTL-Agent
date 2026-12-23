module miter (
    input       clk,
    input       rst,
    input [7:0] dividend,
    input [7:0] divisor,
    input       sign,
    input       opn_valid,
    input       res_ready
);
    logic        gold_res_valid;
    logic [15:0] gold_result;
    logic        gate_res_valid;
    logic [15:0] gate_result;

    gold u_gold (
        .clk      (clk),
        .rst      (rst),
        .dividend (dividend),
        .divisor  (divisor),
        .sign     (sign),
        .opn_valid(opn_valid),
        .res_valid(gold_res_valid),
        .res_ready(res_ready),
        .result   (gold_result)
    );

    gate u_gate (
        .clk      (clk),
        .rst      (rst),
        .dividend (dividend),
        .divisor  (divisor),
        .sign     (sign),
        .opn_valid(opn_valid),
        .res_valid(gate_res_valid),
        .res_ready(res_ready),
        .result   (gate_result)
    );

    // No `assume (divisor != 0)` and no `assume ($stable(sign))`:
    // divide-by-zero and dynamic `sign` behavior must match official Gold exactly.
    initial begin
        assume (rst == 1'b1);
    end

    logic reset_finish = 1'b0;
    always_ff @(posedge clk) begin
        reset_finish <= 1'b1;
    end

    // Both handshake (`res_valid`) and data (`result`) assertions are unconditional
    // after initial reset.
    always_comb begin
        if (reset_finish) begin
            assert (gold_res_valid == gate_res_valid);
            assert (gold_result == gate_result);
        end
    end
endmodule
