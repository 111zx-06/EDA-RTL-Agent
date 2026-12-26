"""Lightweight LangGraph AgentState TypedDict (v2.0)."""

from __future__ import annotations

from typing import Any, TypedDict


class AgentState(TypedDict, total=False):
    # --- Task metadata ---
    run_id: str
    case_id: str
    is_public_case: bool
    gold_path: str
    top_override: str | None
    work_dir: str

    # --- M1 static analysis & baseline diagnosis ---
    gold_hash: str
    rtl_profile: dict[str, Any]
    semantic_guardrails: dict[str, Any]
    baseline_metrics: dict[str, Any]
    baseline_bottleneck: dict[str, Any]
    parameter_checks: list[dict[str, Any]]
    structure_options: list[str]
    proven_plans: list[str]
    events: list[dict[str, Any]]
    repair_fingerprint: str
    rescue_used: bool

    # --- Iteration control & search ---
    control_streak: int
    control_hash: str
    control_ports: list[str]
    xz_negative_constraints: list[str]
    parent_sampling_trace: dict[str, Any] | None
    local_pending: bool
    local_used: bool
    local_mode: bool
    round_kind: str
    round_improved: bool
    round_gain: float
    last_settled_round: int
    structural_best_id: str
    polish_used: bool
    tier_name: str
    round_idx: int
    max_rounds: int
    init_beam_k: int
    beam_strategies: list[str]
    no_improve_streak: int
    low_gain_streak: int
    has_improved_over_gold: bool
    subcheck_error_count: int
    subcheck_timeout_count: int
    tool_error_rounds: int
    consec_tool_error_count: int
    last_tool_error_sig: str
    active_parent_id: str
    active_strategy: str
    strategy_history: list[str]
    pareto_repaired_pairs: list[list[str]]
    dup_retry_used: bool
    pending_anti_dup_retry: bool
    extra_gen_directive: str
    pool_path: str
    best_candidate_id: str
    rejected_hashes: list[str]
    sliding_history: list[dict[str, Any]]
    gate_allowed: bool

    # --- Current round candidate & verification ---
    cand_id: str
    cand_path: str
    cand_hash: str
    cand_valid: bool
    repair_count: int
    max_repairs: int
    repair_action: str  # deterministic_header_fix | llm_patch | abandon
    l2_mode: str
    l2_risks: list[str]
    verify_status: str
    proof_scope: str
    subcheck_results: dict[str, Any]
    failure_class: str
    counterexample: dict[str, Any] | None
    cand_metrics: dict[str, Any] | None
    cand_bottleneck: dict[str, Any] | None
    cand_score_j: float | None

    # --- Budget & ledger ---
    start_monotonic: float
    prompt_tokens_used: int
    completion_tokens_used: int
    token_budget_in: int
    token_budget_out: int
    elapsed_seconds: float
    runtime_budget_s: float
    llm_calls_used: int
    round_llm_calls: int

    # --- Final verification & reporting ---
    should_stop: bool
    stop_reason: str
    final_verdict: dict[str, Any]
    report_path: str
    error_message: str | None
