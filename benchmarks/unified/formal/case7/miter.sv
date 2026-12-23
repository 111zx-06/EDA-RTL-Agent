// Parameters fixed at elaboration via chparam: DATA_WIDTH=64, STG_WIDTH=16.
module miter (
    input        clk,
    input        rst_n,
    input        i_en,
    input [63:0] adda,
    input [63:0] addb
);
    logic [64:0] gold_result;
    logic        gold_o_en;
    logic [64:0] gate_result;
    logic        gate_o_en;

    gold u_gold (
        .clk   (clk),
        .rst_n (rst_n),
        .i_en  (i_en),
        .adda  (adda),
        .addb  (addb),
        .result(gold_result),
        .o_en  (gold_o_en)
    );

    gate u_gate (
        .clk   (clk),
        .rst_n (rst_n),
        .i_en  (i_en),
        .adda  (adda),
        .addb  (addb),
        .result(gate_result),
        .o_en  (gate_o_en)
    );

    initial begin
        assume (rst_n == 1'b0);
    end

    logic reset_finish = 1'b0;
    always_ff @(posedge clk) begin
        reset_finish <= 1'b1;
    end

    // Both control (`o_en`) and data (`result`) assertions sit outside
    // any `if (gold_o_en)` gate to catch spurious pulses and stale outputs.
    always_comb begin
        if (reset_finish) begin
            assert (gold_o_en == gate_o_en);
            assert (gold_result == gate_result);
        end
    end
endmodule
