"""Paired RTL experiment runner. Default mode only writes a manifest, never calls a model."""
from __future__ import annotations

import argparse
from concurrent.futures import FIRST_COMPLETED, ThreadPoolExecutor, wait
import hashlib
import json
import math
import shutil
import statistics
import subprocess
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "output" / "v22_baseline"


def write(path, obj):
    path.write_text(json.dumps(obj, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")


def digest(files):
    h = hashlib.sha256()
    for path in sorted(files):
        h.update(path.name.encode())
        h.update(path.read_bytes())
    return h.hexdigest()


def inventory():
    cases = json.loads((ROOT / "benchmarks/unified/manifest.json").read_text(encoding="utf-8"))
    tasks = {row["id"]: ("public", ROOT / row["gold_rtl"], row["top"]) for row in cases}
    for path in sorted((ROOT / "tests/fixtures/hidden_sim").glob("sim_h*.v")):
        if "_bug" not in path.name:
            tasks[path.stem] = ("hidden_sim", path, None)
    return tasks


def worker(args):
    # A runs in an isolated interpreter with the original sources and shared
    # benchmark, evaluation script and process library. Never copy secrets.
    variant, cid = args.worker
    sys.path.insert(0, str(BASE if variant == "A" else ROOT))
    from src.utils import config
    config.REPO_ROOT = ROOT
    config.DEFAULT_TECHLIB = ROOT / "pdk/NangateOpenCellLibrary_typical.lib"
    from src.optimizer.llm_client import MockLLMClient
    from src.workflow.graph import run_optimization_case

    suite, path, top = inventory()[cid]
    cfg = config.load_config(ROOT / ".env")
    cfg.use_cache = False
    cfg.max_cost_cny = args.max_cost_cny
    if variant != "A":
        cfg.agent_variant = variant
        cfg.model_plans = args.model_plans
    mock = None if args.mode == "live" else MockLLMClient(responses=[path.read_text(encoding="utf-8-sig")])
    result = run_optimization_case(path, args.out, cid, top, suite == "public", config=cfg,
                                   llm_client=mock, max_rounds=args.max_rounds)
    return int(bool(result.get("error_message")))


def record(task, summary):
    verdict = summary.get("final_verdict") or {}
    attempts = verdict.get("attempts", [])
    events = summary.get("events", [])
    failures = Counter(e["failure"] for e in events if e["kind"] == "counterexample")
    history = summary.get("sliding_history", [])
    decisions = [e["decision"] for e in events if "decision" in e] or history
    for e in decisions:
        status = e.get("status", "")
        if status.startswith(("PATCH_", "PARSE_ERROR", "API_ERROR", "EMIT_FAILED")):
            failures[status] += 1
        elif not events and status.startswith("FAIL("):
            failures[status] += 1
    interrupted = (not verdict or bool(summary.get("error_message")) or "api_error" in summary.get("stop_reason", "").lower()
                   or any("API_ERROR" in k for k in failures) or any(e.get("api_ok") is False for e in events))
    return dict(task, interrupted=interrupted, score=verdict.get("score_j"), gold=verdict.get("delivered_is_gold"),
                attempts=len(attempts), passed=sum(a["passed"] for a in attempts),
                tokens=summary["tokens"]["total_tokens"], elapsed=summary["elapsed_seconds"],
                failures=dict(failures), scope=verdict.get("proof_scope"))


def aggregate(tasks, rows):
    groups = []
    for suite, variant in sorted({(t["suite"], t["variant"]) for t in tasks}):
        expected = [t for t in tasks if t["variant"] == variant and t["suite"] == suite]
        good = []
        incomplete = []
        for repeat in sorted({t["repeat"] for t in expected}):
            subset = [r for r in rows if r["suite"] == suite and r["repeat"] == repeat and r["variant"] == variant]
            if (len(subset) != sum(t["repeat"] == repeat for t in expected)
                    or any(r["interrupted"] or r["score"] is None for r in subset)):
                incomplete.append(repeat)
            else:
                good.extend(subset)
        stats = {}
        for cid in sorted({r["case"] for r in good}):
            batch = [r for r in good if r["case"] == cid]
            js = [r["score"] for r in batch]
            attempts = sum(r["attempts"] for r in batch)
            failures = Counter()
            for r in batch:
                failures.update(r["failures"])
            stats[cid] = dict(n=len(js), median_J=statistics.median(js), worst_J=max(js),
                              improved=sum(j < 0.8 for j in js), gold=sum(r["gold"] for r in batch),
                              final_pass_rate=sum(r["passed"] for r in batch) / attempts if attempts else None,
                              tokens=sum(r["tokens"] for r in batch), seconds=sum(r["elapsed"] for r in batch),
                              failures=dict(failures))
        groups.append(dict(suite=suite, variant=variant, incomplete=incomplete, cases=stats,
                           mean_J=statistics.mean(r["score"] for r in good) if good else None,
                           stable_count=sum(s["n"] >= 3 and 3*s["improved"] >= 2*s["n"] for s in stats.values())))
    return groups


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mode", choices=["plan", "mock", "live"], default="plan")
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--variants", default="ABCD")
    parser.add_argument("--cases", nargs="+")
    parser.add_argument("--repeats", type=int, default=3)
    parser.add_argument("--max-rounds", type=int)
    parser.add_argument("--max-cost-cny", type=float, default=10.0)
    parser.add_argument("--jobs", type=int, default=1)
    parser.add_argument("--model-plans", action="store_true")
    parser.add_argument("--worker", nargs=2, help=argparse.SUPPRESS)
    args = parser.parse_args()
    if args.worker:
        return worker(args)
    if (args.repeats < 1 or args.jobs < 1 or not args.variants or set(args.variants) - set("ABCD")
            or len(set(args.variants)) != len(args.variants) or not math.isfinite(args.max_cost_cny)
            or args.max_cost_cny <= 0 or (args.max_rounds is not None and args.max_rounds < 1)):
        parser.error("Invalid repeat count, jobs, variants, cost or round limit")
    sys.path.insert(0, str(ROOT))
    from src.utils.config import load_config
    cfg = load_config()
    cases = inventory()
    selected = args.cases or list(cases)
    if not selected or set(selected) - set(cases) or len(selected) != len(set(selected)):
        parser.error("Unknown or duplicate case")
    if "A" in args.variants and not (BASE / "src/workflow/graph.py").is_file():
        parser.error(f"Missing original snapshot: {BASE}")
    if args.mode == "live" and not cfg.deepseek_api_key:
        parser.error("Missing live API configuration")
    tools = [cfg.yosys_bin, cfg.iverilog_bin, cfg.vvp_bin, cfg.sby_bin, cfg.eqy_bin, "bitwuzla"]
    missing = [tool for tool in tools if not shutil.which(tool)]
    if missing or not cfg.techlib.is_file():
        parser.error(f"Missing tools {missing} or invalid techlib {cfg.techlib}")
    tasks = []
    for repeat in range(1, args.repeats+1):
        for cid in selected:
            offset = (repeat-1) % len(args.variants)
            for v in args.variants[offset:] + args.variants[:offset]:
                tasks.append(dict(suite=cases[cid][0], case=cid, repeat=repeat, variant=v))
    out = args.out.resolve()
    if out.exists():
        parser.error("Use a fresh output path")
    out.mkdir(parents=True)
    manifest = dict(mode=args.mode, tasks=tasks, jobs=args.jobs, max_rounds=args.max_rounds, max_cost_cny=args.max_cost_cny,
                    model=cfg.deepseek_model, explore=cfg.deepseek_explore_model, model_plans=args.model_plans,
                    effort=cfg.deepseek_explore_reasoning_effort, beam=cfg.init_beam_k,
                    sources={v: digest(((BASE if v == "A" else ROOT) / "src").rglob("*.py")) for v in args.variants},
                    techlib=digest([cfg.techlib]), inputs={cid: digest([cases[cid][1]]) for cid in selected},
                    tools={tool: shutil.which(tool) for tool in tools})
    write(out / "manifest.json", manifest)
    print(f"{args.mode}: {len(tasks)} jobs (workers={args.jobs}), {out}", flush=True)
    if args.mode == "plan":
        return 0
    rows_by_idx, spent = {}, 0.0
    stop_flag = False

    def run_one(idx, task, budget_slice):
        folder = out / task["suite"] / str(task["repeat"]) / task["variant"] / task["case"]
        cmd = [sys.executable, "-B", str(Path(__file__).resolve()), "--worker", task["variant"], task["case"],
               "--out", str(folder), "--mode", args.mode, "--max-cost-cny", f"{budget_slice:.6f}"]
        if args.max_rounds:
            cmd.extend(["--max-rounds", str(args.max_rounds)])
        if args.model_plans:
            cmd.append("--model-plans")
        run = subprocess.run(cmd, cwd=ROOT)
        file = folder / "summary.json"
        if not file.is_file():
            return idx, dict(task, interrupted=True, score=None), 0.0, run.returncode
        summary = json.loads(file.read_text(encoding="utf-8"))
        cost = cfg.estimate_cost_cny(summary["tokens"]["prompt_tokens"], summary["tokens"]["completion_tokens"])
        return idx, record(task, summary), cost, run.returncode

    if args.jobs == 1:
        for idx, task in enumerate(tasks):
            remain = args.max_cost_cny - spent
            if remain <= 0:
                break
            _, row, cost, rc = run_one(idx, task, remain)
            rows_by_idx[idx] = row
            spent += cost
            rows = [rows_by_idx[i] for i in sorted(rows_by_idx)]
            write(out / "results.json", dict(mode=args.mode, estimated_cny=spent, rows=rows, groups=aggregate(tasks, rows)))
            print(f"[{len(rows)}/{len(tasks)}] r{task['repeat']}/{task['variant']}/{task['case']} "
                  f"J={row.get('score')} gold={row.get('gold')} {row.get('elapsed')}s spent=¥{spent:.3f}", flush=True)
            if rc or row["interrupted"]:
                break
    else:
        next_idx = 0
        inflight = {}
        with ThreadPoolExecutor(max_workers=args.jobs) as pool:
            while (next_idx < len(tasks) and not stop_flag) or inflight:
                while not stop_flag and next_idx < len(tasks) and len(inflight) < args.jobs:
                    remain = args.max_cost_cny - spent
                    if remain <= 0:
                        stop_flag = True
                        break
                    slots = max(1, min(args.jobs, len(tasks) - next_idx))
                    budget_slice = max(0.01, remain / slots)
                    task = tasks[next_idx]
                    fut = pool.submit(run_one, next_idx, task, budget_slice)
                    inflight[fut] = task
                    next_idx += 1
                if not inflight:
                    break
                done, _ = wait(inflight.keys(), return_when=FIRST_COMPLETED)
                for fut in done:
                    task = inflight.pop(fut)
                    idx, row, cost, rc = fut.result()
                    rows_by_idx[idx] = row
                    spent += cost
                    rows = [rows_by_idx[i] for i in sorted(rows_by_idx)]
                    write(out / "results.json", dict(mode=args.mode, estimated_cny=spent, rows=rows, groups=aggregate(tasks, rows)))
                    print(f"[{len(rows)}/{len(tasks)}] r{task['repeat']}/{task['variant']}/{task['case']} "
                          f"J={row.get('score')} gold={row.get('gold')} {row.get('elapsed')}s spent=¥{spent:.3f}", flush=True)
                    if rc or row["interrupted"]:
                        stop_flag = True
    rows = [rows_by_idx[i] for i in sorted(rows_by_idx)]
    return int(len(rows) != len(tasks) or any(r["interrupted"] for r in rows))


if __name__ == "__main__":
    raise SystemExit(main())
