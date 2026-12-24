"""Paired v2.3 evaluation report generator and independent audit ledger."""

from __future__ import annotations

import argparse
from collections import Counter, defaultdict
import csv
import hashlib
import json
from pathlib import Path
import statistics
import sys
from typing import Any

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from scripts.v23_freeze import verify as verify_snapshot
from scripts.v23_matrix import TREES, directory

HIST_D_PUBLIC_TOKENS = 211_574
HIST_D_PUBLIC_SECONDS = 505.513
HIST_D_PUBLIC_MEAN_J = 0.73321
HIST_D_PUBLIC_SUM_J = 5.86565


def _row_score(row: dict[str, Any]) -> float | None:
    if "score" in row:
        return row["score"]
    return row.get("j")


def _side_key(row: dict[str, Any]) -> Any:
    if row.get("exp") == "C":
        return bool(row.get("plans", False))
    return row["variant"]


def _task_key(row: dict[str, Any]) -> tuple[Any, ...]:
    return (row["exp"], row["suite"], row["case"], row["repeat"], _side_key(row))


def _pair_key(row: dict[str, Any]) -> tuple[Any, ...]:
    return (row["exp"], row["suite"], row["case"], row["repeat"])


def _expected_sides(exp: str) -> tuple[Any, Any]:
    return (False, True) if exp == "C" else ("D", "V23")


def grouped(rows: list[dict[str, Any]]) -> dict[tuple[Any, ...], dict[Any, dict[str, Any]]]:
    """Validate unique task keys and return only complete, non-interrupted pairs."""
    seen: set[tuple[Any, ...]] = set()
    buckets: dict[tuple[Any, ...], dict[Any, dict[str, Any]]] = defaultdict(dict)
    for row in rows:
        tk = _task_key(row)
        if tk in seen:
            raise ValueError(f"Duplicate task key: {tk}")
        seen.add(tk)
        buckets[_pair_key(row)][_side_key(row)] = row

    complete: dict[tuple[Any, ...], dict[Any, dict[str, Any]]] = {}
    for pk, sides in buckets.items():
        s0, s1 = _expected_sides(pk[0])
        if s0 in sides and s1 in sides:
            r0, r1 = sides[s0], sides[s1]
            if (
                not r0.get("interrupted")
                and not r1.get("interrupted")
                and _row_score(r0) is not None
                and _row_score(r1) is not None
            ):
                complete[pk] = sides
    return complete


def collect_incomplete_pairs(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Return pairs missing one side or containing an interrupted/unscored task."""
    seen: set[tuple[Any, ...]] = set()
    buckets: dict[tuple[Any, ...], dict[Any, dict[str, Any]]] = defaultdict(dict)
    for row in rows:
        tk = _task_key(row)
        if tk in seen:
            raise ValueError(f"Duplicate task key: {tk}")
        seen.add(tk)
        buckets[_pair_key(row)][_side_key(row)] = row

    incomplete: list[dict[str, Any]] = []
    for pk in sorted(buckets):
        sides = buckets[pk]
        s0, s1 = _expected_sides(pk[0])
        r0, r1 = sides.get(s0), sides.get(s1)
        reasons = []
        if r0 is None:
            reasons.append(f"missing_{s0}")
        elif r0.get("interrupted") or _row_score(r0) is None:
            reasons.append(f"{s0}:{r0.get('reason') or 'interrupted'}")
        if r1 is None:
            reasons.append(f"missing_{s1}")
        elif r1.get("interrupted") or _row_score(r1) is None:
            reasons.append(f"{s1}:{r1.get('reason') or 'interrupted'}")
        if reasons:
            incomplete.append(
                {
                    "exp": pk[0],
                    "suite": pk[1],
                    "case": pk[2],
                    "repeat": pk[3],
                    "sides": sides,
                    "reasons": reasons,
                }
            )
    return incomplete


def covered(param_results: list[dict[str, Any]]) -> bool:
    """Return True iff at least one parameter set ran and all passed formal checks."""
    return bool(param_results) and all(
        r.get("status") in {"PROVEN", "BOUNDED_PASS"} for r in param_results
    )


def recompute_j(
    base_area: float | None,
    base_delay: float | None,
    deliv_area: float | None,
    deliv_delay: float | None,
    delivered_is_gold: bool,
) -> float:
    """Recompute weighted objective J from raw area/delay ratios (Gold is fixed 0.8)."""
    if delivered_is_gold:
        return 0.8
    if not base_area or not base_delay or deliv_area is None or deliv_delay is None:
        raise ValueError("Missing area or delay for non-Gold J recomputation")
    return 0.5 * (float(deliv_area) / float(base_area)) + 0.3 * (float(deliv_delay) / float(base_delay))


def reconcile_ledger(calls_path: Path) -> dict[str, Any]:
    """Replay calls.jsonl in integer micro-yuan and aggregate per request and per task."""
    if not calls_path.is_file():
        return {
            "exists": False,
            "settled_micro": 0,
            "reserved_micro": 0,
            "request_costs_micro": [],
            "spent_cny": 0.0,
            "reserved_cny": 0.0,
            "total_committed_cny": 0.0,
            "halted": False,
            "halt_reasons": [],
            "total_requests": 0,
            "settled_requests": 0,
            "by_task": {},
        }

    pending: dict[str, dict[str, Any]] = {}
    settled_micro = 0
    request_costs_micro: list[int] = []
    halt_reasons: list[str] = []
    halted = False
    by_task: dict[tuple[Any, ...], dict[str, Any]] = defaultdict(
        lambda: {
            "calls": 0,
            "prompt_tokens": 0,
            "completion_tokens": 0,
            "settled_micro": 0,
            "reserved_micro": 0,
        }
    )

    with calls_path.open("r", encoding="utf-8") as f:
        for raw in f:
            line = raw.strip()
            if not line:
                continue
            row = json.loads(line)
            op = row.get("op")
            key = row.get("id")
            if op == "reserve":
                pending[key] = row
                meta = row.get("meta") or {}
                if meta.get("case") is not None:
                    tk = (
                        meta.get("exp"),
                        meta.get("suite"),
                        meta.get("case"),
                        meta.get("repeat"),
                        bool(meta.get("plans", False)) if meta.get("exp") == "C" else meta.get("variant"),
                    )
                    by_task[tk]["calls"] += 1
            elif op == "settle":
                res = pending.pop(key, None)
                cost = int(row.get("cost", 0))
                settled_micro += cost
                request_costs_micro.append(cost)
                if res is not None:
                    meta = res.get("meta") or {}
                    if meta.get("case") is not None:
                        tk = (
                            meta.get("exp"),
                            meta.get("suite"),
                            meta.get("case"),
                            meta.get("repeat"),
                            bool(meta.get("plans", False)) if meta.get("exp") == "C" else meta.get("variant"),
                        )
                        by_task[tk]["prompt_tokens"] += int(row.get("prompt_tokens", 0) or 0)
                        by_task[tk]["completion_tokens"] += int(row.get("completion_tokens", 0) or 0)
                        by_task[tk]["settled_micro"] += cost
            elif op == "halt":
                halted = True
                reason = row.get("reason", "unknown")
                if reason:
                    halt_reasons.append(str(reason))

    reserved_micro = 0
    for res in pending.values():
        cost = int(res.get("cost", 0))
        reserved_micro += cost
        meta = res.get("meta") or {}
        if meta.get("case") is not None:
            tk = (
                meta.get("exp"),
                meta.get("suite"),
                meta.get("case"),
                meta.get("repeat"),
                bool(meta.get("plans", False)) if meta.get("exp") == "C" else meta.get("variant"),
            )
            by_task[tk]["reserved_micro"] += cost

    return {
        "exists": True,
        "settled_micro": settled_micro,
        "reserved_micro": reserved_micro,
        "request_costs_micro": request_costs_micro,
        "spent_cny": settled_micro / 1_000_000.0,
        "reserved_cny": reserved_micro / 1_000_000.0,
        "total_committed_cny": (settled_micro + reserved_micro) / 1_000_000.0,
        "halted": halted,
        "halt_reasons": halt_reasons,
        "total_requests": len(request_costs_micro) + len(pending),
        "settled_requests": len(request_costs_micro),
        "by_task": dict(by_task),
    }


def _sha256_file(path: Path) -> str:
    if not path.is_file():
        return "缺失"
    return hashlib.sha256(path.read_bytes()).hexdigest()[:16]


def _fmt(val: Any, digits: int = 5) -> str:
    if val is None or val == "":
        return "缺失"
    if isinstance(val, bool):
        return "true" if val else "false"
    if isinstance(val, float):
        return f"{val:.{digits}f}"
    return str(val)


def _ratio_str(num: int, den: int) -> str:
    if den == 0:
        return "N/A (0/0)"
    return f"{num}/{den} ({num / den * 100.0:.1f}%)"


def _snapshot_status() -> list[str]:
    lines: list[str] = []
    for label, tree in TREES.items():
        if not (tree / "snapshot.json").is_file():
            lines.append(f"- `{label}` (`{tree}`): 缺失 snapshot.json")
            continue
        try:
            m = verify_snapshot(tree)
            lines.append(
                f"- `{label}` (`{tree}`): OK (`legacy_src_digest={m['legacy_src_digest'][:16]}...`, {len(m['files'])} 文件)"
            )
        except Exception as exc:
            lines.append(f"- `{label}` (`{tree}`): DRIFT/ERROR ({exc})")
    return lines


def _extract_case_audit(row: dict[str, Any], run_dir: Path, ledger: dict[str, Any]) -> dict[str, Any]:
    wd = directory(run_dir, row)
    summary_path = wd / "summary.json"
    summary: dict[str, Any] = {}
    if summary_path.is_file():
        summary = json.loads(summary_path.read_text(encoding="utf-8"))
    verdict = summary.get("final_verdict") or {}
    base = summary.get("baseline_metrics") or {}
    attempts = verdict.get("attempts") or []
    is_gold = bool(verdict.get("delivered_is_gold", row.get("gold", True)))
    base_area = base.get("area_um2")
    base_delay = base.get("delay_ps")
    deliv_area = verdict.get("area_um2")
    deliv_delay = verdict.get("delay_ps")
    archived_j = verdict.get("score_j", _row_score(row))
    recomp_j: float | None = None
    j_diff: float | None = None
    if summary:
        try:
            recomp_j = recompute_j(base_area, base_delay, deliv_area, deliv_delay, is_gold)
            if archived_j is not None:
                j_diff = abs(recomp_j - float(archived_j))
        except ValueError:
            recomp_j = None

    param_checks = summary.get("parameter_checks") or []
    has_params = bool(param_checks)
    winning_attempt = next((a for a in attempts if a.get("passed")), None)
    param_results = winning_attempt.get("parameter_results", []) if winning_attempt else []
    valid_param_defs = [p for p in param_checks if p.get("status") == "valid"]
    param_cov_ok: bool | None = None
    if has_params and not is_gold:
        param_cov_ok = covered(param_results)

    events = summary.get("events") or []
    rejected_attempts = sum(1 for a in attempts if not a.get("passed"))
    illegal_delivery = bool(
        verdict.get("overall_status") not in {"PASS", "FALLBACK_GOLD"}
        or (not is_gold and has_params and not param_cov_ok)
    )
    solver_timeouts = 0
    for ev in events:
        checks = ev.get("checks") or {}
        for _, v in checks.items():
            st = v[0] if isinstance(v, list) and v else (v.get("status") if isinstance(v, dict) else "")
            if st == "TIMEOUT":
                solver_timeouts += 1

    # Attempt to inspect llm_logs for truncation telemetry if present
    llm_dir = wd / "llm_logs"
    patch_calls = 0
    patch_trunc = 0
    gen_trunc = 0
    if llm_dir.is_dir():
        for lf in llm_dir.glob("*.txt"):
            txt = lf.read_text(encoding="utf-8", errors="replace")
            head = txt.split("\n---\n", 1)[0]
            if "patch" in lf.name:
                patch_calls += 1
                if "finish=length" in head or "finish_reason=length" in head:
                    patch_trunc += 1
            elif "gen" in lf.name:
                if "finish=length" in head or "finish_reason=length" in head:
                    gen_trunc += 1

    tokens = summary.get("tokens") or {}
    p_tok = int(tokens.get("prompt_tokens", 0) or 0)
    c_tok = int(tokens.get("completion_tokens", 0) or 0)
    t_tok = int(tokens.get("total_tokens", row.get("tokens", p_tok + c_tok)) or 0)
    est_cost = float(tokens.get("est_cost_cny", (p_tok * 2 + c_tok * 8) / 1_000_000.0) or 0.0)
    tk = _task_key(row)
    task_ledger = ledger["by_task"].get(tk)

    return {
        "row": row,
        "summary": summary,
        "workdir": wd,
        "is_gold": is_gold,
        "gold_reason": summary.get("gold_reason") or ("quarantined" if is_gold and attempts else ("no_improvement" if is_gold else None)),
        "base_area": base_area,
        "base_delay": base_delay,
        "deliv_area": deliv_area,
        "deliv_delay": deliv_delay,
        "archived_j": archived_j,
        "recomp_j": recomp_j,
        "j_diff": j_diff,
        "rounds": summary.get("rounds_executed"),
        "stop_reason": summary.get("stop_reason", row.get("reason", "缺失")),
        "scope": verdict.get("proof_scope", row.get("scope", "缺失")),
        "verify_status": verdict.get("verify_status", "缺失"),
        "overall_status": verdict.get("overall_status", "缺失"),
        "attempts": attempts,
        "rejected_attempts": rejected_attempts,
        "has_params": has_params,
        "valid_param_defs": valid_param_defs,
        "param_results": param_results,
        "param_cov_ok": param_cov_ok,
        "illegal_delivery": illegal_delivery,
        "failures": row.get("failures") or {},
        "solver_timeouts": solver_timeouts,
        "patch_calls": patch_calls,
        "patch_trunc": patch_trunc,
        "gen_trunc": gen_trunc,
        "rtl_hash": _sha256_file(wd / "optimized.v"),
        "prompt_tokens": p_tok,
        "completion_tokens": c_tok,
        "total_tokens": t_tok,
        "elapsed": float(summary.get("elapsed_seconds", row.get("elapsed", 0.0)) or 0.0),
        "est_cost_cny": est_cost,
        "ledger_cost_cny": (task_ledger["settled_micro"] / 1_000_000.0) if task_ledger else None,
        "ledger_reserved_cny": (task_ledger["reserved_micro"] / 1_000_000.0) if task_ledger else 0.0,
        "events": events,
    }


def _verdict_label(cond: bool | None) -> str:
    if cond is None:
        return "证据不足"
    return "达标" if cond else "未达标"


def generate_report(run_dir: Path, out_md: Path) -> Path:
    """Audit a paired run directory, write pairs.csv and a full Markdown report."""
    run_dir = run_dir.resolve()
    manifest = json.loads((run_dir / "manifest.json").read_text(encoding="utf-8"))
    results = json.loads((run_dir / "results.json").read_text(encoding="utf-8"))
    rows: list[dict[str, Any]] = results.get("rows", [])
    ledger = reconcile_ledger(run_dir / "calls.jsonl")

    complete_pairs = grouped(rows)
    incomplete_pairs = collect_incomplete_pairs(rows)
    audits: dict[tuple[Any, ...], dict[str, Any]] = {
        _task_key(r): _extract_case_audit(r, run_dir, ledger) for r in rows
    }

    # Write pairs.csv
    pairs_csv = run_dir / "pairs.csv"
    fieldnames = [
        "exp", "suite", "case", "repeat",
        "d_j", "v23_j", "delta_j",
        "d_area", "v23_area", "d_delay", "v23_delay",
        "d_tokens", "v23_tokens", "d_elapsed", "v23_elapsed",
        "d_rounds", "v23_rounds", "d_gold", "v23_gold",
        "d_stop", "v23_stop", "d_scope", "v23_scope",
        "complete_pair",
    ]
    all_pks = sorted(set(complete_pairs.keys()) | {(p["exp"], p["suite"], p["case"], p["repeat"]) for p in incomplete_pairs})
    inc_map = {(p["exp"], p["suite"], p["case"], p["repeat"]): p for p in incomplete_pairs}
    with pairs_csv.open("w", encoding="utf-8", newline="\n") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames, lineterminator="\n")
        writer.writeheader()
        for pk in all_pks:
            is_comp = pk in complete_pairs
            sides = complete_pairs[pk] if is_comp else inc_map[pk]["sides"]
            s0, s1 = _expected_sides(pk[0])
            a0 = audits.get(_task_key(sides[s0])) if s0 in sides else None
            a1 = audits.get(_task_key(sides[s1])) if s1 in sides else None
            j0 = a0["recomp_j"] if a0 and a0["recomp_j"] is not None else (_row_score(sides[s0]) if s0 in sides else None)
            j1 = a1["recomp_j"] if a1 and a1["recomp_j"] is not None else (_row_score(sides[s1]) if s1 in sides else None)
            delta = (float(j1) - float(j0)) if (j0 is not None and j1 is not None) else None
            writer.writerow(
                {
                    "exp": pk[0],
                    "suite": pk[1],
                    "case": pk[2],
                    "repeat": pk[3],
                    "d_j": _fmt(j0),
                    "v23_j": _fmt(j1),
                    "delta_j": _fmt(delta),
                    "d_area": _fmt(a0["deliv_area"], 3) if a0 else "",
                    "v23_area": _fmt(a1["deliv_area"], 3) if a1 else "",
                    "d_delay": _fmt(a0["deliv_delay"], 2) if a0 else "",
                    "v23_delay": _fmt(a1["deliv_delay"], 2) if a1 else "",
                    "d_tokens": a0["total_tokens"] if a0 else "",
                    "v23_tokens": a1["total_tokens"] if a1 else "",
                    "d_elapsed": _fmt(a0["elapsed"], 3) if a0 else "",
                    "v23_elapsed": _fmt(a1["elapsed"], 3) if a1 else "",
                    "d_rounds": a0["rounds"] if a0 and a0["rounds"] is not None else "",
                    "v23_rounds": a1["rounds"] if a1 and a1["rounds"] is not None else "",
                    "d_gold": a0["is_gold"] if a0 else "",
                    "v23_gold": a1["is_gold"] if a1 else "",
                    "d_stop": a0["stop_reason"] if a0 else "",
                    "v23_stop": a1["stop_reason"] if a1 else "",
                    "d_scope": a0["scope"] if a0 else "",
                    "v23_scope": a1["scope"] if a1 else "",
                    "complete_pair": is_comp,
                }
            )

    # Suite metrics for acceptance table
    def _suite_repeats(exp: str, suite: str, variant: str) -> dict[int, list[dict[str, Any]]]:
        by_r: dict[int, list[dict[str, Any]]] = defaultdict(list)
        for pk, sides in complete_pairs.items():
            if pk[0] == exp and pk[1] == suite and variant in sides:
                by_r[pk[3]].append(audits[_task_key(sides[variant])])
        return dict(sorted(by_r.items()))

    pub_v23 = _suite_repeats("A", "public", "V23")
    pub_d = _suite_repeats("A", "public", "D")
    sim_v23 = _suite_repeats("A", "hidden_sim", "V23")
    sim_d = _suite_repeats("A", "hidden_sim", "D")
    blind_v23 = _suite_repeats("B", "blind", "V23")
    blind_d = _suite_repeats("B", "blind", "D")

    illegal_count = sum(1 for a in audits.values() if a["illegal_delivery"])
    param_non_gold = [a for a in audits.values() if a["has_params"] and not a["is_gold"]]
    param_pass_all = all(bool(a["param_cov_ok"]) for a in param_non_gold) if param_non_gold else True
    max_cost_cap = float(manifest.get("max_cost_cny", 10.0))

    # Public 8 checks
    pub_ok: bool | None = None
    pub_eff_ok: bool | None = None
    if pub_v23 and all(len(v) == 8 for v in pub_v23.values()):
        pub_ok = all(
            sum(not a["is_gold"] for a in lst) >= 7
            and statistics.mean(a["recomp_j"] if a["recomp_j"] is not None else 0.8 for a in lst) <= 0.720
            for lst in pub_v23.values()
        )
        eff_checks = []
        for r_idx, lst in pub_v23.items():
            dlst = pub_d.get(r_idx, [])
            if len(dlst) != 8:
                eff_checks.append(None)
                continue
            v_tok = sum(a["total_tokens"] for a in lst)
            d_tok = sum(a["total_tokens"] for a in dlst)
            v_sec = sum(a["elapsed"] for a in lst)
            d_sec = sum(a["elapsed"] for a in dlst)
            v_mj = statistics.mean(a["recomp_j"] if a["recomp_j"] is not None else 0.8 for a in lst)
            d_mj = statistics.mean(a["recomp_j"] if a["recomp_j"] is not None else 0.8 for a in dlst)
            eff_checks.append(
                v_tok <= 145_000
                and (d_tok > 0 and (d_tok - v_tok) / d_tok >= 0.30)
                and (d_sec > 0 and (d_sec - v_sec) / d_sec >= 0.20)
                and v_mj <= d_mj
            )
        pub_eff_ok = None if (not eff_checks or any(x is None for x in eff_checks)) else all(eff_checks)

    sim_ok: bool | None = None
    if sim_v23 and all(len(v) == 4 for v in sim_v23.values()):
        sim_ok = all(
            sum(not a["is_gold"] for a in lst) >= 3
            and statistics.mean(a["recomp_j"] if a["recomp_j"] is not None else 0.8 for a in lst) <= 0.760
            for lst in sim_v23.values()
        )

    blind_ok: bool | None = None
    if blind_v23 and all(len(v) == 4 for v in blind_v23.values()):
        all_b = [a for lst in blind_v23.values() for a in lst]
        blind_ok = not any(
            a["row"].get("interrupted") or a["illegal_delivery"] or "timeout" in str(a["stop_reason"]).lower()
            for a in all_b
        )

    cost_ok: bool | None = (ledger["total_committed_cny"] <= max_cost_cap) if ledger["exists"] else None
    compliance_ok = (illegal_count == 0 and param_pass_all and not incomplete_pairs) if rows else None

    md: list[str] = [
        f"# RTL 优化 Agent v2.3 配对评测报告",
        "",
        f"- 运行目录：`{run_dir}`",
        f"- 模式：`{manifest.get('mode')}` · 并发：`jobs={manifest.get('jobs')}` · 预算上限：`¥{max_cost_cap:.2f}`",
        f"- 完成状态：`complete={results.get('complete')}` · 任务行：`{len(rows)}` · 完整配对：`{len(complete_pairs)}` · 残缺配对：`{len(incomplete_pairs)}`",
        f"- 墙钟时间：`{_fmt(results.get('wall'), 3)}s` · 离线门禁记录：`{manifest.get('passed', '缺失')}`",
        f"- 原始证据：`manifest.json`、`results.json`、`calls.jsonl`、`pairs.csv`、逐题 `summary.json`",
        "",
        "## 1. 快照与只读输入完整性",
        "",
        *_snapshot_status(),
        "",
        "## 2. 验收口径总表",
        "",
        "| 项目 | 结论 | 实测摘要 |",
        "| :--- | :---: | :--- |",
        f"| 合规 | {_verdict_label(compliance_ok)} | 非法交付={illegal_count}；参数化非Gold全过={param_pass_all} ({sum(bool(a['param_cov_ok']) for a in param_non_gold)}/{len(param_non_gold)}) |",
        f"| 公开 8 题 | {_verdict_label(pub_ok)} | 完整重复数={len(pub_v23)}（目标：每次 ≥7/8、均值 ≤0.720、冲刺 ≤0.705） |",
        f"| 原模拟 4 题 | {_verdict_label(sim_ok)} | 完整重复数={len(sim_v23)}（目标：每次 ≥3/4、均值 ≤0.760） |",
        f"| 盲测 4 题 | {_verdict_label(blind_ok)} | 完整重复数={len(blind_v23)}（目标：崩溃/失控超时/非法交付均为 0） |",
        f"| 公开效率 | {_verdict_label(pub_eff_ok)} | 目标：≤145,000 Token、相对同批 D 降 ≥30%、累计用时降 ≥20%、均值不退化 |",
        f"| 费用 | {_verdict_label(cost_ok)} | 已结算 ¥{ledger['spent_cny']:.5f} + 待核预留 ¥{ledger['reserved_cny']:.5f} = ¥{ledger['total_committed_cny']:.5f} / ¥{max_cost_cap:.2f} |",
        "",
        "## 3. 分套重复汇总与配对统计",
        "",
    ]

    for exp, suite, title in [
        ("A", "public", "实验 A · 公开 8 题"),
        ("A", "hidden_sim", "实验 A · 原模拟 4 题"),
        ("B", "blind", "实验 B · 盲测 4 题"),
    ]:
        pks = sorted(pk for pk in complete_pairs if pk[0] == exp and pk[1] == suite)
        md.append(f"### {title}")
        md.append("")
        if not pks:
            md.append("无完整配对。")
            md.append("")
            continue
        repeats = sorted({pk[3] for pk in pks})
        md.append("| 重复 | 版本 | 题数 | 优化率 | 均值 J | 中位 J | 最差 J | 总 Token | 累计秒数 |")
        md.append("| :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |")
        for r_idx in repeats:
            for v in ("D", "V23"):
                sub = [audits[_task_key(complete_pairs[pk][v])] for pk in pks if pk[3] == r_idx]
                js = [a["recomp_j"] if a["recomp_j"] is not None else 0.8 for a in sub]
                opt_n = sum(not a["is_gold"] for a in sub)
                md.append(
                    f"| {r_idx} | {v} | {len(sub)} | {_ratio_str(opt_n, len(sub))} | "
                    f"{statistics.mean(js):.5f} | {statistics.median(js):.5f} | {max(js):.5f} | "
                    f"{sum(a['total_tokens'] for a in sub)} | {sum(a['elapsed'] for a in sub):.2f} |"
                )
        deltas = []
        wins = ties = losses = 0
        for pk in pks:
            jd = audits[_task_key(complete_pairs[pk]["D"])]["recomp_j"]
            jv = audits[_task_key(complete_pairs[pk]["V23"])]["recomp_j"]
            if jd is None or jv is None:
                continue
            d = jv - jd
            deltas.append(d)
            if d < -1e-6:
                wins += 1
            elif d > 1e-6:
                losses += 1
            else:
                ties += 1
        if deltas:
            md.append("")
            md.append(
                f"完整配对 `{len(deltas)}` 对（V23 − D）：均值 `{statistics.mean(deltas):+.5f}`、"
                f"中位 `{statistics.median(deltas):+.5f}`、最差 `{max(deltas):+.5f}`、胜/平/负 `{wins}/{ties}/{losses}`。"
            )
        md.append("")

    # Optional C section
    c_pks = sorted(pk for pk in complete_pairs if pk[0] == "C")
    if c_pks:
        md.extend(["### 实验 C · 模型规划对照（`--model-plans`）", ""])
        md.append("| 重复 | 题目 | off J | on J | ΔJ | off 证明 | on 证明 |")
        md.append("| :---: | :--- | :---: | :---: | :---: | :--- | :--- |")
        for pk in c_pks:
            a_off = audits[_task_key(complete_pairs[pk][False])]
            a_on = audits[_task_key(complete_pairs[pk][True])]
            jo, jn = a_off["recomp_j"], a_on["recomp_j"]
            d = (jn - jo) if (jo is not None and jn is not None) else None
            md.append(f"| {pk[3]} | `{pk[2]}` | {_fmt(jo)} | {_fmt(jn)} | {_fmt(d)} | `{a_off['scope']}` | `{a_on['scope']}` |")
        md.append("")

    # Incomplete pairs
    md.extend(["### 残缺/中断配对", ""])
    if not incomplete_pairs:
        md.append("无残缺配对。")
    else:
        md.append("| 实验 | 套件 | 题目 | 重复 | 原因 | 已发生估算费用 |")
        md.append("| :---: | :---: | :--- | :---: | :--- | :---: |")
        for p in incomplete_pairs:
            cost_sum = 0.0
            for side in p["sides"].values():
                a = audits.get(_task_key(side))
                if a:
                    cost_sum += a["ledger_cost_cny"] if a["ledger_cost_cny"] is not None else a["est_cost_cny"]
            md.append(
                f"| {p['exp']} | {p['suite']} | `{p['case']}` | {p['repeat']} | "
                f"{'; '.join(p['reasons'])} | ¥{cost_sum:.5f} |"
            )
    md.append("")

    # case2/4/7 focus
    md.extend(["## 4. `case2` / `case4` / `case7` 逐次追踪", ""])
    focus = [
        a for a in audits.values()
        if a["row"]["suite"] == "public" and a["row"]["case"] in {"case2", "case4", "case7"}
    ]
    if focus:
        md.append("| 题目 | 重复 | 版本 | 重算 J | Gold/回滚 | 终审尝试/否决 | 证明范围 |")
        md.append("| :--- | :---: | :---: | :---: | :---: | :---: | :--- |")
        for a in sorted(focus, key=lambda x: (x["row"]["case"], x["row"]["repeat"], str(_side_key(x["row"])))):
            md.append(
                f"| `{a['row']['case']}` | {a['row']['repeat']} | {_side_key(a['row'])} | {_fmt(a['recomp_j'])} | "
                f"{a['is_gold']} ({a['gold_reason'] or '-'}) | {len(a['attempts'])}/{a['rejected_attempts']} | `{a['scope']}` |"
            )
    else:
        md.append("无相关记录。")
    md.append("")

    # Public efficiency
    md.extend(["## 5. 公开 8 题效率对比", ""])
    md.append(f"历史 D 参照：`{HIST_D_PUBLIC_TOKENS}` Token、`{HIST_D_PUBLIC_SECONDS:.3f}s`、平均 J `{HIST_D_PUBLIC_MEAN_J:.5f}`（合计 `{HIST_D_PUBLIC_SUM_J:.5f}`）。")
    md.append("")
    if pub_v23:
        md.append("| 重复 | D Token | V23 Token | Token 降幅 | D 秒 | V23 秒 | 耗时降幅 | D 均值 J | V23 均值 J |")
        md.append("| :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |")
        for r_idx, vlst in pub_v23.items():
            dlst = pub_d.get(r_idx, [])
            vt = sum(a["total_tokens"] for a in vlst)
            dt = sum(a["total_tokens"] for a in dlst)
            vs = sum(a["elapsed"] for a in vlst)
            ds = sum(a["elapsed"] for a in dlst)
            vj = statistics.mean(a["recomp_j"] if a["recomp_j"] is not None else 0.8 for a in vlst)
            dj = statistics.mean(a["recomp_j"] if a["recomp_j"] is not None else 0.8 for a in dlst) if dlst else None
            t_drop = f"{(dt - vt) / dt * 100.0:+.2f}%" if dt else "N/A"
            s_drop = f"{(ds - vs) / ds * 100.0:+.2f}%" if ds else "N/A"
            md.append(f"| {r_idx} | {dt} | {vt} | {t_drop} | {ds:.2f} | {vs:.2f} | {s_drop} | {_fmt(dj)} | {vj:.5f} |")
    else:
        md.append("无完整公开 8 题配对。")
    md.append("")

    # Blind 4 telemetry
    md.extend(["## 6. 盲测 4 题遥测", ""])
    all_blind = [a for a in audits.values() if a["row"]["suite"] == "blind"]
    if all_blind:
        md.append("| 版本 | 题数 | 优化率 | 崩溃/中断 | 非法交付 | 补丁截断/调用 | 生成截断 | 求解器超时 | 降级(非PROVEN) | Token | 秒 |")
        md.append("| :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |")
        for v in ("D", "V23"):
            sub = [a for a in all_blind if a["row"]["variant"] == v]
            if not sub:
                continue
            opt_n = sum(not a["is_gold"] for a in sub)
            crashes = sum(bool(a["row"].get("interrupted")) for a in sub)
            illegals = sum(a["illegal_delivery"] for a in sub)
            pc = sum(a["patch_calls"] for a in sub)
            pt = sum(a["patch_trunc"] for a in sub)
            gt = sum(a["gen_trunc"] for a in sub)
            to = sum(a["solver_timeouts"] for a in sub)
            dg = sum(a["verify_status"] not in {"PROVEN", "缺失"} for a in sub)
            md.append(
                f"| {v} | {len(sub)} | {_ratio_str(opt_n, len(sub))} | {crashes} | {illegals} | "
                f"{_ratio_str(pt, pc)} | {gt} | {to} | {dg} | "
                f"{sum(a['total_tokens'] for a in sub)} | {sum(a['elapsed'] for a in sub):.2f} |"
            )
    else:
        md.append("无盲测记录。")
    md.append("")

    # Per-case audit table
    md.extend(["## 7. 逐题审计明细", ""])
    md.append("| 实验/套件/题/重/版 | 重算 J | 归档差 | 面积 | 时延 | 轮数 | 终止原因 | Gold/原因 | 终审尝试/否决 | 参数覆盖 | 失败类 | RTL SHA256 |")
    md.append("| :--- | :---: | :---: | :---: | :---: | :---: | :--- | :--- | :---: | :--- | :--- | :--- |")
    for tk in sorted(audits):
        a = audits[tk]
        r = a["row"]
        p_desc = "-"
        if a["has_params"]:
            if a["is_gold"]:
                p_desc = f"Gold自检({len(a['valid_param_defs'])}有效)"
            else:
                ok_n = sum(p.get("status") in {"PROVEN", "BOUNDED_PASS"} for p in a["param_results"])
                p_desc = f"{ok_n}/{len(a['param_results'])}"
        f_desc = ",".join(f"{k}:{v}" for k, v in sorted(a["failures"].items())) or "-"
        md.append(
            f"| `{r['exp']}/{r['suite']}/{r['case']}/r{r['repeat']}/{_side_key(r)}` | {_fmt(a['recomp_j'])} | "
            f"{_fmt(a['j_diff'], 6)} | {_fmt(a['deliv_area'], 3)} | {_fmt(a['deliv_delay'], 2)} | "
            f"{_fmt(a['rounds'], 0)} | `{a['stop_reason']}` | {a['is_gold']}/{a['gold_reason'] or '-'} | "
            f"{len(a['attempts'])}/{a['rejected_attempts']} | {p_desc} | {f_desc} | `{a['rtl_hash']}` |"
        )
    md.append("")

    # Per-round trajectory table
    md.extend(["## 8. 逐轮轨迹明细", ""])
    md.append("| 任务 | 轮 | 父本 | 策略 | 检查 | 失败类 | 本轮调用 | 累计Token(in/out) | 秒 | 停止/原因 |")
    md.append("| :--- | :---: | :--- | :--- | :--- | :--- | :---: | :---: | :---: | :--- |")
    has_events = False
    for tk in sorted(audits):
        a = audits[tk]
        r = a["row"]
        label = f"{r['exp']}/{r['suite']}/{r['case']}/r{r['repeat']}/{_side_key(r)}"
        for ev in a["events"]:
            has_events = True
            checks = ",".join(f"{k}:{v[0]}" if isinstance(v, list) else f"{k}:{v}" for k, v in (ev.get("checks") or {}).items()) or "缺失"
            ctok = ev.get("cumulative_tokens")
            ctok_s = f"{ctok[0]}/{ctok[1]}" if isinstance(ctok, list) and len(ctok) == 2 else "缺失"
            md.append(
                f"| `{label}` | {ev.get('round', '缺失')} | `{ev.get('parent', '缺失')}` | `{ev.get('strategy', ev.get('kind', '缺失'))}` | "
                f"{checks} | {ev.get('failure', '-')} | {ev.get('round_calls', '缺失')} | {ctok_s} | "
                f"{_fmt(ev.get('elapsed'), 2)} | {ev.get('stop', '-')} |"
            )
    if not has_events:
        md.append("| - | - | - | - | - | - | - | - | - | 无逐轮事件 |")
    md.append("")

    # Ledger reconciliation
    sum_req_cny = sum(ledger["request_costs_micro"]) / 1_000_000.0
    sum_case_est_cny = sum(a["est_cost_cny"] for a in audits.values())
    diff_cny = sum_req_cny - sum_case_est_cny
    md.extend([
        "## 9. 账本与费用核对",
        "",
        f"- 账本存在：`{ledger['exists']}` · 熔断状态：`{ledger['halted']}`（原因：{', '.join(ledger['halt_reasons']) or '无'}）",
        f"- 物理请求数：总计 `{ledger['total_requests']}`、已结算 `{ledger['settled_requests']}`、在途/待核 `{ledger['total_requests'] - ledger['settled_requests']}`",
        f"- 逐请求已结算合计：`¥{sum_req_cny:.6f}`（整数微元 `{ledger['settled_micro']}`）",
        f"- 在途/待核预留：`¥{ledger['reserved_cny']:.6f}`（整数微元 `{ledger['reserved_micro']}`）",
        f"- 逐题 `summary.json` 估算合计：`¥{sum_case_est_cny:.6f}`",
        f"- 账本 − 逐题估算差额：`¥{diff_cny:+.6f}`",
        f"- 总承诺费用（已结算 + 待核预留）：`¥{ledger['total_committed_cny']:.6f}` / 上限 `¥{max_cost_cap:.2f}`",
        "- 口径说明：以上金额均为按仓库单价（输入 ¥2/M、输出 ¥8/M）基于 `usage` 估算，服务商实际账单以控制台扣费为准。",
        "",
        "## 10. 风险与后续动作",
        "",
        "- 两次重复仅用于工程筛查；正式结论需结合更多重复与完整配对。",
        "- `BOUNDED_PASS` 仅代表声明深度内有效，不可外推为无界证明。",
        "- 若存在残缺配对或待核预留，须先排查原因与账本差额，不得跨批合并或补零。",
        "",
    ])

    out_md.parent.mkdir(parents=True, exist_ok=True)
    out_md.write_text("\n".join(md), encoding="utf-8", newline="\n")
    return out_md


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run", type=Path, required=True, help="Run directory containing manifest.json/results.json")
    parser.add_argument("--out", type=Path, required=True, help="Output Markdown report path")
    args = parser.parse_args()
    out = generate_report(args.run, args.out)
    print(f"Wrote report: {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
