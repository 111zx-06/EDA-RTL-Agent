"""Unit tests for v2.4-R2: mux_addsub_csa2, duplicate trailing REPLACE tolerance, XZ hints, and proven_plans persistence."""

from __future__ import annotations

import json
from pathlib import Path
import pytest

from src.optimizer.patcher import parse_search_replace_strict
from src.optimizer.structures import STRUCTURAL_PLAN_NAMES, available_plans, emit_structure
from src.synthesis.evaluator import compute_score_j, run_synthesis
from src.utils.config import AppConfig, REPO_ROOT
from src.utils.report_writer import write_case_report
from src.utils.rtl_analyzer import analyze_rtl
from src.utils.schemas import FailureClass, SubcheckResult, VerificationStatus
from src.verifier.counterexample import derive_xz_negative_constraint, extract_counterexample
from src.verifier.pipeline import verify_candidate
from src.workflow.final_verifier import prepare_parameter_checks

CFG = AppConfig(use_cache=False, agent_variant="D", structures_only=True, max_cost_cny=1.0)


@pytest.mark.parametrize(
    "rel",
    [
        "tests/fixtures/hidden_sim/sim_h1.v",
        "tests/fixtures/hidden_blind_v23/opcode_mac.v",
        "tests/fixtures/hidden_blind_v23/pipeline_arithmetic.v",
    ],
)
def test_mux_addsub_csa2_and_composed_proven(tmp_path: Path, rel: str) -> None:
    gold = REPO_ROOT / rel
    prof, _ = analyze_rtl(gold, config=CFG)
    ir = prof.arithmetic
    assert ir.get("kind") == "mux_addsub"
    assert "mux_addsub_csa2" in STRUCTURAL_PLAN_NAMES
    assert "mux_addsub_csa2_reset_trim" in STRUCTURAL_PLAN_NAMES
    assert available_plans(ir, set(), set()) == ["mux_addsub", "reset_trim"]
    after_base = available_plans(ir, {"mux_addsub", "reset_trim"}, {"mux_addsub", "reset_trim"})
    assert "mux_addsub_csa2" in after_base
    assert "mux_addsub_csa2_reset_trim" in after_base

    g_m, _ = run_synthesis(gold, prof.top, tmp_path / "g", "gold", config=CFG)
    assert g_m.status == "PASS"

    g_text = gold.read_text(encoding="utf-8-sig")
    for plan in ("mux_addsub_csa2", "mux_addsub_csa2_reset_trim"):
        code = emit_structure(g_text, prof, plan, tmp_path / f"em_{plan}", CFG)
        assert "gen_rtlo_csa2" in code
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
                assert pv.status == VerificationStatus.PROVEN.value, (
                    f"{rel} {plan} param={pc['params']}: {pv.status} {pv.detail}"
                )
        c_m, _ = run_synthesis(cand, prof.top, tmp_path / f"s_{plan}", plan, config=CFG)
        assert c_m.status == "PASS"
        j = compute_score_j(c_m.area_um2, c_m.delay_ps, g_m.area_um2, g_m.delay_ps)
        assert j < 0.85, f"{rel} {plan} unexpected regression: J={j:.5f}"


def test_parse_search_replace_tolerates_duplicate_trailing_close() -> None:
    dup_close = (
        "<<<<<<< SEARCH\n"
        "assign a = b;\n"
        "=======\n"
        "assign a = ~b;\n"
        ">>>>>>> REPLACE\n"
        ">>>>>>> REPLACE\n"
    )
    ok, blocks, err = parse_search_replace_strict(dup_close)
    assert ok and err == "NONE" and len(blocks) == 1
    assert blocks[0] == ("assign a = b;", "assign a = ~b;")

    # Truncated marker must still fail
    trunc = dup_close[:-2]
    ok_t, b_t, err_t = parse_search_replace_strict(trunc)
    assert not ok_t and b_t == [] and err_t == FailureClass.PATCH_PARSE_ERROR.value

    # Leading stray REPLACE must still fail
    leading = ">>>>>>> REPLACE\n<<<<<<< SEARCH\nx\n=======\ny\n>>>>>>> REPLACE\n"
    ok_l, b_l, err_l = parse_search_replace_strict(leading)
    assert not ok_l and b_l == [] and err_l == FailureClass.PATCH_PARSE_ERROR.value

    # Nested SEARCH must still fail
    nested = "<<<<<<< SEARCH\n<<<<<<< SEARCH\nx\n=======\ny\n>>>>>>> REPLACE\n"
    ok_n, b_n, err_n = parse_search_replace_strict(nested)
    assert not ok_n and b_n == [] and err_n == FailureClass.PATCH_PARSE_ERROR.value

    # Stray REPLACE after non-empty prose must still fail
    prose_after = (
        "<<<<<<< SEARCH\n"
        "a\n"
        "=======\n"
        "b\n"
        ">>>>>>> REPLACE\n"
        "extra note\n"
        ">>>>>>> REPLACE\n"
    )
    ok_p, b_p, err_p = parse_search_replace_strict(prose_after)
    assert not ok_p and b_p == [] and err_p == FailureClass.PATCH_PARSE_ERROR.value


def test_xz_hint_forbids_ternary_and_bitmask() -> None:
    prof, _ = analyze_rtl(REPO_ROOT / "tests/fixtures/hidden_blind_v23/pipeline_arithmetic.v", config=CFG)
    sc = SubcheckResult(
        name="sync_reset_xz_guard",
        status=VerificationStatus.FAIL.value,
        proof_scope="control_xz(sub_mode_i)",
        detail="Global earliest mismatch at t=2862000 on ['out_data']",
        extra={
            "has_xz_diff": True,
            "xz_inputs": ["sub_mode_i"],
            "xz_input_events": ["sub_mode_i=x@t=2842000"],
            "diff_ports": ["out_data"],
            "first_diff_time": 2862000,
            "window_lines": ["t=2862000: OUT(gold/cand)[out_data:0110/xxxx*] <-- FIRST_DIFF"],
        },
    )
    fcls, cex = extract_counterexample({"sync_reset_xz_guard": sc}, prof)
    assert fcls == FailureClass.X_STATE_MISMATCH.value and cex is not None
    joined = "\n".join(cex.lines)
    assert "?:" in joined and "{W{ctrl}}" in joined
    rule = derive_xz_negative_constraint(fcls, cex, {"sync_reset_xz_guard": sc}, prof)
    assert rule is not None and "?:" in rule and "{W{ctrl}}" in rule


def test_report_writer_persists_proven_plans(tmp_path: Path) -> None:
    gold = REPO_ROOT / "benchmarks/public/case1/rtl.v"
    state = {
        "case_id": "test_case",
        "gold_path": str(gold),
        "rtl_profile": {"top": "barrel_shifter", "is_sequential": False, "arithmetic": {"kind": "mux_addsub"}},
        "proven_plans": ["mux_addsub", "reset_trim", "mux_addsub_csa2_reset_trim"],
        "final_verdict": {"delivered_is_gold": True, "overall_status": "PASS", "verify_status": "PROVEN", "score_j": 0.8},
        "baseline_metrics": {"area_um2": 100.0, "delay_ps": 100.0, "depth_ltp": 5},
    }
    write_case_report(state, tmp_path / "rep", config=CFG)
    summary = json.loads((tmp_path / "rep" / "summary.json").read_text(encoding="utf-8"))
    assert summary["proven_plans"] == ["mux_addsub", "reset_trim", "mux_addsub_csa2_reset_trim"]
