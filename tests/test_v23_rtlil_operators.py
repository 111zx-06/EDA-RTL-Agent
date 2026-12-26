"""Offline tests for generalized deterministic RTLIL operators (v1 feasibility)."""
from __future__ import annotations

from pathlib import Path

import pytest

from src.optimizer.structures import available_plans, emit_structure
from src.synthesis.evaluator import run_synthesis
from src.utils.config import AppConfig, REPO_ROOT
from src.utils.rtl_analyzer import analyze_rtl
from src.verifier.l0_lint import run_l0_lint
from src.verifier.l1_formal import run_l1_formal
from src.verifier.l2_sim import run_l2_simulation
from src.verifier.pipeline import aggregate_verification_status
from src.workflow.budget import settle_round

CFG = AppConfig(use_cache=False)


def _prove_full(gold: Path, cand: Path, profile, work: Path, params: dict | None = None) -> str:
    l0, _ = run_l0_lint(gold, cand, profile, work / "lint", CFG)
    assert l0.status == "PROVEN", l0.detail
    checks = run_l1_formal(gold, cand, profile, work / "formal", params=params, config=CFG)
    return aggregate_verification_status(checks)[0]


def test_presum_inline_slice_recovery_without_wire_views(tmp_path):
    """3-stage pipelined adder with direct port slices (no intermediate wire views)."""
    n, w = 3, 8
    src = f"""module inline_pipe(
    input clock, input clear, input start,
    input [{w*n-1}:0] left, input [{w*n-1}:0] right,
    output [{w*n}:0] total, output reg done
);
    reg v0, v1;
    reg [{w-1}:0] l1_d0, r1_d0, l2_d0, r2_d0, l2_d1, r2_d1;
    reg [{w-1}:0] s0, s0_d0, s0_d1, s1, s1_d0, s2;
    reg z0, z1, z2;
    always @(posedge clock or posedge clear) begin
        if (clear) begin
            v0 <= 0; v1 <= 0; done <= 0;
            l1_d0 <= 0; r1_d0 <= 0; l2_d0 <= 0; r2_d0 <= 0; l2_d1 <= 0; r2_d1 <= 0;
            s0 <= 0; s0_d0 <= 0; s0_d1 <= 0; s1 <= 0; s1_d0 <= 0; s2 <= 0;
            z0 <= 0; z1 <= 0; z2 <= 0;
        end else begin
            v0 <= start; v1 <= v0; done <= v1;
            l1_d0 <= left[{2*w-1}:{w}]; r1_d0 <= right[{2*w-1}:{w}];
            l2_d0 <= left[{3*w-1}:{2*w}]; r2_d0 <= right[{3*w-1}:{2*w}];
            l2_d1 <= l2_d0; r2_d1 <= r2_d0;
            s0_d0 <= s0; s0_d1 <= s0_d0; s1_d0 <= s1;
            if (start) {{z0, s0}} <= left[{w-1}:0] + right[{w-1}:0];
            if (v0) {{z1, s1}} <= l1_d0 + r1_d0 + z0;
            if (v1) {{z2, s2}} <= l2_d1 + r2_d1 + z1;
        end
    end
    assign total = {{z2, s2, s1_d0, s0_d1}};
endmodule
"""
    ref = tmp_path / "inline_pipe.v"
    ref.write_text(src, encoding="utf-8", newline="\n")
    prof, _ = analyze_rtl(ref, config=CFG)
    assert prof.arithmetic.get("kind") == "presum"
    assert prof.arithmetic["latency"] == 3
    code = emit_structure(src, prof, "presum_blocks_trim", tmp_path / "emit", CFG)
    cand = tmp_path / "opt.v"
    cand.write_text(code, encoding="utf-8", newline="\n")
    assert _prove_full(ref, cand, prof, tmp_path / "ver") == "PROVEN"


@pytest.mark.parametrize("cmp_op,sym", [("ge", ">="), ("gt", ">"), ("le", "<="), ("lt", "<")])
@pytest.mark.parametrize("with_rev", [False, True])
def test_cmp_sub_pair_comb_and_negative_guards(tmp_path, cmp_op, sym, with_rev):
    rev_line = "    wire [7:0] d_ba = b - a;\n" if with_rev else ""
    out_rev = ", output [7:0] out_rev" if with_rev else ""
    assign_rev = "    assign out_rev = d_ba;\n" if with_rev else ""
    src = f"""module cmp_sub_test(
    input [7:0] a, input [7:0] b,
    output flag, output [7:0] out_ab{out_rev}
);
    wire cmp_res = (a {sym} b);
    wire [7:0] d_ab = a - b;
{rev_line}    assign flag = cmp_res;
    assign out_ab = d_ab;
{assign_rev}endmodule
"""
    ref = tmp_path / "cmp_sub.v"
    ref.write_text(src, encoding="utf-8", newline="\n")
    prof, _ = analyze_rtl(ref, config=CFG)
    assert prof.arithmetic.get("kind") == "cmp_sub_pair"
    assert prof.arithmetic["pairs"][0]["cmp_op"] == cmp_op
    assert bool(prof.arithmetic["pairs"][0]["rev_name"]) == with_rev
    code = emit_structure(src, prof, "cmp_sub_fuse", tmp_path / "emit", CFG)
    cand = tmp_path / "opt.v"
    cand.write_text(code, encoding="utf-8", newline="\n")
    assert _prove_full(ref, cand, prof, tmp_path / "ver") == "PROVEN"

    # Negative guards: signed ports, 4-state literal, parameterized module
    for bad in (
        src.replace("input [7:0] a", "input signed [7:0] a"),
        src.replace("assign flag = cmp_res;", "assign flag = cmp_res ? 1'b1 : 1'bx;"),
        src.replace("module cmp_sub_test(", "module cmp_sub_test #(parameter W=8) ("),
    ):
        ref.write_text(bad, encoding="utf-8", newline="\n")
        assert analyze_rtl(ref, config=CFG)[0].arithmetic == {}


def test_cmp_sub_pair_real_sim_h4(tmp_path):
    gold = REPO_ROOT / "tests/fixtures/hidden_sim/sim_h4.v"
    prof, _ = analyze_rtl(gold, config=CFG)
    assert prof.arithmetic.get("kind") == "cmp_sub_pair"
    assert available_plans(prof.arithmetic, set(), set()) == ["cmp_sub_fuse"]

    m0, _ = run_synthesis(gold, prof.top, tmp_path / "gold_syn", label="gold", config=CFG)
    code = emit_structure(gold.read_text(encoding="utf-8-sig"), prof, "cmp_sub_fuse", tmp_path / "emit", CFG)
    cand = tmp_path / "opt.v"
    cand.write_text(code, encoding="utf-8", newline="\n")
    assert _prove_full(gold, cand, prof, tmp_path / "ver") == "PROVEN"
    sim = run_l2_simulation(gold, cand, prof, tmp_path / "l2", random_cycles=200, config=CFG)
    assert sim.status == "SIM_PASS", sim.detail

    m1, _ = run_synthesis(cand, prof.top, tmp_path / "cand_syn", label="cand", config=CFG)
    j = 0.5 * (m1.area_um2 / m0.area_um2) + 0.3 * (m1.delay_ps / m0.delay_ps)
    assert j < 0.74, f"Expected sim_h4 J < 0.74, got {j:.5f}"


@pytest.mark.parametrize("is_async", [False, True])
def test_reset_trim_synthetic_pipelines(tmp_path, is_async):
    sens = "posedge clk or negedge rst_n" if is_async else "posedge clk"
    src = f"""module pipe_trim(
    input clk, input rst_n, input vld_i,
    input [7:0] d_i, output reg vld_o, output reg [7:0] d_o
);
    reg vld_s1;
    reg [7:0] d_s1;
    always @({sens}) begin
        if (!rst_n) begin
            vld_s1 <= 1'b0;
            d_s1   <= 8'd0;
            vld_o  <= 1'b0;
            d_o    <= 8'd0;
        end else begin
            vld_s1 <= vld_i;
            if (vld_i) d_s1 <= d_i + 8'd1;
            vld_o <= vld_s1;
            if (vld_s1) d_o <= d_s1 + 8'd2;
        end
    end
endmodule
"""
    ref = tmp_path / "pipe_trim.v"
    ref.write_text(src, encoding="utf-8", newline="\n")
    prof, _ = analyze_rtl(ref, config=CFG)
    assert prof.arithmetic.get("kind") == "reset_trim"
    assert prof.arithmetic["trim_regs"] == ["d_s1"]
    code = emit_structure(src, prof, "reset_trim", tmp_path / "emit", CFG)
    cand = tmp_path / "opt.v"
    cand.write_text(code, encoding="utf-8", newline="\n")
    assert _prove_full(ref, cand, prof, tmp_path / "ver") == "PROVEN"
    sim = run_l2_simulation(ref, cand, prof, tmp_path / "l2", random_cycles=150, config=CFG)
    assert sim.status == "SIM_PASS", sim.detail


@pytest.mark.parametrize(
    "rel_path,must_include,must_exclude,param_widths",
    [
        ("tests/fixtures/hidden_sim/sim_h1.v", {"a_s1", "b_s1", "res_s2"}, {"acc_reg", "vld_s1", "vld_s2"}, [8, 12, 16]),
        ("tests/fixtures/hidden_blind_v23/pipeline_arithmetic.v", {"a_s1", "b_s1", "raw_s2"}, {"vld_s1", "vld_s2"}, [8, 12, 16]),
        ("tests/fixtures/hidden_blind_v23/opcode_mac.v", {"a_s1", "b_s1", "sat_s1"}, {"clr_s1", "vld_s1", "op_s1", "acc_o"}, []),
        ("tests/fixtures/hidden_blind_v23/bypass_queue.v", {"slot0", "slot1", "slot2", "slot3"}, {"wr_ptr", "rd_ptr", "count_o"}, [8, 12, 16]),
    ],
)
def test_reset_trim_real_cases_and_params(tmp_path, rel_path, must_include, must_exclude, param_widths):
    gold = REPO_ROOT / rel_path
    prof, _ = analyze_rtl(gold, config=CFG)
    ir = prof.arithmetic
    rt_ir = ir.get("composed_reset_trim") if ir.get("kind") == "mux_addsub" else ir
    assert rt_ir and rt_ir.get("kind") == "reset_trim", f"{rel_path}: got {ir}"
    trim_set = set(rt_ir["trim_regs"])
    assert must_include <= trim_set, f"{rel_path}: missing {must_include - trim_set} in {trim_set}"
    assert not (must_exclude & trim_set), f"{rel_path}: unexpectedly trimmed {must_exclude & trim_set}"

    plans = ["reset_trim"]
    if rt_ir.get("has_sync_clear"):
        plans.append("reset_trim_noclr")
    src = gold.read_text(encoding="utf-8-sig")
    for plan in plans:
        code = emit_structure(src, prof, plan, tmp_path / plan, CFG)
        cand = tmp_path / f"{plan}.v"
        cand.write_text(code, encoding="utf-8", newline="\n")
        assert _prove_full(gold, cand, prof, tmp_path / f"ver_{plan}") == "PROVEN"
        sim = run_l2_simulation(gold, cand, prof, tmp_path / f"l2_{plan}", random_cycles=150, config=CFG)
        assert sim.status == "SIM_PASS", sim.detail
        for w in param_widths:
            assert _prove_full(gold, cand, prof, tmp_path / f"ver_{plan}_w{w}", params={"W": w}) == "PROVEN"


@pytest.mark.parametrize(
    "rel_path",
    [
        "tests/fixtures/hidden_sim/sim_h3.v",
        "benchmarks/public/case5/rtl.v",
        "benchmarks/public/case6/rtl.v",
        "benchmarks/public/case8/rtl.v",
    ],
)
def test_reset_trim_negative_cases(rel_path):
    prof, _ = analyze_rtl(REPO_ROOT / rel_path, config=CFG)
    assert prof.arithmetic.get("kind") != "reset_trim", f"unexpected reset_trim on {rel_path}: {prof.arithmetic}"


def test_settle_round_structure_does_not_burn_patience():
    s = dict(round_idx=1, init_beam_k=2, tier_name="M", round_kind="structure", no_improve_streak=1)
    res = settle_round(s, improved=False, gain=-0.01)
    assert res["no_improve_streak"] == 1
