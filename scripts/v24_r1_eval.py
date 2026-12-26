"""Single-arm evaluation runner & independent 4-state audit for v2.4-R1.

Runs all 16 benchmarks (8 public + 4 hidden_sim + 4 blind) x 1 repeat on the
workspace code with ENABLE_PARENT_SAMPLING=0, deepseek-flash, reasoning_effort=none,
use_cache=False, agent_variant=D, init_beam_k=2.

Usage:
    python -B -m scripts.v24_r1_eval --mode mock --out output/v24_r1_mock --jobs 4
    python -B -m scripts.v24_r1_eval --mode live --out output/v24_r1_live --jobs 4 --max-cost-cny 3.5
    python -B -m scripts.v24_r1_eval --audit-only --out output/v24_r1_live --audit-out output/v24_r1_review/audit.json
"""

from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
import json
import os
from pathlib import Path
import signal
import subprocess
import sys
import tempfile
import threading
import time
from typing import Any

from scripts.v22_matrix import ROOT, inventory, record, write
from scripts.v23_ledger import Ledger, instrument

BLIND = ROOT / "tests/fixtures/hidden_blind_v23"
ENV = {
    "DEEPSEEK_MODEL": "deepseek-flash",
    "DEEPSEEK_EXPLORE_MODEL": "deepseek-flash",
    "DEEPSEEK_REVIEWER_MODEL": "deepseek-flash",
    "DEEPSEEK_REASONING_EFFORT": "none",
    "DEEPSEEK_EXPLORE_REASONING_EFFORT": "none",
    "DEEPSEEK_MAX_TOKENS": "16384",
    "INIT_BEAM_K": "2",
    "ENABLE_PARENT_SAMPLING": "0",
}


def build_tasks() -> list[dict[str, Any]]:
    inv = inventory()
    blind = sorted(p.stem for p in BLIND.glob("*.v"))
    if len(inv) != 12 or len(blind) != 4:
        raise ValueError(f"Unexpected benchmark inventory: inv={len(inv)}, blind={len(blind)}")
    all_cases = [(inv[cid][0], cid) for cid in inv] + [("blind", cid) for cid in blind]
    return [dict(suite=suite, case=cid, repeat=1, variant="V24R1") for suite, cid in all_cases]


def directory(out: Path, t: dict[str, Any]) -> Path:
    return out / t["suite"] / str(t["repeat"]) / t["variant"] / t["case"]


def _resolve_case(suite: str, cid: str) -> tuple[Path, str | None]:
    if suite == "blind":
        return BLIND / f"{cid}.v", None
    _, path, top = inventory()[cid]
    return path, top


def worker(args: argparse.Namespace) -> int:
    task = json.loads(args.worker)
    sys.path.insert(0, str(ROOT))
    os.environ.update(ENV)
    os.environ.pop("VERILATOR_BIN", None)

    from src.optimizer.llm_client import DeepSeekClient, LLMResponse, MockLLMClient
    from src.utils.config import REPO_ROOT, load_config
    from src.workflow.graph import run_optimization_case

    if REPO_ROOT.resolve() != ROOT.resolve():
        raise RuntimeError(f"Unexpected REPO_ROOT: {REPO_ROOT}")

    cfg = load_config(ROOT / ".env")
    cfg.use_cache = False
    cfg.agent_variant = "D"
    cfg.model_plans = False
    cfg.max_cost_cny = float(args.max_cost_cny)
    cfg.init_beam_k = 2
    cfg.enable_parent_sampling = False
    cfg.deepseek_model = "deepseek-flash"
    cfg.deepseek_explore_model = "deepseek-flash"
    cfg.deepseek_reviewer_model = "deepseek-flash"
    cfg.deepseek_reasoning_effort = "none"
    cfg.deepseek_explore_reasoning_effort = "none"
    cfg.deepseek_max_tokens = 16384
    cfg.techlib = ROOT / "pdk/NangateOpenCellLibrary_typical.lib"
    os.environ["TECHLIB"] = str(cfg.techlib)

    path, top = _resolve_case(task["suite"], task["case"])
    ledger = Ledger(args.out, float(args.max_cost_cny))
    if args.mode == "live":
        client = DeepSeekClient(cfg)
        instrument(client, ledger, task)
    else:
        _ = ledger.balance()
        client = MockLLMClient([LLMResponse(path.read_text(encoding="utf-8-sig"), 0, 0, 0, "mock")])

    wd = directory(args.out, task)
    wd.mkdir(parents=True, exist_ok=True)
    write(
        wd / "worker.json",
        dict(
            source=str(ROOT),
            variant=task["variant"],
            enable_parent_sampling=False,
            model=cfg.deepseek_model,
            effort=cfg.deepseek_reasoning_effort,
            max_tokens=cfg.deepseek_max_tokens,
            init_beam_k=cfg.init_beam_k,
            use_cache=cfg.use_cache,
            agent_variant=cfg.agent_variant,
        ),
    )
    r = run_optimization_case(
        path,
        wd,
        task["case"],
        top,
        task["suite"] == "public",
        init_beam_k=2,
        config=cfg,
        llm_client=client,
        max_rounds=1 if args.mode == "mock" else None,
    )
    return int(bool(r.get("error_message")))


def _detect_429_or_timeout(wd: Path, summary: dict[str, Any] | None, rc: int) -> tuple[bool, bool]:
    hit_429 = False
    hit_timeout = rc in (137, -9)
    stderr_path = wd / "worker_stderr.log"
    if stderr_path.is_file():
        txt = stderr_path.read_text(encoding="utf-8", errors="replace").lower()
        if "429" in txt or "ratelimit" in txt or "rate limit" in txt:
            hit_429 = True
    if summary:
        sr = str(summary.get("stop_reason", "")).lower()
        if "429" in sr or "ratelimit" in sr or "rate limit" in sr:
            hit_429 = True
        if "timeout" in sr:
            hit_timeout = True
        for ev in summary.get("events") or []:
            checks = ev.get("checks") or {}
            for val in checks.values():
                st = val[0] if isinstance(val, list) and val else (val.get("status") if isinstance(val, dict) else "")
                if st == "TIMEOUT":
                    hit_timeout = True
    return hit_429, hit_timeout


def _extract_case_stats(wd: Path, summary: dict[str, Any]) -> dict[str, Any]:
    bm = summary.get("baseline_metrics") or {}
    fv = summary.get("final_verdict") or {}
    tok = summary.get("tokens") or {}
    ba = float(bm.get("area_um2") or 0.0)
    bd = float(bm.get("delay_ps") or 0.0)
    fa = float(fv.get("area_um2") or ba)
    fd = float(fv.get("delay_ps") or bd)
    return dict(
        area_um2=fa,
        delay_ps=fd,
        base_area_um2=ba,
        base_delay_ps=bd,
        area_pct=round((1.0 - fa / ba) * 100.0, 2) if ba > 0 else 0.0,
        delay_pct=round((1.0 - fd / bd) * 100.0, 2) if bd > 0 else 0.0,
        score_j=fv.get("score_j"),
        delivered_is_gold=bool(fv.get("delivered_is_gold", True)),
        delivered_cand_id=fv.get("delivered_cand_id"),
        verify_status=fv.get("verify_status"),
        proof_scope=fv.get("proof_scope"),
        stop_reason=summary.get("stop_reason"),
        rounds_executed=summary.get("rounds_executed"),
        llm_calls_used=summary.get("llm_calls_used"),
        prompt_tokens=tok.get("prompt_tokens", 0),
        completion_tokens=tok.get("completion_tokens", 0),
        total_tokens=tok.get("total_tokens", 0),
        est_cost_cny=tok.get("est_cost_cny", 0.0),
        elapsed_seconds=summary.get("elapsed_seconds", 0.0),
        proven_plans=summary.get("proven_plans") or [],
        arithmetic_kind=(summary.get("arithmetic") or {}).get("kind"),
        summary_path=str(wd / "summary.json"),
    )


def _summarize_suite(items: list[dict[str, Any]]) -> dict[str, Any]:
    if not items:
        return {}
    n = len(items)
    js = [float(x["score_j"]) for x in items if x.get("score_j") is not None]
    improved = sum(1 for x in items if x.get("score_j") is not None and float(x["score_j"]) < 0.8 - 1e-6)
    return dict(
        n=n,
        improved=improved,
        mean_j=round(sum(js) / len(js), 5) if js else None,
        total_tokens=sum(int(x.get("total_tokens") or 0) for x in items),
        total_calls=sum(int(x.get("llm_calls_used") or 0) for x in items),
        total_seconds=round(sum(float(x.get("elapsed_seconds") or 0.0) for x in items), 2),
        mean_area_pct=round(sum(float(x.get("area_pct") or 0.0) for x in items) / n, 2),
        mean_delay_pct=round(sum(float(x.get("delay_pct") or 0.0) for x in items) / n, 2),
    )


def _load_baseline_arm(path: Path, suite_variant: str, repeats: tuple[int, ...] = (1,)) -> dict[tuple[str, str], list[dict[str, Any]]]:
    data: dict[tuple[str, str], list[dict[str, Any]]] = {}
    res_file = path / "results.json"
    if not res_file.is_file():
        return data
    payload = json.loads(res_file.read_text(encoding="utf-8"))
    for row in payload.get("rows") or []:
        if row.get("variant") != suite_variant or row.get("repeat") not in repeats:
            continue
        wd = path / row["suite"] / str(row["repeat"]) / row["variant"] / row["case"]
        sf = wd / "summary.json"
        if not sf.is_file():
            continue
        summary = json.loads(sf.read_text(encoding="utf-8"))
        key = (row["suite"], row["case"])
        data.setdefault(key, []).append(_extract_case_stats(wd, summary))
    return data


def audit_run(run_dir: Path, audit_out: Path) -> dict[str, Any]:
    """Run independent control_xz / comb_xprop verification on all non-Gold deliveries."""
    sys.path.insert(0, str(ROOT))
    os.environ.update(ENV)
    os.environ.pop("VERILATOR_BIN", None)

    from src.utils.config import load_config
    from src.utils.rtl_analyzer import analyze_rtl
    from src.verifier.l1_formal import run_comb_xprop_check
    from src.verifier.sync_reset_guard import run_sync_reset_xz_guard

    cfg = load_config(ROOT / ".env")
    cfg.techlib = ROOT / "pdk/NangateOpenCellLibrary_typical.lib"
    os.environ["TECHLIB"] = str(cfg.techlib)

    res_file = run_dir / "results.json"
    payload = json.loads(res_file.read_text(encoding="utf-8"))
    rows = payload.get("rows") or []

    case_records: list[dict[str, Any]] = []
    checks: list[dict[str, Any]] = []
    failures: list[dict[str, Any]] = []

    with tempfile.TemporaryDirectory(prefix="v24_r1_audit_") as tmp:
        tmp_root = Path(tmp)
        for row in sorted(rows, key=lambda r: (r["suite"], r["case"])):
            wd = run_dir / row["suite"] / str(row["repeat"]) / row["variant"] / row["case"]
            sf = wd / "summary.json"
            if not sf.is_file():
                continue
            summary = json.loads(sf.read_text(encoding="utf-8"))
            stats = _extract_case_stats(wd, summary)
            stats.update(suite=row["suite"], case=row["case"], variant=row["variant"])
            case_records.append(stats)

            fv = summary.get("final_verdict") or {}
            cand_raw = fv.get("delivered_rtl_path") or summary.get("delivered_rtl")
            if stats["delivered_is_gold"] or not cand_raw:
                continue
            cand_path = Path(cand_raw)
            gold_path, top = _resolve_case(row["suite"], row["case"])
            if not cand_path.is_file():
                fail_rec = dict(suite=row["suite"], case=row["case"], check="missing_file", status="ERROR", detail=str(cand_path))
                checks.append(fail_rec)
                failures.append(fail_rec)
                continue

            prof, _ = analyze_rtl(gold_path, top=top, config=cfg)
            valid_params: list[dict[str, Any] | None] = [None]
            for pc in summary.get("parameter_checks") or []:
                if pc.get("status") == "valid" and pc.get("params"):
                    valid_params.append(pc["params"])

            if prof.is_sequential:
                for idx, params in enumerate(valid_params):
                    cdir = tmp_root / f"{row['suite']}_{row['case']}_seq_{idx}"
                    res = run_sync_reset_xz_guard(gold_path, cand_path, prof, cdir, config=cfg, params=params)
                    if res is None:
                        continue
                    rec = dict(
                        suite=row["suite"],
                        case=row["case"],
                        check="control_xz",
                        params=params or "default",
                        status=res.status,
                        scope=res.proof_scope,
                        detail=res.detail[:240],
                    )
                    checks.append(rec)
                    if res.status not in {"PROVEN", "BOUNDED_PASS", "SIM_PASS"}:
                        failures.append(rec)
            elif row["case"] == "case2" or prof.has_4state_literals:
                for idx, params in enumerate(valid_params):
                    cdir = tmp_root / f"{row['suite']}_{row['case']}_xprop_{idx}"
                    res = run_comb_xprop_check(
                        gold_path,
                        cand_path,
                        prof,
                        cdir,
                        params=params,
                        timeout=10,
                        yosys_bin=cfg.yosys_bin,
                    )
                    rec = dict(
                        suite=row["suite"],
                        case=row["case"],
                        check="l1_comb_xprop",
                        params=params or "default",
                        status=res.status,
                        scope=res.proof_scope,
                        detail=res.detail[:240],
                    )
                    checks.append(rec)
                    if res.status not in {"PROVEN", "BOUNDED_PASS", "SIM_PASS"}:
                        failures.append(rec)

    by_suite: dict[str, dict[str, Any]] = {}
    for s in ("public", "hidden_sim", "blind"):
        by_suite[s] = _summarize_suite([x for x in case_records if x["suite"] == s])
    by_suite["total"] = _summarize_suite(case_records)

    # Compare vs step3_ab OFF and p1v2 V23P
    step3_off = _load_baseline_arm(ROOT / "output/v23p_step3_ab", "OFF", (1,))
    p1v2_v23p = _load_baseline_arm(ROOT / "output/v23p_live_p1v2", "V23P", (1, 2))

    def _agg_base(bmap: dict[tuple[str, str], list[dict[str, Any]]]) -> dict[str, Any]:
        out: dict[str, Any] = {}
        all_items: list[dict[str, Any]] = []
        for s in ("public", "hidden_sim", "blind"):
            s_items = [it for (su, _), lst in bmap.items() if su == s for it in lst]
            out[s] = _summarize_suite(s_items)
            all_items.extend(s_items)
        out["total"] = _summarize_suite(all_items)
        return out

    comparisons = {
        "step3_ab_OFF_r1": _agg_base(step3_off) if step3_off else {},
        "p1v2_V23P_r1r2": _agg_base(p1v2_v23p) if p1v2_v23p else {},
    }

    report = dict(
        run_dir=str(run_dir),
        complete=bool(payload.get("complete")),
        balance=payload.get("balance"),
        wall_seconds=payload.get("wall"),
        active_jobs=payload.get("active_jobs"),
        throttle_events=payload.get("throttle_events") or [],
        summary_by_suite=by_suite,
        comparisons=comparisons,
        audit_total=len(checks),
        audit_passed=len(checks) - len(failures),
        audit_failed=len(failures),
        audit_failures=failures,
        audit_checks=checks,
        cases=case_records,
    )
    audit_out.parent.mkdir(parents=True, exist_ok=True)
    write(audit_out, report)
    print(
        f"[AUDIT] complete={report['complete']} total_J={by_suite['total'].get('mean_j')} "
        f"public_J={by_suite['public'].get('mean_j')} ({by_suite['public'].get('improved')}/8) "
        f"public_tok={by_suite['public'].get('total_tokens')} "
        f"checks={report['audit_passed']}/{report['audit_total']} fails={report['audit_failed']}",
        flush=True,
    )
    return report


def run(args: argparse.Namespace) -> int:
    out = args.out
    if out.exists():
        raise FileExistsError(f"Output directory already exists: {out}")

    if args.mode == "live":
        from dotenv import dotenv_values

        if not (os.getenv("DEEPSEEK_API_KEY") or dotenv_values(ROOT / ".env").get("DEEPSEEK_API_KEY")):
            raise ValueError("Missing DEEPSEEK_API_KEY")

    tasks = build_tasks()
    manifest = dict(
        experiment="v24_r1_single_arm",
        mode=args.mode,
        tasks=tasks,
        jobs=args.jobs,
        max_cost_cny=args.max_cost_cny,
        config=ENV,
        use_cache=False,
        agent_variant="D",
        model_plans=False,
    )
    out.mkdir(parents=True, exist_ok=False)
    write(out / "manifest.json", manifest)

    ledger = Ledger(out, args.max_cost_cny)
    stop = threading.Event()
    cond = threading.Condition()
    active_limit = args.jobs
    active_jobs = 0
    timeout_events = 0
    throttle_events: list[dict[str, Any]] = []
    rows: list[dict[str, Any]] = []
    start = time.monotonic()

    def save() -> bool:
        balance = ledger.balance()
        complete = (
            len(rows) == len(tasks)
            and not any(r["interrupted"] for r in rows)
            and not balance["reserved"]
            and not balance["halted"]
        )
        write(
            out / "pending.json",
            dict(
                rows=rows,
                complete=complete,
                balance=balance,
                wall=round(time.monotonic() - start, 3),
                active_jobs=active_limit,
                throttle_events=throttle_events,
            ),
        )
        (out / "pending.json").replace(out / "results.json")
        return complete

    def maybe_throttle(reason: str, task: dict[str, Any]) -> None:
        nonlocal active_limit
        if active_limit > 3:
            old = active_limit
            active_limit = 3
            throttle_events.append(
                dict(at=round(time.monotonic() - start, 3), old_jobs=old, new_jobs=active_limit, reason=reason, task=task)
            )
            print(f"[THROTTLE] concurrency {old} -> {active_limit} ({reason})", flush=True)
            cond.notify_all()

    def run_task(t: dict[str, Any]) -> None:
        nonlocal active_jobs, timeout_events
        with cond:
            while active_jobs >= active_limit and not stop.is_set() and not ledger.balance()["halted"]:
                cond.wait(timeout=1.0)
            if stop.is_set() or ledger.balance()["halted"]:
                return
            active_jobs += 1
        try:
            wd = directory(out, t)
            wd.mkdir(parents=True, exist_ok=False)
            cmd = [
                sys.executable,
                "-B",
                "-m",
                "scripts.v24_r1_eval",
                "--mode",
                args.mode,
                "--worker",
                json.dumps(t),
                "--out",
                str(out),
                "--max-cost-cny",
                str(args.max_cost_cny),
            ]
            child_env = os.environ.copy()
            child_env.update(ENV)
            child_env.pop("VERILATOR_BIN", None)
            with (wd / "worker_stdout.log").open("w", encoding="utf-8") as fo, (
                wd / "worker_stderr.log"
            ).open("w", encoding="utf-8") as fe:
                p = subprocess.Popen(cmd, cwd=ROOT, env=child_env, stdout=fo, stderr=fe, start_new_session=True)
                try:
                    rc = p.wait(timeout=900)
                except subprocess.TimeoutExpired:
                    os.killpg(p.pid, signal.SIGKILL)
                    rc = p.wait()
            sf = wd / "summary.json"
            summary = json.loads(sf.read_text(encoding="utf-8")) if sf.is_file() else None
            hit_429, hit_timeout = _detect_429_or_timeout(wd, summary, rc)
            if summary is not None:
                row = record(t, summary)
                row.update(
                    calls=summary["llm_calls_used"],
                    reason=summary["stop_reason"],
                    rc=rc,
                    proven_plans=summary.get("proven_plans") or [],
                )
                row["interrupted"] |= bool(rc)
            else:
                row = dict(t, interrupted=True, score=None, reason=f"worker_rc={rc}", rc=rc)
            if row["interrupted"]:
                stop.set()
            with cond:
                if hit_timeout:
                    timeout_events += 1
                if hit_429:
                    maybe_throttle("api_429", t)
                elif timeout_events >= 2:
                    maybe_throttle(f"timeouts={timeout_events}", t)
                rows.append(row)
                save()
                bal = ledger.balance()
                print(
                    f"[{len(rows)}/{len(tasks)}] {t['suite']}/{t['case']} "
                    f"J={row['score']} tok={row.get('tokens')} plans={row.get('proven_plans')} "
                    f"rc={rc} reason={row.get('reason')} "
                    f"spent=¥{bal['spent']/1_000_000:.4f} resv=¥{bal['reserved']/1_000_000:.4f} "
                    f"halted={bal['halted']} jobs={active_limit}",
                    flush=True,
                )
        finally:
            with cond:
                active_jobs -= 1
                cond.notify_all()

    with ThreadPoolExecutor(max_workers=args.jobs) as pool:
        futures = [pool.submit(run_task, t) for t in tasks]
        for f in as_completed(futures):
            try:
                f.result()
            except Exception:
                stop.set()
                raise

    completed = save()
    if completed and args.audit_out is not None and args.mode == "live":
        audit_report = audit_run(out, args.audit_out)
        if audit_report["audit_failed"] > 0:
            return 2
    return int(not completed)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--mode", choices=["mock", "live"], default="mock")
    parser.add_argument("--jobs", type=int, default=4)
    parser.add_argument("--max-cost-cny", type=float, default=3.5)
    parser.add_argument("--audit-out", type=Path, default=None)
    parser.add_argument("--audit-only", action="store_true")
    parser.add_argument("--worker", help=argparse.SUPPRESS)
    args = parser.parse_args()
    args.out = args.out.resolve()
    if args.audit_out is not None:
        args.audit_out = args.audit_out.resolve()
    os.environ.update(ENV)
    os.environ.pop("VERILATOR_BIN", None)
    if args.audit_only:
        audit_path = args.audit_out or (ROOT / "output/v24_r1_review/audit.json")
        rep = audit_run(args.out, audit_path)
        return int(rep["audit_failed"] > 0)
    if not 0 < args.max_cost_cny <= 10 or args.jobs < 1:
        parser.error("Invalid limits")
    return worker(args) if args.worker else run(args)


if __name__ == "__main__":
    raise SystemExit(main())
