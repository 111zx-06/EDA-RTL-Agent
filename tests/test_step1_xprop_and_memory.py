"""Offline 0-Token regression tests for Step 1: Yosys xprop formal checks & in-task 4-state prohibitions."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from src.optimizer.llm_client import MockLLMClient
from src.optimizer.prompts import (
    SYSTEM_PROMPT,
    build_generation_messages,
    build_local_messages,
    build_patch_repair_messages,
)
from src.utils.config import AppConfig, REPO_ROOT
from src.utils.rtl_analyzer import analyze_rtl
from src.utils.schemas import (
    CounterexampleSummary,
    EliteCandidate,
    FailureClass,
    SubcheckResult,
    VerificationStatus,
)
from src.verifier.counterexample import derive_xz_negative_constraint, extract_counterexample
from src.verifier.l1_formal import run_comb_xprop_check, run_seq_xprop_check
from src.verifier.pipeline import aggregate_verification_status, verify_candidate
from src.workflow.elite_pool import ElitePool
from src.workflow.final_verifier import run_final_verification
from src.workflow.graph import run_optimization_case


@pytest.mark.parametrize("cid", ["case1", "case2", "case3"])
def test_comb_xprop_gold_selfcheck_proven(tmp_path: Path, cid: str) -> None:
    gold = REPO_ROOT / f"benchmarks/public/{cid}/rtl.v"
    profile = analyze_rtl(gold)[0]
    res = verify_candidate(gold, gold, profile, tmp_path / cid)
    assert res.status == VerificationStatus.PROVEN.value, res.detail
    if profile.has_4state_literals:
        assert "l1_comb_xprop" in res.subchecks
        assert res.subchecks["l1_comb_xprop"]["status"] == VerificationStatus.PROVEN.value
    else:
        assert "l1_comb_xprop" not in res.subchecks
        direct = run_comb_xprop_check(gold, gold, profile, tmp_path / f"{cid}_direct", timeout=8)
        assert direct.status == VerificationStatus.PROVEN.value


def test_comb_xprop_clean_case2_opt_passes(tmp_path: Path) -> None:
    gold = REPO_ROOT / "benchmarks/public/case2/rtl.v"
    cand = tmp_path / "c2_clean.v"
    cand.write_text(
        gold.read_text(encoding="utf-8-sig").replace(
            "assign abs_rounded_o = abs_value_i + round_up;",
            """function automatic [DAT_WIDTH-1:0] select_rounded;
        input [DAT_WIDTH-1:0] value;
        input increment;
        begin
            case (increment)
                1'b0: select_rounded = value + 1'b0;
                1'b1: select_rounded = value + 1'b1;
                default: select_rounded = {DAT_WIDTH{1'bx}};
            endcase
        end
    endfunction
    assign abs_rounded_o = select_rounded(abs_value_i, round_up);""",
        ),
        encoding="utf-8",
        newline="\n",
    )
    profile = analyze_rtl(gold)[0]
    res = verify_candidate(gold, cand, profile, tmp_path / "ver")
    assert res.status == VerificationStatus.PROVEN.value, res.detail
    assert res.subchecks["l1_comb_xprop"]["status"] == VerificationStatus.PROVEN.value


def test_comb_xprop_catches_case2_carry_select_in_search_and_final(tmp_path: Path) -> None:
    gold = REPO_ROOT / "benchmarks/public/case2/rtl.v"
    profile = analyze_rtl(gold)[0]
    bad = tmp_path / "c2_csel_bad.v"
    bad.write_text(
        gold.read_text(encoding="utf-8-sig").replace(
            "assign abs_rounded_o = abs_value_i + round_up;",
            """wire mode_invalid = (rnd_mode_i != FRM_RNE) && (rnd_mode_i != FRM_RTZ) &&
                        (rnd_mode_i != FRM_RDN) && (rnd_mode_i != FRM_RUP) &&
                        (rnd_mode_i != FRM_RMM);
    assign abs_rounded_o = mode_invalid ? {DAT_WIDTH{1'bx}}
                                        : (round_up ? (abs_value_i + 1'b1) : abs_value_i);""",
        ),
        encoding="utf-8",
        newline="\n",
    )
    # 1. Caught during search despite passing -set-def-inputs primary check
    res = verify_candidate(gold, bad, profile, tmp_path / "search")
    assert res.subchecks["l1_comb_4state"]["status"] == VerificationStatus.PROVEN.value
    assert res.subchecks["l1_comb_xprop"]["status"] == VerificationStatus.FAIL.value
    assert res.status == VerificationStatus.FAIL.value
    assert res.failure_class == FailureClass.X_STATE_MISMATCH.value
    assert res.counterexample is not None
    assert res.counterexample.source == "l1_xprop"
    assert len(res.counterexample.lines) <= 13
    joined = "\n".join(res.counterexample.lines)
    assert "XZ_TRIGGER:" in joined and "XZ_FIX_HINT:" in joined
    assert "x" in joined.lower()

    # 2. Caught during independent FinalVerifier and rolled back to Gold
    pool = ElitePool(tmp_path / "pool.json", base_area=115.178, base_delay=781.59)
    pool.init_gold("hg", str(gold), 115.178, 781.59, 12, {})
    pool.add_candidate(
        EliteCandidate(
            cand_id="csel_escape",
            cand_hash="h_csel",
            rtl_path=str(bad),
            parent_id="gold",
            strategy="carry_select",
            round_idx=1,
            verify_status=VerificationStatus.PROVEN.value,
            proof_scope="proven",
            trust_tier=1,
            area_um2=110.0,
            delay_ps=500.0,
            depth_ltp=9,
            score_j=0.669,
        )
    )
    verdict = run_final_verification(
        pool,
        gold,
        profile,
        tmp_path / "final",
        case_id="case2",
        is_public_manifest_case=True,
        config=AppConfig(),
    )
    assert verdict.delivered_is_gold
    assert verdict.attempts[0]["checks"]["l1_comb_xprop"]["status"] == VerificationStatus.FAIL.value


@pytest.mark.parametrize(
    "case_id,rel_path",
    [
        ("case2", "output/v23_live_paired/public/1/V23/case2/optimized.v"),
        ("case2", "output/v23p_live_xz/public/1/V23P/case2/optimized.v"),
        ("case3", "output/v23p_live_xz/public/2/V23P/case3/optimized.v"),
    ],
)
def test_comb_xprop_catches_archived_regressions(tmp_path: Path, case_id: str, rel_path: str) -> None:
    cand = REPO_ROOT / rel_path
    if not cand.is_file():
        pytest.skip(f"Archived delivery not present: {rel_path}")
    gold = REPO_ROOT / f"benchmarks/public/{case_id}/rtl.v"
    profile = analyze_rtl(gold)[0]
    res = run_comb_xprop_check(gold, cand, profile, tmp_path / "xprop", timeout=8)
    assert res.status == VerificationStatus.FAIL.value, f"{rel_path}: {res.status} {res.detail}"
    assert not res.extra.get("advisory")


def test_seq_xprop_catches_datapath_x_bug_and_allows_valid_opt(tmp_path: Path) -> None:
    gold = tmp_path / "acc_gold.v"
    bad = tmp_path / "acc_bad.v"
    gold.write_text(
        """module acc(input clk, input rst_n, input en, input [7:0] a, output reg [7:0] q);
always @(posedge clk or negedge rst_n)
  if (!rst_n) q <= 8'd0;
  else q <= a + en;
endmodule
""",
        encoding="utf-8",
        newline="\n",
    )
    bad.write_text(
        gold.read_text(encoding="utf-8").replace("q <= a + en;", "q <= en ? (a + 8'd1) : a;"),
        encoding="utf-8",
        newline="\n",
    )
    profile = analyze_rtl(gold)[0]

    # Gold self-check succeeds as BOUNDED_PASS (never falsely promotes to PROVEN)
    rx_self = run_seq_xprop_check(gold, gold, profile, tmp_path / "self", steps=4, timeout=8)
    assert rx_self is not None
    assert rx_self.status == VerificationStatus.BOUNDED_PASS.value

    # Standalone seq_xprop rejects mutant and attributes 'en' via l1_xprop decoder
    rx_bad = run_seq_xprop_check(gold, bad, profile, tmp_path / "bad_xprop", steps=4, timeout=8)
    assert rx_bad is not None
    assert rx_bad.status == VerificationStatus.FAIL.value
    fcls, cex = extract_counterexample({"l1_seq_xprop": rx_bad}, profile)
    assert fcls == FailureClass.X_STATE_MISMATCH.value
    assert cex is not None and cex.source == "l1_xprop"
    assert "en" in rx_bad.extra.get("x_inputs", [])

    # End-to-end verify_candidate rejects via l1_seq_xprop on 4-state sequential design (explicit 1'bx literal)
    gold_4s = tmp_path / "acc4s_gold.v"
    bad_4s = tmp_path / "acc4s_bad.v"
    gold_4s.write_text(
        """module acc4s(input clk, input rst_n, input en, input [7:0] a, output reg [7:0] q);
always @(posedge clk)
  if (!rst_n) q <= 8'h00;
  else if (a == 8'hff) q <= 8'hxx;
  else q <= a + en;
endmodule
""",
        encoding="utf-8",
        newline="\n",
    )
    bad_4s.write_text(
        gold_4s.read_text(encoding="utf-8").replace("q <= a + en;", "q <= en ? (a + 8'd1) : a;"),
        encoding="utf-8",
        newline="\n",
    )
    prof_4s = analyze_rtl(gold_4s)[0]
    assert prof_4s.has_4state_literals
    res_bad = verify_candidate(gold_4s, bad_4s, prof_4s, tmp_path / "bad4s_ver")
    assert res_bad.status == VerificationStatus.FAIL.value
    assert res_bad.failure_class == FailureClass.X_STATE_MISMATCH.value
    assert res_bad.counterexample is not None
    assert res_bad.counterexample.source == "l1_xprop"
    assert "en" in res_bad.subchecks["l1_seq_xprop"]["extra"].get("x_inputs", [])

    # Valid equivalent sequential optimization (explicit zero-extension + split sum) passes seq_xprop
    acc_opt = tmp_path / "acc_opt.v"
    acc_opt.write_text(
        """module acc(input clk, input rst_n, input en, input [7:0] a, output reg [7:0] q);
  wire [7:0] inc_w = {7'd0, en};
  wire [7:0] sum_w = a + inc_w;
  always @(posedge clk or negedge rst_n)
    if (!rst_n) q <= 8'd0;
    else q <= sum_w;
endmodule
""",
        encoding="utf-8",
        newline="\n",
    )
    rx_opt = run_seq_xprop_check(gold, acc_opt, profile, tmp_path / "opt_xprop", steps=4, timeout=8)
    assert rx_opt is not None
    assert rx_opt.status == VerificationStatus.BOUNDED_PASS.value

    # Guard check: designs with div/mod cleanly skip seq_xprop (returns None)
    h4_gold = REPO_ROOT / "tests/fixtures/hidden_sim/sim_h4.v"
    h4_prof = analyze_rtl(h4_gold)[0]
    assert h4_prof.has_div_mod
    assert run_seq_xprop_check(h4_gold, h4_gold, h4_prof, tmp_path / "h4_xprop", steps=4, timeout=8) is None


def test_xprop_advisory_isolation_and_seq_guard_lattice() -> None:
    assert aggregate_verification_status(
        {
            "l1_comb_fraig": SubcheckResult("l1_comb_fraig", "PROVEN", "2state_unbounded"),
            "l1_comb_xprop": SubcheckResult(
                "l1_comb_xprop", "TIMEOUT", "comb_xprop_3state", extra={"xprop": True, "advisory": True}
            ),
        }
    )[0] == VerificationStatus.PROVEN.value

    assert aggregate_verification_status(
        {
            "l1_comb_fraig": SubcheckResult("l1_comb_fraig", "PROVEN", "2state_unbounded"),
            "l1_comb_xprop": SubcheckResult(
                "l1_comb_xprop", "ERROR", "comb_xprop_3state", extra={"xprop": True, "advisory": True}
            ),
        }
    )[0] == VerificationStatus.PROVEN.value

    assert aggregate_verification_status(
        {
            "l1_comb_fraig": SubcheckResult("l1_comb_fraig", "PROVEN", "2state_unbounded"),
            "l1_comb_xprop": SubcheckResult(
                "l1_comb_xprop", "FAIL", "comb_xprop_3state", extra={"xprop": True}
            ),
        }
    )[0] == VerificationStatus.FAIL.value

    assert aggregate_verification_status(
        {
            "l1a_clk2ff_bmc": SubcheckResult("l1a_clk2ff_bmc", "BOUNDED_PASS", "bounded_4state_k4"),
            "l1_seq_xprop": SubcheckResult("l1_seq_xprop", "BOUNDED_PASS", "seq_xprop_k4", extra={"xprop": True}),
            "l1b_pdr": SubcheckResult("l1b_pdr", "TIMEOUT", "2state_post_reset_unbounded"),
        }
    )[0] == VerificationStatus.TIMEOUT.value


def test_derive_xz_negative_constraint_variants() -> None:
    c6_prof = analyze_rtl(REPO_ROOT / "benchmarks/public/case6/rtl.v")[0]
    c2_prof = analyze_rtl(REPO_ROOT / "benchmarks/public/case2/rtl.v")[0]

    # Non-4-state failure returns None
    cex_2st = CounterexampleSummary("COMB_NEQ", "l1_sat", "mismatch", diff_ports=["out"])
    assert derive_xz_negative_constraint("COMB_NEQ", cex_2st, {}, c2_prof) is None

    # Z-loss
    sc_z = SubcheckResult(
        "sync_reset_xz_guard",
        "FAIL",
        "control_xz(i_en)",
        detail="o_en gold=z vs cand=x",
        extra={"xz_inputs": ["i_en"], "diff_ports": ["o_en"]},
    )
    cex_z = CounterexampleSummary("X_STATE_MISMATCH", "sync_reset_xz_guard", sc_z.detail, diff_ports=["o_en"])
    rule_z = derive_xz_negative_constraint("X_STATE_MISMATCH", cex_z, {"sync_reset_xz_guard": sc_z}, c6_prof)
    assert rule_z is not None and len(rule_z) <= 160
    assert "Z" in rule_z and "i_en" in rule_z and "o_en" in rule_z

    # Reset branch
    sc_rst = SubcheckResult(
        "sync_reset_xz_guard",
        "FAIL",
        "sync_reset_xz",
        detail="dataOut gold=0000 vs cand=xxxx",
        extra={"xz_inputs": ["Rst"], "diff_ports": ["dataOut"]},
    )
    cex_rst = CounterexampleSummary("X_STATE_MISMATCH", "sync_reset_xz_guard", sc_rst.detail, diff_ports=["dataOut"])
    rule_rst = derive_xz_negative_constraint("X_STATE_MISMATCH", cex_rst, {"sync_reset_xz_guard": sc_rst}, c6_prof)
    assert rule_rst is not None and "reset" in rule_rst.lower() and "Rst" in rule_rst

    # Control branch
    sc_en = SubcheckResult(
        "sync_reset_xz_guard",
        "FAIL",
        "control_xz(EN)",
        detail="EMPTY gold=0 vs cand=1",
        extra={"xz_inputs": ["EN"], "diff_ports": ["EMPTY"]},
    )
    cex_en = CounterexampleSummary("X_STATE_MISMATCH", "sync_reset_xz_guard", sc_en.detail, diff_ports=["EMPTY"])
    rule_en = derive_xz_negative_constraint("X_STATE_MISMATCH", cex_en, {"sync_reset_xz_guard": sc_en}, c6_prof)
    assert rule_en is not None and "branch" in rule_en.lower() and "EN" in rule_en

    # l1_xprop
    sc_xp = SubcheckResult(
        "l1_comb_xprop",
        "FAIL",
        "comb_xprop_3state",
        extra={"xprop": True, "x_inputs": ["effective_subtraction_i"]},
    )
    cex_xp = CounterexampleSummary(
        "X_STATE_MISMATCH", "l1_xprop", "Formal counterexample", diff_ports=["abs_rounded_o"]
    )
    rule_xp = derive_xz_negative_constraint("X_STATE_MISMATCH", cex_xp, {"l1_comb_xprop": sc_xp}, c2_prof)
    assert rule_xp is not None and "3-state" in rule_xp and "effective_subtraction_i" in rule_xp

    # l2_sim t=0 sensitivity
    cex_t0 = CounterexampleSummary("X_STATE_MISMATCH", "l2_sim", "t=0 mismatch", first_diff_time=0, diff_ports=["y"])
    rule_t0 = derive_xz_negative_constraint("X_STATE_MISMATCH", cex_t0, {}, c2_prof)
    assert rule_t0 is not None and "sensitivity" in rule_t0.lower()

    # Prompt injection helpers dedup & cap at 4
    items = [f"DO NOT test rule {i}" for i in range(6)] + ["DO NOT test rule 0"]
    g_msgs = build_generation_messages("module m; endmodule", {}, {}, {}, {}, "safe_equiv_cleanup", [], 2, negative_constraints=items)
    p_msgs = build_patch_repair_messages("module m; endmodule", "module m; endmodule", {}, "X_STATE_MISMATCH", "cex", 1, negative_constraints=items)
    l_msgs = build_local_messages("module m; endmodule", ["en"], "local_sharing", negative_constraints=items)
    for msgs in (g_msgs, p_msgs, l_msgs):
        body = msgs[1]["content"]
        assert "Learned In-Task 4-State Prohibitions (Strictly Obey)" in body
        assert "DO NOT test rule 0" in body
        assert "DO NOT test rule 3" in body
        assert "DO NOT test rule 4" not in body
        assert body.count("DO NOT test rule 0") == 1


def test_in_task_negative_constraint_persists_to_round2_and_summary(tmp_path: Path) -> None:
    assert len(SYSTEM_PROMPT.encode("utf-8")) <= 1200

    gold = REPO_ROOT / "benchmarks/public/case6/rtl.v"
    src = gold.read_text(encoding="utf-8-sig")
    start = src.index("if (EN == 0)")
    stop = src.index("if (Rst == 1)", start)
    bad_en = src[:start] + "if (EN) begin\n            " + src[stop:]

    # Round 1 emits bad EN rewrite -> sync_reset_xz_guard FAIL -> patch fails -> Round 2 sees prohibition
    mock = MockLLMClient(
        responses=[
            f"```verilog\n{bad_en}\n```",
            "Unable to emit a valid patch.",
            f"```verilog\n{src}\n```",
        ]
    )
    out_dir = tmp_path / "c6_mem"
    res = run_optimization_case(
        gold_path=gold,
        work_dir=out_dir,
        case_id="case6",
        is_public_case=True,
        max_rounds=2,
        init_beam_k=2,
        llm_client=mock,
        config=AppConfig(use_cache=False, agent_variant="B"),
    )
    # Call 0: Round 1 gen; Call 1: Round 1 patch1; Call 2: Round 2 gen
    assert len(mock.calls) >= 3
    r2_user = mock.calls[2][1]["content"]
    assert "Learned In-Task 4-State Prohibitions (Strictly Obey)" in r2_user
    assert "EN" in r2_user

    summary = json.loads((out_dir / "summary.json").read_text(encoding="utf-8"))
    neg = summary.get("xz_negative_constraints", [])
    assert neg and any("EN" in rule for rule in neg)
    assert res["final_verdict"]["delivered_is_gold"]
