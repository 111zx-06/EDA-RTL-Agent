"""0-Token regression tests for P1 fixes: L0 nonsynth 4-state guard, EQY fallback, X/Z hints, Pareto guidance."""

from __future__ import annotations

from pathlib import Path

import pytest

from src.optimizer.patcher import decide_repair_action
from src.utils.config import AppConfig, REPO_ROOT
from src.utils.rtl_analyzer import analyze_rtl
from src.utils.schemas import EliteCandidate, VerificationStatus
from src.verifier.counterexample import extract_counterexample
from src.verifier.l0_lint import run_l0_lint
from src.verifier.l1_formal import run_eqy_check
from src.verifier.sync_reset_guard import run_sync_reset_xz_guard
from src.workflow.budget import repair_threshold
from src.workflow.elite_pool import ElitePool
from src.workflow.final_verifier import run_final_verification


def _reordered_case1_rtl() -> str:
    """Reordered 1-2-4 barrel shifter keeping Gold instance names (triggers EQY partition collision)."""
    return """module barrel_shifter (in, ctrl, out);
  input  [7:0] in;
  input [2:0] ctrl;
  output [7:0] out;
  wire [7:0] x,y;

  // 1-bit shift right (fine stage first)
  mux2X1  ins_07 (.in0(in[7]),.in1(1'b0),.sel(ctrl[0]),.out(x[7]));
  mux2X1  ins_06 (.in0(in[6]),.in1(in[7]),.sel(ctrl[0]),.out(x[6]));
  mux2X1  ins_05 (.in0(in[5]),.in1(in[6]),.sel(ctrl[0]),.out(x[5]));
  mux2X1  ins_04 (.in0(in[4]),.in1(in[5]),.sel(ctrl[0]),.out(x[4]));
  mux2X1  ins_03 (.in0(in[3]),.in1(in[4]),.sel(ctrl[0]),.out(x[3]));
  mux2X1  ins_02 (.in0(in[2]),.in1(in[3]),.sel(ctrl[0]),.out(x[2]));
  mux2X1  ins_01 (.in0(in[1]),.in1(in[2]),.sel(ctrl[0]),.out(x[1]));
  mux2X1  ins_00 (.in0(in[0]),.in1(in[1]),.sel(ctrl[0]),.out(x[0]));

  // 2-bit shift right (mid stage)
  mux2X1  ins_27 (.in0(x[7]),.in1(1'b0),.sel(ctrl[1]),.out(y[7]));
  mux2X1  ins_26 (.in0(x[6]),.in1(1'b0),.sel(ctrl[1]),.out(y[6]));
  mux2X1  ins_25 (.in0(x[5]),.in1(x[7]),.sel(ctrl[1]),.out(y[5]));
  mux2X1  ins_24 (.in0(x[4]),.in1(x[6]),.sel(ctrl[1]),.out(y[4]));
  mux2X1  ins_23 (.in0(x[3]),.in1(x[5]),.sel(ctrl[1]),.out(y[3]));
  mux2X1  ins_22 (.in0(x[2]),.in1(x[4]),.sel(ctrl[1]),.out(y[2]));
  mux2X1  ins_21 (.in0(x[1]),.in1(x[3]),.sel(ctrl[1]),.out(y[1]));
  mux2X1  ins_20 (.in0(x[0]),.in1(x[2]),.sel(ctrl[1]),.out(y[0]));

  // 4-bit shift right (coarse stage last)
  mux2X1  ins_17 (.in0(y[7]),.in1(1'b0),.sel(ctrl[2]),.out(out[7]));
  mux2X1  ins_16 (.in0(y[6]),.in1(1'b0),.sel(ctrl[2]),.out(out[6]));
  mux2X1  ins_15 (.in0(y[5]),.in1(1'b0),.sel(ctrl[2]),.out(out[5]));
  mux2X1  ins_14 (.in0(y[4]),.in1(1'b0),.sel(ctrl[2]),.out(out[4]));
  mux2X1  ins_13 (.in0(y[3]),.in1(y[7]),.sel(ctrl[2]),.out(out[3]));
  mux2X1  ins_12 (.in0(y[2]),.in1(y[6]),.sel(ctrl[2]),.out(out[2]));
  mux2X1  ins_11 (.in0(y[1]),.in1(y[5]),.sel(ctrl[2]),.out(out[1]));
  mux2X1  ins_10 (.in0(y[0]),.in1(y[4]),.sel(ctrl[2]),.out(out[0]));

endmodule

module mux2X1( in0,in1,sel,out);
input in0,in1;
input sel;
output out;
assign out=(sel)?in1:in0;
endmodule
"""


@pytest.mark.parametrize(
    "snippet",
    [
        "wire round_up_x = (round_up === 1'bx);",
        "wire round_up_z = (round_up !== 1'bz);",
        "wire round_up_u = $isunknown(round_up);",
    ],
)
def test_l0_rejects_nonsynth_4state_ops_and_routes_to_repair(tmp_path: Path, snippet: str) -> None:
    gold = REPO_ROOT / "benchmarks/public/case2/rtl.v"
    profile = analyze_rtl(gold)[0]
    src = gold.read_text(encoding="utf-8-sig")

    bad = tmp_path / "bad_nonsynth.v"
    bad.write_text(
        src.replace(
            "assign abs_rounded_o = abs_value_i + round_up;",
            f"{snippet}\n    assign abs_rounded_o = abs_value_i + round_up;",
        ),
        encoding="utf-8",
        newline="\n",
    )

    l0_res, fclass = run_l0_lint(gold, bad, profile, tmp_path / "l0_bad", config=AppConfig())
    assert l0_res.status == VerificationStatus.FAIL.value
    assert l0_res.proof_scope == "l0_nonsynth_4state"
    assert fclass == "SYNTAX_ERROR"
    assert l0_res.extra.get("nonsynth_ops")

    cex_fclass, cex = extract_counterexample({"l0_lint": l0_res}, profile, l0_failure_class=fclass)
    assert cex_fclass == "SYNTAX_ERROR"
    assert cex is not None
    assert any("non-synthesizable" in line for line in cex.lines)
    assert decide_repair_action(cex_fclass, repair_count=0, max_repairs=2) == "llm_patch"

    # Clean synthesizable candidate must pass L0
    clean_res, clean_fc = run_l0_lint(gold, gold, profile, tmp_path / "l0_clean", config=AppConfig())
    assert clean_res.status == VerificationStatus.PROVEN.value
    assert clean_fc == "NONE"


def test_l0_does_not_reject_when_gold_already_has_case_equality(tmp_path: Path) -> None:
    gold = tmp_path / "gold_ce.v"
    gold.write_text(
        "module g(input a, output y);\n  assign y = (a === 1'bx) ? 1'b0 : a;\nendmodule\n",
        encoding="utf-8",
        newline="\n",
    )
    profile = analyze_rtl(gold)[0]
    res, fclass = run_l0_lint(gold, gold, profile, tmp_path / "l0_gold_ce", config=AppConfig())
    assert res.status == VerificationStatus.PROVEN.value
    assert fclass == "NONE"


def test_eqy_flattened_fallback_passes_reordered_case1_and_rejects_mutant(tmp_path: Path) -> None:
    gold = REPO_ROOT / "benchmarks/public/case1/rtl.v"
    profile = analyze_rtl(gold)[0]
    cfg = AppConfig()

    good = tmp_path / "case1_reordered.v"
    good.write_text(_reordered_case1_rtl(), encoding="utf-8", newline="\n")

    # 1. Direct run_eqy_check automatically falls back to flattened + rename -hide
    eqy_res = run_eqy_check(gold, good, profile, tmp_path / "eqy_good", timeout=30, config=cfg)
    assert eqy_res.status == VerificationStatus.PROVEN.value, eqy_res.detail
    assert eqy_res.proof_scope == "eqy_flattened"

    # 2. FinalVerifier delivers valid reordered candidate with eqy:PASS(flattened)
    pool = ElitePool(tmp_path / "pool_good.json", base_area=45.752, base_delay=213.25)
    pool.init_gold("g_hash", str(gold), 45.752, 213.25, 5, {})
    pool.add_candidate(
        EliteCandidate(
            cand_id="r1_reordered",
            cand_hash="reordered_h1",
            rtl_path=str(good),
            parent_id="gold",
            strategy="mux_tree_restructure",
            round_idx=1,
            verify_status=VerificationStatus.PROVEN.value,
            proof_scope="comb_fraig",
            trust_tier=1,
            area_um2=44.954,
            delay_ps=215.7,
            depth_ltp=5,
            score_j=0.7947,
        )
    )
    verdict = run_final_verification(
        pool=pool,
        gold_path=gold,
        profile=profile,
        work_dir=tmp_path / "fv_good",
        case_id="case1",
        is_public_manifest_case=True,
        config=cfg,
    )
    assert verdict.overall_status == "PASS", verdict.to_dict()
    assert not verdict.delivered_is_gold
    assert verdict.verify_status == VerificationStatus.PROVEN.value
    assert "eqy:PASS(flattened)" in verdict.proof_scope

    # 3. 1-bit mutant of the reordered candidate must be strictly rejected
    bad = tmp_path / "case1_mutant.v"
    bad.write_text(_reordered_case1_rtl().replace("1'b0", "1'b1", 1), encoding="utf-8", newline="\n")
    bad_pool = ElitePool(tmp_path / "pool_bad.json", base_area=45.752, base_delay=213.25)
    bad_pool.init_gold("g_hash", str(gold), 45.752, 213.25, 5, {})
    bad_pool.add_candidate(
        EliteCandidate(
            cand_id="r1_mutant",
            cand_hash="mutant_h1",
            rtl_path=str(bad),
            parent_id="gold",
            strategy="mux_tree_restructure",
            round_idx=1,
            verify_status=VerificationStatus.PROVEN.value,
            proof_scope="comb_fraig",
            trust_tier=1,
            area_um2=44.0,
            delay_ps=210.0,
            depth_ltp=5,
            score_j=0.776,
        )
    )
    bad_verdict = run_final_verification(
        pool=bad_pool,
        gold_path=gold,
        profile=profile,
        work_dir=tmp_path / "fv_bad",
        case_id="case1",
        is_public_manifest_case=True,
        config=cfg,
    )
    assert bad_verdict.delivered_is_gold
    assert bad_verdict.overall_status == "FALLBACK_GOLD"


def test_delayed_xz_control_attributed_with_compact_hint(tmp_path: Path) -> None:
    gold = tmp_path / "gold_delay.v"
    bad = tmp_path / "bad_delay.v"
    gold.write_text(
        """module delayed_ctrl(input clk, input go, output reg q);
  reg stored;
  always @(posedge clk) begin
    if (go == 1'b0)
      stored <= 1'b1;
    else
      stored <= 1'b0;
    q <= stored;
  end
endmodule
""",
        encoding="utf-8",
        newline="\n",
    )
    bad.write_text(
        """module delayed_ctrl(input clk, input go, output reg q);
  reg stored;
  always @(posedge clk) begin
    if (go)
      stored <= 1'b0;
    else
      stored <= 1'b1;
    q <= stored;
  end
endmodule
""",
        encoding="utf-8",
        newline="\n",
    )
    profile = analyze_rtl(gold)[0]
    guard = run_sync_reset_xz_guard(gold, bad, profile, tmp_path / "guard", AppConfig())
    assert guard is not None
    assert guard.status == VerificationStatus.FAIL.value
    assert guard.extra.get("has_xz_input") is True
    assert "go" in guard.extra.get("xz_inputs", [])
    assert guard.extra.get("has_xz_diff") is True

    fclass, cex = extract_counterexample({"sync_reset_xz_guard": guard}, profile)
    assert fclass == "X_STATE_MISMATCH"
    assert cex is not None
    assert len(cex.lines) <= 13
    assert any(line.startswith("XZ_TRIGGER:") and "go=" in line for line in cex.lines)
    assert any(line.startswith("XZ_FIX_HINT:") and "go" in line for line in cex.lines)


def test_repair_threshold_preserves_winning_dimension_hint(tmp_path: Path) -> None:
    pool = ElitePool(tmp_path / "pool.json", base_area=100.0, base_delay=500.0)
    pool.init_gold("hg", str(tmp_path / "g.v"), 100.0, 500.0, 10, {})
    opmac = EliteCandidate(
        cand_id="opmac",
        cand_hash="h_opmac",
        rtl_path=str(tmp_path / "opmac.v"),
        parent_id="gold",
        strategy="test",
        round_idx=1,
        verify_status=VerificationStatus.PROVEN.value,
        proof_scope="proven",
        trust_tier=1,
        area_um2=80.23,
        delay_ps=649.85,
        depth_ltp=10,
        score_j=0.79106,
    )
    pool.add_candidate(opmac)
    delay_hint = repair_threshold("pareto_repair_delay", opmac, pool)
    assert "Restoring delay to Gold (500.00 ps)" in delay_hint
    assert "J=0.70115" in delay_hint
    assert "Keep area near parent (80.230 um2)" in delay_hint

    pool2 = ElitePool(tmp_path / "pool2.json", base_area=115.178, base_delay=781.59)
    pool2.init_gold("hg", str(tmp_path / "g.v"), 115.178, 781.59, 12, {})
    c2 = EliteCandidate(
        cand_id="c2_r1",
        cand_hash="h_c2",
        rtl_path=str(tmp_path / "c2.v"),
        parent_id="gold",
        strategy="test",
        round_idx=1,
        verify_status=VerificationStatus.PROVEN.value,
        proof_scope="proven",
        trust_tier=1,
        area_um2=130.606,
        delay_ps=365.87,
        depth_ltp=8,
        score_j=0.70741,
    )
    pool2.add_candidate(c2)
    area_hint = repair_threshold("pareto_repair_area", c2, pool2)
    assert "Restoring area to Gold (115.178 um2)" in area_hint
    assert "Keep delay near parent (365.87 ps)" in area_hint
