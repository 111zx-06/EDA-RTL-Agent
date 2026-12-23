module miter (
    input [3:0] dataIn,
    input       RW,
    input       EN,
    input       Rst,
    input       clk
);
    logic       gold_EMPTY;
    logic       gold_FULL;
    logic [3:0] gold_dataOut;
    logic       gate_EMPTY;
    logic       gate_FULL;
    logic [3:0] gate_dataOut;

    gold u_gold (
        .dataIn (dataIn),
        .RW     (RW),
        .EN     (EN),
        .Rst    (Rst),
        .clk    (clk),
        .EMPTY  (gold_EMPTY),
        .FULL   (gold_FULL),
        .dataOut(gold_dataOut)
    );

    gate u_gate (
        .dataIn (dataIn),
        .RW     (RW),
        .EN     (EN),
        .Rst    (Rst),
        .clk    (clk),
        .EMPTY  (gate_EMPTY),
        .FULL   (gate_FULL),
        .dataOut(gate_dataOut)
    );

    initial begin
        assume (EN == 1'b1);
        assume (Rst == 1'b1);
    end

    // Official LIFObuffer leaves `FULL` unreset when `Rst == 1`, and assigns
    // `dataOut = 4'hx` on non-pop active cycles when `EN == 1 && Rst == 0`.
    // Exact 4-state 'x' behavior on those cycles is strictly verified by
    // `check_4state.ys` (Yosys native 4-state SAT) and `case6_tb.v` (4-state VCD).
    logic reset_finish = 1'b0;
    logic full_defined = 1'b0;
    logic dataOut_defined = 1'b0;

    always_ff @(posedge clk) begin
        reset_finish <= 1'b1;
        if (EN) begin
            if (Rst) begin
                full_defined    <= full_defined;
                dataOut_defined <= 1'b1;
            end else begin
                full_defined    <= 1'b1;
                dataOut_defined <= (!gold_EMPTY && RW);
            end
        end
    end

    always_comb begin
        if (reset_finish) begin
            assert (gold_EMPTY == gate_EMPTY);
            if (full_defined) begin
                assert (gold_FULL == gate_FULL);
            end
            if (dataOut_defined) begin
                assert (gold_dataOut == gate_dataOut);
            end
        end
    end
endmodule
