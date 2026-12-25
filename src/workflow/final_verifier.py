"""Independent FinalVerifier with ranked quarantine & iterative rollback to Gold."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path
from typing import Any, Callable

from src.utils.cache import ResultCache
from src.utils.config import AppConfig, REPO_ROOT, load_config
from src.utils.rtl_analyzer import analyze_rtl
from src.utils.schemas import (
    EliteCandidate,
    FinalVerdict,
    RTLProfile,
    VerificationStatus,
)
from src.verifier.l0_lint import parameter_proposals, probe_parameter_set, run_l0_lint
from src.verifier.l1_formal import (
    EQY_PARTITION_COLLISION_MARKERS,
    run_comb_xprop_check,
    run_eqy_check,
    run_l1_formal,
)
from src.verifier.l2_sim import run_l2_simulation
from src.verifier.pipeline import aggregate_verification_status
from src.verifier.sync_reset_guard import run_sync_reset_xz_guard
from src.workflow.elite_pool import ElitePool


def _verify_public_via_unified_eval(
    case_id: str,
    cand_rtl: Path,
    work_dir: Path,
    config: AppConfig,
    gold_path: Path | None = None,
    profile: RTLProfile | None = None,
) -> tuple[bool, str, str, dict[str, Any]]:
    """Run independent unified_eval.py --formal --eqy --tb-mode both --strict-exit on a public case."""
    work_dir.mkdir(parents=True, exist_ok=True)
    cand_stage = work_dir / "stage"
    cand_stage.mkdir(parents=True, exist_ok=True)
    staged_file = cand_stage / f"{case_id}.v"
    staged_file.write_text(cand_rtl.read_text(encoding="utf-8-sig"), encoding="utf-8", newline="\n")

    eval_out = work_dir / "unified_eval_out"
    cmd = [
        sys.executable,
        str((REPO_ROOT / "scripts" / "unified_eval.py").resolve()),
        "--candidates-dir",
        str(cand_stage.resolve()),
        "--cases",
        case_id,
        "--label",
        f"final_{case_id}",
        "--tb-mode",
        "both",
        "--formal",
        "--eqy",
        "--strict-exit",
        "--techlib",
        str(config.techlib.resolve()),
        "--timeout",
        str(config.final_verify_timeout_s),
        "--out",
        str(eval_out.resolve()),
    ]
    try:
        subprocess.run(
            cmd,
            cwd=REPO_ROOT,
            capture_output=True,
            text=True,
            errors="replace",
            timeout=config.final_verify_timeout_s * 3,
        )
    except subprocess.TimeoutExpired:
        return False, VerificationStatus.TIMEOUT.value, "unified_eval_timeout", {"error": "timeout"}
    except OSError as exc:
        return False, VerificationStatus.ERROR.value, "unified_eval_oserror", {"error": str(exc)}

    # NEVER rely solely on process exit code — always inspect structured summary.json!
    summary_file = eval_out / "summary.json"
    if not summary_file.is_file():
        return False, VerificationStatus.ERROR.value, "missing_summary", {"error": "summary.json not produced"}

    try:
        summary = json.loads(summary_file.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        return False, VerificationStatus.ERROR.value, "corrupt_summary", {"error": str(exc)}

    overall = summary.get("overall_verdict", "ERROR")
    cases = summary.get("cases", [])
    case_row = cases[0] if cases else {}
    audit_flags = case_row.get("static_audit", {}).get("flags", [])
    disqualified = bool(case_row.get("static_audit", {}).get("disqualified", False))
    case_verdict = case_row.get("case_verdict", "ERROR")

    passed = (overall == "PASS") and (case_verdict == "PASS") and (not disqualified)
    if passed:
        formal_sub = case_row.get("formal", {}).get("detail", "")
        sim_sub = case_row.get("sim", {}).get("detail", "")
        return True, VerificationStatus.PROVEN.value, f"unified_eval({formal_sub}; {sim_sub})", case_row

    if not disqualified and case_row.get("sim", {}).get("status") == "PASS":
        formal_subchecks = case_row.get("formal", {}).get("subchecks", {})
        eqy_info = formal_subchecks.get("eqy") or {}
        eqy_detail = str(eqy_info.get("detail", ""))
        other_formal = {k: v for k, v in formal_subchecks.items() if k != "eqy"}
        if (
            eqy_info.get("status") == "ERROR"
            and any(marker in eqy_detail for marker in EQY_PARTITION_COLLISION_MARKERS)
            and other_formal
            and all(v.get("status") == "PASS" for v in other_formal.values())
        ):
            g_path = gold_path or (Path(case_row["gold_rtl"]) if case_row.get("gold_rtl") else None)
            prof = profile
            if prof is None and g_path is not None and g_path.is_file():
                prof = analyze_rtl(g_path, config=config)[0]
            if g_path is not None and prof is not None:
                eqy_fb = run_eqy_check(
                    g_path,
                    cand_rtl,
                    prof,
                    work_dir / "eqy_flattened_fallback",
                    timeout=config.final_verify_timeout_s,
                    config=config,
                    flatten=True,
                )
                case_row.setdefault("subchecks", {})["eqy_flattened_fallback"] = eqy_fb.to_dict()
                if eqy_fb.status == VerificationStatus.PROVEN.value:
                    formal_sub = str(case_row.get("formal", {}).get("detail", "")).replace(
                        "eqy:ERROR", "eqy:PASS(flattened)"
                    )
                    sim_sub = case_row.get("sim", {}).get("detail", "")
                    return True, VerificationStatus.PROVEN.value, f"unified_eval({formal_sub}; {sim_sub})", case_row
                if eqy_fb.status == VerificationStatus.FAIL.value:
                    return (
                        False,
                        VerificationStatus.FAIL.value,
                        "unified_eval_failed(verdict=FAIL,eqy_flattened=FAIL)",
                        case_row,
                    )

    st = VerificationStatus.FAIL.value if (case_verdict in {"FAIL", "DISQUALIFIED"} or disqualified) else case_verdict
    return False, st, f"unified_eval_failed(verdict={case_verdict},flags={audit_flags})", case_row


def _verify_unknown_circuit_strict(
    gold_path: Path,
    cand_path: Path,
    profile: RTLProfile,
    work_dir: Path,
    config: AppConfig,
) -> tuple[bool, str, str, dict[str, Any]]:
    """Strict FinalVerifier for unknown/hidden circuits: 2x L1 + 3-seed L2 + alt-param check."""
    work_dir.mkdir(parents=True, exist_ok=True)
    subchecks = {}

    # 1. L0 strict re-check
    l0_res, _ = run_l0_lint(gold_path, cand_path, profile, work_dir / "l0", config=config)
    subchecks["l0_lint"] = l0_res
    if l0_res.status != VerificationStatus.PROVEN.value:
        return False, l0_res.status, l0_res.proof_scope, {"l0": l0_res.to_dict()}

    # 2. Tightened L1 formal (2x timeout)
    l1_res = run_l1_formal(
        gold_path, cand_path, profile, work_dir / "l1", config=config, timeout_scale=2.0
    )
    subchecks.update(l1_res)

    # Optional EQY cross-check for combinational designs
    if not profile.is_sequential and not profile.has_4state_literals:
        eqy_r = run_eqy_check(gold_path, cand_path, profile, work_dir / "eqy", timeout=30, config=config)
        if eqy_r.status in {VerificationStatus.PROVEN.value, VerificationStatus.FAIL.value}:
            subchecks["l1_eqy"] = eqy_r

    # 3. Multi-seed enhanced L2 simulation (3 independent seeds, 2x cycles)
    seeds = (0xDEADBEEF, 0x13579BDF, 0xCAFEBABE)
    for idx, sd in enumerate(seeds):
        r_sim = run_l2_simulation(
            gold_path,
            cand_path,
            profile,
            work_dir / f"l2_seed{idx}",
            tb_path=None,
            seed=sd,
            random_cycles=600,
            config=config,
        )
        r_sim.extra["required"] = True
        subchecks[f"l2_sim_s{idx}"] = r_sim
        if r_sim.status == VerificationStatus.FAIL.value:
            break

    status, scope, detail = aggregate_verification_status(subchecks)
    acceptable = status in {
        VerificationStatus.PROVEN.value,
        VerificationStatus.BOUNDED_PASS.value,
        VerificationStatus.SIM_PASS.value,
    }
    return (
        acceptable,
        status,
        scope,
        {"detail": detail, "subchecks": {k: v.to_dict() for k, v in subchecks.items()}},
    )


def prepare_parameter_checks(
    gold: Path,
    profile: RTLProfile,
    work: Path,
    cfg: AppConfig,
    cache: ResultCache | None = None,
) -> list[dict]:
    """One self-check per Gold/proposal per case, shared by all delivery attempts."""
    if not profile.params:
        return []
    cache_keys = [profile.rtl_hash, profile.top, cfg.agent_variant, "v22_p1"]
    if cache is not None and cfg.use_cache:
        cached = cache.get("param_checks", cache_keys)
        if cached is not None and isinstance(cached.get("rows"), list):
            rows = cached["rows"]
            work.mkdir(parents=True, exist_ok=True)
            (work / "coverage.json").write_text(json.dumps(rows, indent=2) + "\n", encoding="utf-8", newline="\n")
            return rows
    rows = []
    selected = 0
    for i, params in enumerate(parameter_proposals(profile)):
        row = probe_parameter_set(gold, profile.top, params, work / f"probe_{i}", cfg)
        rows.append(row)
        if row["status"] != "elaborated":
            continue
        if selected >= 2:
            row.update(status="unverified", reason="self-check limit")
            continue
        checks = run_l1_formal(gold, gold, profile, work / f"self_{i}", params, cfg, timeout_scale=0.8)
        status, scope, detail = aggregate_verification_status(checks)
        row.update(self_status=status, scope=scope, reason=detail)
        if status in {"PROVEN", "BOUNDED_PASS"}:
            row["status"] = "valid"
            selected += 1
        else:
            row["status"] = "unverified"
    work.mkdir(parents=True, exist_ok=True)
    (work / "coverage.json").write_text(json.dumps(rows, indent=2) + "\n", encoding="utf-8", newline="\n")
    if cache is not None and cfg.use_cache:
        cache.set("param_checks", cache_keys, {"rows": rows})
    return rows


def check_candidate_parameters(gold: Path, cand: Path, profile: RTLProfile, work: Path,
                               cfg: AppConfig, rows: list[dict]) -> list[dict]:
    results = []
    for i, row in enumerate(rows):
        if row["status"] != "valid":
            continue
        params = row["params"]
        probe = probe_parameter_set(cand, profile.top, params, work / f"candidate_probe_{i}", cfg)
        if probe["status"] != "elaborated" or probe["ports"] != row["ports"]:
            status = "ERROR" if probe["status"] == "unverified" else "FAIL"
            scope, detail = "parameter_interface", probe.get("reason", "port signature mismatch")
        else:
            checks = run_l1_formal(gold, cand, profile, work / f"alt_{i}", params, cfg)
            status, scope, detail = aggregate_verification_status(checks)
            if status in {"PROVEN", "BOUNDED_PASS"}:
                guard = run_sync_reset_xz_guard(
                    gold, cand, profile, work / f"alt_{i}" / "sync_reset_xz", cfg, params
                )
                if guard and guard.status != "SIM_PASS":
                    status, scope, detail = guard.status, guard.proof_scope, guard.detail
        results.append(dict(params=params, status=status, scope=scope, detail=detail))
        if status == "FAIL":
            break
    return results


def run_final_verification(
    pool: ElitePool,
    gold_path: Path,
    profile: RTLProfile,
    work_dir: Path,
    case_id: str | None = None,
    is_public_manifest_case: bool = False,
    config: AppConfig | None = None,
    custom_judge: Callable[[EliteCandidate, Path], tuple[bool, str, str, dict[str, Any]]] | None = None,
    parameter_checks: list[dict] | None = None,
) -> FinalVerdict:
    """Iterate ranked ElitePool candidates through independent FinalVerifier; quarantine failures & rollback to Gold."""
    cfg = config or load_config()
    work_dir.mkdir(parents=True, exist_ok=True)
    attempts: list[dict[str, Any]] = []

    while True:
        queue = pool.ranked_delivery_queue()
        if not queue:
            gold = pool.candidates[pool.gold_id]
            return FinalVerdict(
                delivered_cand_id=gold.cand_id,
                delivered_rtl_path=gold.rtl_path,
                delivered_is_gold=True,
                overall_status="FALLBACK_GOLD" if attempts else "PASS",
                verify_status=VerificationStatus.PROVEN.value,
                proof_scope="gold_baseline",
                trust_tier=1,
                area_um2=gold.area_um2,
                delay_ps=gold.delay_ps,
                depth_ltp=gold.depth_ltp,
                score_j=gold.score_j,
                attempts=attempts,
                detail="Delivered immutable Gold baseline (no surviving superior candidate)",
            )

        cand = queue[0]
        cand_work = work_dir / f"attempt_{len(attempts) + 1}_{cand.cand_id}"
        if custom_judge is not None:
            ok, v_status, scope, info = custom_judge(cand, cand_work)
        elif is_public_manifest_case and case_id:
            ok, v_status, scope, info = _verify_public_via_unified_eval(
                case_id, Path(cand.rtl_path), cand_work, cfg, gold_path=gold_path, profile=profile
            )
        else:
            ok, v_status, scope, info = _verify_unknown_circuit_strict(
                gold_path, Path(cand.rtl_path), profile, cand_work, cfg
            )

        if ok and custom_judge is None:
            guard = run_sync_reset_xz_guard(
                gold_path, Path(cand.rtl_path), profile, cand_work / "sync_reset_xz", cfg
            )
            if guard:
                info.setdefault("subchecks", {})[guard.name] = guard.to_dict()
                if guard.status != "SIM_PASS":
                    ok, v_status, scope = False, guard.status, guard.proof_scope

        if ok and custom_judge is None and not profile.is_sequential and profile.has_4state_literals:
            xprop_res = run_comb_xprop_check(
                gold_path,
                Path(cand.rtl_path),
                profile,
                cand_work / "comb_xprop",
                timeout=max(4, min(10, cfg.l1_formal_timeout_s // 2)),
                yosys_bin=cfg.yosys_bin,
            )
            info.setdefault("subchecks", {})[xprop_res.name] = xprop_res.to_dict()
            if xprop_res.status == VerificationStatus.FAIL.value:
                ok, v_status, scope = False, VerificationStatus.FAIL.value, xprop_res.proof_scope

        alt_results = []
        if ok and profile.params and custom_judge is None:
            if parameter_checks is None:
                parameter_checks = prepare_parameter_checks(gold_path, profile, work_dir / "parameters", cfg)
            alt_results = check_candidate_parameters(
                gold_path, Path(cand.rtl_path), profile, cand_work, cfg, parameter_checks
            )
            bad = next((r for r in alt_results if r["status"] == "FAIL"), None)
            bad = bad or next((r for r in alt_results if r["status"] not in {"PROVEN", "BOUNDED_PASS"}), None)
            if bad:
                ok, v_status = False, bad["status"]
                scope = f"non_default_param_{v_status.lower()}({bad['params']})"
            elif alt_results:
                scope += " + alt[" + ",".join(r["status"] for r in alt_results) + "]"
                if v_status == "PROVEN" and any(r["status"] == "BOUNDED_PASS" for r in alt_results):
                    v_status = "BOUNDED_PASS"
            else:
                ok, v_status = False, VerificationStatus.INCONCLUSIVE.value
                scope += " + alt[NO_COVERAGE]"

        attempts.append(
            {
                "cand_id": cand.cand_id,
                "score_j": round(cand.score_j, 4),
                "passed": ok,
                "parameter_results": alt_results,
                "checks": {k: {"status": sc["status"], "scope": sc.get("proof_scope", ""),
                               "seconds": sc.get("elapsed_s")}
                           for k, sc in info.get("subchecks", {}).items()},
                "verify_status": v_status,
                "proof_scope": scope,
            }
        )

        if ok:
            final_tier = 1 if v_status == VerificationStatus.PROVEN.value else (
                2 if v_status == VerificationStatus.BOUNDED_PASS.value else 3
            )
            return FinalVerdict(
                delivered_cand_id=cand.cand_id,
                delivered_rtl_path=cand.rtl_path,
                delivered_is_gold=False,
                overall_status="PASS",
                verify_status=v_status,
                proof_scope=scope,
                trust_tier=final_tier,
                area_um2=cand.area_um2,
                delay_ps=cand.delay_ps,
                depth_ltp=cand.depth_ltp,
                score_j=cand.score_j,
                attempts=attempts,
                detail=f"Candidate {cand.cand_id} passed independent FinalVerifier ({v_status})",
            )

        # Failed FinalVerifier -> quarantine & loop to next best candidate!
        pool.quarantine(cand.cand_id, f"FinalVerifier failed: {v_status} ({scope})")
