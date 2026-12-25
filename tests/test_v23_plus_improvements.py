"""Deterministic 0-Token regression tests for v2.3+ targeted improvements."""

from __future__ import annotations

import shutil
from pathlib import Path
from types import SimpleNamespace

import pytest

from src.optimizer.patcher import apply_search_replace, parse_search_replace_strict
from src.optimizer.prompts import build_generation_messages
from src.synthesis.bottleneck import (
    _classify_nangate45_gate,
    _find_dead_registers,
    _mine_rtlil_patterns,
    _parse_abc_critical_path,
)
from src.utils.config import AppConfig, REPO_ROOT
from src.utils.rtl_analyzer import analyze_rtl
from src.utils.schemas import EliteCandidate, SubcheckResult, SynthMetrics, VerificationStatus
from src.verifier import l1_formal
from src.verifier.pipeline import aggregate_verification_status
from src.verifier.sync_reset_guard import (
    has_explicit_reset_else_guard,
    run_sync_reset_xz_guard,
)
from src.workflow.budget import repair_threshold, settle_round
from src.workflow.elite_pool import ElitePool


def _make_cand(
    cand_id: str,
    area: float,
    delay: float,
    score_j: float,
    tier: int = 1,
) -> EliteCandidate:
    return EliteCandidate(
        cand_id=cand_id,
        cand_hash=f"h_{cand_id}",
        rtl_path=f"/tmp/{cand_id}.v",
        parent_id="gold",
        strategy="test",
        round_idx=1,
        verify_status=VerificationStatus.PROVEN.value if tier == 1 else VerificationStatus.BOUNDED_PASS.value,
        proof_scope="proven",
        trust_tier=tier,
        area_um2=area,
        delay_ps=delay,
        depth_ltp=10,
        score_j=score_j,
    )


def test_pareto_repair_unlocks_sub_gold_imbalanced_anchors(tmp_path: Path) -> None:
    pool = ElitePool(tmp_path / "pool.json", base_area=100.0, base_delay=500.0)
    pool.init_gold("hg", str(tmp_path / "g.v"), 100.0, 500.0, 10, {})

    # Sub-Gold delay-regressed anchor (like opcode_mac: area -19.8%, delay +30.0%, J=0.791)
    opmac = _make_cand("opmac", area=80.23, delay=649.85, score_j=0.79106)
    pool.add_candidate(opmac)
    targets = pool.get_pareto_repair_targets()
    assert targets["repair_delay_anchor"] == "opmac"
    assert targets["repair_delay_potential"] == pytest.approx(0.79106 - (0.5 * 0.8023 + 0.3), abs=1e-4)
    assert targets["repair_area_anchor"] is None

    hint = repair_threshold("pareto_repair_delay", opmac, pool)
    assert "Restoring delay to Gold (500.00 ps)" in hint
    assert "J=0.70115" in hint

    # Sub-Gold area-regressed anchor (like case2 r1: area +13.4%, delay -53.2%, J=0.707)
    pool2 = ElitePool(tmp_path / "pool2.json", base_area=115.178, base_delay=781.59)
    pool2.init_gold("hg", str(tmp_path / "g.v"), 115.178, 781.59, 12, {})
    c2_r1 = _make_cand("c2_r1", area=130.606, delay=365.87, score_j=0.70741)
    pool2.add_candidate(c2_r1)
    t2 = pool2.get_pareto_repair_targets()
    assert t2["repair_area_anchor"] == "c2_r1"
    assert t2["repair_delay_anchor"] is None
    hint2 = repair_threshold("pareto_repair_area", c2_r1, pool2)
    assert "Restoring area to Gold (115.178 um2)" in hint2

    # Balanced winner (both dimensions better than Gold) must NOT trigger repair
    pool3 = ElitePool(tmp_path / "pool3.json", base_area=100.0, base_delay=500.0)
    pool3.init_gold("hg", str(tmp_path / "g.v"), 100.0, 500.0, 10, {})
    pool3.add_candidate(_make_cand("balanced", area=90.0, delay=450.0, score_j=0.72))
    t3 = pool3.get_pareto_repair_targets()
    assert t3["repair_delay_anchor"] is None and t3["repair_area_anchor"] is None

    # Inferior J >= 0.80 anchor whose hyp_j (0.7648) > best_j (0.75155) must NOT be selected
    # over best_r3 (whose +3.89% delay regression yields pot=0.01166 >= 0.010).
    pool4 = ElitePool(tmp_path / "pool4.json", base_area=389.424, base_delay=383.98)
    pool4.init_gold("hg", str(tmp_path / "g.v"), 389.424, 383.98, 9, {})
    pool4.add_candidate(_make_cand("best_r3", area=342.608, delay=398.9, score_j=0.75155, tier=2))
    pool4.add_candidate(_make_cand("weak_r4", area=362.026, delay=531.09, score_j=0.87976, tier=2))
    t4 = pool4.get_pareto_repair_targets()
    assert t4["repair_delay_anchor"] == "best_r3"
    assert t4["repair_delay_anchor"] != "weak_r4"

    # Stronger sub-Gold anchor whose hyp_j (0.7000) beats best_j (0.75155) by >= 0.010 MUST be selected
    pool4.add_candidate(_make_cand("strong_r5", area=311.539, delay=500.0, score_j=0.79065, tier=2))
    t5 = pool4.get_pareto_repair_targets()
    assert t5["repair_delay_anchor"] == "strong_r5"
    assert t5["repair_delay_potential"] == pytest.approx(0.75155 - 0.7, abs=1e-3)


def test_beam_round2_does_not_burn_patience_after_round1_win() -> None:
    s_win = dict(round_idx=2, init_beam_k=2, tier_name="M", round_kind="beam", no_improve_streak=0)
    assert settle_round(s_win, improved=False, gain=0.0)["no_improve_streak"] == 0

    s_loss = dict(round_idx=2, init_beam_k=2, tier_name="M", round_kind="beam", no_improve_streak=1)
    assert settle_round(s_loss, improved=False, gain=0.0)["no_improve_streak"] == 1

    s_search = dict(round_idx=3, init_beam_k=2, tier_name="M", round_kind="search", no_improve_streak=0)
    assert settle_round(s_search, improved=False, gain=0.0)["no_improve_streak"] == 1


def test_atomic_abc_critical_path_ignores_incomplete_higher_delay() -> None:
    log = """ABC: WireLoad = "none" Delay = 950.00 ps
ABC: WireLoad = "none" Delay = 800.00 ps
ABC: Path  0 --  1 : 0  1 pi A = 0.00 Df = 1.0 -0.1 ps S = 1.0 ps
ABC: Path  1 --  2 : 1  2 XOR2_X1 A = 1.00 Df = 800.0 -1.0 ps S = 15.0 ps
ABC: Start-point = pi1 (\\a [1]).  End-point = po1 (\\z).
ABC: WireLoad = "none" Delay = 300.00 ps
ABC: Path  0 --  1 : 0  1 pi A = 0.00 Df = 1.0 -0.1 ps S = 1.0 ps
ABC: Path  1 --  2 : 1  1 BUF_X1 A = 1.00 Df = 300.0 -1.0 ps S = 2.0 ps
ABC: Start-point = pi2 (\\b).  End-point = po2 (\\y).
"""
    crit = _parse_abc_critical_path(log)
    assert crit["start"] == "a [1]"
    assert crit["end"] == "z"
    assert crit["all_gates"] == ["XOR2_X1"]
    assert crit["max_fanout_node"] == "XOR2_X1(fo=2)"


def test_dead_register_detection_and_cmp_sub_counter_guard(tmp_path: Path) -> None:
    import json

    pre = {
        "modules": {
            "top_m": {
                "ports": {
                    "clk": {"direction": "input", "bits": [1]},
                    "in_d": {"direction": "input", "bits": [2, 3]},
                    "out_y": {"direction": "output", "bits": [10, 11]},
                },
                "netnames": {
                    "live_reg": {"hide_name": 0, "bits": [10, 11]},
                    "dead_shadow": {"hide_name": 0, "bits": [20, 21]},
                },
                "cells": {
                    "ff_live": {
                        "type": "$dff",
                        "port_directions": {"CLK": "input", "D": "input", "Q": "output"},
                        "connections": {"CLK": [1], "D": [2, 3], "Q": [10, 11]},
                    },
                    "ff_dead": {
                        "type": "$dff",
                        "port_directions": {"CLK": "input", "D": "input", "Q": "output"},
                        "connections": {"CLK": [1], "D": [2, 3], "Q": [20, 21]},
                    },
                    "cnt_sub": {
                        "type": "$sub",
                        "port_directions": {"A": "input", "B": "input", "Y": "output"},
                        "connections": {"A": [30, 31, 32, 33], "B": ["1", "0", "0", "0"], "Y": [34, 35, 36, 37]},
                    },
                    "cnt_gt": {
                        "type": "$gt",
                        "port_directions": {"A": "input", "B": "input", "Y": "output"},
                        "connections": {"A": [30, 31, 32, 33], "B": ["0", "0", "0", "0"], "Y": [38]},
                    },
                },
            }
        }
    }
    pre_path = tmp_path / "pre.json"
    pre_path.write_text(json.dumps(pre), encoding="utf-8")

    dead = _find_dead_registers(str(pre_path), "top_m")
    assert dead == ["dead_shadow(2b)"]

    prof = SimpleNamespace(is_sequential=True, ports=[], arithmetic={})
    metrics = SynthMetrics(status="PASS", area_um2=100.0, delay_ps=200.0, depth_ltp=6, seq_ratio=0.1)
    pats, strats = _mine_rtlil_patterns(str(pre_path), "top_m", prof, metrics, {"start": "", "end": "", "all_gates": []})
    assert strats[0] != "cmp_sub_fusion"

    pats2, strats2 = _mine_rtlil_patterns(
        str(pre_path), "top_m", prof, metrics, {"start": "", "end": "", "all_gates": []}, dead_regs=dead
    )
    assert pats2[0].startswith("dead_unobservable_regs(")
    assert strats2[0] == "state_reg_pruning"

    # Sequential arbiter with 4 narrow <=4b comparators + 6 narrow <=4b subtractors + wide mux cascade
    # must NOT emit cmp_sub_restore_chain or put cmp_sub_fusion first.
    arb_cells = {
        f"cmp_{i}": {
            "type": "$gt",
            "port_directions": {"A": "input", "B": "input", "Y": "output"},
            "connections": {"A": [10, 11, 12, 13], "B": ["0", "0", "0", "0"], "Y": [20 + i]},
        }
        for i in range(4)
    }
    arb_cells.update(
        {
            f"sub_{i}": {
                "type": "$sub",
                "port_directions": {"A": "input", "B": "input", "Y": "output"},
                "connections": {"A": [30, 31, 32, 33], "B": ["1", "0", "0", "0"], "Y": [40 + i, 50 + i, 60 + i, 70 + i]},
            }
            for i in range(6)
        }
    )
    arb_cells.update(
        {
            f"mux_{i}": {
                "type": "$mux",
                "port_directions": {"A": "input", "B": "input", "S": "input", "Y": "output"},
                "connections": {"A": [1], "B": [2], "S": [3], "Y": [100 + i]},
            }
            for i in range(16)
        }
    )
    arb_pre = tmp_path / "arb_pre.json"
    arb_pre.write_text(json.dumps({"modules": {"arb": {"ports": {}, "netnames": {}, "cells": arb_cells}}}), encoding="utf-8")
    arb_pats, arb_strats = _mine_rtlil_patterns(
        str(arb_pre), "arb", prof, metrics, {"start": "", "end": "", "all_gates": []}
    )
    assert not any(p.startswith("cmp_sub_restore_chain") for p in arb_pats)
    assert arb_strats[0] != "cmp_sub_fusion"


def test_large_module_block_patch_prompt_and_generation() -> None:
    parent = "module big(input a, input b, output y);\n  assign y = a & b;\nendmodule\n"
    msgs = build_generation_messages(
        parent_rtl=parent,
        guardrails={"preserve_interface": "big"},
        baseline_metrics={"area_um2": 100.0, "delay_ps": 200.0, "depth_ltp": 5},
        parent_metrics={"area_um2": 95.0, "delay_ps": 190.0, "depth_ltp": 5},
        parent_bottleneck={},
        strategy_name="resource_sharing_cse",
        sliding_history=[],
        round_idx=2,
        edit_mode="block_patch",
    )
    assert "BLOCK SEARCH/REPLACE MODE" in msgs[1]["content"]
    reply = (
        "PLAN:\n- Invariant: exact\n"
        "<<<<<<< SEARCH\n"
        "  assign y = a & b;\n"
        "=======\n"
        "  wire tmp = a & b;\n"
        "  assign y = tmp;\n"
        ">>>>>>> REPLACE\n"
    )
    ok, blocks, err = parse_search_replace_strict(reply)
    assert ok and err == "NONE"
    applied, patched, _ = apply_search_replace(parent, blocks)
    assert applied and "wire tmp = a & b;" in patched


def test_sync_reset_xz_guard_precision_and_advisory_isolation(tmp_path: Path) -> None:
    for rel in ("benchmarks/public/case2/rtl.v", "benchmarks/public/case7/rtl.v"):
        p = REPO_ROOT / rel
        prof, _ = analyze_rtl(p)
        assert has_explicit_reset_else_guard(p.read_text(encoding="utf-8-sig"), prof) == []

    plain_sync = tmp_path / "plain_sync.v"
    plain_sync.write_text(
        "module m(input clk, input rst, input d, output reg q);\n"
        "always @(posedge clk) begin\n"
        "  if (rst) q <= 1'b0;\n"
        "  else q <= d;\n"
        "end\n"
        "endmodule\n",
        encoding="utf-8",
    )
    prof_plain, _ = analyze_rtl(plain_sync)
    assert has_explicit_reset_else_guard(plain_sync.read_text(), prof_plain) == []

    c6 = REPO_ROOT / "benchmarks/public/case6/rtl.v"
    prof_c6, _ = analyze_rtl(c6)
    assert has_explicit_reset_else_guard(c6.read_text(encoding="utf-8-sig"), prof_c6) == ["Rst"]

    # Lattice invariants: FAIL always vetoes; advisory INCONCLUSIVE never downgrades PROVEN;
    # sync_reset_xz_guard SIM_PASS never promotes on its own.
    assert aggregate_verification_status(
        {
            "l1": SubcheckResult("l1", "PROVEN", "proven"),
            "sync_reset_xz_guard": SubcheckResult("sync_reset_xz_guard", "FAIL", "sync_reset_xz"),
        }
    )[0] == "FAIL"
    assert aggregate_verification_status(
        {
            "l1": SubcheckResult("l1", "PROVEN", "proven"),
            "sync_reset_xz_guard": SubcheckResult(
                "sync_reset_xz_guard", "INCONCLUSIVE", "sync_reset_xz", extra={"advisory": True}
            ),
        }
    )[0] == "PROVEN"
    assert aggregate_verification_status(
        {"sync_reset_xz_guard": SubcheckResult("sync_reset_xz_guard", "SIM_PASS", "sync_reset_xz")}
    )[0] == "INCONCLUSIVE"

    c6_bad = REPO_ROOT / "output/v23_live_paired/public/1/V23/case6/optimized.v"
    if c6_bad.is_file() and shutil.which("iverilog") and shutil.which("vvp"):
        r_bad = run_sync_reset_xz_guard(c6, c6_bad, prof_c6, tmp_path / "c6_bad", AppConfig())
        assert r_bad is not None and r_bad.status == "FAIL"
        r_ok = run_sync_reset_xz_guard(c6, c6, prof_c6, tmp_path / "c6_ok", AppConfig())
        assert r_ok is not None and r_ok.status == "SIM_PASS"


def test_bounded_4state_fallback_depth_retains_proof(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    src = tmp_path / "unreset_seq.v"
    src.write_text(
        "module u(input clk, input en, input [3:0] d, output reg [3:0] q);\n"
        "always @(posedge clk) if (en) q <= d;\n"
        "endmodule\n",
        encoding="utf-8",
    )
    prof, _ = analyze_rtl(src)
    seen_steps: list[int] = []

    def fake_bmc(*args, **kwargs) -> SubcheckResult:
        steps = kwargs["steps"]
        seen_steps.append(steps)
        if steps == 12:
            return SubcheckResult("l1_seq_4state_bmc", "TIMEOUT", "bounded_4state_k12")
        return SubcheckResult("l1_seq_4state_bmc", "BOUNDED_PASS", "bounded_4state_k10")

    monkeypatch.setattr(l1_formal, "_run_seq_bounded_4state", fake_bmc)
    res = l1_formal.run_l1_formal(src, src, prof, tmp_path / "l1", config=AppConfig(), timeout_scale=2.0)
    assert seen_steps == [12, 10]
    sc = res["l1_seq_4state_bmc"]
    assert sc.status == "BOUNDED_PASS"
    assert sc.extra["target_depth"] == 12
    assert sc.extra["completed_depth"] == 10
    assert "target_k12_timeout" in sc.proof_scope


def test_abc_path_stats_zeros_missing_cout_duplicates_and_groups() -> None:
    # 1. Real zero values must be preserved (never skipped as falsy)
    zero_log = """ABC: WireLoad = "none" Delay = 120.00 ps
ABC: Path  0 --  1 : 0  1 pi A = 0.00 Df = 0.0 0.0 ps S = 0.0 ps Cin = 0.0 ff Cout = 0.0 ff
ABC: Path  1 --  2 : 1  0 INV_X1 A = 0.00 Df = 60.0 0.0 ps S = 0.0 ps Cin = 0.0 ff Cout = 0.0 ff
ABC: Path  2 --  3 : 2  2 NAND2_X1 A = 0.00 Df = 120.0 0.0 ps S = 10.0 ps Cin = 1.0 ff Cout = 4.0 ff
ABC: Start-point = pi0 (\\in_a).  End-point = po0 (\\out_y).
"""
    crit_z = _parse_abc_critical_path(zero_log)
    ps = crit_z["path_stats"]
    assert ps["effective_stages"] == 2
    assert ps["fanout"] == {"count": 2, "sum": 2, "mean": 1.0, "pvar": 1.0}
    assert ps["slew_ps"] == {"count": 2, "sum": 10.0, "mean": 5.0, "pvar": 25.0}
    assert ps["abc_cout_ff"] == {"count": 2, "sum": 4.0, "mean": 2.0, "pvar": 4.0}
    assert ps["gate_groups"]["BUF/INV"] == 1
    assert ps["gate_groups"]["NAND/NOR"] == 1

    # 2. Missing Cout & partial Cout return exact sample counts and None when absent (no NaN)
    nocout_log = """ABC: WireLoad = "none" Delay = 200.00 ps
ABC: Path  0 --  1 : 0  1 pi A = 0.00 Df = 1.0 0.0 ps S = 1.0 ps
ABC: Path  1 --  2 : 1  3 AOI21_X2 A = 1.00 Df = 100.0 0.0 ps S = 20.0 ps
ABC: Path  2 --  3 : 2  1 MUX2_X1 A = 1.00 Df = 200.0 0.0 ps S = 40.0 ps
ABC: Start-point = pi1 (\\x).  End-point = po1 (\\y).
"""
    ps_no = _parse_abc_critical_path(nocout_log)["path_stats"]
    assert ps_no["effective_stages"] == 2
    assert ps_no["abc_cout_ff"] == {"count": 0, "sum": None, "mean": None, "pvar": None}
    assert ps_no["fanout"] == {"count": 2, "sum": 4, "mean": 2.0, "pvar": 1.0}
    assert ps_no["slew_ps"] == {"count": 2, "sum": 60.0, "mean": 30.0, "pvar": 100.0}

    partial_cout_log = """ABC: WireLoad = "none" Delay = 200.00 ps
ABC: Path  0 --  1 : 0  1 pi A = 0.00 Df = 1.0 0.0 ps S = 1.0 ps
ABC: Path  1 --  2 : 1  3 XNOR2_X1 A = 1.00 Df = 100.0 0.0 ps S = 20.0 ps Cout = 8.0 ff
ABC: Path  2 --  3 : 2  1 FA_X1 A = 1.00 Df = 200.0 0.0 ps S = 40.0 ps
ABC: Start-point = pi1 (\\x).  End-point = po1 (\\y).
"""
    ps_part = _parse_abc_critical_path(partial_cout_log)["path_stats"]
    assert ps_part["abc_cout_ff"] == {"count": 1, "sum": 8.0, "mean": 8.0, "pvar": 0.0}
    assert ps_part["gate_groups"]["XOR/XNOR"] == 1
    assert ps_part["gate_groups"]["other"] == 1

    # 3. Incomplete / empty logs return safe zero/None stats
    ps_empty = _parse_abc_critical_path("ABC: WireLoad = \"none\" Delay = 999.00 ps\n")["path_stats"]
    assert ps_empty["effective_stages"] == 0
    assert ps_empty["fanout"] == {"count": 0, "sum": None, "mean": None, "pvar": None}
    assert ps_empty["slew_ps"] == {"count": 0, "sum": None, "mean": None, "pvar": None}
    assert ps_empty["abc_cout_ff"] == {"count": 0, "sum": None, "mean": None, "pvar": None}

    # 4. Duplicate endpoints across multiple complete blocks pick max-delay block atomically
    dup_log = """ABC: WireLoad = "none" Delay = 150.00 ps
ABC: Path  0 --  1 : 0  1 pi A = 0.00 Df = 1.0 0.0 ps S = 1.0 ps
ABC: Path  1 --  2 : 1  9 BUF_X4 A = 1.00 Df = 150.0 0.0 ps S = 10.0 ps Cout = 2.0 ff
ABC: Start-point = pi1 (\\s).  End-point = po1 (\\e).
ABC: WireLoad = "none" Delay = 400.00 ps
ABC: Path  0 --  1 : 0  1 pi A = 0.00 Df = 1.0 0.0 ps S = 1.0 ps
ABC: Path  1 --  2 : 1  2 OAI22_X1 A = 1.00 Df = 200.0 0.0 ps S = 30.0 ps Cout = 6.0 ff
ABC: Path  2 --  3 : 2  4 XOR2_X1 A = 1.00 Df = 400.0 0.0 ps S = 50.0 ps Cout = 10.0 ff
ABC: Start-point = pi1 (\\s).  End-point = po1 (\\e).
ABC: WireLoad = "none" Delay = 900.00 ps
ABC: Path  0 --  1 : 0  1 pi A = 0.00 Df = 1.0 0.0 ps S = 1.0 ps
ABC: Path  1 --  2 : 1  7 AND2_X1 A = 1.00 Df = 900.0 0.0 ps S = 99.0 ps Cout = 99.0 ff
"""
    crit_dup = _parse_abc_critical_path(dup_log)
    assert crit_dup["all_gates"] == ["OAI22_X1", "XOR2_X1"]
    assert crit_dup["path_stats"]["effective_stages"] == 2
    assert crit_dup["path_stats"]["fanout"] == {"count": 2, "sum": 6, "mean": 3.0, "pvar": 1.0}
    assert crit_dup["path_stats"]["abc_cout_ff"] == {"count": 2, "sum": 16.0, "mean": 8.0, "pvar": 4.0}
    assert crit_dup["path_stats"]["gate_groups"] == {
        "NAND/NOR": 0,
        "AOI/OAI": 1,
        "XOR/XNOR": 1,
        "MUX": 0,
        "BUF/INV": 0,
        "other": 0,
    }

    # 5. All 6 Nangate45 gate groups
    assert _classify_nangate45_gate("NOR3_X4") == "NAND/NOR"
    assert _classify_nangate45_gate("NAND4_X1") == "NAND/NOR"
    assert _classify_nangate45_gate("AOI211_X2") == "AOI/OAI"
    assert _classify_nangate45_gate("OAI22_X1") == "AOI/OAI"
    assert _classify_nangate45_gate("XOR2_X1") == "XOR/XNOR"
    assert _classify_nangate45_gate("XNOR2_X2") == "XOR/XNOR"
    assert _classify_nangate45_gate("MUX2_X1") == "MUX"
    assert _classify_nangate45_gate("BUF_X4") == "BUF/INV"
    assert _classify_nangate45_gate("INV_X1") == "BUF/INV"
    assert _classify_nangate45_gate("CLKBUF_X2") == "BUF/INV"
    assert _classify_nangate45_gate("AND2_X1") == "other"
    assert _classify_nangate45_gate("OR3_X1") == "other"

    # 6. Cross-check archived case6 Gold log (if present)
    c6_log = REPO_ROOT / "output/v23p_live_xz/public/1/V23P/case6/baseline_synth/gold.log"
    if c6_log.is_file():
        c6_crit = _parse_abc_critical_path(c6_log.read_text(encoding="utf-8", errors="replace"))
        c6_ps = c6_crit["path_stats"]
        assert c6_ps["effective_stages"] == 5
        assert c6_ps["fanout"] == {"count": 5, "sum": 27, "mean": 5.4, "pvar": 8.24}
        assert c6_ps["abc_cout_ff"] == {"count": 5, "sum": 64.4, "mean": 12.88, "pvar": 15.342}
        assert c6_ps["slew_ps"] == {"count": 5, "sum": 179.1, "mean": 35.82, "pvar": 209.654}

