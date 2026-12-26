"""Pre-call budget gate, token/runtime ledger, and early-stop convergence controller."""

from __future__ import annotations

from typing import Any

from src.utils.config import AppConfig, BudgetTier, TIER_BUDGETS


def repair_threshold(strategy, parent, pool):
    """Hold the winning metric fixed and solve the J objective for the other."""
    target = pool.best_active_score_j()
    if strategy == "pareto_repair_delay":
        limit = pool.base_delay * (target - 0.5 * parent.area_um2 / pool.base_area) / 0.3
        if limit <= 0:
            return ""
        msg = f"At unchanged area, delay must be below {limit:.2f} ps to beat J={target:.5f}."
        hyp_j = 0.5 * parent.area_um2 / pool.base_area + 0.3
        if hyp_j < target - 1e-4:
            msg += f" Restoring delay to Gold ({pool.base_delay:.2f} ps) yields J={hyp_j:.5f}."
        msg += f" Keep area near parent ({parent.area_um2:.3f} um2) while cutting critical-path delay."
        return msg
    if strategy == "pareto_repair_area":
        limit = pool.base_area * (target - 0.3 * parent.delay_ps / pool.base_delay) / 0.5
        if limit <= 0:
            return ""
        msg = f"At unchanged delay, area must be below {limit:.3f} um2 to beat J={target:.5f}."
        hyp_j = 0.5 + 0.3 * parent.delay_ps / pool.base_delay
        if hyp_j < target - 1e-4:
            msg += f" Restoring area to Gold ({pool.base_area:.3f} um2) yields J={hyp_j:.5f}."
        msg += f" Keep delay near parent ({parent.delay_ps:.2f} ps); do not revert to a slow serial chain."
        return msg
    return ""


def can_rescue(state, pool, reason):
    """Override soft stops once per case for any unrepaired Pareto anchor."""
    if state.get("rescue_used") or not reason.startswith(("patience_", "low_marginal_")):
        return False
    if state["round_idx"] >= state["max_rounds"]:
        return False
    targets = pool.get_pareto_repair_targets()
    for dim in ("area", "delay"):
        cid = targets.get(f"repair_{dim}_anchor")
        if cid and [cid, f"pareto_repair_{dim}"] not in state.get("pareto_repaired_pairs", []):
            return True
    return False


def estimate_prompt_tokens(messages: list[dict[str, str]]) -> int:
    total_chars = sum(len(m.get("content", "")) for m in messages)
    return max(64, total_chars // 3)


def check_pre_call_budget(
    prompt_tokens_used: int,
    completion_tokens_used: int,
    token_budget_in: int,
    token_budget_out: int,
    elapsed_seconds: float,
    runtime_budget_s: float,
    est_in: int,
    est_out: int,
    est_runtime_s: float = 5.0,
    config: AppConfig | None = None,
) -> tuple[bool, str]:
    """Pre-call gate checked BEFORE launching any LLM call or expensive EDA task."""
    if prompt_tokens_used + est_in > token_budget_in:
        return (
            False,
            f"pre_call_gate: input token budget exceeded ({prompt_tokens_used}+{est_in} > {token_budget_in})",
        )
    if completion_tokens_used + est_out > token_budget_out:
        return (
            False,
            f"pre_call_gate: output token budget exceeded ({completion_tokens_used}+{est_out} > {token_budget_out})",
        )
    if elapsed_seconds + est_runtime_s > runtime_budget_s:
        return (
            False,
            f"pre_call_gate: runtime budget exceeded ({elapsed_seconds:.1f}+{est_runtime_s:.1f}s > {runtime_budget_s:.1f}s)",
        )
    if config is not None:
        est_cost = config.estimate_cost_cny(
            prompt_tokens_used + est_in, completion_tokens_used + est_out
        )
        if est_cost > config.max_cost_cny:
            return (
                False,
                f"pre_call_gate: cost cap exceeded (est={est_cost:.4f} CNY > {config.max_cost_cny:.4f} CNY)",
            )
    return True, "ok"


def settle_round(state, *, improved: bool, gain: float) -> dict:
    """One decision per complete logical round, including any same-round retries."""
    idx = state["round_idx"]
    if state.get("last_settled_round") == idx or state.get("pending_anti_dup_retry"):
        return {}
    prev_streak = state.get("no_improve_streak", 0)
    streak = 0 if improved else prev_streak + 1
    if state.get("round_kind") == "structure" and not improved:
        streak = prev_streak
    elif state.get("round_kind") == "beam":
        # Round-2 orthogonal exploration from Gold must not burn a patience slot
        # when Round 1 already improved over Gold (prev_streak == 0).
        streak = 0 if (not improved and prev_streak == 0 and idx >= 2) else min(streak, 1)
    small = improved and 0 < gain < TIER_BUDGETS[state["tier_name"]].min_score_gain
    return dict(last_settled_round=idx, no_improve_streak=streak,
                low_gain_streak=state.get("low_gain_streak", 0) + 1 if small else 0)


def qualifies_for_polish(candidate, gold, *, allow_bounded_4state: bool = False) -> bool:
    if candidate.is_gold:
        return False
    if candidate.verify_status != "PROVEN" and not (
        allow_bounded_4state and candidate.verify_status == "BOUNDED_PASS"
    ):
        return False
    j = 0.5 * candidate.area_um2 / gold.area_um2 + 0.3 * candidate.delay_ps / gold.delay_ps
    return j <= gold.score_j * .90 + 1e-12


def evaluate_stop_conditions(
    round_idx: int,
    max_rounds: int,
    no_improve_streak: int,
    low_gain_streak: int,
    prompt_tokens_used: int,
    completion_tokens_used: int,
    token_budget_in: int,
    token_budget_out: int,
    elapsed_seconds: float,
    runtime_budget_s: float,
    tier: BudgetTier,
    init_beam_k: int = 1,
    pending_anti_dup_retry: bool = False,
) -> tuple[bool, str]:
    """Determine whether the optimization loop should terminate and proceed to FinalVerifier."""
    if prompt_tokens_used >= token_budget_in:
        return True, f"input_token_budget_exhausted({prompt_tokens_used}/{token_budget_in})"
    if completion_tokens_used >= token_budget_out:
        return True, f"output_token_budget_exhausted({completion_tokens_used}/{token_budget_out})"
    if elapsed_seconds >= runtime_budget_s:
        return True, f"runtime_budget_exhausted({elapsed_seconds:.1f}s/{runtime_budget_s:.1f}s)"
    if pending_anti_dup_retry:
        return False, ""
    if round_idx >= max_rounds:
        return True, f"max_rounds_reached({round_idx}/{max_rounds})"
    # Never trigger patience early-stop before Round-1 orthogonal beam has finished populating ElitePool
    if round_idx >= max(1, init_beam_k) and no_improve_streak >= tier.patience:
        return True, f"patience_exhausted(no_improve_streak={no_improve_streak})"
    if low_gain_streak >= 3 and round_idx >= max(3, init_beam_k + 1):
        return True, f"low_marginal_gain_early_stop(streak={low_gain_streak})"
    return False, ""
