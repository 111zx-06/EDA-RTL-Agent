"""Offline 0-Token tests for v2.4 M2: mux_addsub, composable multi-plan, and locked-control rewrite."""

from __future__ import annotations

from pathlib import Path
import pytest

from src.optimizer.llm_client import MockLLMClient
from src.optimizer.patcher import validate_local_mode_candidate, validate_locked_control_edit
from src.optimizer.structures import STRUCTURAL_PLAN_NAMES, available_plans, emit_structure
from src.synthesis.evaluator import compute_score_j, run_synthesis
from src.utils.arithmetic import simplify_and_or_add, split_top_addsub
from src.utils.config import AppConfig, REPO_ROOT
from src.utils.rtl_analyzer import analyze_rtl
from src.utils.schemas import CounterexampleSummary, VerificationStatus
from src.verifier.counterexample import control_update
from src.verifier.pipeline import verify_candidate
from src.workflow.final_verifier import prepare_parameter_checks, run_final_verification
from src.workflow.graph import run_optimization_case

CFG = AppConfig(use_cache=False, agent_variant="D", structures_only=True, max_cost_cny=1.0)


def test_split_top_addsub_and_and_or_identity() -> None:
    assert split_top_addsub("a_ext + b_ext") == ("+", "a_ext", "b_ext")
    assert split_top_addsub("{1'b0, a[W-1:0]} - {1'b0, b[W-1:0]}") == (
        "-",
        "{1'b0, a[W-1:0]}",
        "{1'b0, b[W-1:0]}",
    )
    assert split_top_addsub("a + b + c") is None
    assert split_top_addsub("-a") is None
    assert split_top_addsub("sel ? a + b : c") is None
    assert simplify_and_or_add("+", "{1'b0, (a_s1 & b_s1)}", "{1'b0, (a_s1 | b_s1)}") == (
        "{1'b0, a_s1}",
        "{1'b0, b_s1}",
    )
    assert simplify_and_or_add("+", "(x | y)", "(y & x)") == ("y", "x")
    assert simplify_and_or_add("-", "{1'b0, (a & b)}", "{1'b0, (a | b)}") == (
        "{1'b0, (a & b)}",
        "{1'b0, (a | b)}",
    )


@pytest.mark.parametrize(
    "rel,expected_target,min_ops",
    [
        ("tests/fixtures/hidden_sim/sim_h1.v", "alu_wide", 4),
        ("tests/fixtures/hidden_blind_v23/opcode_mac.v", "alu_wide", 5),
        ("tests/fixtures/hidden_blind_v23/pipeline_arithmetic.v", "sum_comb", 2),
    ],
)
def test_mux_addsub_and_composable_reset_trim_proven(
    tmp_path: Path, rel: str, expected_target: str, min_ops: int
) -> None:
    gold = REPO_ROOT / rel
    prof, _ = analyze_rtl(gold, config=CFG)
    ir = prof.arithmetic
    assert ir.get("kind") == "mux_addsub", ir
    assert ir["target"] == expected_target
    assert ir["op_count"] >= min_ops
    assert "composed_reset_trim" in ir
    assert "mux_addsub" in STRUCTURAL_PLAN_NAMES
    assert "mux_addsub_reset_trim" in STRUCTURAL_PLAN_NAMES

    # Check composable plan unlocking order
    assert available_plans(ir, set(), set()) == ["mux_addsub", "reset_trim"]
    assert "mux_addsub_reset_trim" in available_plans(
        ir, {"mux_addsub", "reset_trim"}, {"mux_addsub", "reset_trim"}
    )

    g_m, _ = run_synthesis(gold, prof.top, tmp_path / "g", "gold", config=CFG)
    assert g_m.status == "PASS"

    g_text = gold.read_text(encoding="utf-8-sig")
    for plan in ("mux_addsub", "mux_addsub_reset_trim"):
        code = emit_structure(g_text, prof, plan, tmp_path / f"em_{plan}", CFG)
        cand = tmp_path / f"{plan}.v"
        cand.write_text(code, encoding="utf-8", newline="\n")
        ver = verify_candidate(gold, cand, prof, tmp_path / f"ver_{plan}", config=CFG)
        assert ver.status == VerificationStatus.PROVEN.value, f"{rel} {plan}: {ver.status} {ver.detail}"
        if prof.params:
            pchecks = prepare_parameter_checks(gold, prof, tmp_path / f"p_{plan}", CFG)
            for idx, pc in enumerate(pchecks):
                if pc.get("status") != "valid":
                    continue
                pv = verify_candidate(
                    gold, cand, prof, tmp_path / f"vp_{plan}_{idx}",
                    params=pc["params"], config=CFG,
                )
                assert pv.status == VerificationStatus.PROVEN.value, f"{rel} {plan} param={pc['params']}: {pv.detail}"
        c_m, _ = run_synthesis(cand, prof.top, tmp_path / f"s_{plan}", plan, config=CFG)
        assert c_m.status == "PASS"
        j = compute_score_j(c_m.area_um2, c_m.delay_ps, g_m.area_um2, g_m.delay_ps)
        if plan == "mux_addsub_reset_trim" or min_ops >= 4:
            assert j < 0.80, f"{rel} {plan} did not beat Gold: J={j:.5f}"
        else:
            # 2-op mux_addsub alone may trade small XOR/mux overhead before composing with reset_trim.
            assert j < 0.85, f"{rel} {plan} regressed excessively: J={j:.5f}"


def test_mux_addsub_workflow_0token(tmp_path: Path) -> None:
    for rel in (
        "tests/fixtures/hidden_sim/sim_h1.v",
        "tests/fixtures/hidden_blind_v23/opcode_mac.v",
        "tests/fixtures/hidden_blind_v23/pipeline_arithmetic.v",
    ):
        gold = REPO_ROOT / rel
        res = run_optimization_case(
            gold, tmp_path / f"wf_{gold.stem}", gold.stem,
            is_public_case=False, llm_client=MockLLMClient(responses=[]), config=CFG,
        )
        fv = res["final_verdict"]
        assert fv["verify_status"] == VerificationStatus.PROVEN.value
        assert fv["score_j"] < 0.80, f"{gold.stem} workflow J={fv['score_j']}"
        assert not fv["delivered_is_gold"]
        assert "mux_addsub" in res["proven_plans"]
        assert "mux_addsub_reset_trim" in res["proven_plans"]


def test_mux_addsub_negative_cases(tmp_path: Path) -> None:
    # 1. Single adder only
    s1 = tmp_path / "single.v"
    s1.write_text(
        """module single(input sel, input [7:0] a, input [7:0] b, output reg [8:0] y);
    always @(*) begin
        y = 9'd0;
        if (sel) y = {1'b0, a} + {1'b0, b};
        else y = {1'b0, a};
    end
endmodule
""",
        encoding="utf-8",
    )
    assert analyze_rtl(s1, config=CFG)[0].arithmetic.get("kind") != "mux_addsub"

    # 2. Signed operands
    s2 = tmp_path / "signed_alu.v"
    s2.write_text(
        """module signed_alu(input sel, input signed [7:0] a, input signed [7:0] b, output reg signed [8:0] y);
    always @(*) begin
        if (sel) y = a + b;
        else y = a - b;
    end
endmodule
""",
        encoding="utf-8",
    )
    assert analyze_rtl(s2, config=CFG)[0].arithmetic.get("kind") != "mux_addsub"

    # 3. Conflicting double write inside the same branch
    s3 = tmp_path / "dup_write.v"
    s3.write_text(
        """module dup_write(input sel, input en, input [7:0] a, input [7:0] b, input [7:0] c, output reg [8:0] out_y);
    reg [8:0] tmp;
    always @(*) begin
        tmp = 9'd0;
        if (sel) begin
            tmp = {1'b0, a} + {1'b0, b};
            if (en) tmp = {1'b0, b} + {1'b0, c};
        end else begin
            tmp = {1'b0, a} - {1'b0, c};
        end
        out_y = tmp;
    end
endmodule
""",
        encoding="utf-8",
    )
    assert analyze_rtl(s3, config=CFG)[0].arithmetic.get("kind") != "mux_addsub"


def test_validate_local_mode_and_locked_control(tmp_path: Path) -> None:
    # Positive 1: bounded scalar-carry continuous assign (case2 L39)
    c2 = REPO_ROOT / "benchmarks/public/case2/rtl.v"
    c2_prof, _ = analyze_rtl(c2, config=CFG)
    c2_txt = c2.read_text(encoding="utf-8-sig")
    ok, reason = validate_local_mode_candidate(
        c2_txt,
        c2_txt.replace("abs_value_i + round_up", "round_up + abs_value_i"),
        c2_prof,
        work_dir=tmp_path / "c2_br",
    )
    assert ok, reason

    # Positive 2: non-blocking datapath RHS edit with locked control skeleton on sim_h1
    h1 = REPO_ROOT / "tests/fixtures/hidden_sim/sim_h1.v"
    h1_prof, _ = analyze_rtl(h1, config=CFG)
    h1_txt = h1.read_text(encoding="utf-8-sig")
    ok, reason = validate_local_mode_candidate(
        h1_txt,
        h1_txt.replace("acc_reg <= acc_sum[W-1:0];", "acc_reg <= (acc_sum[W-1:0]);"),
        h1_prof,
        work_dir=tmp_path / "h1_nb",
    )
    assert ok, reason

    # Positive 3: combinational add/sub rewrite inside always @(*)
    ok, reason = validate_locked_control_edit(
        h1_txt,
        h1_txt.replace(
            "2'b10:   alu_wide = {1'b0, (a_s1 ^ b_s1)} + {{W{1'b0}}, 1'b1};",
            "2'b10:   alu_wide = {1'b0, a_s1 ^ b_s1} + {{W{1'b0}}, 1'b1};",
        ),
        h1_prof,
        work_dir=tmp_path / "h1_comb",
    )
    assert ok, reason

    # Negatives: reset modification, always header edit, control output edit, port width change, ===
    bad_cases = [
        h1_txt.replace("if (!arst_n)", "if (arst_n)"),
        h1_txt.replace("always @(posedge clk_i or negedge arst_n)", "always @(posedge clk_i)"),
        h1_txt.replace("out_vld <= vld_s2;", "out_vld <= ~vld_s2;"),
        h1_txt.replace("output reg  [W-1:0] out_sum,", "output reg  [W:0] out_sum,"),
        h1_txt.replace("if (in_vld)", "if (in_vld === 1'b1)"),
    ]
    for idx, bad in enumerate(bad_cases):
        b_ok, b_r = validate_locked_control_edit(
            h1_txt, bad, h1_prof, work_dir=tmp_path / f"bad_{idx}"
        )
        assert not b_ok, f"negative case {idx} should fail: {b_r}"


def test_control_update_triggers_local_on_x_state_mismatch() -> None:
    h1_prof, _ = analyze_rtl(REPO_ROOT / "tests/fixtures/hidden_sim/sim_h1.v", config=CFG)
    s: dict = {}
    s.update(
        control_update(
            s, h1_prof, "h1", CounterexampleSummary("X_STATE_MISMATCH", "l1", "x diff", diff_ports=["out_vld"])
        )
    )
    assert s["control_streak"] == 1 and not s["local_pending"]
    s.update(
        control_update(
            s, h1_prof, "h2", CounterexampleSummary("X_STATE_MISMATCH", "l1", "x diff", diff_ports=["out_ovf"])
        )
    )
    assert s["control_streak"] == 2 and s["local_pending"]
