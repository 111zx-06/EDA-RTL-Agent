"""Irreversible 7-state conflict resolution lattice and unified L0->L1->L2 verification pipeline."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from src.utils.config import AppConfig, load_config
from src.utils.schemas import (
    FailureClass,
    RTLProfile,
    SubcheckResult,
    VerificationResult,
    VerificationStatus,
)
from src.verifier.counterexample import extract_counterexample
from src.verifier.l0_lint import run_l0_lint
from src.verifier.l1_formal import run_l1_formal
from src.verifier.l2_sim import run_l2_simulation


def aggregate_verification_status(
    subchecks: dict[str, SubcheckResult],
) -> tuple[str, str, str]:
    """Irreversible severity lattice:

    FAIL > ERROR > INCONCLUSIVE > TIMEOUT (unless L2 SIM_PASS fallback succeeded)
    > {PROVEN, BOUNDED_PASS, SIM_PASS}.

    CRITICAL INVARIANT: Any FAIL in ANY subcheck is NEVER overridden by PASS/TIMEOUT/ERROR.
    """
    if not subchecks:
        return VerificationStatus.INCONCLUSIVE.value, "empty", "No verification subchecks executed"

    # Ignore l0_lint when deciding between PROVEN / BOUNDED_PASS / SIM_PASS
    # (l0_lint only blocks on FAIL/ERROR/TIMEOUT, it never grants mathematical PROVEN on its own!)
    all_vals = list(subchecks.values())
    equiv_vals = [sc for name, sc in subchecks.items() if name != "l0_lint"]

    # 1. Absolute veto: ANY FAIL -> FAIL
    fails = [sc for sc in all_vals if sc.status == VerificationStatus.FAIL.value]
    if fails:
        names = ", ".join(sc.name for sc in fails)
        return VerificationStatus.FAIL.value, fails[0].proof_scope, f"Counterexample/violation in: {names}"

    # 2. ERROR takes precedence over passing or timeout
    errors = [sc for sc in all_vals if sc.status == VerificationStatus.ERROR.value]
    if errors:
        # Allow L2 SIM_PASS fallback if ONLY an L1 formal engine errored and L2 explicitly passed
        non_l1_errors = [sc for sc in errors if not sc.name.startswith("l1")]
        l2 = subchecks.get("l2_sim")
        if non_l1_errors or not (l2 and l2.status == VerificationStatus.SIM_PASS.value):
            names = ", ".join(sc.name for sc in errors)
            return VerificationStatus.ERROR.value, errors[0].proof_scope, f"Tool/env error in: {names}"

    # 3. INCONCLUSIVE (e.g. anti-fake-PASS liveness failure)
    inconc = [sc for sc in all_vals if sc.status == VerificationStatus.INCONCLUSIVE.value]
    if inconc:
        names = ", ".join(sc.name for sc in inconc)
        return VerificationStatus.INCONCLUSIVE.value, inconc[0].proof_scope, f"Inconclusive: {names} ({inconc[0].detail})"

    # 4. Evaluate equivalence subchecks (excluding l0_lint)
    if not equiv_vals:
        return VerificationStatus.INCONCLUSIVE.value, "l0_only", "Only L0 executed"

    has_proven = any(sc.status == VerificationStatus.PROVEN.value for sc in equiv_vals)
    has_bounded = any(sc.status == VerificationStatus.BOUNDED_PASS.value for sc in equiv_vals)
    has_sim_pass = any(sc.status == VerificationStatus.SIM_PASS.value for sc in equiv_vals)
    has_timeout = any(sc.status == VerificationStatus.TIMEOUT.value for sc in equiv_vals)

    # A post-reset proof cannot stand in for the independent asynchronous guard.
    guard = subchecks.get("l1a_clk2ff_bmc")
    if guard and guard.status not in {"PROVEN", "BOUNDED_PASS"}:
        if has_sim_pass:
            return VerificationStatus.SIM_PASS.value, "sim_async_guard_unresolved", guard.detail
        return guard.status, guard.proof_scope, guard.detail
    if guard and not has_proven and not any(
        sc.name != guard.name and sc.status == "BOUNDED_PASS" for sc in equiv_vals
    ):
        if has_sim_pass:
            return VerificationStatus.SIM_PASS.value, "sim_only_async_guard_passed", "No datapath proof"
        status = VerificationStatus.TIMEOUT.value if has_timeout else VerificationStatus.INCONCLUSIVE.value
        return status, guard.proof_scope, "Only the asynchronous reset guard passed"

    # Full PROVEN requires at least one PROVEN subcheck and no unresolved bounded-only requirement
    if has_proven and not has_bounded:
        p_scopes = [sc.proof_scope for sc in equiv_vals if sc.status == VerificationStatus.PROVEN.value and sc.proof_scope]
        return VerificationStatus.PROVEN.value, "+".join(p_scopes) or "proven", "Formal equivalence proven"

    if has_bounded:
        b_scopes = [sc.proof_scope for sc in equiv_vals if sc.status in {VerificationStatus.BOUNDED_PASS.value, VerificationStatus.SIM_PASS.value} and sc.proof_scope]
        # Note: even if L1a bounded + L1b proven both ran, if the primary formal check was bounded-only (e.g. 4-state seq),
        # keep BOUNDED_PASS unless a full PROVEN covers the entire design.
        if has_proven:
            p_scopes = [sc.proof_scope for sc in equiv_vals if sc.status == VerificationStatus.PROVEN.value and sc.proof_scope]
            return VerificationStatus.PROVEN.value, "+".join(p_scopes + b_scopes), "Formal equivalence proven (+ bounded check)"
        return VerificationStatus.BOUNDED_PASS.value, "+".join(b_scopes) or "bounded", "Bounded formal check passed"

    if has_sim_pass:
        s_scopes = [sc.proof_scope for sc in equiv_vals if sc.status == VerificationStatus.SIM_PASS.value and sc.proof_scope]
        note = " (L1 formal timed out/errored)" if (has_timeout or errors) else ""
        return VerificationStatus.SIM_PASS.value, "+".join(s_scopes) or "sim_4state", f"Enhanced 4-state simulation passed{note}"

    if has_timeout:
        return VerificationStatus.TIMEOUT.value, "timeout", "Verification timed out without proof or simulation pass"

    return VerificationStatus.INCONCLUSIVE.value, "unknown", "Unresolved verification state"


def verify_candidate(
    gold_path: Path,
    cand_path: Path,
    profile: RTLProfile,
    work_dir: Path,
    tb_path: Path | None = None,
    params: dict[str, Any] | None = None,
    seed: int = 0xDEADBEEF,
    random_cycles: int = 350,
    timeout_scale: float = 1.0,
    force_l2: bool = False,
    config: AppConfig | None = None,
) -> VerificationResult:
    """Execute full L0 -> L1 -> (L2) verification pyramid with 7-state lattice adjudication."""
    cfg = config or load_config()
    work_dir.mkdir(parents=True, exist_ok=True)
    subchecks: dict[str, SubcheckResult] = {}

    # --- L0 ---
    l0_res, l0_fclass = run_l0_lint(gold_path, cand_path, profile, work_dir / "l0", config=cfg)
    subchecks[l0_res.name] = l0_res
    if l0_res.status != VerificationStatus.PROVEN.value:
        st, scope, detail = aggregate_verification_status(subchecks)
        fcls, cex = extract_counterexample(subchecks, profile, l0_failure_class=l0_fclass)
        return VerificationResult(
            status=st,
            proof_scope=scope,
            failure_class=fcls,
            subchecks={k: v.to_dict() for k, v in subchecks.items()},
            counterexample=cex,
            detail=detail,
        )

    # --- L1 Formal ---
    l1_results = run_l1_formal(
        gold_path,
        cand_path,
        profile,
        work_dir / "l1",
        params=params,
        config=cfg,
        timeout_scale=timeout_scale,
    )
    subchecks.update(l1_results)
    st_after_l1, _, _ = aggregate_verification_status(subchecks)

    # Short-circuit immediately on definitive FAIL from L1!
    if st_after_l1 == VerificationStatus.FAIL.value:
        st, scope, detail = aggregate_verification_status(subchecks)
        fcls, cex = extract_counterexample(subchecks, profile)
        return VerificationResult(
            status=st,
            proof_scope=scope,
            failure_class=fcls,
            subchecks={k: v.to_dict() for k, v in subchecks.items()},
            counterexample=cex,
            detail=detail,
        )

    # --- L2 Simulation (mandatory for BOUNDED_PASS / TIMEOUT / ERROR / INCONCLUSIVE, or when force_l2=True) ---
    need_l2 = force_l2 or (st_after_l1 != VerificationStatus.PROVEN.value)
    if need_l2:
        l2_res = run_l2_simulation(
            gold_path,
            cand_path,
            profile,
            work_dir / "l2",
            tb_path=tb_path,
            params=params,
            seed=seed,
            random_cycles=random_cycles,
            config=cfg,
        )
        subchecks[l2_res.name] = l2_res

    st, scope, detail = aggregate_verification_status(subchecks)
    fcls, cex = (
        extract_counterexample(subchecks, profile)
        if st not in {VerificationStatus.PROVEN.value, VerificationStatus.BOUNDED_PASS.value, VerificationStatus.SIM_PASS.value}
        else (FailureClass.NONE.value, None)
    )
    return VerificationResult(
        status=st,
        proof_scope=scope,
        failure_class=fcls,
        subchecks={k: v.to_dict() for k, v in subchecks.items()},
        counterexample=cex,
        detail=detail,
    )
