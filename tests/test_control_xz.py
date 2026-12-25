"""Control inputs with unknown values must survive both search and final review."""
from dataclasses import replace

import pytest

from src.utils.config import AppConfig, REPO_ROOT
from src.utils.rtl_analyzer import analyze_rtl
from src.verifier.pipeline import aggregate_verification_status, plan_after_l1, run_planned_l2, verify_candidate
from src.utils.schemas import SubcheckResult
from src.verifier.sync_reset_guard import run_sync_reset_xz_guard
from src.workflow.elite_pool import ElitePool
from src.workflow.final_verifier import run_final_verification
from src.optimizer.structures import emit_structure


def test_enable_rewrite_rejected_during_search(tmp_path):
    gold = REPO_ROOT / "benchmarks/public/case6/rtl.v"
    bad = tmp_path / "changed.v"
    src = gold.read_text()
    # A two-state equivalent change with a different fall-through for X and Z.
    start = src.index("if (EN == 0)")
    stop = src.index("if (Rst == 1)", start)
    bad.write_text(src[:start] + "if (EN) begin\n            " + src[stop:])
    result = verify_candidate(gold, bad, analyze_rtl(gold)[0], tmp_path / "search")
    assert result.status == "FAIL" and result.failure_class == "X_STATE_MISMATCH"
    assert result.counterexample.source == "sync_reset_xz_guard"
    assert any("EN=x" in line or "EN=z" in line for line in result.counterexample.lines)


def test_final_review_rolls_back_escaped_enable_rewrite(tmp_path):
    gold = REPO_ROOT / "benchmarks/public/case6/rtl.v"
    cand = REPO_ROOT / "output/v23p_live_paired/public/1/V23P/case6/optimized.v"
    pool = ElitePool(tmp_path / "pool.json", 256.158, 304.14)
    base = pool.init_gold("g", str(gold), 256.158, 304.14, 6, {})
    pool.add_candidate(replace(base, cand_id="escape", cand_hash="h", rtl_path=str(cand),
                               score_j=0.79965, area_um2=274.246, delay_ps=267.99, is_gold=False))
    verdict = run_final_verification(pool, gold, analyze_rtl(gold)[0], tmp_path / "final",
                                     case_id="case6", is_public_manifest_case=True)
    assert verdict.delivered_is_gold
    assert verdict.attempts[0]["checks"]["sync_reset_xz_guard"]["status"] == "FAIL"


@pytest.mark.parametrize("unknown", ["x", "z"])
def test_selector_checked_with_parameter_overrides(tmp_path, unknown):
    gold, bad = tmp_path / "base.v", tmp_path / "bad.v"
    gold.write_text("""
module slot #(parameter W=4)(input clk, reset_n, take, dir,
                             input [W-1:0] payload, output reg [W-1:0] q);
always @(negedge clk or negedge reset_n)
  if (!reset_n) q <= 0;
  else if (take) begin
    if (dir == 0) q <= payload;
    else if (dir == 1) q <= ~payload;
  end
endmodule
""")
    bad.write_text(gold.read_text().replace("dir == 0", f"dir == 0 || dir === 1'b{unknown}"))
    profile = analyze_rtl(gold)[0]
    for width in (1, 11):
        work = tmp_path / str(width)
        good = run_sync_reset_xz_guard(gold, gold, profile, work / "same", AppConfig(), {"W": width})
        assert good and good.status == "SIM_PASS"
        diff = run_sync_reset_xz_guard(gold, bad, profile, work / "changed", AppConfig(), {"W": width})
        assert diff and diff.status == "FAIL"
        assert any(f"dir={unknown}" in line for line in diff.extra["window_lines"])


def test_without_reset_still_checks_scalar_control(tmp_path):
    gold, bad = tmp_path / "g.v", tmp_path / "c.v"
    gold.write_text("""module pick(input clk, sel, input [7:0] d, output reg [7:0] q);
always @(posedge clk) if (!sel) q <= d; else q <= ~d;
endmodule
""")
    bad.write_text(gold.read_text().replace("if (!sel) q <= d; else q <= ~d;",
                                            "if (sel) q <= ~d; else q <= d;"))
    result = verify_candidate(gold, bad, analyze_rtl(gold)[0], tmp_path / "work")
    assert result.status == "FAIL"
    assert result.counterexample.source == "sync_reset_xz_guard"


def test_proven_does_not_mask_failed_control_simulator(tmp_path):
    gold = tmp_path / "clk_en.v"
    gold.write_text("""module ff(input clk, en, input [2:0] d, output reg [2:0] q);
always @(posedge clk) if (en) q <= d;
endmodule
""")
    profile = analyze_rtl(gold)[0]
    mode, risks = plan_after_l1("PROVEN", profile, gold, gold)
    checks = {"l1": SubcheckResult("l1", "PROVEN")}
    if mode != "done":
        checks.update(run_planned_l2(gold, gold, profile, tmp_path, mode, risks,
                                     AppConfig(iverilog_bin=str(tmp_path / "missing-iverilog"))))
    assert aggregate_verification_status(checks)[0] == "ERROR"


def test_presum_pipeline_propagates_high_impedance_valid(tmp_path):
    gold = REPO_ROOT / "benchmarks/public/case7/rtl.v"
    profile = analyze_rtl(gold)[0]
    cand = tmp_path / "presum.v"
    cand.write_text(emit_structure(gold.read_text(), profile, "presum_trim", tmp_path, AppConfig()))
    guard = run_sync_reset_xz_guard(gold, cand, profile, tmp_path / "test", AppConfig())
    assert guard.status == "SIM_PASS", guard.detail


def test_mixed_control_polarities_produce_live_transactions(tmp_path):
    gold = REPO_ROOT / "tests/fixtures/hidden_blind_v23/opcode_mac.v"
    guard = run_sync_reset_xz_guard(gold, gold, analyze_rtl(gold)[0], tmp_path, AppConfig())
    assert guard.status == "SIM_PASS", guard.detail


def test_direction_xz_under_mixed_polarity_handshake(tmp_path):
    gold, bad = tmp_path / "gold.v", tmp_path / "bad.v"
    gold.write_text("""module handshake(input clk, rst_n, req, stall, direction, output reg q);
always @(posedge clk or negedge rst_n)
    if (!rst_n) q <= 0;
    else if (req && !stall) begin
        if (direction == 0) q <= 0;
        else q <= 1;
    end
endmodule
""")
    bad.write_text(gold.read_text().replace("direction == 0) q <= 0;\n        else q <= 1;",
                                            "direction) q <= 1;\n        else q <= 0;"))
    result = verify_candidate(gold, bad, analyze_rtl(gold)[0], tmp_path / "mixed")
    assert result.status == "FAIL" and result.failure_class == "X_STATE_MISMATCH"
    assert any("direction=x" in line for line in result.counterexample.lines)


def test_counterexample_shows_previous_cycle_input_at_ps_precision(tmp_path):
    gold, bad = tmp_path / "gold.v", tmp_path / "bad.v"
    gold.write_text("""`timescale 1ns/1ps
module delay(input clk, go, output reg q);
reg stored;
always @(posedge clk) begin
    stored <= go;
    q <= stored;
end
endmodule
""")
    bad.write_text(gold.read_text().replace("stored <= go;", "stored <= go | 1'b0;"))
    guard = run_sync_reset_xz_guard(gold, bad, analyze_rtl(gold)[0], tmp_path, AppConfig())
    assert guard.status == "FAIL"
    assert any("go=z" in line for line in guard.extra["window_lines"])
