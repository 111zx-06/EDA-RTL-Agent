"""Deterministic bottleneck-driven optimization strategy and parent anchor selector."""

from __future__ import annotations

import random
from typing import Any, Sequence

from src.optimizer.parent_sampler import sample_parent_softmax

STRATEGY_DESCRIPTIONS: dict[str, str] = {
    "critical_path_polish": (
        "Keep the proven parent architecture. Change only the critical carry or mux cone reported "
        "below. Preserve all parameterized slices, reset and control. Aim for lower weighted J."
    ),
    "safe_equiv_cleanup": (
        "Round-1 safe equivalent micro-architecture optimization: remove dead/redundant logic, "
        "factor common subexpressions, prune unused bits/registers, and simplify boolean/conditional "
        "structures while strictly preserving exact cycle behavior and 4-state semantics."
    ),
    "control_data_decouple": (
        "Decouple late-arriving narrow control/mode decisions from wide data arithmetic chains: "
        "precompute data-path results in parallel blocks and apply top-level carry-select/mux selection."
    ),
    "carry_select_precompute": (
        "Break long ripple-carry or incrementer chains via block-level parallel precomputation "
        "(e.g. 4-bit or 8-bit chunks with group propagate prefix) and carry-select muxing."
    ),
    "carry_chain_prefix_tree": (
        "Replace long serial carry chains in wide adders/subtractors/incrementers with balanced "
        "parallel-prefix structures (Kogge-Stone, Brent-Kung, or Sklansky) to cut Delay (ps)."
    ),
    "resource_sharing_cse": (
        "Eliminate duplicate adders/subtractors/comparators across mutually exclusive branches by "
        "sharing arithmetic units via input muxing and extracting common subexpressions."
    ),
    "cond_arith_refactor": (
        "Refactor conditional 2's-complement negations (`en ? ~x + 1 : x`) and conditional add/sub "
        "into mux-free prefix-OR XOR-mask or unified add/sub structures to cut MUX2 and adder area."
    ),
    "cmp_sub_fusion": (
        "Preserve exact > vs >=, signedness, extension, bypass and truncation. Fuse into a single "
        "borrow/carry-producing subtraction to avoid duplicating carry chains."
    ),
    "mux_tree_restructure": (
        "Balance deep priority mux cascades (`if/else if` chains or wide `$pmux`) into balanced "
        "trees and hoist shared control predicates out of data muxes."
    ),
    "state_reg_pruning": (
        "Identify redundant state/flag flip-flops (e.g. flags derivable from reachable counter states "
        "or redundant sign/MSB bits) and merge into compact encodings to cut sequential area."
    ),
    "fsm_encoding_opt": (
        "Optimize FSM state encoding and next-state/output decode logic to shorten critical decode "
        "paths and eliminate unnecessary state registers without changing cycle latency."
    ),
    "boolean_algebra_simplify": (
        "Apply algebraic factoring, De Morgan simplification, and tree balancing to reduce combinational "
        "area and critical-path gate depth."
    ),
    "bitwidth_pruning": (
        "Tighten intermediate wire and arithmetic widths where upper/lower bits are provably constant "
        "or unused, preserving parameterized generic expressions."
    ),
    "pareto_repair_delay": (
        "Pareto Delay Repair: The parent candidate ALREADY achieved major Area savings vs Gold, "
        "but its Delay regressed and dragged J >= 0.80. KEEP the parent's area-saving register/"
        "sharing architecture and ONLY restructure its reported new critical path (prefix tree, "
        "carry-select, or balanced mux tree) to pull Delay down without blowing up Area."
    ),
    "pareto_repair_area": (
        "Pareto Area Repair: The parent candidate ALREADY achieved major Delay savings vs Gold, "
        "but its Area regressed and dragged J >= 0.80. KEEP the parent's low-delay critical-path "
        "topology and trim duplicate arithmetic/MUX/FF area on non-critical paths to cut Area below Gold."
    ),
}

DEFAULT_STRATEGY_ORDER = [
    "safe_equiv_cleanup",
    "resource_sharing_cse",
    "cond_arith_refactor",
    "carry_select_precompute",
    "carry_chain_prefix_tree",
    "state_reg_pruning",
    "mux_tree_restructure",
    "boolean_algebra_simplify",
]


STRUCTURAL_PIVOT_STRATEGIES = [
    "control_data_decouple",
    "carry_select_precompute",
    "cond_arith_refactor",
    "carry_chain_prefix_tree",
    "state_reg_pruning",
]

AREA_FOCUSED_STRATEGIES = {
    "state_reg_pruning",
    "fsm_encoding_opt",
    "resource_sharing_cse",
    "cond_arith_refactor",
    "cmp_sub_fusion",
    "bitwidth_pruning",
    "safe_equiv_cleanup",
    "boolean_algebra_simplify",
}

TIMING_FOCUSED_STRATEGIES = {
    "control_data_decouple",
    "carry_select_precompute",
    "carry_chain_prefix_tree",
    "mux_tree_restructure",
    "cmp_sub_fusion",
}


def select_round1_beam_strategies(
    gold_bottleneck: dict[str, Any] | None,
    is_sequential: bool,
    beam_k: int = 2,
) -> list[str]:
    """Choose `beam_k` orthogonal Round-1 exploration strategies anchored on Gold."""
    k = max(1, int(beam_k))
    recs = [
        s
        for s in (gold_bottleneck or {}).get("recommended_strategies", [])
        if s in STRATEGY_DESCRIPTIONS and s not in {"pareto_repair_delay", "pareto_repair_area"}
    ]
    if not recs:
        recs = ["state_reg_pruning", "carry_chain_prefix_tree"] if is_sequential else ["safe_equiv_cleanup", "carry_chain_prefix_tree"]

    chosen: list[str] = [recs[0]]
    if k == 1:
        return chosen

    first_is_area = chosen[0] in AREA_FOCUSED_STRATEGIES and chosen[0] not in TIMING_FOCUSED_STRATEGIES
    first_is_timing = chosen[0] in TIMING_FOCUSED_STRATEGIES and chosen[0] not in AREA_FOCUSED_STRATEGIES

    # Slot 2: pick an orthogonal direction (timing vs area/register)
    orth_pool = list(recs[1:]) + [
        s
        for s in DEFAULT_STRATEGY_ORDER
        if s not in recs and (is_sequential or s not in {"state_reg_pruning", "fsm_encoding_opt"})
    ]
    if first_is_area:
        for s in orth_pool:
            if s not in chosen and s in TIMING_FOCUSED_STRATEGIES:
                chosen.append(s)
                break
    elif first_is_timing:
        for s in orth_pool:
            if s not in chosen and s in AREA_FOCUSED_STRATEGIES:
                chosen.append(s)
                break

    # Fill any remaining beam slots with distinct recommended/default strategies
    for s in orth_pool:
        if len(chosen) >= k:
            break
        if s not in chosen:
            chosen.append(s)

    return chosen[:k]


def select_parent_and_strategy(
    round_idx: int,
    no_improve_streak: int,
    pool_anchors: dict[str, str],
    parent_bottlenecks: dict[str, dict[str, Any]],
    strategy_history: list[str],
    is_sequential: bool,
    low_gain_streak: int = 0,
    pareto_repair_targets: dict[str, Any] | None = None,
    repaired_anchors: set[tuple[str, str]] | None = None,
    *,
    sampling_candidates: Sequence[Any] | None = None,
    enable_parent_sampling: bool = False,
    parent_sampling_temperature: float = 1.0,
    parent_sampling_rng: random.Random | None = None,
    sampling_trace: dict[str, Any] | None = None,
) -> tuple[str, str]:
    """Deterministically choose (parent_candidate_id, strategy_name) balancing exploitation & exploration.

    pool_anchors keys: 'gold', 'best_score', 'best_area', 'best_delay'.
    """
    gold_id = pool_anchors["gold"]
    best_score_id = pool_anchors.get("best_score", gold_id)
    best_area_id = pool_anchors.get("best_area", best_score_id)
    best_delay_id = pool_anchors.get("best_delay", best_score_id)
    repaired = repaired_anchors or set()

    # 0. Priority Pareto-Repair dispatch (round >= 2):
    #    If a single-dimension winner has J >= 0.8000, repair its dragging dimension first!
    if round_idx >= 2 and pareto_repair_targets:
        delay_anchor = pareto_repair_targets.get("repair_delay_anchor")
        area_anchor = pareto_repair_targets.get("repair_area_anchor")
        delay_gain = float(pareto_repair_targets.get("repair_delay_potential", 0.0) or 0.0)
        area_gain = float(pareto_repair_targets.get("repair_area_potential", 0.0) or 0.0)

        repair_opts: list[tuple[float, str, str]] = []
        if delay_anchor and (delay_anchor, "pareto_repair_delay") not in repaired:
            repair_opts.append((delay_gain, delay_anchor, "pareto_repair_delay"))
        if area_anchor and (area_anchor, "pareto_repair_area") not in repaired:
            repair_opts.append((area_gain, area_anchor, "pareto_repair_area"))
        if repair_opts:
            repair_opts.sort(key=lambda x: x[0], reverse=True)
            _, anchor_id, repair_strat = repair_opts[0]
            return anchor_id, repair_strat

    # 1. Parent anchor selection (deterministic exploration/exploitation)
    if round_idx == 1:
        parent_id = gold_id
    elif no_improve_streak == 0 and low_gain_streak == 0:
        parent_id = best_score_id
    elif no_improve_streak == 1 or low_gain_streak >= 1:
        # Optional plateau diversity sampling (OFF by default); strictly inside best trust tier.
        sampled_id: str | None = None
        if enable_parent_sampling and sampling_candidates is not None:
            try:
                sampled_id, s_trace = sample_parent_softmax(
                    sampling_candidates,
                    temperature=parent_sampling_temperature,
                    rng=parent_sampling_rng,
                )
            except Exception as exc:
                sampled_id = None
                s_trace = {"used": False, "reason": f"sampler_error:{exc}"}
            if sampling_trace is not None:
                sampling_trace.clear()
                sampling_trace.update(s_trace)
        if sampled_id is not None:
            parent_id = sampled_id
        # Pivot to an alternate Pareto anchor (or Gold) to break out of small-gain plateau
        elif best_delay_id != best_score_id:
            parent_id = best_delay_id
        elif best_area_id != best_score_id:
            parent_id = best_area_id
        else:
            parent_id = best_score_id
    else:
        # Restart fresh exploration from Gold to escape local optimum
        parent_id = gold_id

    bn = parent_bottlenecks.get(parent_id, {}) or parent_bottlenecks.get(gold_id, {})
    recs = list(bn.get("recommended_strategies", []))

    # 2. Strategy selection avoiding recently tried strategies
    used = set(strategy_history)
    if round_idx == 1:
        # Round 1 prioritizes top bottleneck strategy if strong signal, else safe_equiv_cleanup
        for s in recs:
            if s in STRATEGY_DESCRIPTIONS and s not in used:
                return parent_id, s
        return parent_id, "safe_equiv_cleanup"

    # When stuck on marginal gains, prioritize high-impact structural rewrite strategies first
    if low_gain_streak >= 1:
        for s in STRUCTURAL_PIVOT_STRATEGIES:
            if not is_sequential and s == "state_reg_pruning":
                continue
            if s not in used:
                return parent_id, s

    for s in recs:
        if s in STRATEGY_DESCRIPTIONS and s not in used:
            return parent_id, s

    for s in DEFAULT_STRATEGY_ORDER:
        if not is_sequential and s in {"state_reg_pruning", "fsm_encoding_opt"}:
            continue
        if s not in used:
            return parent_id, s

    # All strategies tried once — cycle deterministically
    fallback_list = [s for s in (recs + DEFAULT_STRATEGY_ORDER) if s in STRATEGY_DESCRIPTIONS]
    chosen = fallback_list[(round_idx - 1) % len(fallback_list)] if fallback_list else "boolean_algebra_simplify"
    return parent_id, chosen
