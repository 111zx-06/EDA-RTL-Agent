"""Single-variable online A/B runner: ENABLE_PARENT_SAMPLING=0 (OFF) vs 1 (ON).

Runs all 16 benchmarks (8 public + 4 hidden_sim + 4 blind) x 1 repeat = 32 tasks
on the exact same workspace code, toggling only `cfg.enable_parent_sampling`.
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
import threading
import time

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
    "PARENT_SAMPLING_TEMPERATURE": "1.0",
    "PARENT_SAMPLING_SEED": "42",
}


def build_tasks() -> list[dict]:
    tasks: list[dict] = []
    blind = sorted(p.stem for p in BLIND.glob("*.v"))
    inv = inventory()
    if len(inv) != 12 or len(blind) != 4:
        raise ValueError(f"Unexpected benchmark inventory: inv={len(inv)}, blind={len(blind)}")
    all_cases = [(inv[cid][0], cid) for cid in inv] + [("blind", cid) for cid in blind]
    for i, (suite, cid) in enumerate(all_cases):
        order = ("OFF", "ON") if i % 2 == 0 else ("ON", "OFF")
        for arm in order:
            tasks.append(dict(suite=suite, case=cid, repeat=1, variant=arm))
    return tasks


def directory(out: Path, t: dict) -> Path:
    return out / t["suite"] / str(t["repeat"]) / t["variant"] / t["case"]


def worker(args: argparse.Namespace) -> int:
    task = json.loads(args.worker)
    sys.path.insert(0, str(ROOT))
    os.environ.update(ENV)
    os.environ["ENABLE_PARENT_SAMPLING"] = "1" if task["variant"] == "ON" else "0"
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
    cfg.enable_parent_sampling = task["variant"] == "ON"
    cfg.parent_sampling_temperature = float(args.temperature)
    cfg.parent_sampling_seed = int(args.seed)
    cfg.deepseek_model = "deepseek-flash"
    cfg.deepseek_explore_model = "deepseek-flash"
    cfg.deepseek_reviewer_model = "deepseek-flash"
    cfg.deepseek_reasoning_effort = "none"
    cfg.deepseek_explore_reasoning_effort = "none"
    cfg.deepseek_max_tokens = 16384
    cfg.techlib = ROOT / "pdk/NangateOpenCellLibrary_typical.lib"
    os.environ["TECHLIB"] = str(cfg.techlib)

    cid = task["case"]
    if task["suite"] == "blind":
        path, top = BLIND / (cid + ".v"), None
    else:
        _, path, top = inventory()[cid]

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
            arm=task["variant"],
            enable_parent_sampling=cfg.enable_parent_sampling,
            parent_sampling_temperature=cfg.parent_sampling_temperature,
            parent_sampling_seed=cfg.parent_sampling_seed,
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
        cid,
        top,
        task["suite"] == "public",
        init_beam_k=2,
        config=cfg,
        llm_client=client,
        max_rounds=1 if args.mode == "mock" else None,
    )
    return int(bool(r.get("error_message")))


def _detect_429_or_timeout(wd: Path, summary: dict | None, rc: int) -> tuple[bool, bool]:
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
        experiment="step3_parent_sampling_ab",
        mode=args.mode,
        tasks=tasks,
        jobs=args.jobs,
        temperature=args.temperature,
        seed=args.seed,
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
    active_pairs = 0
    timeout_events = 0
    throttle_events: list[dict] = []
    rows: list[dict] = []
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

    def maybe_throttle(reason: str, task: dict) -> None:
        nonlocal active_limit
        if active_limit > 3:
            old = active_limit
            active_limit = 3
            throttle_events.append(
                dict(at=round(time.monotonic() - start, 3), old_jobs=old, new_jobs=active_limit, reason=reason, task=task)
            )
            print(f"[THROTTLE] concurrency {old} -> {active_limit} ({reason})", flush=True)
            cond.notify_all()

    def run_pair(a: dict, b: dict) -> None:
        nonlocal active_pairs, timeout_events
        with cond:
            while active_pairs >= active_limit and not stop.is_set() and not ledger.balance()["halted"]:
                cond.wait(timeout=1.0)
            if stop.is_set() or ledger.balance()["halted"]:
                return
            active_pairs += 1
        try:
            for t in (a, b):
                if stop.is_set() or ledger.balance()["halted"]:
                    return
                wd = directory(out, t)
                wd.mkdir(parents=True, exist_ok=False)
                cmd = [
                    sys.executable,
                    "-B",
                    "-m",
                    "scripts.v23p_step3_ab",
                    "--mode",
                    args.mode,
                    "--worker",
                    json.dumps(t),
                    "--out",
                    str(out),
                    "--max-cost-cny",
                    str(args.max_cost_cny),
                    "--temperature",
                    str(args.temperature),
                    "--seed",
                    str(args.seed),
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
                        sampling_used=sum(
                            1
                            for e in (summary.get("events") or [])
                            if isinstance(e.get("parent_sampling"), dict) and e["parent_sampling"].get("used")
                        ),
                    )
                    row["interrupted"] |= bool(rc)
                else:
                    row = dict(t, interrupted=True, score=None, reason=f"worker_rc={rc}", rc=rc, sampling_used=0)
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
                        f"[{len(rows)}/{len(tasks)}] {t['suite']}/{t['case']}/{t['variant']} "
                        f"J={row['score']} tok={row.get('tokens')} samp={row.get('sampling_used')} "
                        f"rc={rc} reason={row.get('reason')} "
                        f"spent=¥{bal['spent']/1_000_000:.4f} resv=¥{bal['reserved']/1_000_000:.4f} "
                        f"halted={bal['halted']} jobs={active_limit}",
                        flush=True,
                    )
        finally:
            with cond:
                active_pairs -= 1
                cond.notify_all()

    pairs = list(zip(tasks[::2], tasks[1::2]))
    with ThreadPoolExecutor(max_workers=args.jobs) as pool:
        futures = [pool.submit(run_pair, a, b) for a, b in pairs]
        for f in as_completed(futures):
            try:
                f.result()
            except Exception:
                stop.set()
                raise

    completed = save()
    return int(not completed)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--mode", choices=["mock", "live"], default="mock")
    parser.add_argument("--jobs", type=int, default=4)
    parser.add_argument("--max-cost-cny", type=float, default=5.0)
    parser.add_argument("--temperature", type=float, default=1.0)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--worker", help=argparse.SUPPRESS)
    args = parser.parse_args()
    args.out = args.out.resolve()
    os.environ.update(ENV)
    os.environ.pop("VERILATOR_BIN", None)
    if not 0 < args.max_cost_cny <= 10 or args.jobs < 1:
        parser.error("Invalid limits")
    return worker(args) if args.worker else run(args)


if __name__ == "__main__":
    raise SystemExit(main())
