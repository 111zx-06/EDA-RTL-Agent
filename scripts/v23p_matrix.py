"""WSL2 parallel paired experiment: V23 (frozen v2.3) vs V23P (frozen v2.3+).

Run as: python -B -m scripts.v23p_matrix --mode {plan,mock,live} ...
Does not modify existing v23_* scripts, snapshots, or output/v23_* directories.
"""

from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
import hashlib
import json
import os
from pathlib import Path
import signal
import subprocess
import sys
import threading
import time
import xml.etree.ElementTree as ET

from scripts.v22_matrix import ROOT, inventory, record, write
from scripts.v23_freeze import signatures, verify
from scripts.v23_ledger import Ledger, instrument

TREES = {
    "V23": ROOT / "output/v23_frozen_candidate",
    "V23P": ROOT / "output/v23p_frozen_candidate",
}
BLIND = ROOT / "tests/fixtures/hidden_blind_v23"
ENV = {
    "DEEPSEEK_MODEL": "deepseek-flash",
    "DEEPSEEK_EXPLORE_MODEL": "deepseek-flash",
    "DEEPSEEK_REVIEWER_MODEL": "deepseek-flash",
    "DEEPSEEK_REASONING_EFFORT": "none",
    "DEEPSEEK_EXPLORE_REASONING_EFFORT": "none",
    "DEEPSEEK_MAX_TOKENS": "16384",
    "INIT_BEAM_K": "2",
}


def build_tasks(repeats: int, blind: list[str]) -> list[dict]:
    tasks: list[dict] = []
    for exp, names, n in [("A", inventory(), repeats), ("B", blind, 1)]:
        for r in range(1, n + 1):
            for i, cid in enumerate(names):
                order = ("V23", "V23P") if (i + r) % 2 else ("V23P", "V23")
                for v in order:
                    tasks.append(
                        dict(
                            exp=exp,
                            suite=names[cid][0] if exp == "A" else "blind",
                            case=cid,
                            repeat=r,
                            variant=v,
                        )
                    )
    return tasks


def directory(out: Path, t: dict) -> Path:
    return out / t["suite"] / str(t["repeat"]) / t["variant"] / t["case"]


def worker(args: argparse.Namespace) -> int:
    task = json.loads(args.worker)
    root = args.candidate_tree if task["variant"] == "V23P" else TREES["V23"].resolve()

    preloaded = [m for m in list(sys.modules) if m == "src" or m.startswith("src.")]
    if preloaded:
        raise RuntimeError(f"Mixed imports detected before worker init: {preloaded[:10]}")

    sys.path.insert(0, str(root))
    os.environ.update(ENV)
    os.environ.pop("VERILATOR_BIN", None)

    from src.optimizer.llm_client import DeepSeekClient, LLMResponse, MockLLMClient
    from src.utils.config import REPO_ROOT, load_config
    from src.workflow.graph import run_optimization_case

    if REPO_ROOT.resolve() != root:
        raise RuntimeError(f"Mixed imports: REPO_ROOT={REPO_ROOT.resolve()} != {root}")

    cfg = load_config(ROOT / ".env")
    cfg.use_cache = False
    cfg.agent_variant = "D"
    cfg.model_plans = False
    cfg.max_cost_cny = float(args.max_cost_cny)
    cfg.init_beam_k = 2
    cfg.deepseek_model = "deepseek-flash"
    cfg.deepseek_explore_model = "deepseek-flash"
    cfg.deepseek_reviewer_model = "deepseek-flash"
    cfg.deepseek_reasoning_effort = "none"
    cfg.deepseek_explore_reasoning_effort = "none"
    cfg.deepseek_max_tokens = 16384
    cfg.techlib = root / "pdk/NangateOpenCellLibrary_typical.lib"
    os.environ["TECHLIB"] = str(cfg.techlib)
    os.environ.pop("VERILATOR_BIN", None)

    cid = task["case"]
    if task["suite"] == "blind":
        path, top = BLIND / (cid + ".v"), None
    else:
        _, path, top = inventory()[cid]
        path = root / path.relative_to(ROOT)

    ledger = Ledger(args.out, float(args.max_cost_cny))
    if args.mode == "live":
        client = DeepSeekClient(cfg)
        instrument(client, ledger, task)
    else:
        # Exercise cross-process ledger flock safety during mock gate.
        _ = ledger.balance()
        client = MockLLMClient([LLMResponse(path.read_text(encoding="utf-8-sig"), 0, 0, 0, "mock")])

    wd = directory(args.out, task)
    wd.mkdir(parents=True, exist_ok=True)
    write(
        wd / "worker.json",
        dict(
            source=str(root),
            repo_root=str(REPO_ROOT.resolve()),
            evaluator=str(root / "scripts/unified_eval.py"),
            model=cfg.deepseek_model,
            explore_model=cfg.deepseek_explore_model,
            reviewer_model=cfg.deepseek_reviewer_model,
            effort=cfg.deepseek_reasoning_effort,
            explore_effort=cfg.deepseek_explore_reasoning_effort,
            max_tokens=cfg.deepseek_max_tokens,
            init_beam_k=cfg.init_beam_k,
            use_cache=cfg.use_cache,
            verilator_bin=os.environ.get("VERILATOR_BIN"),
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


def locked_inputs() -> dict[str, str]:
    paths = [
        *BLIND.glob("*.v"),
        *ROOT.glob("scripts/v23*.py"),
        *ROOT.glob("tests/*.py"),
    ]
    return {str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(set(paths))}


def offline_gate(xml: Path) -> int:
    suite = ET.parse(xml).find("testsuite")
    if suite is None:
        raise ValueError(f"Missing testsuite element in {xml}")
    ids = [t.get("name") for t in suite.findall("testcase")]
    if (
        len(ids) <= 52
        or "test_zero_hardcoding_in_src" not in ids
        or any(int(suite.get(k, "0")) for k in ("failures", "skipped", "errors"))
    ):
        raise ValueError(f"Offline regression gate failed on {xml}")
    return len(ids)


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
    blind = sorted(p.stem for p in BLIND.glob("*.v"))
    if len(blind) != 4 or len(inventory()) != 12:
        raise ValueError("Incomplete benchmark inventory")

    trees = {**TREES, "V23P": args.candidate_tree}
    snapshots = {k: verify(p) for k, p in trees.items()}
    if snapshots["V23P"]["files"] != signatures(ROOT):
        raise ValueError("Current workspace differs from frozen V23P snapshot")
    for path, digest in snapshots["V23"]["files"].items():
        if not path.startswith("src/") and snapshots["V23P"]["files"].get(path) != digest:
            raise ValueError("Different shared input vs V23: " + path)
    for path, digest in snapshots["V23P"]["files"].items():
        if not path.startswith("src/") and snapshots["V23"]["files"].get(path) != digest:
            raise ValueError("Extra shared input in V23P: " + path)

    out = args.out
    if out.exists():
        raise FileExistsError(f"Output directory already exists: {out}")

    tasks = build_tasks(args.repeats, blind)
    manifest = dict(
        mode=args.mode,
        tasks=tasks,
        jobs=args.jobs,
        repeats=args.repeats,
        config=ENV,
        use_cache=False,
        agent_variant="D",
        model_plans=False,
        max_cost_cny=args.max_cost_cny,
        trees={k: str(v) for k, v in trees.items()},
        candidate_label=snapshots["V23P"]["label"],
        sources={k: m["legacy_src_digest"] for k, m in snapshots.items()},
        locked=locked_inputs(),
    )
    if args.mode == "live":
        from dotenv import dotenv_values

        if not (os.getenv("DEEPSEEK_API_KEY") or dotenv_values(ROOT / ".env").get("DEEPSEEK_API_KEY")):
            raise ValueError("Missing DEEPSEEK_API_KEY")
        manifest["passed"] = offline_gate(args.offline)
        prior = json.loads((args.mock / "manifest.json").read_text(encoding="utf-8"))
        prior_res = json.loads((args.mock / "results.json").read_text(encoding="utf-8"))
        if (
            prior["mode"] != "mock"
            or prior["locked"] != manifest["locked"]
            or prior["sources"] != manifest["sources"]
            or not prior_res["complete"]
            or prior["tasks"] != tasks
        ):
            raise ValueError("Mock gate mismatch (manifest, sources, locked inputs, tasks, or incomplete)")
    elif args.mode == "mock" and args.offline.is_file():
        manifest["passed"] = offline_gate(args.offline)

    out.mkdir(parents=True, exist_ok=False)
    write(out / "manifest.json", manifest)
    if args.mode == "plan":
        print(f"plan: {len(tasks)} tasks ({len(tasks)//2} pairs), out={out}", flush=True)
        return 0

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
            ev = dict(at=round(time.monotonic() - start, 3), old_jobs=old, new_jobs=active_limit, reason=reason, task=task)
            throttle_events.append(ev)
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
                if wd.exists():
                    raise FileExistsError(f"Task directory conflict: {wd}")
                wd.mkdir(parents=True, exist_ok=False)
                cmd = [
                    sys.executable,
                    "-B",
                    "-m",
                    "scripts.v23p_matrix",
                    "--candidate-tree",
                    str(args.candidate_tree),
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
                        f"[{len(rows)}/{len(tasks)}] {t['suite']}/{t['case']}/r{t['repeat']}/{t['variant']} "
                        f"J={row['score']} rc={rc} reason={row.get('reason')} "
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
    parser.add_argument("--mode", choices=["plan", "mock", "live"], default="plan")
    parser.add_argument("--jobs", type=int, default=4)
    parser.add_argument("--repeats", type=int, default=2)
    parser.add_argument("--max-cost-cny", type=float, default=10.0)
    parser.add_argument("--offline", type=Path, default=ROOT / "output/v23p_offline.xml")
    parser.add_argument("--mock", type=Path, default=ROOT / "output/v23p_mock")
    parser.add_argument("--candidate-tree", type=Path, default=TREES["V23P"],
                        help="Frozen challenger snapshot. V23 always uses its original tree.")
    parser.add_argument("--worker", help=argparse.SUPPRESS)
    args = parser.parse_args()
    args.out = args.out.resolve()
    args.candidate_tree = args.candidate_tree.resolve()
    os.environ.update(ENV)
    os.environ.pop("VERILATOR_BIN", None)
    if not 0 < args.max_cost_cny <= 10 or args.repeats < 2 or args.jobs < 1:
        parser.error("Invalid limits")
    return worker(args) if args.worker else run(args)


if __name__ == "__main__":
    raise SystemExit(main())
