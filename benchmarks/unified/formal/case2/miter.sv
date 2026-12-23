// Parameters fixed at elaboration via chparam: DAT_WIDTH=24.
module miter (
    input  [23:0] abs_value_i,
    input         sign_i,
    input  [ 1:0] round_sticky_bits_i,
    input  [ 2:0] rnd_mode_i,
    input         effective_subtraction_i
);
    logic [23:0] gold_abs_rounded_o;
    logic        gold_sign_o;
    logic        gold_exact_zero_o;
    logic [23:0] gate_abs_rounded_o;
    logic        gate_sign_o;
    logic        gate_exact_zero_o;

    gold u_gold (
        .abs_value_i            (abs_value_i),
        .sign_i                 (sign_i),
        .round_sticky_bits_i    (round_sticky_bits_i),
        .rnd_mode_i             (rnd_mode_i),
        .effective_subtraction_i(effective_subtraction_i),
        .abs_rounded_o          (gold_abs_rounded_o),
        .sign_o                 (gold_sign_o),
        .exact_zero_o           (gold_exact_zero_o)
    );

    gate u_gate (
        .abs_value_i            (abs_value_i),
        .sign_i                 (sign_i),
        .round_sticky_bits_i    (round_sticky_bits_i),
        .rnd_mode_i             (rnd_mode_i),
        .effective_subtraction_i(effective_subtraction_i),
        .abs_rounded_o          (gate_abs_rounded_o),
        .sign_o                 (gate_sign_o),
        .exact_zero_o           (gate_exact_zero_o)
    );

    // 2-state SBY smtbmc models `default: round_up = 1'bx;` as an arbitrary 0/1 value,
    // which would cause spurious counterexamples on modes 3'd5..3'd7.
    // Illegal modes 5..7 with exact 4-state 'x' semantics are proved unconditionally by
    // check_4state.ys (native Yosys 4-state SAT with -keepdc) and check.eqy.
    always_comb begin
        assume (rnd_mode_i <= 3'd4);
    end

    always_comb begin
        assert (gold_abs_rounded_o == gate_abs_rounded_o);
        assert (gold_sign_o == gate_sign_o);
        assert (gold_exact_zero_o == gate_exact_zero_o);
    end
endmodule
