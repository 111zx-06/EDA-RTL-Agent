"""Regression tests for v2.5-R3: stateful 4-state guard, TB/miter naming isolation,
reset_trim safety filter, reachable-X analysis, solver scheduling, CEX classification,
adaptive early-stop, polish drag gating, and verification tool error telemetry.
"""

from __future__ import annotations

import json
import time
from pathlib import Path
from unittest.mock import patch

import pytest

from src.optimizer.llm_client import MockLLMClient
from src.optimizer.structures import emit_structure
from src.synthesis.evaluator import compute_score_j, run_synthesis
from src.utils.config import AppConfig, REPO_ROOT, TIER_BUDGETS
from src.utils.report_writer import write_case_report
from src.utils.rtl_analyzer import analyze_rtl
from src.utils.schemas import (
    EliteCandidate,
    FailureClass,
    SubcheckResult,
    VerificationStatus,
)
from src.verifier import l1_formal
from src.verifier.counterexample import extract_counterexample
from src.verifier.pipeline import aggregate_verification_status, verify_candidate
from src.verifier.sync_reset_guard import run_sync_reset_xz_guard
from src.workflow.budget import (
    evaluate_stop_conditions,
    qualifies_for_polish,
    settle_round,
    structural_converged,
)
from src.workflow.graph import run_optimization_case

CFG = AppConfig(use_cache=False, agent_variant="D", structures_only=True, max_cost_cny=1.0)


def _cand_if_exists(rel: str) -> Path | None:
    p = REPO_ROOT / rel
    return p if p.is_file() else None


def test_stateful_4state_guard_catches_transfer15_and_probe72_12(tmp_path: Path) -> None:
    cases = [
        (
            "benchmarks/peer_rtl28/rtl/transfer_15.v",
            "output/v24_r2_peer_seq_live/peer_seq/1/V24R2/transfer_15/optimized.v",
            "decay_en",
        ),
        (
            "benchmarks/peer_rtl28/rtl/probe72_12.v",
            "output/v24_r2_peer_seq_live/peer_seq/1/V24R2/probe72_12/optimized.v",
            "restart",
        ),
    ]
    for gold_rel, cand_rel, expected_ctrl in cases:
        gold = REPO_ROOT / gold_rel
        cand = _cand_if_exists(cand_rel)
        if cand is None:
            pytest.skip(f"Historical candidate not present: {cand_rel}")
        prof, _ = analyze_rtl(gold, config=CFG)
        gold_self = run_sync_reset_xz_guard(
            gold, gold, prof, tmp_path / f"{gold.stem}_self", config=CFG
        )
        assert gold_self is not None and gold_self.status == VerificationStatus.SIM_PASS.value, (
            f"Gold self-check failed on {gold_rel}: {gold_self}"
        )
        res = run_sync_reset_xz_guard(
            gold, cand, prof, tmp_path / f"{gold.stem}_cand", config=CFG
        )
        assert res is not None and res.status == VerificationStatus.FAIL.value, (
            f"Expected FAIL on {cand_rel}, got {res}"
        )
        assert res.extra.get("has_xz_input") is True
        assert expected_ctrl in (res.extra.get("xz_inputs") or []), res.extra


@pytest.mark.parametrize("width", [4, 8, 10])
def test_stateful_4state_guard_catches_bypass_queue_reset_trim(tmp_path: Path, width: int) -> None:
    gold = REPO_ROOT / "tests/fixtures/hidden_blind_v23/bypass_queue.v"
    prof, _ = analyze_rtl(gold, config=CFG)
    src = gold.read_text(encoding="utf-8-sig")
    params = None if width == 8 else {"W": width}

    gold_self = run_sync_reset_xz_guard(
        gold, gold, prof, tmp_path / f"bq_self_{width}", config=CFG, params=params
    )
    assert gold_self is not None and gold_self.status == VerificationStatus.SIM_PASS.value

    for plan in ("reset_trim", "reset_trim_noclr"):
        code = emit_structure(src, prof, plan, tmp_path / f"emit_{plan}_{width}", CFG)
        cand = tmp_path / f"{plan}_{width}.v"
        cand.write_text(code, encoding="utf-8", newline="\n")
        res = run_sync_reset_xz_guard(
            gold, cand, prof, tmp_path / f"xz_{plan}_{width}", config=CFG, params=params
        )
        assert res is not None and res.status == VerificationStatus.FAIL.value, (
            f"bypass_queue W={width} {plan} should FAIL 4-state guard, got {res}"
        )
        assert res.extra.get("has_xz_input") is True
        assert "clr_i" in (res.extra.get("xz_inputs") or []), res.extra


@pytest.mark.parametrize(
    "gold_rel,plan",
    [
        ("benchmarks/public/case7/rtl.v", "presum_blocks_trim"),
        ("tests/fixtures/hidden_sim/sim_h1.v", "mux_addsub_csa2_reset_trim"),
        ("tests/fixtures/hidden_blind_v23/opcode_mac.v", "mux_addsub_csa2_reset_trim"),
    ],
)
def test_stateful_4state_guard_preserves_legal_trim_and_async_rst(
    tmp_path: Path, gold_rel: str, plan: str
) -> None:
    gold = REPO_ROOT / gold_rel
    prof, _ = analyze_rtl(gold, config=CFG)
    code = emit_structure(gold.read_text(encoding="utf-8-sig"), prof, plan, tmp_path / f"em_{plan}", CFG)
    cand = tmp_path / f"{gold.stem}_{plan}.v"
    cand.write_text(code, encoding="utf-8", newline="\n")
    t0 = time.monotonic()
    res = run_sync_reset_xz_guard(gold, cand, prof, tmp_path / f"xz_{gold.stem}", config=CFG)
    dt = time.monotonic() - t0
    assert res is not None and res.status == VerificationStatus.SIM_PASS.value, (
        f"False reject on {gold_rel} {plan}: {res}"
    )
    assert dt < 5.0, f"sync_reset_xz_guard too slow on {gold_rel}: {dt:.2f}s"


def test_tb_and_miter_naming_collision_isolation(tmp_path: Path) -> None:
    rtl = """module gold(
    input  wire       clk,
    input  wire       rst_n,
    input  wire       tick,
    input  wire       rnd,
    input  wire       k,
    input  wire       dut,
    input  wire       reset_finish,
    input  wire [3:0] gold_y,
    output reg  [3:0] y
);
    always @(posedge clk or negedge rst_n) begin
        if (!rst_n)
            y <= 4'd0;
        else if (tick && (rnd ^ k ^ dut ^ reset_finish))
            y <= gold_y + 4'd1;
    end
endmodule
"""
    gp = tmp_path / "gold.v"
    gp.write_text(rtl, encoding="utf-8", newline="\n")
    prof, _ = analyze_rtl(gp, config=CFG)
    ver = verify_candidate(gp, gp, prof, tmp_path / "ver", force_l2=True, config=CFG)
    assert ver.status == VerificationStatus.PROVEN.value, f"{ver.status}: {ver.detail}"
    assert all(sc["status"] not in {"ERROR", "TIMEOUT"} for sc in ver.subchecks.values()), ver.subchecks


def test_probe72_05_candidate_passes_without_tick_collision(tmp_path: Path) -> None:
    gold = REPO_ROOT / "benchmarks/peer_rtl28/rtl/probe72_05.v"
    cand = _cand_if_exists(
        "output/v24_r2_peer_seq_live/peer_seq/1/V24R2/probe72_05/candidates/r1_ae7fe5c5.v"
    )
    if cand is None:
        pytest.skip("Historical probe72_05 candidate not present")
    prof, _ = analyze_rtl(gold, config=CFG)
    ver = verify_candidate(gold, cand, prof, tmp_path / "ver_p05", config=CFG)
    assert ver.status == VerificationStatus.PROVEN.value, f"{ver.status}: {ver.detail}"
    gm, _ = run_synthesis(gold, prof.top, tmp_path / "sg", "gold", config=CFG)
    cm, _ = run_synthesis(cand, prof.top, tmp_path / "sc", "cand", config=CFG)
    j = compute_score_j(cm.area_um2, cm.delay_ps, gm.area_um2, gm.delay_ps)
    assert abs(j - 0.79009) < 0.005, f"Unexpected J={j}"


def test_reset_trim_rejects_ungated_probe72_08_and_keeps_pipelines() -> None:
    p08, _ = analyze_rtl(REPO_ROOT / "benchmarks/peer_rtl28/rtl/probe72_08.v", config=CFG)
    assert p08.arithmetic.get("kind") != "reset_trim", f"probe72_08 should not trim: {p08.arithmetic}"

    for rel in (
        "tests/fixtures/hidden_sim/sim_h1.v",
        "tests/fixtures/hidden_blind_v23/pipeline_arithmetic.v",
        "tests/fixtures/hidden_blind_v23/opcode_mac.v",
    ):
        prof, _ = analyze_rtl(REPO_ROOT / rel, config=CFG)
        ir = prof.arithmetic
        rt = ir.get("composed_reset_trim") if ir.get("kind") == "mux_addsub" else ir
        assert rt and rt.get("kind") == "reset_trim", f"{rel}: {ir}"


@pytest.mark.parametrize(
    "rel,expected",
    [
        ("tests/fixtures/hidden_blind_v23/protocol_arbiter.v", False),
        ("benchmarks/peer_rtl28/rtl/transfer_11.v", False),
        ("benchmarks/peer_rtl28/rtl/transfer_13.v", False),
        ("benchmarks/peer_rtl28/rtl/transfer_14.v", False),
        ("benchmarks/peer_rtl28/rtl/transfer_15.v", False),
        ("benchmarks/peer_rtl28/rtl/transfer_16.v", False),
        ("benchmarks/public/case2/rtl.v", True),
        ("benchmarks/public/case6/rtl.v", True),
        ("tests/fixtures/hidden_sim/sim_h3.v", True),
    ],
)
def test_has_4state_literals_reachable_x_precision(rel: str, expected: bool) -> None:
    prof, _ = analyze_rtl(REPO_ROOT / rel, config=CFG)
    assert prof.has_4state_literals is expected, f"{rel}: got {prof.has_4state_literals}"


def test_reachable_x_detects_oob_array_without_literal(tmp_path: Path) -> None:
    rtl = """module oob_comb(input [1:0] sel, input [3:0] a, output reg [3:0] y);
    reg [3:0] mem [0:2];
    always @(*) begin
        mem[0] = a;
        mem[1] = ~a;
        mem[2] = a + 4'd1;
        y = mem[sel];
    end
endmodule
"""
    p = tmp_path / "oob_comb.v"
    p.write_text(rtl, encoding="utf-8", newline="\n")
    prof, _ = analyze_rtl(p, config=CFG)
    assert prof.has_4state_literals is True


@pytest.mark.parametrize(
    "rel",
    [
        "tests/fixtures/hidden_blind_v23/protocol_arbiter.v",
        "benchmarks/peer_rtl28/rtl/transfer_15.v",
    ],
)
def test_fixed_solver_scheduling_fast_unbounded_proven(tmp_path: Path, rel: str) -> None:
    gold = REPO_ROOT / rel
    prof, _ = analyze_rtl(gold, config=CFG)
    t0 = time.monotonic()
    res = l1_formal.run_l1_formal(gold, gold, prof, tmp_path / gold.stem, config=CFG)
    dt = time.monotonic() - t0
    st, _, detail = aggregate_verification_status(res)
    assert st == VerificationStatus.PROVEN.value, f"{rel}: {st} {detail}"
    assert dt < 5.0, f"{rel} too slow: {dt:.2f}s"


def test_sby_unknown_maps_to_inconclusive(tmp_path: Path) -> None:
    gold = REPO_ROOT / "benchmarks/public/case5/rtl.v"
    prof, _ = analyze_rtl(gold, config=CFG)

    class _FakeProc:
        returncode = 1
        stdout = "SBY 12:00:00 [check] DONE (UNKNOWN, rc=16)\n"
        stderr = ""

    with patch("src.verifier.l1_formal.subprocess.run", return_value=_FakeProc()):
        res = l1_formal._run_sby_seq_prove(
            gold, gold, prof, tmp_path / "sby", None, "abc pdr", "prove", 0, 5, "sby", "yosys"
        )
    assert res.status == VerificationStatus.INCONCLUSIVE.value


def test_counterexample_4state_does_not_misclassify_2state_diff() -> None:
    prof, _ = analyze_rtl(REPO_ROOT / "benchmarks/public/case6/rtl.v", config=CFG)
    sc = SubcheckResult(
        name="l1_seq_4state_bmc",
        status=VerificationStatus.FAIL.value,
        proof_scope="bounded_4state_k10",
        detail="Counterexample found",
        extra={
            "log_tail": (
                "  Time Signal Name             Dec       Hex           Bin\n"
                "  ---- --------------- ----------- --------- -------------\n"
                "     1 \\in_data_in              5         5          0101\n"
                "     1 \\gold_data_out           5         5          0101\n"
                "     1 \\gate_data_out           4         4          0100\n"
                "     1 \\trigger                 1         1             1\n"
            )
        },
    )
    fcls, cex = extract_counterexample({"l1_seq_4state_bmc": sc}, prof)
    assert fcls == FailureClass.SEQ_NEQ.value
    assert cex is not None and cex.failure_class == FailureClass.SEQ_NEQ.value


def test_budget_streak_adaptive_patience_and_polish_gating() -> None:
    # structure fail -> beam fail at R2 MUST NOT stay at streak=0 when has_improved_over_gold=False
    s_beam_no_win = dict(
        round_idx=2,
        init_beam_k=2,
        tier_name="M",
        round_kind="beam",
        no_improve_streak=0,
        has_improved_over_gold=False,
    )
    assert settle_round(s_beam_no_win, improved=False, gain=0.0)["no_improve_streak"] == 1

    # When has_improved_over_gold=True, beam R2 still preserves streak=0
    s_beam_win = dict(s_beam_no_win, has_improved_over_gold=True)
    assert settle_round(s_beam_win, improved=False, gain=0.0)["no_improve_streak"] == 0

    # Adaptive patience: at Gold (0.8), S/M tier gets patience=3
    t_m = TIER_BUDGETS["M"]
    assert not evaluate_stop_conditions(3, t_m.max_rounds, 2, 0, 0, 0, 1000, 1000, 1, 50, t_m, 2, best_score_j=0.80)[0]
    assert evaluate_stop_conditions(4, t_m.max_rounds, 3, 0, 0, 0, 1000, 1000, 1, 50, t_m, 2, best_score_j=0.80)[0]

    # Strongly improved (<=0.72): L tier tightens patience from 3 to 2
    t_l = TIER_BUDGETS["L"]
    assert evaluate_stop_conditions(3, t_l.max_rounds, 2, 0, 0, 0, 1000, 1000, 1, 50, t_l, 2, best_score_j=0.70)[0]

    # Polish drag gating
    gold = EliteCandidate(
        cand_id="gold", cand_hash="g", rtl_path="/tmp/g.v", parent_id="", strategy="gold",
        round_idx=0, verify_status="PROVEN", proof_scope="gold", trust_tier=1,
        area_um2=100.0, delay_ps=100.0, depth_ltp=1, score_j=0.80, is_gold=True,
    )
    dual_win = EliteCandidate(
        cand_id="dw", cand_hash="h1", rtl_path="/tmp/1.v", parent_id="gold", strategy="s",
        round_idx=1, verify_status="PROVEN", proof_scope="p", trust_tier=1,
        area_um2=80.0, delay_ps=90.0, depth_ltp=1, score_j=0.67,
    )
    delay_drag = EliteCandidate(
        cand_id="dd", cand_hash="h2", rtl_path="/tmp/2.v", parent_id="gold", strategy="s",
        round_idx=1, verify_status="PROVEN", proof_scope="p", trust_tier=1,
        area_um2=60.0, delay_ps=105.0, depth_ltp=1, score_j=0.615,
    )
    assert structural_converged(dual_win, gold) is True
    assert qualifies_for_polish(dual_win, gold) is False
    assert qualifies_for_polish(delay_drag, gold) is True


def test_tool_error_abort_and_summary_telemetry(tmp_path: Path) -> None:
    gold = REPO_ROOT / "benchmarks/public/case5/rtl.v"
    src = gold.read_text(encoding="utf-8-sig")
    # Two distinct normalized RTL texts so anti-duplicate doesn't block R1/R2
    c1 = src.replace("endmodule", "wire __dummy_err_1 = 1'b0;\nendmodule")
    c2 = src.replace("endmodule", "wire __dummy_err_2 = 1'b0;\nendmodule")
    mock = MockLLMClient(responses=[f"```verilog\n{c1}\n```", f"```verilog\n{c2}\n```"])
    fake_l0 = (
        SubcheckResult("l0_lint", VerificationStatus.ERROR.value, "l0", detail="mock compiler crash"),
        FailureClass.NONE.value,
    )
    cfg = AppConfig(use_cache=False, agent_variant="D", max_cost_cny=1.0)
    with patch("src.workflow.graph.run_l0_lint", return_value=fake_l0):
        res = run_optimization_case(
            gold_path=gold,
            work_dir=tmp_path / "err_abort",
            case_id="err_abort",
            max_rounds=5,
            init_beam_k=2,
            llm_client=mock,
            config=cfg,
        )
    assert res["stop_reason"] == "tool_error_abort(ERROR:l0_lint)", res["stop_reason"]
    assert res["round_idx"] == 2
    assert res["subcheck_error_count"] == 2
    assert res["tool_error_rounds"] == 2
    summary = json.loads((tmp_path / "err_abort" / "summary.json").read_text(encoding="utf-8"))
    assert summary["verification_telemetry"]["subcheck_error_count"] == 2
    assert summary["verification_telemetry"]["tool_error_rounds"] == 2


def test_sync_reset_guard_handles_stripped_timescale(tmp_path: Path) -> None:
    gold = REPO_ROOT / "tests/fixtures/hidden_sim/sim_h2.v"
    src = gold.read_text(encoding="utf-8-sig")
    assert "`timescale" in src
    stripped = "\n".join(ln for ln in src.splitlines() if not ln.strip().startswith("`timescale")) + "\n"
    cand = tmp_path / "sim_h2_notimescale.v"
    cand.write_text(stripped, encoding="utf-8", newline="\n")
    prof, _ = analyze_rtl(gold, config=CFG)
    res = run_sync_reset_xz_guard(gold, cand, prof, tmp_path / "xz_ts", config=CFG)
    assert res is not None and res.status == VerificationStatus.SIM_PASS.value, res

