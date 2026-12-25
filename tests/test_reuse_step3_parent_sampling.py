"""Offline 0-Token regression tests for Step 3: softmax parent diversity sampling & pareto_front."""

from __future__ import annotations

from collections import Counter
import math
from pathlib import Path
import random

import pytest

from src.optimizer.llm_client import MockLLMClient
from src.optimizer.parent_sampler import pareto_front, sample_parent_softmax
from src.optimizer.strategy import select_parent_and_strategy
from src.utils.config import AppConfig, REPO_ROOT, load_config
from src.utils.schemas import EliteCandidate
from src.workflow.graph import run_optimization_case


def _cand(
    cid: str,
    score_j: float,
    area: float = 100.0,
    delay: float = 100.0,
    tier: int = 1,
    is_gold: bool = False,
    quarantined: bool = False,
) -> EliteCandidate:
    return EliteCandidate(
        cand_id=cid,
        cand_hash=f"h_{cid}",
        rtl_path=f"/tmp/{cid}.v",
        parent_id="gold",
        strategy="test",
        round_idx=1,
        verify_status="PROVEN" if tier == 1 else "BOUNDED_PASS",
        proof_scope="proven",
        trust_tier=tier,
        area_um2=area,
        delay_ps=delay,
        depth_ltp=5,
        score_j=score_j,
        is_gold=is_gold,
        quarantined=quarantined,
    )


def test_default_config_off() -> None:
    cfg = load_config()
    assert cfg.enable_parent_sampling is False
    assert cfg.parent_sampling_temperature == pytest.approx(1.0)
    assert isinstance(cfg.parent_sampling_seed, int)


def test_fixed_seed_reproducibility_and_global_rng_isolation() -> None:
    pool = [_cand("gold", 0.8, is_gold=True), _cand("a", 0.72), _cand("b", 0.75), _cand("c", 0.78)]
    random.seed(111)
    d1 = [sample_parent_softmax(pool, temperature=0.8, rng=random.Random(123))[0] for _ in range(20)]
    random.seed(999)
    d2 = [sample_parent_softmax(pool, temperature=0.8, rng=random.Random(123))[0] for _ in range(20)]
    assert d1 == d2


def test_tied_scores_uniform_and_lower_score_favored() -> None:
    tied = [_cand("a", 0.75, 100, 100), _cand("b", 0.75, 110, 90)]
    chosen, trace = sample_parent_softmax(tied, temperature=0.5, rng=random.Random(7))
    assert chosen in {"a", "b"}
    assert trace["used"] is True
    assert trace["probabilities"] == {"a": 0.5, "b": 0.5}

    counts = Counter(sample_parent_softmax(tied, temperature=0.5, rng=random.Random(i))[0] for i in range(200))
    assert 70 <= counts["a"] <= 130 and 70 <= counts["b"] <= 130

    skewed = [_cand("good", 0.65), _cand("mid", 0.73), _cand("bad", 0.79)]
    _, t_warm = sample_parent_softmax(skewed, temperature=2.0, rng=random.Random(0))
    _, t_cold = sample_parent_softmax(skewed, temperature=0.4, rng=random.Random(0))
    assert t_warm["probabilities"]["good"] > t_warm["probabilities"]["mid"] > t_warm["probabilities"]["bad"]
    assert t_cold["probabilities"]["good"] > t_warm["probabilities"]["good"]


def test_boundary_guards_and_fallback() -> None:
    anchors = {"gold": "gold", "best_score": "a", "best_area": "a", "best_delay": "b"}
    bns = {"gold": {}, "a": {}, "b": {}}

    # Empty, single candidate, NaN/inf, temperature <= 0 / NaN
    assert sample_parent_softmax([], 1.0, random.Random(1))[0] is None
    assert sample_parent_softmax([_cand("a", 0.7)], 1.0, random.Random(1))[0] is None
    assert sample_parent_softmax([_cand("a", math.nan), _cand("b", 0.7)], 1.0, random.Random(1))[0] is None
    assert sample_parent_softmax([_cand("a", math.inf), _cand("b", 0.7)], 1.0, random.Random(1))[0] is None
    assert sample_parent_softmax([_cand("a", 0.7), _cand("b", 0.75)], 0.0, random.Random(1))[0] is None
    assert sample_parent_softmax([_cand("a", 0.7), _cand("b", 0.75)], -1.0, random.Random(1))[0] is None
    assert sample_parent_softmax([_cand("a", 0.7), _cand("b", 0.75)], math.nan, random.Random(1))[0] is None

    trace: dict = {}
    p_id, _ = select_parent_and_strategy(
        round_idx=3,
        no_improve_streak=1,
        pool_anchors=anchors,
        parent_bottlenecks=bns,
        strategy_history=[],
        is_sequential=False,
        sampling_candidates=[_cand("a", 0.7), _cand("b", 0.75)],
        enable_parent_sampling=True,
        parent_sampling_temperature=0.0,
        parent_sampling_rng=random.Random(1),
        sampling_trace=trace,
    )
    assert p_id == "b"  # exact fallback to best_delay_id
    assert trace["used"] is False


def test_trust_tier_isolation_and_gold_quarantined_exclusion() -> None:
    pool = [
        _cand("gold", 0.80, is_gold=True),
        _cand("bad_q", 0.50, quarantined=True),
        _cand("t1_a", 0.74, tier=1),
        _cand("t1_b", 0.76, tier=1),
        _cand("t2_fast", 0.60, tier=2),
    ]
    for seed in range(50):
        cid, tr = sample_parent_softmax(pool, temperature=0.5, rng=random.Random(seed))
        assert cid in {"t1_a", "t1_b"}
        assert tr["trust_tier"] == 1
        assert set(tr["probabilities"]) == {"t1_a", "t1_b"}

    # Only Tier 2 non-Gold exists -> samples strictly within Tier 2
    t2_only = [
        _cand("gold", 0.80, is_gold=True),
        _cand("t2_a", 0.70, tier=2),
        _cand("t2_b", 0.72, tier=2),
        _cand("t3_c", 0.55, tier=3),
    ]
    cid, tr = sample_parent_softmax(t2_only, temperature=1.0, rng=random.Random(3))
    assert cid in {"t2_a", "t2_b"} and tr["trust_tier"] == 2


def test_off_by_default_parity_and_pareto_repair_priority() -> None:
    anchors = {"gold": "gold", "best_score": "a", "best_area": "c", "best_delay": "b"}
    bns = {"gold": {}, "a": {"recommended_strategies": ["resource_sharing_cse"]}, "b": {}, "c": {}}
    pool = [_cand("gold", 0.8, is_gold=True), _cand("a", 0.72), _cand("b", 0.74), _cand("c", 0.76)]

    for r_idx in (1, 2, 3, 4):
        for streak in (0, 1, 2):
            for lg in (0, 1):
                base = select_parent_and_strategy(r_idx, streak, anchors, bns, [], True, low_gain_streak=lg)
                off = select_parent_and_strategy(
                    r_idx,
                    streak,
                    anchors,
                    bns,
                    [],
                    True,
                    low_gain_streak=lg,
                    sampling_candidates=pool,
                    enable_parent_sampling=False,
                    parent_sampling_temperature=0.5,
                    parent_sampling_rng=random.Random(9),
                )
                assert off == base

    # Pareto repair MUST preempt sampling even when enable_parent_sampling=True
    trace: dict = {}
    p_id, strat = select_parent_and_strategy(
        round_idx=3,
        no_improve_streak=1,
        pool_anchors=anchors,
        parent_bottlenecks=bns,
        strategy_history=[],
        is_sequential=True,
        pareto_repair_targets={"repair_delay_anchor": "c", "repair_delay_potential": 0.05},
        sampling_candidates=pool,
        enable_parent_sampling=True,
        parent_sampling_rng=random.Random(9),
        sampling_trace=trace,
    )
    assert (p_id, strat) == ("c", "pareto_repair_delay")
    assert trace == {}


def test_pareto_front_pure_function() -> None:
    rows = [
        {"id": "p1", "area_um2": 10.0, "delay_ps": 5.0, "trust_tier": 1},
        {"id": "p2", "area_um2": 10.0, "delay_ps": 6.0, "trust_tier": 1},
        {"id": "p3_t2", "area_um2": 12.0, "delay_ps": 4.0, "trust_tier": 2},
        {"id": "p3_t1", "area_um2": 12.0, "delay_ps": 4.0, "trust_tier": 1},
        {"id": "bad", "area_um2": math.nan, "delay_ps": 1.0, "trust_tier": 1},
    ]
    front = pareto_front(rows)
    assert [r["id"] for r in front] == ["p1", "p3_t1"]


def test_graph_records_parent_sampling_trace_only_when_enabled(tmp_path: Path) -> None:
    gold = REPO_ROOT / "benchmarks/public/case1/rtl.v"
    g_src = gold.read_text(encoding="utf-8-sig")
    # Two distinct equivalent barrel_shifter variants so plateau sampling has >= 2 Tier-1 candidates
    v1 = g_src.replace("// 4-bit shift", "// variant 1\n  wire dummy_v1 = in[0] ^ in[0];\n  // 4-bit shift")
    v1 = v1.replace("mux2X1  ins_10 (.in0(in[0]),.in1(in[4]),.sel(ctrl[2]),.out(x[0]));", "mux2X1  ins_10 (.in0(in[0]),.in1(in[4]),.sel(ctrl[2]),.out(x[0]));")
    # Actually alter gate ordering slightly (1-2-4 vs 4-2-1) for genuinely distinct PPA
    from tests.test_p1_fixes import _reordered_case1_rtl

    opt_a = _reordered_case1_rtl()
    opt_b = g_src.replace(
        "  mux2X1  ins_07 (.in0(y[7]),.in1(1'b0),.sel(ctrl[0]),.out(out[7]));",
        "  assign out[7] = ctrl[0] ? 1'b0 : y[7];",
    )

    for enabled in (False, True):
        cfg = AppConfig(
            use_cache=False,
            enable_param_sweep=False,
            enable_parent_sampling=enabled,
            parent_sampling_temperature=0.8,
            parent_sampling_seed=42,
        )
        mock = MockLLMClient(
            responses=[
                f"```verilog\n{opt_a}\n```",
                f"```verilog\n{opt_b}\n```",
                f"```verilog\n{g_src}\n```",
                f"```verilog\n{g_src}\n```",
            ]
        )
        res = run_optimization_case(
            gold_path=gold,
            work_dir=tmp_path / f"s_{int(enabled)}",
            case_id="case1",
            is_public_case=True,
            max_rounds=3,
            init_beam_k=1,
            llm_client=mock,
            config=cfg,
        )
        attempts = [e for e in res["events"] if e.get("kind") == "attempt"]
        if enabled:
            assert any("parent_sampling" in e for e in attempts), attempts
        else:
            assert all("parent_sampling" not in e for e in attempts), attempts
