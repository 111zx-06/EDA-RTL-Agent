"""14-node LangGraph closed-loop RTL optimization workflow (Architecture v2.0)."""

from __future__ import annotations

import hashlib
import json
import random
import time
from pathlib import Path
from typing import Any, Callable

from langgraph.graph import END, StateGraph

from src.optimizer.llm_client import BaseLLMClient, DeepSeekClient
from src.optimizer.patcher import (
    valid_local_change,
    validate_local_mode_candidate,
    apply_search_replace,
    decide_repair_action,
    extract_plan_block,
    extract_verilog_block,
    parse_search_replace_strict,
    try_deterministic_header_fix,
)
from src.optimizer.structures import STRUCTURAL_PLAN_NAMES, available_plans, emit_structure, plan_messages, read_plan
from src.optimizer.playbook import select_playbook_cards
from src.optimizer.prompts import build_local_messages, build_generation_messages, build_patch_repair_messages
from src.optimizer.strategy import select_parent_and_strategy, select_round1_beam_strategies
from src.synthesis.bottleneck import diagnose_bottleneck
from src.synthesis.evaluator import compute_score_j, run_synthesis
from src.synthesis.param_sweep import run_localparam_sweep
from src.utils.cache import ResultCache
from src.utils.config import AppConfig, TIER_BUDGETS, load_config, select_budget_tier
from src.utils.report_writer import write_case_report
from src.utils.rtl_analyzer import analyze_rtl
from src.utils.schemas import (
    ClockSpec,
    EliteCandidate,
    FailureClass,
    ParamSpec,
    PortSpec,
    RTLProfile,
    ResetSpec,
    SubcheckResult,
    TRUST_TIER_RANK,
    VerificationStatus,
)
from src.utils.verilog_utils import rtl_sha256
from src.verifier.counterexample import control_update, derive_xz_negative_constraint, extract_counterexample
from src.verifier.l0_lint import run_l0_lint
from src.verifier.l1_formal import run_l1_formal, upgrade_bounded_proof
from src.verifier.comb_guard import try_comb_sensitivity_fix
from src.verifier.pipeline import aggregate_verification_status, plan_after_l1, run_planned_l2
from src.workflow.budget import (
    check_pre_call_budget,
    estimate_prompt_tokens,
    evaluate_stop_conditions,
    can_rescue,
    settle_round,
    structural_converged,
    qualifies_for_polish,
    repair_threshold,
)
from src.workflow.elite_pool import ElitePool
from src.workflow.final_verifier import prepare_parameter_checks, run_final_verification
from src.workflow.state import AgentState


ANTI_DUP_DIRECTIVE = (
    "CRITICAL ANTI-DUPLICATE DIRECTIVE: Your previous attempt matched an existing RTL hash "
    "or identical Gold PPA fingerprint. You are STRICTLY FORBIDDEN from reusing the parent datapath "
    "as-is. You MUST alter the register/state structure, reset topology, storage topology, or "
    "arithmetic carry/prefix/mux topology to produce a genuinely different synthesized netlist."
)


def _compute_drag_dim(d_area_pct: float, d_delay_pct: float) -> str:
    if d_area_pct > 0.2 and d_delay_pct > 0.2:
        return "both"
    if d_delay_pct > 0.2:
        return "delay"
    if d_area_pct > 0.2:
        return "area"
    # Both improved or flat: identify which dimension has smaller weighted contribution
    return "delay" if (0.3 * (-d_delay_pct) < 0.5 * (-d_area_pct)) else "area"


def _needs_4state_seq(profile: RTLProfile) -> bool:
    out_names = {p.name for p in profile.output_ports}
    return bool(
        profile.is_sequential
        and (profile.has_4state_literals or any(u in out_names for u in profile.unreset_registers))
    )


def _format_crit_summary(bottleneck: dict[str, Any] | None, depth_ltp: int | None) -> str:
    if not bottleneck:
        return ""
    cp = bottleneck.get("critical_path") or {}
    st = str(cp.get("start", "") or "")
    en = str(cp.get("end", "") or "")
    gc = cp.get("gate_count")
    if not st and not en:
        return ""
    # Strip verbose "(via ...)" suffix for compact history
    st = st.split(" (via ")[0][:22]
    en = en.split(" (via ")[0][:22]
    return f"{st}->{en}({gc}g,ltp={depth_ltp})"[:72]


def _profile_from_dict(d: dict[str, Any]) -> RTLProfile:
    return RTLProfile(
        top=d["top"],
        rtl_path=d["rtl_path"],
        rtl_hash=d["rtl_hash"],
        line_count=d["line_count"],
        is_sequential=d["is_sequential"],
        ports=[PortSpec(**p) for p in d.get("ports", [])],
        params=[ParamSpec(**p) for p in d.get("params", [])],
        clocks=[ClockSpec(**c) for c in d.get("clocks", [])],
        resets=[ResetSpec(**r) for r in d.get("resets", [])],
        signal_confidence=d.get("signal_confidence", "HIGH"),
        has_4state_literals=d.get("has_4state_literals", False),
        four_state_sites=d.get("four_state_sites", []),
        has_casex_casez=d.get("has_casex_casez", False),
        unreset_registers=d.get("unreset_registers", []),
        has_latches=d.get("has_latches", False),
        has_signed_ops=d.get("has_signed_ops", False),
        has_div_mod=d.get("has_div_mod", False),
        control_output_candidates=d.get("control_output_candidates", []),
        ff_bit_count=d.get("ff_bit_count", 0),
        arithmetic=d.get("arithmetic", {}),
    )


def _subchecks_from_dict(d: dict[str, Any]) -> dict[str, SubcheckResult]:
    out: dict[str, SubcheckResult] = {}
    for k, v in d.items():
        if isinstance(v, SubcheckResult):
            out[k] = v
        else:
            out[k] = SubcheckResult(**v)
    return out


def build_rtl_agent_graph(
    llm_client: BaseLLMClient | None = None,
    config: AppConfig | None = None,
    custom_final_judge: Callable[[EliteCandidate, Path], tuple[bool, str, str, dict[str, Any]]] | None = None,
):
    """Build and compile the 14-node LangGraph StateGraph per Architecture v2.0."""
    cfg = config or load_config()
    cache = ResultCache(cfg.cache_dir, enabled=cfg.use_cache)

    def _get_llm() -> BaseLLMClient:
        nonlocal llm_client
        if cfg.structures_only:
            raise RuntimeError("LLM disabled for offline structural search")
        if llm_client is None:
            llm_client = DeepSeekClient(cfg)
        return llm_client

    def _elapsed(state: AgentState) -> float:
        return round(time.monotonic() - state.get("start_monotonic", time.monotonic()), 3)

    # ==================== NODE 1: InitAndAnalyze ====================
    def node_init_and_analyze(state: AgentState) -> dict[str, Any]:
        work_dir = Path(state["work_dir"]).resolve()
        work_dir.mkdir(parents=True, exist_ok=True)
        gold_path = Path(state["gold_path"]).resolve()
        try:
            profile, guardrails = analyze_rtl(gold_path, top=state.get("top_override"), config=cfg)
        except Exception as exc:
            return {
                "error_message": f"InitAndAnalyze failed: {exc}",
                "stop_reason": "init_error",
                "elapsed_seconds": _elapsed(state),
            }

        tier = select_budget_tier(profile.line_count, len(profile.ports), profile.is_sequential)
        max_rounds = state.get("max_rounds") or tier.max_rounds
        raw_beam_k = state.get("init_beam_k") or cfg.init_beam_k
        init_beam_k = max(1, min(int(raw_beam_k), int(max_rounds)))
        tok_in = state.get("token_budget_in") or tier.token_budget_in
        tok_out = state.get("token_budget_out") or tier.token_budget_out
        rt_lim = state.get("runtime_budget_s") or tier.runtime_budget_s

        if profile.arithmetic and cfg.agent_variant != "B":
            ir = profile.arithmetic
            if ir["kind"] == "presum":
                guardrails.forbidden_actions.append(
                    f"Keep {ir['latency']} aligned stages, {ir['width_expr']}+1 pre-sums, hold on bubbles. "
                    "Use original typed view expressions exactly: " +
                    ", ".join(op["expr"] for s in ir["stages"] for op in s["operands"])
                )
            elif ir["kind"] == "restore":
                guardrails.forbidden_actions.append(
                    f"Preserve unsigned {'>' if ir['strict'] else '>='}, {ir['width']}-bit "
                    "per-step truncation, low bypass, high input bit and zero divisor behavior."
                )
            elif ir["kind"] == "cmp_sub_pair":
                guardrails.forbidden_actions.append(
                    "Preserve unsigned compare/subtract widths and carry polarity."
                )
            elif ir["kind"] == "reset_trim":
                guardrails.forbidden_actions.append(
                    "Preserve reset on all output, state, feedback, and hold-control registers."
                )
            elif ir["kind"] == "mux_addsub":
                guardrails.forbidden_actions.append(
                    "Preserve mutually exclusive add/sub widths, carry polarity, and downstream flag semantics."
                )
                if ir.get("composed_reset_trim"):
                    guardrails.forbidden_actions.append(
                        "Preserve reset on all output, state, feedback, and hold-control registers."
                    )
        return {
            "events": [],
            "proven_plans": [],
            "rescue_used": False,
            "gold_hash": profile.rtl_hash,
            "rtl_profile": profile.to_dict(),
            "semantic_guardrails": guardrails.to_dict(),
            "tier_name": tier.name,
            "round_idx": 0,
            "max_rounds": max_rounds,
            "init_beam_k": init_beam_k,
            "beam_strategies": [],
            "no_improve_streak": 0,
            "low_gain_streak": 0,
            "has_improved_over_gold": False,
            "subcheck_error_count": 0,
            "subcheck_timeout_count": 0,
            "tool_error_rounds": 0,
            "consec_tool_error_count": 0,
            "last_tool_error_sig": "",
            "xz_negative_constraints": [],
            "strategy_history": [],
            "pareto_repaired_pairs": [],
            "dup_retry_used": False,
            "pending_anti_dup_retry": False,
            "extra_gen_directive": "",
            "rejected_hashes": [],
            "sliding_history": [],
            "prompt_tokens_used": 0,
            "completion_tokens_used": 0,
            "token_budget_in": tok_in,
            "token_budget_out": tok_out,
            "runtime_budget_s": rt_lim,
            "llm_calls_used": 0,
            "max_repairs": cfg.max_repairs_per_round,
            "error_message": None,
            "elapsed_seconds": _elapsed(state),
        }

    # ==================== NODE 2: BaselineSynthAndDiagnose ====================
    def node_baseline_synth(state: AgentState) -> dict[str, Any]:
        work_dir = Path(state["work_dir"]).resolve()
        gold_path = Path(state["gold_path"]).resolve()
        profile = _profile_from_dict(state["rtl_profile"])
        metrics, arts = run_synthesis(
            gold_path, profile.top, work_dir / "baseline_synth", label="gold", config=cfg, cache=cache, export_diag_json=True
        )
        if metrics.status != "PASS" or not metrics.area_um2 or not metrics.delay_ps:
            return {
                "baseline_metrics": metrics.to_dict(),
                "error_message": f"Baseline synthesis failed: {metrics.detail}",
                "stop_reason": "baseline_synth_error",
                "elapsed_seconds": _elapsed(state),
            }

        checks = []
        if profile.params and _elapsed(state) < state["runtime_budget_s"]:
            checks = prepare_parameter_checks(gold_path, profile, work_dir / "parameters", cfg, cache=cache)
        bn = diagnose_bottleneck(profile, metrics, arts)
        pool_path = work_dir / "pool_state.json"
        pool = ElitePool(pool_path, base_area=metrics.area_um2, base_delay=metrics.delay_ps)
        pool.init_gold(
            gold_hash=profile.rtl_hash,
            gold_path=str(gold_path),
            area_um2=metrics.area_um2,
            delay_ps=metrics.delay_ps,
            depth_ltp=metrics.depth_ltp,
            bottleneck=bn.to_dict(),
        )
        beam_strats = select_round1_beam_strategies(
            bn.to_dict(),
            is_sequential=profile.is_sequential,
            beam_k=state.get("init_beam_k", 1),
        )
        return {
            "baseline_metrics": metrics.to_dict(),
            "parameter_checks": checks,
            "baseline_bottleneck": bn.to_dict(),
            "beam_strategies": beam_strats,
            "pool_path": str(pool_path),
            "best_candidate_id": "gold",
            "elapsed_seconds": _elapsed(state),
        }

    # ==================== NODE 3: PlanAndBudgetGate ====================
    def node_plan_and_budget_gate(state: AgentState) -> dict[str, Any]:
        elapsed = _elapsed(state)
        pool = ElitePool.load(Path(state["pool_path"]))
        profile = _profile_from_dict(state["rtl_profile"])

        # Free anti-duplicate rewrite within the SAME round (does not advance round_idx or streak)
        if state.get("pending_anti_dup_retry"):
            parent_id = state["active_parent_id"]
            strategy = state["active_strategy"]
            parent_cand = pool.candidates[parent_id]
            parent_rtl = Path(parent_cand.rtl_path).read_text(encoding="utf-8-sig")
            est_in = max(450, len(parent_rtl) // 3 + 550)
            est_out = max(250, min(2000, len(parent_rtl) // 3 + 250))
            ok, reason = check_pre_call_budget(
                prompt_tokens_used=state.get("prompt_tokens_used", 0),
                completion_tokens_used=state.get("completion_tokens_used", 0),
                token_budget_in=state["token_budget_in"],
                token_budget_out=state["token_budget_out"],
                elapsed_seconds=elapsed,
                runtime_budget_s=state["runtime_budget_s"],
                est_in=est_in,
                est_out=est_out,
                est_runtime_s=10.0,
                config=cfg,
            )
            if not ok:
                return {
                    "gate_allowed": False,
                    "pending_anti_dup_retry": False,
                    "stop_reason": reason,
                    "elapsed_seconds": elapsed,
                }
            return {
                "gate_allowed": True,
                "pending_anti_dup_retry": False,
                "dup_retry_used": True,
                "extra_gen_directive": ANTI_DUP_DIRECTIVE,
                "repair_count": 0,
                "subcheck_results": {},
                "counterexample": None,
                "failure_class": FailureClass.NONE.value,
                "cand_metrics": None,
                "cand_bottleneck": None,
                "cand_score_j": None,
                "elapsed_seconds": elapsed,
            }

        next_round = state.get("round_idx", 0) + 1
        max_rounds = state["max_rounds"]
        if next_round > max_rounds:
            return {
                "gate_allowed": False,
                "stop_reason": f"max_rounds_reached({state.get('round_idx', 0)}/{max_rounds})",
                "elapsed_seconds": elapsed,
            }

        beam_k = max(1, min(int(state.get("init_beam_k", 1)), int(max_rounds)))
        beam_strats = list(state.get("beam_strategies", []))
        repaired_pairs = [list(p) for p in state.get("pareto_repaired_pairs", [])]

        options = []
        if cfg.agent_variant in {"C", "D"}:
            options = available_plans(profile.arithmetic, set(state.get("proven_plans", [])),
                                      set(state.get("strategy_history", [])))
        kind = "search"
        sample_trace: dict[str, Any] = {}
        structural = pool.candidates.get(state.get("structural_best_id", ""))
        struct_rounds = sum(
            1 for s in state.get("strategy_history", [])
            if s in STRUCTURAL_PLAN_NAMES
        )
        beam_idx = (next_round - 1) - struct_rounds
        if options:
            kind = "structure"
            parent_id, strategy = pool.gold_id, options[0]
        elif cfg.structures_only:
            return {"gate_allowed": False, "stop_reason": "structural_search_complete", "elapsed_seconds": elapsed}
        elif (structural and not state.get("polish_used")
              and structural_converged(
                  structural,
                  pool.candidates[pool.gold_id],
                  allow_bounded_4state=_needs_4state_seq(profile),
              )):
            if qualifies_for_polish(
                structural,
                pool.candidates[pool.gold_id],
                allow_bounded_4state=_needs_4state_seq(profile),
            ):
                kind = "polish"
                parent_id, strategy = structural.cand_id, "critical_path_polish"
            else:
                return {
                    "gate_allowed": False,
                    "stop_reason": "structural_converged_no_polish_needed",
                    "elapsed_seconds": elapsed,
                }
        elif 0 <= beam_idx < beam_k and beam_idx < len(beam_strats):
            parent_id = pool.gold_id
            kind = "beam"
            strategy = beam_strats[beam_idx]
        else:
            anchors = pool.get_anchors()
            parent_bns = {cid: c.bottleneck for cid, c in pool.candidates.items()}
            pareto_targets = pool.get_pareto_repair_targets()
            repaired_set = {(p[0], p[1]) for p in repaired_pairs if len(p) == 2}
            seed_bytes = hashlib.sha256(
                f"{cfg.parent_sampling_seed}:{state.get('case_id', '')}:{next_round}".encode("utf-8")
            ).digest()
            round_rng = random.Random(int.from_bytes(seed_bytes[:8], "big"))
            parent_id, strategy = select_parent_and_strategy(
                round_idx=next_round,
                no_improve_streak=state.get("no_improve_streak", 0),
                pool_anchors=anchors,
                parent_bottlenecks=parent_bns,
                strategy_history=state.get("strategy_history", []),
                is_sequential=profile.is_sequential,
                low_gain_streak=state.get("low_gain_streak", 0),
                pareto_repair_targets=pareto_targets,
                repaired_anchors=repaired_set,
                sampling_candidates=list(pool.candidates.values()),
                enable_parent_sampling=cfg.enable_parent_sampling,
                parent_sampling_temperature=cfg.parent_sampling_temperature,
                parent_sampling_rng=round_rng,
                sampling_trace=sample_trace,
            )
            if strategy in {"pareto_repair_delay", "pareto_repair_area"}:
                repaired_pairs.append([parent_id, strategy])

        local = (state.get("local_pending", False) and kind in {"beam", "search"})
        if local:
            parent_id = pool.gold_id
            sample_trace.clear()
            if strategy.startswith("pareto_repair_"):
                repaired_pairs.pop()
            strategy = ("local_delay" if kind == "beam" and strategy in
                        {"mux_tree_restructure", "carry_chain_prefix_tree", "control_data_decouple"}
                        else "local_sharing")

        # Pre-call budget check BEFORE generating prompt or calling API
        parent_cand = pool.candidates[parent_id]
        parent_rtl = Path(parent_cand.rtl_path).read_text(encoding="utf-8-sig")
        est_in = 0 if options else max(400, len(parent_rtl) // 3 + 500)
        est_out = 0 if options else max(250, min(2000, len(parent_rtl) // 3 + 250))
        ok, reason = check_pre_call_budget(
            prompt_tokens_used=state.get("prompt_tokens_used", 0),
            completion_tokens_used=state.get("completion_tokens_used", 0),
            token_budget_in=state["token_budget_in"],
            token_budget_out=state["token_budget_out"],
            elapsed_seconds=elapsed,
            runtime_budget_s=state["runtime_budget_s"],
            est_in=est_in,
            est_out=est_out,
            est_runtime_s=10.0,
            config=cfg,
        )
        if not ok:
            return {
                "gate_allowed": False,
                "stop_reason": reason,
                "elapsed_seconds": elapsed,
            }

        return {
            "gate_allowed": True,
            "round_idx": next_round,
            "round_kind": kind, "local_mode": local,
            "local_pending": False if local else state.get("local_pending", False),
            "local_used": local or state.get("local_used", False),
            "control_streak": 0 if local else state.get("control_streak", 0),
            "polish_used": kind == "polish" or state.get("polish_used", False),
            "round_improved": False, "round_gain": 0.0,
            "structure_options": options,
            "repair_fingerprint": "",
            "cand_id": "", "cand_hash": "",
            "verify_status": "",
            "proof_scope": "",
            "active_parent_id": parent_id,
            "parent_sampling_trace": sample_trace if sample_trace else None,
            "active_strategy": strategy,
            "strategy_history": [*state.get("strategy_history", []), strategy],
            "pareto_repaired_pairs": repaired_pairs,
            "pending_anti_dup_retry": False,
            "extra_gen_directive": repair_threshold(strategy, parent_cand, pool) if cfg.agent_variant == "D" else "",
            "repair_count": 0,
            "round_llm_calls": 0,
            "subcheck_results": {},
            "counterexample": None,
            "failure_class": FailureClass.NONE.value,
            "cand_metrics": None,
            "cand_bottleneck": None,
            "cand_score_j": None,
            "elapsed_seconds": elapsed,
        }

    # ==================== NODE 4: CandidateGenerator ====================
    def node_candidate_generator(state: AgentState) -> dict[str, Any]:
        work_dir = Path(state["work_dir"]).resolve()
        pool = ElitePool.load(Path(state["pool_path"]))
        parent = pool.candidates[state["active_parent_id"]]
        parent_rtl = Path(parent.rtl_path).read_text(encoding="utf-8-sig")
        options = state.get("structure_options")
        if options:
            profile = _profile_from_dict(state["rtl_profile"])
            plan = options[0]
            ledger = {}
            if cfg.model_plans and not cfg.structures_only and len(options) > 1:
                messages = plan_messages(profile.arithmetic, options, state["sliding_history"])
                ok, _ = check_pre_call_budget(
                    state["prompt_tokens_used"], state["completion_tokens_used"],
                    state["token_budget_in"], state["token_budget_out"], _elapsed(state),
                    state["runtime_budget_s"], estimate_prompt_tokens(messages), 256, config=cfg,
                )
                if ok:
                    resp = _get_llm().chat(messages, max_tokens=256, reasoning_effort="none",
                                           model=cfg.deepseek_explore_model or cfg.deepseek_model)
                    ledger = dict(prompt_tokens_used=state["prompt_tokens_used"] + resp.prompt_tokens,
                                  completion_tokens_used=state["completion_tokens_used"] + resp.completion_tokens,
                                  llm_calls_used=state["llm_calls_used"] + 1, round_llm_calls=1)
                    selected = read_plan(resp.content, profile.arithmetic, options) if resp.ok else None
                    plan = selected or plan
                    ledger["events"] = [*state["events"], dict(round=state["round_idx"], kind="plan",
                                        options=options, selected=selected, api_ok=resp.ok, fallback=not selected)]
            ledger.update(active_strategy=plan, strategy_history=[*state["strategy_history"][:-1], plan])
            try:
                code = emit_structure(parent_rtl, profile, plan, work_dir / "structures" / plan, cfg)
                chash = rtl_sha256(code)
                if pool.is_duplicate_hash(chash):
                    raise ValueError("duplicate RTL")
                cid = f"r{state['round_idx']}_{chash[:8]}"
                path = work_dir / "candidates" / f"{cid}.v"
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(code, encoding="utf-8", newline="\n")
            except (ValueError, OSError) as exc:
                event = dict(round=state["round_idx"], strategy=plan, status="EMIT_FAILED", note=str(exc))
                return dict(ledger, cand_valid=False,
                            sliding_history=[*state["sliding_history"], event][-6:], elapsed_seconds=_elapsed(state))
            return dict(ledger, cand_valid=True, cand_id=cid, cand_hash=chash, cand_path=str(path),
                        elapsed_seconds=_elapsed(state))

        parent_metrics = {
            "area_um2": parent.area_um2,
            "delay_ps": parent.delay_ps,
            "depth_ltp": parent.depth_ltp,
        }
        parent_bn = parent.bottleneck or state["baseline_bottleneck"]
        cards = select_playbook_cards(parent_bn, max_cards=2)
        extra_dir = state.get("extra_gen_directive", "")
        dup_retry_used = bool(state.get("dup_retry_used", False))
        local = state.get("local_mode", False)
        use_block_patch = (
            (not local)
            and len(parent_rtl.splitlines()) >= 120
            and (
                state["round_idx"] >= 2
                or state["active_strategy"]
                in {"pareto_repair_delay", "pareto_repair_area", "critical_path_polish"}
            )
        )
        can_retry = state["round_kind"] != "polish" and not local
        call_limit = TIER_BUDGETS[state["tier_name"]].max_llm_calls_per_round
        gen_max_tokens = min(cfg.deepseek_max_tokens, 4096) if use_block_patch else cfg.deepseek_max_tokens

        messages = build_generation_messages(
            parent_rtl=parent_rtl,
            guardrails=state["semantic_guardrails"],
            baseline_metrics=state["baseline_metrics"],
            parent_metrics=parent_metrics,
            parent_bottleneck=parent_bn,
            strategy_name=state["active_strategy"],
            sliding_history=state.get("sliding_history", []),
            round_idx=state["round_idx"],
            playbook_cards=cards,
            extra_directive=extra_dir,
            edit_mode="block_patch" if use_block_patch else "full",
            negative_constraints=state.get("xz_negative_constraints", []),
        )

        if local:
            messages = build_local_messages(
                parent_rtl,
                state.get("control_ports", []),
                state["active_strategy"],
                negative_constraints=state.get("xz_negative_constraints", []),
            )

        # Double-check exact prompt token estimate right before API call
        est_in = estimate_prompt_tokens(messages)
        ok, reason = check_pre_call_budget(
            state.get("prompt_tokens_used", 0),
            state.get("completion_tokens_used", 0),
            state["token_budget_in"],
            state["token_budget_out"],
            _elapsed(state),
            state["runtime_budget_s"],
            est_in=est_in,
            est_out=gen_max_tokens,
            config=cfg,
        )
        if not ok:
            return {
                "cand_valid": False,
                "should_stop": True,
                "stop_reason": reason,
                "elapsed_seconds": _elapsed(state),
            }

        explore_model = cfg.deepseek_explore_model or cfg.deepseek_model
        explore_effort = cfg.deepseek_explore_reasoning_effort
        retrying_ppa = extra_dir == ANTI_DUP_DIRECTIVE
        gen_temp = 0.45 if retrying_ppa else 0.2

        resp = _get_llm().chat(
            messages,
            temperature=gen_temp,
            max_tokens=gen_max_tokens,
            model=explore_model,
            reasoning_effort=explore_effort,
        )
        llm_log_dir = work_dir / "llm_logs"
        llm_log_dir.mkdir(parents=True, exist_ok=True)
        log_suffix = "_antidup" if retrying_ppa else ""
        plan_text = extract_plan_block(resp.content)
        (llm_log_dir / f"r{state['round_idx']}_gen{log_suffix}.txt").write_text(
            f"model={resp.model} effort={resp.reasoning_effort} ok={resp.ok} finish_reason={resp.finish_reason} "
            f"p_tok={resp.prompt_tokens} c_tok={resp.completion_tokens} reasoning_chars={resp.reasoning_chars}\n"
            f"error={resp.error}\nplan={plan_text}\n---\n{resp.content}\n",
            encoding="utf-8",
            newline="\n",
        )
        p_used = state.get("prompt_tokens_used", 0) + resp.prompt_tokens
        c_used = state.get("completion_tokens_used", 0) + resp.completion_tokens
        calls_used = state.get("llm_calls_used", 0) + 1
        r_calls = state.get("round_llm_calls", 0) + 1

        if not resp.ok:
            hist = [
                *state.get("sliding_history", []),
                {
                    "round": state["round_idx"],
                    "strategy": state["active_strategy"],
                    "status": "API_ERROR",
                    "note": resp.error[:120],
                },
            ]
            return {
                "cand_valid": False,
                "should_stop": True,
                "stop_reason": f"api_error_rollback({resp.error[:120]})",
                "prompt_tokens_used": p_used,
                "completion_tokens_used": c_used,
                "llm_calls_used": calls_used,
                "round_llm_calls": r_calls,
                "sliding_history": hist[-6:],
                "elapsed_seconds": _elapsed(state),
            }

        def _parse_gen_code(r_obj) -> str | None:
            if local:
                p_ok, blocks, _ = parse_search_replace_strict(r_obj.content)
                if p_ok and r_obj.finish_reason != "length":
                    applied, changed, _ = apply_search_replace(parent_rtl, blocks)
                    if applied:
                        loc_ok, _ = validate_local_mode_candidate(
                            parent_rtl,
                            changed,
                            _profile_from_dict(state["rtl_profile"]),
                            yosys_bin=cfg.yosys_bin,
                            work_dir=work_dir / "local_validate" / f"r{state['round_idx']}",
                        )
                        if loc_ok:
                            return changed
                return None
            if use_block_patch:
                p_ok, blocks, p_err = parse_search_replace_strict(r_obj.content)
                if p_ok and r_obj.finish_reason != "length":
                    applied, changed, _ = apply_search_replace(parent_rtl, blocks)
                    if applied:
                        return changed
                elif p_err == "NO_BLOCKS" and r_obj.finish_reason != "length":
                    return extract_verilog_block(r_obj.content)
                return None
            return extract_verilog_block(r_obj.content)

        code = _parse_gen_code(resp)
        if not code:
            # Allow at most 1 lightweight format-correction retry (reasoning_effort="none" to prevent length truncation)
            ok_retry, _ = check_pre_call_budget(
                p_used,
                c_used,
                state["token_budget_in"],
                state["token_budget_out"],
                _elapsed(state),
                state["runtime_budget_s"],
                est_in=est_in + 300,
                est_out=min(cfg.deepseek_max_tokens, 4096),
                config=cfg,
            )
            if ok_retry and can_retry and r_calls < call_limit:
                retry_msgs = list(messages)
                if resp.content.strip():
                    retry_msgs.append({"role": "assistant", "content": resp.content[:600]})
                retry_instruction = (
                    "Your previous response did not contain valid, uniquely matching SEARCH/REPLACE blocks. "
                    "Immediately output a 4-line PLAN: header followed by exact SEARCH/REPLACE blocks "
                    "(or a single complete ```verilog ... ``` module code block as fallback)."
                    if use_block_patch
                    else (
                        "Your previous response did not contain a complete Verilog module code block. "
                        "Immediately output a 4-line PLAN: header followed by the complete optimized "
                        "Verilog module inside a single ```verilog ... ``` code fence."
                    )
                )
                retry_msgs.append({"role": "user", "content": retry_instruction})
                r2 = _get_llm().chat(
                    retry_msgs,
                    temperature=0.1,
                    max_tokens=min(cfg.deepseek_max_tokens, 4096),
                    model=cfg.deepseek_model,
                    reasoning_effort="none",
                )
                p_used += r2.prompt_tokens
                c_used += r2.completion_tokens
                calls_used += 1
                r_calls += 1
                (llm_log_dir / f"r{state['round_idx']}_gen{log_suffix}_retry.txt").write_text(
                    f"model={r2.model} effort={r2.reasoning_effort} ok={r2.ok} finish_reason={r2.finish_reason} "
                    f"p_tok={r2.prompt_tokens} c_tok={r2.completion_tokens} reasoning_chars={r2.reasoning_chars}\n"
                    f"error={r2.error}\n---\n{r2.content}\n",
                    encoding="utf-8",
                    newline="\n",
                )
                if r2.ok:
                    resp = r2
                    code = _parse_gen_code(r2)

        if not code:
            snippet = resp.content.strip().replace("\n", " ")[:120]
            hist = [
                *state.get("sliding_history", []),
                {
                    "round": state["round_idx"],
                    "strategy": state["active_strategy"],
                    "status": "PARSE_ERROR",
                    "note": f"finish={resp.finish_reason or 'unknown'} | head={snippet!r}",
                },
            ]
            return {
                "cand_valid": False,
                "prompt_tokens_used": p_used,
                "completion_tokens_used": c_used,
                "llm_calls_used": calls_used,
                "round_llm_calls": r_calls,
                "sliding_history": hist[-6:],
                "elapsed_seconds": _elapsed(state),
            }

        chash = rtl_sha256(code)
        if pool.is_duplicate_hash(chash) and not dup_retry_used and can_retry and r_calls < call_limit:
            # Share one extra model call between hash and mapped-metric duplicates per case.
            dup_retry_used = True
            ok_adup, _ = check_pre_call_budget(
                p_used,
                c_used,
                state["token_budget_in"],
                state["token_budget_out"],
                _elapsed(state),
                state["runtime_budget_s"],
                est_in=est_in + 120,
                est_out=cfg.deepseek_max_tokens,
                config=cfg,
            )
            if ok_adup:
                adup_msgs = build_generation_messages(
                    parent_rtl=parent_rtl,
                    guardrails=state["semantic_guardrails"],
                    baseline_metrics=state["baseline_metrics"],
                    parent_metrics=parent_metrics,
                    parent_bottleneck=parent_bn,
                    strategy_name=state["active_strategy"],
                    sliding_history=state.get("sliding_history", []),
                    round_idx=state["round_idx"],
                    playbook_cards=cards,
                    extra_directive=ANTI_DUP_DIRECTIVE,
                    negative_constraints=state.get("xz_negative_constraints", []),
                )
                r_adup = _get_llm().chat(
                    adup_msgs,
                    temperature=0.45,
                    max_tokens=cfg.deepseek_max_tokens,
                    model=explore_model,
                    reasoning_effort=explore_effort,
                )
                p_used += r_adup.prompt_tokens
                c_used += r_adup.completion_tokens
                calls_used += 1
                r_calls += 1
                (llm_log_dir / f"r{state['round_idx']}_gen_antidup_hash.txt").write_text(
                    f"model={r_adup.model} effort={r_adup.reasoning_effort} ok={r_adup.ok} "
                    f"finish_reason={r_adup.finish_reason} p_tok={r_adup.prompt_tokens} "
                    f"c_tok={r_adup.completion_tokens} reasoning_chars={r_adup.reasoning_chars}\n"
                    f"error={r_adup.error}\n---\n{r_adup.content}\n",
                    encoding="utf-8",
                    newline="\n",
                )
                if r_adup.ok:
                    code2 = extract_verilog_block(r_adup.content)
                    if code2:
                        code = code2
                        chash = rtl_sha256(code)

        if pool.is_duplicate_hash(chash):
            hist = [
                *state.get("sliding_history", []),
                {
                    "round": state["round_idx"],
                    "strategy": state["active_strategy"],
                    "status": "DUPLICATE",
                    "note": f"Duplicate RTL hash {chash[:10]} (after anti-dup retry={dup_retry_used})",
                },
            ]
            return {
                "cand_valid": False,
                "cand_hash": chash,
                "dup_retry_used": dup_retry_used,
                "prompt_tokens_used": p_used,
                "completion_tokens_used": c_used,
                "llm_calls_used": calls_used,
                "round_llm_calls": r_calls,
                "sliding_history": hist[-6:],
                "elapsed_seconds": _elapsed(state),
            }

        cand_id = f"r{state['round_idx']}_{chash[:8]}"
        cand_dir = work_dir / "candidates"
        cand_dir.mkdir(parents=True, exist_ok=True)
        cand_path = cand_dir / f"{cand_id}.v"
        cand_path.write_text(code, encoding="utf-8", newline="\n")

        return {
            "cand_valid": True,
            "cand_id": cand_id,
            "cand_path": str(cand_path),
            "cand_hash": chash,
            "dup_retry_used": dup_retry_used,
            "prompt_tokens_used": p_used,
            "completion_tokens_used": c_used,
            "llm_calls_used": calls_used,
            "round_llm_calls": r_calls,
            "elapsed_seconds": _elapsed(state),
        }

    # ==================== NODE 5: L0Lint ====================
    def node_l0_lint(state: AgentState) -> dict[str, Any]:
        profile = _profile_from_dict(state["rtl_profile"])
        wdir = Path(state["work_dir"]) / "verify" / f"{state['cand_id']}_rep{state.get('repair_count', 0)}" / "l0"
        l0_res, l0_fclass = run_l0_lint(
            Path(state["gold_path"]), Path(state["cand_path"]), profile, wdir, config=cfg
        )
        subs = {"l0_lint": l0_res.to_dict()}
        return {
            "subcheck_results": subs,
            "verify_status": l0_res.status,
            "proof_scope": l0_res.proof_scope,
            "failure_class": l0_fclass,
            "elapsed_seconds": _elapsed(state),
        }

    # ==================== NODE 6: L1Formal ====================
    def node_l1_formal(state: AgentState) -> dict[str, Any]:
        profile = _profile_from_dict(state["rtl_profile"])
        wdir = Path(state["work_dir"]) / "verify" / f"{state['cand_id']}_rep{state.get('repair_count', 0)}" / "l1"
        l1_res = run_l1_formal(
            Path(state["gold_path"]), Path(state["cand_path"]), profile, wdir, config=cfg
        )
        subs = dict(state.get("subcheck_results", {}))
        for k, v in l1_res.items():
            subs[k] = v.to_dict()
        st, scope, _ = aggregate_verification_status(_subchecks_from_dict(subs))
        mode, risks = plan_after_l1(st, profile, Path(state["gold_path"]), Path(state["cand_path"]))
        return {
            "l2_mode": mode, "l2_risks": list(risks),
            "subcheck_results": subs,
            "verify_status": st,
            "proof_scope": scope,
            "elapsed_seconds": _elapsed(state),
        }

    # ==================== NODE 7: L2Simulation ====================
    def node_l2_simulation(state: AgentState) -> dict[str, Any]:
        profile = _profile_from_dict(state["rtl_profile"])
        wdir = Path(state["work_dir"]) / "verify" / f"{state['cand_id']}_rep{state.get('repair_count', 0)}" / "l2"
        checks = run_planned_l2(Path(state["gold_path"]), Path(state["cand_path"]), profile,
                                wdir, state["l2_mode"], state["l2_risks"], cfg)
        subs = dict(state["subcheck_results"])
        subs.update({k: v.to_dict() for k, v in checks.items()})
        st, scope, _ = aggregate_verification_status(_subchecks_from_dict(subs))
        return {
            "subcheck_results": subs,
            "verify_status": st,
            "proof_scope": scope,
            "elapsed_seconds": _elapsed(state),
        }

    # ==================== NODE 8: CounterexampleExtractor ====================
    def node_counterexample(state: AgentState) -> dict[str, Any]:
        profile = _profile_from_dict(state["rtl_profile"])
        subs = _subchecks_from_dict(state.get("subcheck_results", {}))
        fcls, cex = extract_counterexample(
            subs, profile, l0_failure_class=state.get("failure_class", FailureClass.NONE.value)
        )
        action = decide_repair_action(
            fcls, state.get("repair_count", 0), state.get("max_repairs", cfg.max_repairs_per_round)
        )
        fingerprint = rtl_sha256(cex.to_compact_text()) if cex else ""
        if (state.get("structure_options") or cfg.structures_only or state.get("local_mode")
                or state.get("round_kind") == "polish"):
            action = "abandon"
        tier = TIER_BUDGETS[state["tier_name"]]
        if state.get("round_llm_calls", 0) >= tier.max_llm_calls_per_round:
            action = "abandon"
        if (cex and cex.source == "l2_sim" and not profile.is_sequential
                and state.get("repair_count", 0) < state["max_repairs"]
                and try_comb_sensitivity_fix(Path(state["cand_path"]).read_text(), profile)):
            action = "comb_sensitivity_fix"
        if fingerprint and fingerprint == state.get("repair_fingerprint"):
            action = "abandon"
        # Check pre-call budget if LLM patch is needed
        if action == "llm_patch":
            ok, _ = check_pre_call_budget(
                state.get("prompt_tokens_used", 0),
                state.get("completion_tokens_used", 0),
                state["token_budget_in"],
                state["token_budget_out"],
                _elapsed(state),
                state["runtime_budget_s"],
                est_in=500,
                est_out=300,
                config=cfg,
            )
            if not ok:
                action = "abandon"

        neg_rule = derive_xz_negative_constraint(fcls, cex, subs, profile)
        neg_list = list(state.get("xz_negative_constraints", []))
        if neg_rule and neg_rule not in neg_list:
            neg_list = (neg_list + [neg_rule])[:4]

        updates: dict[str, Any] = {
            **control_update(state, profile, state.get("cand_hash", ""), cex),
            "xz_negative_constraints": neg_list,
            "failure_class": fcls,
            "counterexample": cex.to_dict() if cex else None,
            "repair_action": action,
            "repair_fingerprint": fingerprint,
            "events": [*state["events"], dict(round=state["round_idx"], kind="counterexample",
                       cand_hash=state["cand_hash"], repair=state.get("repair_count", 0),
                       checks={k: [v.status, v.elapsed_s] for k, v in subs.items()},
                       failure=fcls, action=action, negative_constraint=neg_rule,
                       cex=cex.to_dict() if cex else None)],
            "elapsed_seconds": _elapsed(state),
        }
        if action == "abandon":
            pool = ElitePool.load(Path(state["pool_path"]))
            pool.mark_rejected(state.get("cand_hash", ""))
            hist = [
                *state.get("sliding_history", []),
                {
                    "round": state["round_idx"],
                    "strategy": state["active_strategy"],
                    "status": f"FAIL({fcls})",
                    "note": cex.headline[:100] if cex else state.get("verify_status", "FAIL"),
                },
            ]
            updates["sliding_history"] = hist[-5:]
        return updates

    # ==================== NODE 9: PatchRepair ====================
    def node_patch_repair(state: AgentState) -> dict[str, Any]:
        action = state.get("repair_action", "abandon")
        cand_path = Path(state["cand_path"])
        cand_text = cand_path.read_text(encoding="utf-8-sig")
        new_rep_cnt = state.get("repair_count", 0) + 1

        if action == "comb_sensitivity_fix":
            fixed = try_comb_sensitivity_fix(cand_text, _profile_from_dict(state["rtl_profile"]))
            if not fixed:
                return dict(cand_valid=False)
            patched_path = cand_path.with_name(f"{state['cand_id']}_p{new_rep_cnt}.v")
            patched_path.write_text(fixed, encoding="utf-8", newline="\n")
            return dict(cand_path=str(patched_path), cand_hash=rtl_sha256(fixed),
                        cand_valid=True, repair_count=new_rep_cnt, subcheck_results={})

        # 1. Deterministic 0-Token header fix for INTERFACE_ERROR
        if action == "deterministic_header_fix":
            gold_text = Path(state["gold_path"]).read_text(encoding="utf-8-sig")
            ok, fixed = try_deterministic_header_fix(gold_text, cand_text, state["rtl_profile"]["top"])
            if ok:
                patched_path = cand_path.with_name(f"{state['cand_id']}_p{new_rep_cnt}.v")
                patched_path.write_text(fixed, encoding="utf-8", newline="\n")
                return {
                    "cand_path": str(patched_path),
                    "cand_hash": rtl_sha256(fixed),
                    "cand_valid": True,
                    "repair_count": new_rep_cnt,
                    "subcheck_results": {},
                    "elapsed_seconds": _elapsed(state),
                }
            # Fallback to LLM patch if deterministic header fix was no-op

        # 2. LLM SEARCH/REPLACE patch (always grounded in immutable Gold RTL!)
        gold_text = Path(state["gold_path"]).read_text(encoding="utf-8-sig")
        cex_dict = state.get("counterexample") or {}
        cex_lines = [cex_dict.get("headline", "Verification failed")] + list(cex_dict.get("lines", []))
        messages = build_patch_repair_messages(
            gold_rtl=gold_text,
            cand_rtl=cand_text,
            guardrails=state["semantic_guardrails"],
            failure_class=state.get("failure_class", FailureClass.COMB_NEQ.value),
            counterexample_text="\n".join(cex_lines[:15]),
            repair_attempt=new_rep_cnt,
            negative_constraints=state.get("xz_negative_constraints", []),
        )
        patch_cap = min(
            cfg.deepseek_max_tokens,
            max(cfg.deepseek_patch_max_tokens, 3072 if len(cand_text.splitlines()) >= 120 else 2048),
        )
        ok, reason = check_pre_call_budget(
            state["prompt_tokens_used"], state["completion_tokens_used"],
            state["token_budget_in"], state["token_budget_out"], _elapsed(state),
            state["runtime_budget_s"], estimate_prompt_tokens(messages), patch_cap,
            config=cfg,
        )
        if not ok:
            return dict(cand_valid=False, should_stop=True, stop_reason=reason, elapsed_seconds=_elapsed(state))
        resp = _get_llm().chat(
            messages,
            temperature=0.1,
            max_tokens=patch_cap,
            model=cfg.deepseek_model,
            reasoning_effort="none",
        )
        llm_log_dir = Path(state["work_dir"]).resolve() / "llm_logs"
        llm_log_dir.mkdir(parents=True, exist_ok=True)
        (llm_log_dir / f"r{state['round_idx']}_patch{new_rep_cnt}.txt").write_text(
            f"model={resp.model} effort={resp.reasoning_effort} ok={resp.ok} finish_reason={resp.finish_reason} "
            f"p_tok={resp.prompt_tokens} c_tok={resp.completion_tokens} reasoning_chars={resp.reasoning_chars}\n"
            f"error={resp.error}\n---\n{resp.content}\n",
            encoding="utf-8",
            newline="\n",
        )
        p_used = state.get("prompt_tokens_used", 0) + resp.prompt_tokens
        c_used = state.get("completion_tokens_used", 0) + resp.completion_tokens
        calls_used = state.get("llm_calls_used", 0) + 1
        r_calls = state.get("round_llm_calls", 0) + 1

        if not resp.ok:
            pool = ElitePool.load(Path(state["pool_path"]))
            pool.mark_rejected(state.get("cand_hash", ""))
            hist = [
                *state.get("sliding_history", []),
                {
                    "round": state["round_idx"],
                    "strategy": state["active_strategy"],
                    "status": "PATCH_API_ERROR",
                    "note": f"patch#{new_rep_cnt} API error: {resp.error[:100]}",
                },
            ]
            return {
                "cand_valid": False,
                "repair_count": new_rep_cnt,
                "prompt_tokens_used": p_used,
                "completion_tokens_used": c_used,
                "llm_calls_used": calls_used,
                "round_llm_calls": r_calls,
                "sliding_history": hist[-5:],
                "elapsed_seconds": _elapsed(state),
            }

        parse_ok, blocks, parse_err = parse_search_replace_strict(resp.content)
        patched = cand_text
        p_status = FailureClass.PATCH_APPLY_FAIL.value
        if resp.finish_reason == "length":
            ok, patch_detail = False, "Truncated patch"
            p_status = "PATCH_TRUNCATED"
        elif parse_err == FailureClass.PATCH_PARSE_ERROR.value:
            ok, patch_detail = False, "Malformed SEARCH/REPLACE markers"
            p_status = FailureClass.PATCH_PARSE_ERROR.value
        elif parse_err == "NO_BLOCKS":
            # Optional safe fallback only if LLM returned full fenced module with zero patch markers
            full_code = extract_verilog_block(resp.content)
            if full_code:
                ok, patched, patch_detail = True, full_code, "Applied full module fallback"
            else:
                ok, patch_detail = False, "No SEARCH/REPLACE blocks found"
                p_status = FailureClass.PATCH_APPLY_FAIL.value
        else:
            ok, patched, patch_detail = apply_search_replace(cand_text, blocks)
            if not ok:
                p_status = FailureClass.PATCH_APPLY_FAIL.value

        if not ok:
            pool = ElitePool.load(Path(state["pool_path"]))
            pool.mark_rejected(state.get("cand_hash", ""))
            hist = [
                *state.get("sliding_history", []),
                {
                    "round": state["round_idx"],
                    "strategy": state["active_strategy"],
                    "status": p_status,
                    "note": f"patch#{new_rep_cnt} finish={resp.finish_reason or 'unknown'}: {patch_detail[:100]}",
                },
            ]
            return {
                "cand_valid": False,
                "failure_class": p_status,
                "repair_count": new_rep_cnt,
                "prompt_tokens_used": p_used,
                "completion_tokens_used": c_used,
                "llm_calls_used": calls_used,
                "round_llm_calls": r_calls,
                "sliding_history": hist[-5:],
                "elapsed_seconds": _elapsed(state),
            }

        patched_path = cand_path.with_name(f"{state['cand_id']}_p{new_rep_cnt}.v")
        patched_path.write_text(patched, encoding="utf-8", newline="\n")
        return {
            "cand_path": str(patched_path),
            "cand_hash": rtl_sha256(patched),
            "cand_valid": True,
            "repair_count": new_rep_cnt,
            "subcheck_results": {},
            "prompt_tokens_used": p_used,
            "completion_tokens_used": c_used,
            "llm_calls_used": calls_used,
            "round_llm_calls": r_calls,
            "elapsed_seconds": _elapsed(state),
        }

    # ==================== NODE 10: CandidateSynthAndDiagnose ====================
    def node_candidate_synth(state: AgentState) -> dict[str, Any]:
        profile = _profile_from_dict(state["rtl_profile"])
        cand_path = Path(state["cand_path"])
        cand_hash = state["cand_hash"]
        cand_id = state["cand_id"]
        wdir = Path(state["work_dir"]) / "synth" / cand_id
        metrics, arts = run_synthesis(
            cand_path,
            profile.top,
            wdir,
            label=cand_id,
            config=cfg,
            cache=cache,
            export_diag_json=True,
        )
        if metrics.status != "PASS" or not metrics.area_um2 or not metrics.delay_ps:
            return {
                "cand_metrics": metrics.to_dict(),
                "cand_bottleneck": None,
                "cand_score_j": None,
                "elapsed_seconds": _elapsed(state),
            }
        base_m = state["baseline_metrics"]
        score_j = compute_score_j(metrics.area_um2, metrics.delay_ps, base_m["area_um2"], base_m["delay_ps"])

        # T5: Upgrade high-gain Tier-2 (BOUNDED_PASS) candidates before sweep/pool insertion
        cur_v_status = state.get("verify_status", "")
        cur_scope = state.get("proof_scope", "")
        cur_subs = dict(state.get("subcheck_results", {}))
        pool = ElitePool.load(Path(state["pool_path"]))
        if (
            cfg.agent_variant == "D"
            and cur_v_status == VerificationStatus.BOUNDED_PASS.value
            and score_j < pool.best_score_candidate().score_j - 0.015
            and _elapsed(state) + 25 < state["runtime_budget_s"]
        ):
            up_res = upgrade_bounded_proof(
                gold_path=Path(state["gold_path"]),
                cand_path=cand_path,
                profile=profile,
                work_dir=wdir / "proof_upgrade",
                config=cfg,
            )
            if up_res:
                for k, v in up_res.items():
                    cur_subs[k] = v.to_dict()
                new_st, new_scope, _ = aggregate_verification_status(_subchecks_from_dict(cur_subs))
                if new_st == VerificationStatus.FAIL.value:
                    return {
                        "cand_path": str(cand_path),
                        "cand_hash": cand_hash,
                        "verify_status": new_st,
                        "proof_scope": new_scope,
                        "subcheck_results": cur_subs,
                        "cand_metrics": None,
                        "cand_bottleneck": None,
                        "cand_score_j": None,
                        "elapsed_seconds": _elapsed(state),
                    }
                if new_st == VerificationStatus.PROVEN.value:
                    cur_v_status = new_st
                    cur_scope = new_scope

        # T5: 0-Token localparam tuning knob auto-sweep for PROVEN candidates
        if (cfg.enable_param_sweep and cur_v_status == VerificationStatus.PROVEN.value
                and _elapsed(state) + 10 < state["runtime_budget_s"]):
            sw = run_localparam_sweep(
                gold_path=Path(state["gold_path"]),
                cand_path=cand_path,
                profile=profile,
                base_area=base_m["area_um2"],
                base_delay=base_m["delay_ps"],
                orig_metrics=metrics,
                orig_score_j=score_j,
                work_dir=wdir / "param_sweep",
                config=cfg,
                cache=cache,
                max_trials=3,
                deadline=state["start_monotonic"] + state["runtime_budget_s"],
            )
            if sw.get("improved"):
                cand_path = Path(sw["rtl_path"])
                cand_hash = sw["rtl_hash"]
                metrics = sw["metrics"]
                arts = sw["artifacts"] or arts
                score_j = float(sw["score_j"])
                cur_scope, cur_subs = sw["proof_scope"], sw["subchecks"]

        bn = diagnose_bottleneck(profile, metrics, arts)
        return {
            "cand_path": str(cand_path),
            "cand_hash": cand_hash,
            "verify_status": cur_v_status,
            "proof_scope": cur_scope,
            "subcheck_results": cur_subs,
            "cand_metrics": metrics.to_dict(),
            "cand_bottleneck": bn.to_dict(),
            "cand_score_j": round(score_j, 5),
            "elapsed_seconds": _elapsed(state),
        }

    # ==================== NODE 11: EvaluateAndUpdatePool ====================
    def node_eval_update_pool(state: AgentState) -> dict[str, Any]:
        pool = ElitePool.load(Path(state["pool_path"]))
        cm = state.get("cand_metrics") or {}
        score_j = state.get("cand_score_j")
        if cm.get("status") != "PASS" or score_j is None:
            pool.mark_rejected(state.get("cand_hash", ""))
            return {
                "elapsed_seconds": _elapsed(state),
            }

        prev_active_best_j = pool.best_active_score_j()
        v_status = state["verify_status"]
        area_val = float(cm["area_um2"])
        delay_val = float(cm["delay_ps"])
        base_m = state["baseline_metrics"]
        d_area_pct = round((area_val - float(base_m["area_um2"])) / float(base_m["area_um2"]) * 100.0, 2)
        d_delay_pct = round((delay_val - float(base_m["delay_ps"])) / float(base_m["delay_ps"]) * 100.0, 2)
        drag_dim = _compute_drag_dim(d_area_pct, d_delay_pct)
        crit_summary = _format_crit_summary(state.get("cand_bottleneck"), cm.get("depth_ltp"))

        cand = EliteCandidate(
            cand_id=state["cand_id"],
            cand_hash=state["cand_hash"],
            rtl_path=state["cand_path"],
            parent_id=state["active_parent_id"],
            strategy=state["active_strategy"],
            round_idx=state["round_idx"],
            verify_status=v_status,
            proof_scope=state.get("proof_scope", ""),
            trust_tier=TRUST_TIER_RANK.get(v_status, 3),
            area_um2=area_val,
            delay_ps=delay_val,
            depth_ltp=cm.get("depth_ltp"),
            score_j=float(score_j),
            bottleneck=state.get("cand_bottleneck") or {},
        )
        accepted, refreshed, reason = pool.add_candidate(cand)
        tier = TIER_BUDGETS.get(state.get("tier_name", "M"), TIER_BUDGETS["M"])

        # T3: Duplicate PPA fingerprint with Gold/existing -> 1 free anti-duplicate rewrite without penalizing streak
        if (
            not accepted
            and not state.get("structure_options")
            and not state.get("local_mode")
            and state.get("round_kind") != "polish"
            and state["round_llm_calls"] < tier.max_llm_calls_per_round
            and "Duplicate PPA fingerprint" in reason
            and not state.get("dup_retry_used", False)
        ):
            ok_retry, _ = check_pre_call_budget(
                state.get("prompt_tokens_used", 0),
                state.get("completion_tokens_used", 0),
                state["token_budget_in"],
                state["token_budget_out"],
                _elapsed(state),
                state["runtime_budget_s"],
                est_in=600,
                est_out=800,
                config=cfg,
            )
            if ok_retry:
                hist = [
                    *state.get("sliding_history", []),
                    {
                        "round": state["round_idx"],
                        "strategy": state["active_strategy"],
                        "status": f"{v_status}(DUP_PPA_RETRY)",
                        "area": round(area_val, 3),
                        "delay": round(delay_val, 2),
                        "d_area_pct": d_area_pct,
                        "d_delay_pct": d_delay_pct,
                        "drag_dim": drag_dim,
                        "crit_summary": crit_summary,
                        "score_j": round(float(score_j), 4),
                        "note": f"{reason} -> free anti-dup rewrite",
                    },
                ]
                return {
                    "best_candidate_id": pool.best_score_candidate().cand_id,
                    "dup_retry_used": True,
                    "pending_anti_dup_retry": True,
                    "sliding_history": hist[-6:],
                    "elapsed_seconds": _elapsed(state),
                }

        # BOUNDED_PASS (Tier 2) strictly beating active best J also resets no_improve_streak
        # while strictly preserving Tier 1 > Tier 2 > Tier 3 isolation in ElitePool.
        refreshed_tier2_active = (
            accepted
            and cand.trust_tier <= 2
            and float(score_j) < prev_active_best_j - 1e-6
        )
        effective_improve = refreshed or refreshed_tier2_active

        structural_id = state.get("structural_best_id", "")
        if state.get("structure_options") and refreshed and v_status == "PROVEN":
            structural_id = cand.cand_id
        elif (
            state.get("structure_options")
            and _needs_4state_seq(_profile_from_dict(state["rtl_profile"]))
            and refreshed_tier2_active
            and v_status == VerificationStatus.BOUNDED_PASS.value
        ):
            structural_id = cand.cand_id

        tag = "BEST" if refreshed else ("BEST_T2" if refreshed_tier2_active else ("POOL" if accepted else "DROP"))
        hist = [
            *state.get("sliding_history", []),
            {
                "round": state["round_idx"],
                "strategy": state["active_strategy"],
                "status": f"{v_status}({tag})",
                "area": round(area_val, 3),
                "delay": round(delay_val, 2),
                "d_area_pct": d_area_pct,
                "d_delay_pct": d_delay_pct,
                "drag_dim": drag_dim,
                "crit_summary": crit_summary,
                "score_j": round(float(score_j), 4),
                "note": reason,
            },
        ]
        return {
            "best_candidate_id": pool.best_score_candidate().cand_id,
            "has_improved_over_gold": bool(
                state.get("has_improved_over_gold", False)
                or pool.best_active_score_j() < 0.8 - 1e-6
            ),
            "proven_plans": [*state["proven_plans"], state["active_strategy"]]
                if state.get("structure_options") and v_status == "PROVEN" else state["proven_plans"],
            "round_improved": effective_improve,
            "round_gain": prev_active_best_j - float(score_j),
            "structural_best_id": structural_id,
            "pending_anti_dup_retry": False,
            "sliding_history": hist[-6:],
            "elapsed_seconds": _elapsed(state),
        }

    # ==================== NODE 12: StopController ====================
    def node_stop_controller(state: AgentState) -> dict[str, Any]:
        elapsed = _elapsed(state)
        if state.get("should_stop"):
            return {"should_stop": True, "elapsed_seconds": elapsed,
                    "events": [*state["events"], dict(kind="stop", round=state["round_idx"],
                               reason=state.get("stop_reason", ""), decision=(state["sliding_history"] or [{}])[-1])]}

        # Verification tool ERROR/TIMEOUT/INCONCLUSIVE telemetry & repeat-error abort
        subs_raw = state.get("subcheck_results") or {}
        err_names = sorted(
            k for k, v in subs_raw.items()
            if isinstance(v, dict) and v.get("status") == VerificationStatus.ERROR.value
            and not (v.get("extra") or {}).get("advisory")
        )
        to_names = sorted(
            k for k, v in subs_raw.items()
            if isinstance(v, dict) and v.get("status") == VerificationStatus.TIMEOUT.value
            and not (v.get("extra") or {}).get("advisory")
        )
        total_err = int(state.get("subcheck_error_count", 0)) + len(err_names)
        total_to = int(state.get("subcheck_timeout_count", 0)) + len(to_names)
        tool_err_rounds = int(state.get("tool_error_rounds", 0))
        consec_err = int(state.get("consec_tool_error_count", 0))
        last_err_sig = str(state.get("last_tool_error_sig", ""))
        hist_update: dict[str, Any] = {}

        v_status = state.get("verify_status", "")
        is_tool_round = bool(state.get("cand_valid")) and v_status in {
            VerificationStatus.ERROR.value,
            VerificationStatus.TIMEOUT.value,
            VerificationStatus.INCONCLUSIVE.value,
        }
        if is_tool_round:
            bad_names = err_names or to_names or sorted(
                k for k, v in subs_raw.items()
                if isinstance(v, dict) and v.get("status") == v_status
                and not (v.get("extra") or {}).get("advisory")
            )
            detail_parts = []
            for bn_k in bad_names[:2]:
                det = str((subs_raw.get(bn_k) or {}).get("detail", "")).strip()
                detail_parts.append(f"{bn_k}:{det[:80]}")
            sig = f"{v_status}:{'|'.join(bad_names) or 'unknown'}"
            tool_err_rounds += 1
            if sig == last_err_sig:
                consec_err += 1
            else:
                consec_err = 1
                last_err_sig = sig
            hist_update["sliding_history"] = [
                *state.get("sliding_history", []),
                {
                    "round": state.get("round_idx", 0),
                    "strategy": state.get("active_strategy", ""),
                    "status": f"TOOL_{v_status}",
                    "note": "; ".join(detail_parts)[:180] or sig,
                },
            ][-6:]
        elif state.get("cand_valid"):
            consec_err = 0
            last_err_sig = ""

        telemetry = {
            "subcheck_error_count": total_err,
            "subcheck_timeout_count": total_to,
            "tool_error_rounds": tool_err_rounds,
            "consec_tool_error_count": consec_err,
            "last_tool_error_sig": last_err_sig,
            **hist_update,
        }

        tier = TIER_BUDGETS.get(state.get("tier_name", "M"), TIER_BUDGETS["M"])
        settlement = settle_round(state, improved=state.get("round_improved", False),
                                  gain=state.get("round_gain", 0.0))
        state = {**state, **settlement, **telemetry}

        best_j: float | None = None
        pool_file = state.get("pool_path")
        if pool_file and Path(pool_file).is_file():
            best_j = ElitePool.load(Path(pool_file)).best_active_score_j()

        stop, reason = evaluate_stop_conditions(
            round_idx=state.get("round_idx", 0),
            max_rounds=state["max_rounds"],
            no_improve_streak=state.get("no_improve_streak", 0),
            low_gain_streak=state.get("low_gain_streak", 0),
            prompt_tokens_used=state.get("prompt_tokens_used", 0),
            completion_tokens_used=state.get("completion_tokens_used", 0),
            token_budget_in=state["token_budget_in"],
            token_budget_out=state["token_budget_out"],
            elapsed_seconds=elapsed,
            runtime_budget_s=state["runtime_budget_s"],
            tier=tier,
            init_beam_k=state.get("init_beam_k", 1),
            pending_anti_dup_retry=bool(state.get("pending_anti_dup_retry", False)),
            best_score_j=best_j,
        )
        if is_tool_round and consec_err >= 2:
            stop = True
            reason = f"tool_error_abort({last_err_sig})"
        if state.get("round_kind") == "polish" and not reason.startswith(
                ("input_token", "output_token", "runtime_budget", "tool_error_abort")):
            stop = True
            reason = ("polish_improved" if state["round_improved"] else
                      "polish_no_gain" if state.get("cand_score_j") is not None else "polish_failed")
        soft = reason.startswith(("patience_", "low_marginal_"))
        if soft and state.get("structure_options") and available_plans(
                state["rtl_profile"]["arithmetic"], set(state["proven_plans"]), set(state["strategy_history"])):
            stop, reason = False, ""
        if soft and state.get("local_pending") and not state.get("local_used"):
            stop, reason = False, ""
        if state.get("verify_status") != "FAIL":
            settlement.update(control_streak=0, control_hash="")
        rescued = False
        if stop and cfg.agent_variant == "D" and not cfg.structures_only and not reason.startswith("tool_error_abort"):
            pool = ElitePool.load(Path(state["pool_path"]))
            if can_rescue(state, pool, reason):
                ok, _ = check_pre_call_budget(
                    state["prompt_tokens_used"], state["completion_tokens_used"], state["token_budget_in"],
                    state["token_budget_out"], elapsed, state["runtime_budget_s"], 600, 800, 10, cfg
                )
                if ok:
                    rescued, stop = True, False
        last = (state.get("sliding_history") or [{}])[-1]
        event = dict(kind="attempt", round=state["round_idx"], strategy=state["active_strategy"],
                     parent=state["active_parent_id"], cand_hash=state.get("cand_hash"),
                     repair=state.get("repair_count"), mode=state["round_kind"], local=state["local_mode"],
                     scope=state.get("proof_scope"), round_calls=state.get("round_llm_calls"),
                     cumulative_tokens=[state["prompt_tokens_used"], state["completion_tokens_used"]],
                     stop=reason if stop else "", streak=state["no_improve_streak"],
                     cand_id=state.get("cand_id"), decision=last if last.get("round") == state["round_idx"] else {},
                     score_j=state.get("cand_score_j"), rescue=rescued, elapsed=elapsed,
                     checks={k: [v["status"], v["elapsed_s"]] for k, v in state.get("subcheck_results", {}).items()})
        if state.get("parent_sampling_trace"):
            event["parent_sampling"] = state["parent_sampling_trace"]
        return {
            "events": [*state["events"], event],
            **telemetry,
            **settlement,
            "rescue_used": rescued or state.get("rescue_used", False),
            "should_stop": stop,
            "stop_reason": reason if stop else state.get("stop_reason", ""),
            "elapsed_seconds": elapsed,
        }

    # ==================== NODE 13: FinalVerifier ====================
    def node_final_verifier(state: AgentState) -> dict[str, Any]:
        pool = ElitePool.load(Path(state["pool_path"]))
        profile = _profile_from_dict(state["rtl_profile"])
        verdict = run_final_verification(
            pool=pool,
            gold_path=Path(state["gold_path"]),
            profile=profile,
            work_dir=Path(state["work_dir"]) / "final_verify",
            case_id=state.get("case_id"),
            is_public_manifest_case=bool(state.get("is_public_case", False)),
            config=cfg,
            custom_judge=custom_final_judge,
            parameter_checks=state.get("parameter_checks"),
        )
        return {
            "final_verdict": verdict.to_dict(),
            "elapsed_seconds": _elapsed(state),
        }

    # ==================== NODE 14: ReportGenerator ====================
    def node_report_generator(state: AgentState) -> dict[str, Any]:
        report_path = write_case_report(state, Path(state["work_dir"]), config=cfg)
        return {
            "report_path": str(report_path),
            "elapsed_seconds": _elapsed(state),
        }

    # ==================== GRAPH WIRING & CONDITIONAL ROUTING ====================
    g = StateGraph(AgentState)
    g.add_node("InitAndAnalyze", node_init_and_analyze)
    g.add_node("BaselineSynthAndDiagnose", node_baseline_synth)
    g.add_node("PlanAndBudgetGate", node_plan_and_budget_gate)
    g.add_node("CandidateGenerator", node_candidate_generator)
    g.add_node("L0Lint", node_l0_lint)
    g.add_node("L1Formal", node_l1_formal)
    g.add_node("L2Simulation", node_l2_simulation)
    g.add_node("CounterexampleExtractor", node_counterexample)
    g.add_node("PatchRepair", node_patch_repair)
    g.add_node("CandidateSynthAndDiagnose", node_candidate_synth)
    g.add_node("EvaluateAndUpdatePool", node_eval_update_pool)
    g.add_node("StopController", node_stop_controller)
    g.add_node("FinalVerifier", node_final_verifier)
    g.add_node("ReportGenerator", node_report_generator)

    g.set_entry_point("InitAndAnalyze")

    g.add_conditional_edges(
        "InitAndAnalyze",
        lambda s: "ReportGenerator" if s.get("error_message") else "BaselineSynthAndDiagnose",
    )
    g.add_conditional_edges(
        "BaselineSynthAndDiagnose",
        lambda s: "ReportGenerator" if s.get("error_message") else "PlanAndBudgetGate",
    )
    g.add_conditional_edges(
        "PlanAndBudgetGate",
        lambda s: "CandidateGenerator" if s.get("gate_allowed") else "FinalVerifier",
    )
    g.add_conditional_edges(
        "CandidateGenerator",
        lambda s: (
            "FinalVerifier"
            if s.get("should_stop")
            else ("L0Lint" if s.get("cand_valid") else "StopController")
        ),
    )
    g.add_conditional_edges(
        "L0Lint",
        lambda s: (
            "L1Formal"
            if s.get("verify_status") == VerificationStatus.PROVEN.value
            else (
                "CounterexampleExtractor"
                if s.get("verify_status") == VerificationStatus.FAIL.value
                else "StopController"
            )
        ),
    )
    g.add_conditional_edges(
        "L1Formal",
        lambda s: (
            "CandidateSynthAndDiagnose"
            if s["l2_mode"] == "done"
            else (
                "CounterexampleExtractor"
                if s.get("verify_status") == VerificationStatus.FAIL.value
                else "L2Simulation"
            )
        ),
    )
    g.add_conditional_edges(
        "L2Simulation",
        lambda s: (
            "CandidateSynthAndDiagnose"
            if s.get("verify_status")
            in {
                VerificationStatus.PROVEN.value,
                VerificationStatus.BOUNDED_PASS.value,
                VerificationStatus.SIM_PASS.value,
            }
            else (
                "CounterexampleExtractor"
                if s.get("verify_status") == VerificationStatus.FAIL.value
                else "StopController"
            )
        ),
    )
    g.add_conditional_edges(
        "CounterexampleExtractor",
        lambda s: "StopController" if s.get("repair_action") == "abandon" else "PatchRepair",
    )
    g.add_conditional_edges(
        "PatchRepair",
        lambda s: "L0Lint" if s.get("cand_valid") else "StopController",
    )
    g.add_edge("CandidateSynthAndDiagnose", "EvaluateAndUpdatePool")
    g.add_edge("EvaluateAndUpdatePool", "StopController")
    g.add_conditional_edges(
        "StopController",
        lambda s: "FinalVerifier" if s.get("should_stop") else "PlanAndBudgetGate",
    )
    g.add_edge("FinalVerifier", "ReportGenerator")
    g.add_edge("ReportGenerator", END)

    return g.compile()


def run_optimization_case(
    gold_path: Path,
    work_dir: Path,
    case_id: str | None = None,
    top: str | None = None,
    is_public_case: bool = False,
    max_rounds: int | None = None,
    init_beam_k: int | None = None,
    token_budget_in: int | None = None,
    token_budget_out: int | None = None,
    runtime_budget_s: float | None = None,
    llm_client: BaseLLMClient | None = None,
    config: AppConfig | None = None,
    custom_final_judge: Callable[[EliteCandidate, Path], tuple[bool, str, str, dict[str, Any]]] | None = None,
) -> AgentState:
    """High-level entry point to optimize a single RTL file end-to-end."""
    app = build_rtl_agent_graph(
        llm_client=llm_client, config=config, custom_final_judge=custom_final_judge
    )
    init_state: AgentState = {
        "run_id": work_dir.name,
        "case_id": case_id or gold_path.stem,
        "is_public_case": is_public_case,
        "gold_path": str(gold_path.resolve()),
        "top_override": top,
        "work_dir": str(work_dir.resolve()),
        "start_monotonic": time.monotonic(),
    }
    if max_rounds is not None:
        init_state["max_rounds"] = max_rounds
    if init_beam_k is not None:
        init_state["init_beam_k"] = init_beam_k
    if token_budget_in is not None:
        init_state["token_budget_in"] = token_budget_in
    if token_budget_out is not None:
        init_state["token_budget_out"] = token_budget_out
    if runtime_budget_s is not None:
        init_state["runtime_budget_s"] = runtime_budget_s

    return app.invoke(init_state, config={"recursion_limit": 160})
