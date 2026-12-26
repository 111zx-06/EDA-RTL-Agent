"""Unified evaluation runner & apples-to-apples 4-state audit for v2.5-R3.

Supports both:
  - internal16 (8 public + 4 hidden_sim + 4 blind)
  - peer_seq12 (12 unseen sequential cases from benchmarks/peer_rtl28/manifest.json)

Reports verification tool error/timeout telemetry and proof-status breakdown, and can
audit any historical run (v2.4-R1, v2.4-R2, v2.5-R3) under the exact same upgraded
stateful 4-state judge for strictly apples-to-apples comparison.

Usage:
    python -B -m scripts.v25_r3_eval --suite internal16 --mode mock --out output/v25_r3_mock --jobs 4
    python -B -m scripts.v25_r3_eval --suite peer_seq12 --mode mock --out output/v25_r3_peer_seq_mock --jobs 4
    python -B -m scripts.v25_r3_eval --suite internal16 --mode live --out output/v25_r3_live --jobs 4 --max-cost-cny 3.0 --audit-out output/v25_r3_review/audit.json
    python -B -m scripts.v25_r3_eval --suite peer_seq12 --mode live --out output/v25_r3_peer_seq_live --jobs 4 --max-cost-cny 2.5 --audit-out output/v25_r3_peer_seq_review/audit.json
    python -B -m scripts.v25_r3_eval --suite internal16 --audit-only --out output/v24_r2_live --audit-out output/v25_r3_review/audit_v24_r2_unified.json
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
PEER_MANIFEST = ROOT / "benchmarks/peer_rtl28/manifest.json"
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


def load_peer_seq_inventory() -> dict[str, dict[str, Any]]:
    rows = json.loads(PEER_MANIFEST.read_text(encoding="utf-8"))
    out: dict[str, dict[str, Any]] = {}
    for row in rows:
        if row.get("kind") == "seq" or row.get("type") == "sequential":
            out[row["id"]] = row
    if len(out) != 12:
        raise ValueError(f"Expected 12 sequential peer_rtl28 cases, got {len(out)}")
    return out


def build_tasks(suite: str) -> list[dict[str, Any]]:
    if suite == "internal16":
        inv = inventory()
        blind = sorted(p.stem for p in BLIND.glob("*.v"))
        if len(inv) != 12 or len(blind) != 4:
            raise ValueError(f"Unexpected benchmark inventory: inv={len(inv)}, blind={len(blind)}")
        all_cases = [(inv[cid][0], cid) for cid in inv] + [("blind", cid) for cid in blind]
        return [dict(suite=s, case=cid, repeat=1, variant="V25R3") for s, cid in all_cases]
    if suite == "peer_seq12":
        inv = load_peer_seq_inventory()
        return [
            dict(suite="peer_seq", cohort=row["cohort"], case=cid, repeat=1, variant="V25R3")
            for cid, row in inv.items()
        ]
    raise ValueError(f"Unknown suite: {suite}")


def directory(out: Path, t: dict[str, Any]) -> Path:
    return out / t["suite"] / str(t["repeat"]) / t["variant"] / t["case"]


def resolve_case(suite: str, cid: str) -> tuple[Path, str | None, bool, str | None]:
    """Return (gold_path, top, is_public, cohort)."""
    if suite == "peer_seq":
        row = load_peer_seq_inventory()[cid]
        return ROOT / row["rtl"], row["top"], False, row.get("cohort")
    if suite == "blind":
        return BLIND / f"{cid}.v", None, False, None
    s_name, path, top = inventory()[cid]
    return path, top, (s_name == "public"), None


def _count_subcheck_events(summary: dict[str, Any]) -> tuple[int, int, int]:
    """Extract (subcheck_error_count, subcheck_timeout_count, tool_error_rounds) with legacy fallback."""
    vt = summary.get("verification_telemetry")
    if isinstance(vt, dict):
        return (
            int(vt.get("subcheck_error_count", 0)),
            int(vt.get("subcheck_timeout_count", 0)),
            int(vt.get("tool_error_rounds", 0)),
        )
    errs = 0
    tos = 0
    err_rounds = 0
    for ev in summary.get("events") or []:
        if ev.get("kind") != "attempt":
            continue
        checks = ev.get("checks") or {}
        r_bad = False
        for val in checks.values():
            st = val[0] if isinstance(val, list) and val else (val.get("status") if isinstance(val, dict) else "")
            if st == "ERROR":
                errs += 1
                r_bad = True
            elif st == "TIMEOUT":
                tos += 1
                r_bad = True
        if r_bad:
            err_rounds += 1
    return errs, tos, err_rounds


def _extract_case_stats(wd: Path, summary: dict[str, Any], cohort: str | None = None) -> dict[str, Any]:
    bm = summary.get("baseline_metrics") or {}
    fv = summary.get("final_verdict") or {}
    tok = summary.get("tokens") or {}
    ba = float(bm.get("area_um2") or 0.0)
    bd = float(bm.get("delay_ps") or 0.0)
    fa = float(fv.get("area_um2") or ba)
    fd = float(fv.get("delay_ps") or bd)
    area_pct = round((1.0 - fa / ba) * 100.0, 2) if ba > 0 else 0.0
    delay_pct = round((1.0 - fd / bd) * 100.0, 2) if bd > 0 else 0.0
    g_pct = round((5.0 * area_pct + 3.0 * delay_pct) / 8.0, 3)
    errs, tos, err_rounds = _count_subcheck_events(summary)
    return dict(
        cohort=cohort,
        area_um2=fa,
        delay_ps=fd,
        base_area_um2=ba,
        base_delay_ps=bd,
        area_pct=area_pct,
        delay_pct=delay_pct,
        g_pct=g_pct,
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
        subcheck_error_count=errs,
        subcheck_timeout_count=tos,
        tool_error_rounds=err_rounds,
        summary_path=str(wd / "summary.json"),
    )


def _summarize(items: list[dict[str, Any]], disqualified_keys: set[tuple[str, str]] | None = None) -> dict[str, Any]:
    if not items:
        return {}
    n = len(items)
    js = [float(x["score_j"]) for x in items if x.get("score_j") is not None]
    improved = sum(1 for x in items if x.get("score_j") is not None and float(x["score_j"]) < 0.8 - 1e-6)
    proven = sum(1 for x in items if x.get("verify_status") == "PROVEN" and not x.get("delivered_is_gold"))
    bounded = sum(1 for x in items if x.get("verify_status") == "BOUNDED_PASS" and not x.get("delivered_is_gold"))
    sim_pass = sum(1 for x in items if x.get("verify_status") == "SIM_PASS" and not x.get("delivered_is_gold"))
    out = dict(
        n=n,
        improved=improved,
        proven_non_gold=proven,
        bounded_non_gold=bounded,
        sim_pass_non_gold=sim_pass,
        mean_j=round(sum(js) / len(js), 5) if js else None,
        mean_g_pct=round(sum(float(x.get("g_pct") or 0.0) for x in items) / n, 3),
        mean_area_pct=round(sum(float(x.get("area_pct") or 0.0) for x in items) / n, 2),
        mean_delay_pct=round(sum(float(x.get("delay_pct") or 0.0) for x in items) / n, 2),
        total_tokens=sum(int(x.get("total_tokens") or 0) for x in items),
        total_calls=sum(int(x.get("llm_calls_used") or 0) for x in items),
        total_seconds=round(sum(float(x.get("elapsed_seconds") or 0.0) for x in items), 2),
        subcheck_error_count=sum(int(x.get("subcheck_error_count") or 0) for x in items),
        subcheck_timeout_count=sum(int(x.get("subcheck_timeout_count") or 0) for x in items),
        tool_error_rounds=sum(int(x.get("tool_error_rounds") or 0) for x in items),
    )
    if disqualified_keys is not None:
        adj_js = [
            0.8 if (x.get("suite", ""), x["case"]) in disqualified_keys else float(x["score_j"])
            for x in items
            if x.get("score_j") is not None
        ]
        adj_imp = sum(
            1
            for x in items
            if (x.get("suite", ""), x["case"]) not in disqualified_keys
            and x.get("score_j") is not None
            and float(x["score_j"]) < 0.8 - 1e-6
        )
        out["unified_improved"] = adj_imp
        out["unified_mean_j"] = round(sum(adj_js) / len(adj_js), 5) if adj_js else None
    return out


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

    path, top, is_pub, cohort = resolve_case(task["suite"], task["case"])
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
            cohort=cohort,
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
        is_pub,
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
    return hit_429, hit_timeout


def audit_run(suite: str, run_dir: Path, audit_out: Path) -> dict[str, Any]:
    """Audit all non-Gold deliveries under the upgraded stateful 4-state judge."""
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

    payload = json.loads((run_dir / "results.json").read_text(encoding="utf-8"))
    rows = payload.get("rows") or []

    cases: list[dict[str, Any]] = []
    checks: list[dict[str, Any]] = []
    failures: list[dict[str, Any]] = []
    disqualified: set[tuple[str, str]] = set()

    with tempfile.TemporaryDirectory(prefix="v25_r3_audit_") as tmp:
        tmp_root = Path(tmp)
        for row in sorted(rows, key=lambda r: (r["suite"], r["case"])):
            wd = run_dir / row["suite"] / str(row["repeat"]) / row["variant"] / row["case"]
            sf = wd / "summary.json"
            if not sf.is_file():
                continue
            summary = json.loads(sf.read_text(encoding="utf-8"))
            gold_path, top, _, cohort = resolve_case(row["suite"], row["case"])
            stats = _extract_case_stats(wd, summary, cohort=cohort)
            stats.update(suite=row["suite"], case=row["case"], variant=row["variant"])
            cases.append(stats)

            fv = summary.get("final_verdict") or {}
            cand_raw = fv.get("delivered_rtl_path") or summary.get("delivered_rtl")
            if stats["delivered_is_gold"] or not cand_raw:
                continue
            cand_path = Path(cand_raw)
            if not cand_path.is_file():
                rec = dict(suite=row["suite"], case=row["case"], cohort=cohort, check="missing_file", status="ERROR", detail=str(cand_path))
                checks.append(rec)
                failures.append(rec)
                disqualified.add((row["suite"], row["case"]))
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
                        cohort=cohort,
                        check="control_xz",
                        params=params or "default",
                        status=res.status,
                        scope=res.proof_scope,
                        xz_inputs=res.extra.get("xz_inputs", []),
                        detail=res.detail[:240],
                    )
                    checks.append(rec)
                    if res.status not in {"PROVEN", "BOUNDED_PASS", "SIM_PASS"}:
                        failures.append(rec)
                        disqualified.add((row["suite"], row["case"]))
            elif row["case"] == "case2" or prof.has_4state_literals:
                for idx, params in enumerate(valid_params):
                    cdir = tmp_root / f"{row['suite']}_{row['case']}_xprop_{idx}"
                    res = run_comb_xprop_check(
                        gold_path, cand_path, prof, cdir, params=params, timeout=10, yosys_bin=cfg.yosys_bin
                    )
                    rec = dict(
                        suite=row["suite"],
                        case=row["case"],
                        cohort=cohort,
                        check="l1_comb_xprop",
                        params=params or "default",
                        status=res.status,
                        scope=res.proof_scope,
                        detail=res.detail[:240],
                    )
                    checks.append(rec)
                    if res.status not in {"PROVEN", "BOUNDED_PASS", "SIM_PASS"}:
                        failures.append(rec)
                        disqualified.add((row["suite"], row["case"]))

    grouped: dict[str, dict[str, Any]] = {}
    if suite == "peer_seq12":
        grouped["T16"] = _summarize([x for x in cases if x["cohort"] == "T16"], disqualified)
        grouped["S12"] = _summarize([x for x in cases if x["cohort"] == "S12"], disqualified)
        grouped["total"] = _summarize(cases, disqualified)
    else:
        pub_cases = [x for x in cases if x["suite"] == "public"]
        grouped["public"] = _summarize(pub_cases, disqualified)
        grouped["public_comb"] = _summarize([x for x in pub_cases if x["case"] in {"case1", "case2", "case3", "case4"}], disqualified)
        grouped["public_seq"] = _summarize([x for x in pub_cases if x["case"] in {"case5", "case6", "case7", "case8"}], disqualified)
        grouped["hidden_sim"] = _summarize([x for x in cases if x["suite"] == "hidden_sim"], disqualified)
        grouped["blind"] = _summarize([x for x in cases if x["suite"] == "blind"], disqualified)
        grouped["total"] = _summarize(cases, disqualified)

    report = dict(
        suite=suite,
        run_dir=str(run_dir),
        complete=bool(payload.get("complete")),
        balance=payload.get("balance"),
        wall_seconds=payload.get("wall"),
        active_jobs=payload.get("active_jobs"),
        throttle_events=payload.get("throttle_events") or [],
        summary_grouped=grouped,
        audit_total=len(checks),
        audit_passed=len(checks) - len(failures),
        audit_failed=len(failures),
        disqualified_cases=sorted(f"{s}/{c}" for s, c in disqualified),
        audit_failures=failures,
        audit_checks=checks,
        cases=cases,
    )
    audit_out.parent.mkdir(parents=True, exist_ok=True)
    write(audit_out, report)
    tot = grouped["total"]
    pub_note = ""
    if "public" in grouped:
        pb = grouped["public"]
        pub_note = (
            f" | public={pb.get('unified_improved')}/{pb.get('n')} "
            f"pub_J={pb.get('unified_mean_j')} pub_tok={pb.get('total_tokens')} "
            f"pub_s={pb.get('total_seconds')}"
        )
    print(
        f"[AUDIT:{suite}] complete={report['complete']} "
        f"imp={tot.get('improved')}/{tot.get('n')} raw_J={tot.get('mean_j')} "
        f"unified_imp={tot.get('unified_improved')}/{tot.get('n')} unified_J={tot.get('unified_mean_j')} "
        f"proven={tot.get('proven_non_gold')} bounded={tot.get('bounded_non_gold')} "
        f"tok={tot.get('total_tokens')} err={tot.get('subcheck_error_count')} to={tot.get('subcheck_timeout_count')} "
        f"checks={report['audit_passed']}/{report['audit_total']} fails={report['audit_failed']}{pub_note}",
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

    tasks = build_tasks(args.suite)
    manifest = dict(
        experiment=f"v25_r3_{args.suite}",
        suite=args.suite,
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
                "scripts.v25_r3_eval",
                "--suite",
                args.suite,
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
                errs, tos, er_r = _count_subcheck_events(summary)
                row.update(
                    calls=summary["llm_calls_used"],
                    reason=summary["stop_reason"],
                    rc=rc,
                    proven_plans=summary.get("proven_plans") or [],
                    subcheck_error_count=errs,
                    subcheck_timeout_count=tos,
                    tool_error_rounds=er_r,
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
                    f"J={row['score']} tok={row.get('tokens')} err={row.get('subcheck_error_count',0)} "
                    f"to={row.get('subcheck_timeout_count',0)} rc={rc} reason={row.get('reason')} "
                    f"spent=¥{bal['spent']/1_000_000:.4f} jobs={active_limit}",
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
        audit_report = audit_run(args.suite, out, args.audit_out)
        if audit_report["audit_failed"] > 0:
            return 2
    return int(not completed)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--suite", choices=["internal16", "peer_seq12"], required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--mode", choices=["mock", "live"], default="mock")
    parser.add_argument("--jobs", type=int, default=4)
    parser.add_argument("--max-cost-cny", type=float, default=3.0)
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
        audit_path = args.audit_out or (ROOT / f"output/v25_r3_review/audit_{args.suite}.json")
        rep = audit_run(args.suite, args.out, audit_path)
        return int(rep["audit_failed"] > 0)
    if not 0 < args.max_cost_cny <= 10 or args.jobs < 1:
        parser.error("Invalid limits")
    return worker(args) if args.worker else run(args)


if __name__ == "__main__":
    raise SystemExit(main())
