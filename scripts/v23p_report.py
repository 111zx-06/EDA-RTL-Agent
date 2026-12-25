"""Paired v2.3+ (V23P vs V23) evaluation report generator and audit script."""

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
from scripts.v23_report import covered, recompute_j, reconcile_ledger
from scripts.v23p_matrix import TREES, directory

FOCUS_CASES = ("case2", "case5", "case6", "opcode_mac", "protocol_arbiter")
HIST_V23_RUN = REPO_ROOT / "output/v23_live_paired"


def _row_score(row: dict[str, Any]) -> float | None:
    return row.get("score") if "score" in row else row.get("j")


def _task_key(row: dict[str, Any]) -> tuple[Any, ...]:
    return (row["exp"], row["suite"], row["case"], row["repeat"], row["variant"])


def _pair_key(row: dict[str, Any]) -> tuple[Any, ...]:
    return (row["exp"], row["suite"], row["case"], row["repeat"])


def _pct(base: float | None, cur: float | None) -> float | None:
    if base in (None, 0) or cur is None:
        return None
    return (float(cur) - float(base)) / float(base) * 100.0


def _fmt(val: Any, digits: int = 5) -> str:
    if val is None or val == "":
        return "缺失"
    if isinstance(val, bool):
        return "true" if val else "false"
    if isinstance(val, float):
        return f"{val:.{digits}f}"
    return str(val)


def _fmt_pct(val: float | None) -> str:
    return "N/A" if val is None else f"{val:+.2f}%"


def _ratio(num: int, den: int) -> str:
    if den == 0:
        return "N/A (0/0)"
    return f"{num}/{den} ({num / den * 100.0:.1f}%)"


def _sha256_file(path: Path) -> str:
    if not path.is_file():
        return "缺失"
    return hashlib.sha256(path.read_bytes()).hexdigest()[:16]


def grouped_pairs(
    rows: list[dict[str, Any]],
) -> tuple[dict[tuple[Any, ...], dict[str, dict[str, Any]]], list[dict[str, Any]]]:
    seen: set[tuple[Any, ...]] = set()
    buckets: dict[tuple[Any, ...], dict[str, dict[str, Any]]] = defaultdict(dict)
    for row in rows:
        tk = _task_key(row)
        if tk in seen:
            raise ValueError(f"Duplicate task key: {tk}")
        seen.add(tk)
        buckets[_pair_key(row)][row["variant"]] = row

    complete: dict[tuple[Any, ...], dict[str, dict[str, Any]]] = {}
    incomplete: list[dict[str, Any]] = []
    for pk in sorted(buckets):
        sides = buckets[pk]
        r0, r1 = sides.get("V23"), sides.get("V23P")
        reasons = []
        if r0 is None:
            reasons.append("missing_V23")
        elif r0.get("interrupted") or _row_score(r0) is None:
            reasons.append(f"V23:{r0.get('reason') or 'interrupted'}")
        if r1 is None:
            reasons.append("missing_V23P")
        elif r1.get("interrupted") or _row_score(r1) is None:
            reasons.append(f"V23P:{r1.get('reason') or 'interrupted'}")
        if reasons:
            incomplete.append(
                dict(exp=pk[0], suite=pk[1], case=pk[2], repeat=pk[3], sides=sides, reasons=reasons)
            )
        else:
            complete[pk] = sides
    return complete, incomplete


def _inspect_case_features(wd: Path, summary: dict[str, Any]) -> dict[str, Any]:
    events = summary.get("events") or []
    history = summary.get("sliding_history") or []
    pool_file = wd / "pool_state.json"
    pool = json.loads(pool_file.read_text(encoding="utf-8")) if pool_file.is_file() else {}
    cands = pool.get("candidates") or {}
    llm_dir = wd / "llm_logs"

    # 1. pareto_repair
    pr_events = []
    for ev in events:
        if ev.get("kind") == "attempt" and ev.get("strategy") in {"pareto_repair_delay", "pareto_repair_area"}:
            dec = ev.get("decision") or {}
            pr_events.append(
                dict(
                    round=ev.get("round"),
                    strategy=ev.get("strategy"),
                    parent=ev.get("parent"),
                    score_j=ev.get("score_j"),
                    status=dec.get("status"),
                )
            )

    # 2. block_patch (parent >= 120 lines and round >= 2 or repair/polish)
    bp_enabled = 0
    bp_sr_emitted = 0
    bp_sr_trunc = 0
    bp_sr_fail = 0
    bp_sr_ok = 0
    bp_rounds: list[dict[str, Any]] = []
    for ev in events:
        if ev.get("kind") != "attempt" or ev.get("mode") == "structure" or ev.get("local"):
            continue
        parent_id = ev.get("parent")
        parent_rtl = (cands.get(parent_id) or {}).get("rtl_path")
        line_count = None
        if parent_rtl and Path(parent_rtl).is_file():
            line_count = len(Path(parent_rtl).read_text(encoding="utf-8-sig").splitlines())
        rnum = ev.get("round")
        strat = ev.get("strategy")
        eligible = (
            line_count is not None
            and line_count >= 120
            and (
                (rnum is not None and rnum >= 2)
                or strat in {"pareto_repair_delay", "pareto_repair_area", "critical_path_polish"}
            )
        )
        gen_logs = sorted(llm_dir.glob(f"r{rnum}_gen*.txt")) if llm_dir.is_dir() else []
        sr_emitted = False
        sr_trunc = False
        for gf in gen_logs:
            txt = gf.read_text(encoding="utf-8", errors="replace")
            head = txt.split("\n---\n", 1)[0]
            if "<<<<<<< SEARCH" in txt:
                sr_emitted = True
            if "finish_reason=length" in head or "finish=length" in head:
                sr_trunc = True
        if eligible:
            bp_enabled += 1
            status = str((ev.get("decision") or {}).get("status", ""))
            if sr_emitted:
                bp_sr_emitted += 1
            if sr_trunc:
                bp_sr_trunc += 1
            if status in {"PARSE_ERROR", "PATCH_PARSE_ERROR", "PATCH_APPLY_FAIL", "PATCH_TRUNCATED"}:
                bp_sr_fail += 1
            elif status and not status.startswith("FAIL("):
                bp_sr_ok += 1
            bp_rounds.append(
                dict(
                    round=rnum,
                    strategy=strat,
                    parent_lines=line_count,
                    sr_emitted=sr_emitted,
                    sr_trunc=sr_trunc,
                    status=status,
                )
            )

    # 3. sync_reset_xz_guard
    xz_hits = []
    for ev in events:
        chks = ev.get("checks") or {}
        if "sync_reset_xz_guard" in chks:
            res = chks["sync_reset_xz_guard"]
            st = res[0] if isinstance(res, list) and res else str(res)
            xz_hits.append(dict(kind=ev.get("kind"), round=ev.get("round"), repair=ev.get("repair"), status=st))
    xz_verify_dirs = (
        sorted(str(p.relative_to(wd)) for p in (wd / "verify").rglob("sync_reset_xz"))
        if (wd / "verify").is_dir()
        else []
    )
    xz_final_dirs = (
        sorted(str(p.relative_to(wd)) for p in (wd / "final_verify").rglob("sync_reset_xz"))
        if (wd / "final_verify").is_dir()
        else []
    )

    # 4. bounded_4state_k10 fallback
    k10_scopes = []
    for ev in events:
        sc = str(ev.get("scope") or "")
        if "bounded_4state_k10" in sc or "target_k12_timeout" in sc:
            k10_scopes.append(dict(round=ev.get("round"), scope=sc))
    fv_scope = str((summary.get("final_verdict") or {}).get("proof_scope") or "")
    k10_final_scope = ("bounded_4state_k10" in fv_scope or "target_k12_timeout" in fv_scope)
    k10_ys_files = []
    for sub in ("verify", "final_verify"):
        base = wd / sub
        if not base.is_dir():
            continue
        for ys in sorted(base.rglob("l1_seq_4state_bmc.ys")):
            if "sat -verify -seq 10" in ys.read_text(encoding="utf-8", errors="replace"):
                k10_ys_files.append(str(ys.relative_to(wd)))

    # 5. dead_registers (bonus telemetry)
    gold_dead = ((cands.get("gold") or {}).get("bottleneck") or {}).get("dead_registers") or []

    # Truncation counts across all llm_logs
    patch_calls = patch_trunc = gen_calls = gen_trunc = 0
    if llm_dir.is_dir():
        for lf in llm_dir.glob("*.txt"):
            head = lf.read_text(encoding="utf-8", errors="replace").split("\n---\n", 1)[0]
            is_trunc = "finish=length" in head or "finish_reason=length" in head
            if "patch" in lf.name:
                patch_calls += 1
                if is_trunc:
                    patch_trunc += 1
            elif "gen" in lf.name:
                gen_calls += 1
                if is_trunc:
                    gen_trunc += 1

    return dict(
        pareto_repair=pr_events,
        block_patch=dict(
            enabled=bp_enabled,
            sr_emitted=bp_sr_emitted,
            sr_trunc=bp_sr_trunc,
            sr_fail=bp_sr_fail,
            sr_ok=bp_sr_ok,
            rounds=bp_rounds,
        ),
        sync_reset_xz_guard=dict(
            hits=xz_hits,
            verify_dirs=xz_verify_dirs,
            final_dirs=xz_final_dirs,
            status_counts=dict(Counter(h["status"] for h in xz_hits)),
        ),
        bounded_4state_k10=dict(
            triggered=bool(k10_scopes or k10_final_scope or k10_ys_files),
            event_hits=k10_scopes,
            final_scope_hit=k10_final_scope,
            ys_files=k10_ys_files,
        ),
        dead_registers_gold=gold_dead,
        patch_calls=patch_calls,
        patch_trunc=patch_trunc,
        gen_calls=gen_calls,
        gen_trunc=gen_trunc,
        history=history,
    )


def _extract_audit(row: dict[str, Any], run_dir: Path, ledger: dict[str, Any]) -> dict[str, Any]:
    wd = directory(run_dir, row)
    sf = wd / "summary.json"
    summary = json.loads(sf.read_text(encoding="utf-8")) if sf.is_file() else {}
    verdict = summary.get("final_verdict") or {}
    base = summary.get("baseline_metrics") or {}
    attempts = verdict.get("attempts") or []
    is_gold = bool(verdict.get("delivered_is_gold", row.get("gold", True)))
    base_area, base_delay = base.get("area_um2"), base.get("delay_ps")
    deliv_area, deliv_delay = verdict.get("area_um2"), verdict.get("delay_ps")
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
    param_cov_ok = covered(param_results) if (has_params and not is_gold) else None

    tokens = summary.get("tokens") or {}
    p_tok = int(tokens.get("prompt_tokens", 0) or 0)
    c_tok = int(tokens.get("completion_tokens", 0) or 0)
    t_tok = int(tokens.get("total_tokens", row.get("tokens", p_tok + c_tok)) or 0)
    est_cost = float(tokens.get("est_cost_cny", (p_tok * 2 + c_tok * 8) / 1_000_000.0) or 0.0)
    tk = _task_key(row)
    tl = ledger["by_task"].get(tk)

    feats = _inspect_case_features(wd, summary) if summary else {}
    rejected_attempts = sum(1 for a in attempts if not a.get("passed"))
    quarantined = bool(is_gold and attempts)

    return dict(
        row=row,
        summary=summary,
        workdir=wd,
        is_gold=is_gold,
        gold_reason=summary.get("gold_reason") or ("quarantined" if quarantined else ("no_improvement" if is_gold else None)),
        base_area=base_area,
        base_delay=base_delay,
        deliv_area=deliv_area,
        deliv_delay=deliv_delay,
        d_area_pct=_pct(base_area, deliv_area),
        d_delay_pct=_pct(base_delay, deliv_delay),
        archived_j=archived_j,
        recomp_j=recomp_j,
        j_diff=j_diff,
        rounds=summary.get("rounds_executed"),
        stop_reason=summary.get("stop_reason", row.get("reason", "缺失")),
        scope=verdict.get("proof_scope", row.get("scope", "缺失")),
        verify_status=verdict.get("verify_status", "缺失"),
        overall_status=verdict.get("overall_status", "缺失"),
        attempts=attempts,
        rejected_attempts=rejected_attempts,
        quarantined=quarantined,
        has_params=has_params,
        param_results=param_results,
        param_cov_ok=param_cov_ok,
        illegal_delivery=bool(
            verdict.get("overall_status") not in {"PASS", "FALLBACK_GOLD"}
            or (not is_gold and has_params and not param_cov_ok)
        ),
        failures=row.get("failures") or {},
        rtl_hash=_sha256_file(wd / "optimized.v"),
        prompt_tokens=p_tok,
        completion_tokens=c_tok,
        total_tokens=t_tok,
        elapsed=float(summary.get("elapsed_seconds", row.get("elapsed", 0.0)) or 0.0),
        est_cost_cny=est_cost,
        ledger_cost_cny=(tl["settled_micro"] / 1_000_000.0) if tl else None,
        events=summary.get("events") or [],
        features=feats,
    )


def _load_hist_d_public() -> list[dict[str, Any]]:
    rows = []
    for rep in (1, 2):
        rep_dir = HIST_V23_RUN / "public" / str(rep) / "D"
        if not rep_dir.is_dir():
            continue
        items = []
        for sf in sorted(rep_dir.glob("*/summary.json")):
            s = json.loads(sf.read_text(encoding="utf-8"))
            bm = s.get("baseline_metrics") or {}
            fv = s.get("final_verdict") or {}
            tok = s.get("tokens") or {}
            is_gold = bool(fv.get("delivered_is_gold", True))
            j = recompute_j(bm.get("area_um2"), bm.get("delay_ps"), fv.get("area_um2"), fv.get("delay_ps"), is_gold)
            items.append(
                dict(
                    case=sf.parent.name,
                    j=j,
                    is_gold=is_gold,
                    d_area_pct=_pct(bm.get("area_um2"), fv.get("area_um2")),
                    d_delay_pct=_pct(bm.get("delay_ps"), fv.get("delay_ps")),
                    prompt_tokens=int(tok.get("prompt_tokens", 0) or 0),
                    completion_tokens=int(tok.get("completion_tokens", 0) or 0),
                    total_tokens=int(tok.get("total_tokens", 0) or 0),
                    elapsed=float(s.get("elapsed_seconds", 0.0) or 0.0),
                )
            )
        if items:
            rows.append(
                dict(
                    repeat=rep,
                    n=len(items),
                    opt_n=sum(not x["is_gold"] for x in items),
                    mean_j=statistics.mean(x["j"] for x in items),
                    median_j=statistics.median(x["j"] for x in items),
                    worst_j=max(x["j"] for x in items),
                    mean_d_area=statistics.mean(x["d_area_pct"] for x in items if x["d_area_pct"] is not None),
                    mean_d_delay=statistics.mean(x["d_delay_pct"] for x in items if x["d_delay_pct"] is not None),
                    prompt_tokens=sum(x["prompt_tokens"] for x in items),
                    completion_tokens=sum(x["completion_tokens"] for x in items),
                    total_tokens=sum(x["total_tokens"] for x in items),
                    elapsed=sum(x["elapsed"] for x in items),
                )
            )
    return rows


def _snapshot_lines(manifest: dict) -> list[str]:
    lines = []
    for label, path in manifest.get("trees", TREES).items():
        tree = Path(path)
        if not (tree / "snapshot.json").is_file():
            lines.append(f"- `{label}` (`{tree}`): 缺失 snapshot.json")
            continue
        try:
            m = verify_snapshot(tree)
            if m["legacy_src_digest"] != manifest["sources"][label]:
                raise ValueError("Snapshot differs from batch manifest")
            lines.append(
                f"- `{label}` (`{tree}`): OK (`legacy_src_digest={m['legacy_src_digest'][:16]}...`, {len(m['files'])} 文件)"
            )
        except Exception as exc:
            lines.append(f"- `{label}` (`{tree}`): DRIFT/ERROR ({exc})")
    return lines


def _suite_stats(sub: list[dict[str, Any]]) -> dict[str, Any]:
    js = [a["recomp_j"] if a["recomp_j"] is not None else 0.8 for a in sub]
    da = [a["d_area_pct"] for a in sub if a["d_area_pct"] is not None]
    dd = [a["d_delay_pct"] for a in sub if a["d_delay_pct"] is not None]
    pc = sum(a["features"].get("patch_calls", 0) for a in sub)
    pt = sum(a["features"].get("patch_trunc", 0) for a in sub)
    gc = sum(a["features"].get("gen_calls", 0) for a in sub)
    gt = sum(a["features"].get("gen_trunc", 0) for a in sub)
    l_cost = [a["ledger_cost_cny"] for a in sub if a["ledger_cost_cny"] is not None]
    return dict(
        n=len(sub),
        opt_n=sum(not a["is_gold"] for a in sub),
        mean_j=statistics.mean(js) if js else None,
        median_j=statistics.median(js) if js else None,
        worst_j=max(js) if js else None,
        mean_d_area=statistics.mean(da) if da else None,
        mean_d_delay=statistics.mean(dd) if dd else None,
        prompt_tokens=sum(a["prompt_tokens"] for a in sub),
        completion_tokens=sum(a["completion_tokens"] for a in sub),
        total_tokens=sum(a["total_tokens"] for a in sub),
        elapsed=sum(a["elapsed"] for a in sub),
        est_cost=sum(l_cost) if len(l_cost) == len(sub) else sum(a["est_cost_cny"] for a in sub),
        patch_trunc=pt,
        patch_calls=pc,
        gen_trunc=gt,
        gen_calls=gc,
        rejected_attempts=sum(a["rejected_attempts"] for a in sub),
        quarantined=sum(a["quarantined"] for a in sub),
    )


def _wtl(complete_pairs: dict, pks: list[tuple], audits: dict) -> tuple[int, int, int, list[float]]:
    w = t = l = 0
    deltas: list[float] = []
    for pk in pks:
        jv = audits[_task_key(complete_pairs[pk]["V23"])]["recomp_j"]
        jp = audits[_task_key(complete_pairs[pk]["V23P"])]["recomp_j"]
        if jv is None or jp is None:
            continue
        d = jp - jv
        deltas.append(d)
        if d < -1e-6:
            w += 1
        elif d > 1e-6:
            l += 1
        else:
            t += 1
    return w, t, l, deltas


def generate_report(run_dir: Path, out_md: Path) -> Path:
    run_dir = run_dir.resolve()
    manifest = json.loads((run_dir / "manifest.json").read_text(encoding="utf-8"))
    results = json.loads((run_dir / "results.json").read_text(encoding="utf-8"))
    rows: list[dict[str, Any]] = results.get("rows", [])
    ledger = reconcile_ledger(run_dir / "calls.jsonl")
    complete_pairs, incomplete_pairs = grouped_pairs(rows)
    audits = {_task_key(r): _extract_audit(r, run_dir, ledger) for r in rows}

    # Write pairs.csv
    pairs_csv = run_dir / "pairs.csv"
    fieldnames = [
        "exp", "suite", "case", "repeat",
        "v23_j", "v23p_j", "delta_j",
        "v23_area", "v23p_area", "v23_delay", "v23p_delay",
        "v23_d_area_pct", "v23p_d_area_pct", "v23_d_delay_pct", "v23p_d_delay_pct",
        "v23_tokens", "v23p_tokens", "v23_elapsed", "v23p_elapsed",
        "v23_rounds", "v23p_rounds", "v23_gold", "v23p_gold",
        "v23_stop", "v23p_stop", "v23_scope", "v23p_scope",
        "complete_pair",
    ]
    inc_map = {(p["exp"], p["suite"], p["case"], p["repeat"]): p for p in incomplete_pairs}
    all_pks = sorted(set(complete_pairs.keys()) | set(inc_map.keys()))
    with pairs_csv.open("w", encoding="utf-8", newline="\n") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames, lineterminator="\n")
        writer.writeheader()
        for pk in all_pks:
            is_comp = pk in complete_pairs
            sides = complete_pairs[pk] if is_comp else inc_map[pk]["sides"]
            a0 = audits.get(_task_key(sides["V23"])) if "V23" in sides else None
            a1 = audits.get(_task_key(sides["V23P"])) if "V23P" in sides else None
            j0 = a0["recomp_j"] if a0 else None
            j1 = a1["recomp_j"] if a1 else None
            delta = (j1 - j0) if (j0 is not None and j1 is not None) else None
            writer.writerow(
                dict(
                    exp=pk[0], suite=pk[1], case=pk[2], repeat=pk[3],
                    v23_j=_fmt(j0), v23p_j=_fmt(j1), delta_j=_fmt(delta),
                    v23_area=_fmt(a0["deliv_area"], 3) if a0 else "",
                    v23p_area=_fmt(a1["deliv_area"], 3) if a1 else "",
                    v23_delay=_fmt(a0["deliv_delay"], 2) if a0 else "",
                    v23p_delay=_fmt(a1["deliv_delay"], 2) if a1 else "",
                    v23_d_area_pct=_fmt(a0["d_area_pct"], 2) if a0 else "",
                    v23p_d_area_pct=_fmt(a1["d_area_pct"], 2) if a1 else "",
                    v23_d_delay_pct=_fmt(a0["d_delay_pct"], 2) if a0 else "",
                    v23p_d_delay_pct=_fmt(a1["d_delay_pct"], 2) if a1 else "",
                    v23_tokens=a0["total_tokens"] if a0 else "",
                    v23p_tokens=a1["total_tokens"] if a1 else "",
                    v23_elapsed=_fmt(a0["elapsed"], 3) if a0 else "",
                    v23p_elapsed=_fmt(a1["elapsed"], 3) if a1 else "",
                    v23_rounds=a0["rounds"] if a0 and a0["rounds"] is not None else "",
                    v23p_rounds=a1["rounds"] if a1 and a1["rounds"] is not None else "",
                    v23_gold=a0["is_gold"] if a0 else "",
                    v23p_gold=a1["is_gold"] if a1 else "",
                    v23_stop=a0["stop_reason"] if a0 else "",
                    v23p_stop=a1["stop_reason"] if a1 else "",
                    v23_scope=a0["scope"] if a0 else "",
                    v23p_scope=a1["scope"] if a1 else "",
                    complete_pair=is_comp,
                )
            )

    max_cost_cap = float(manifest.get("max_cost_cny", 10.0))
    wall_s = float(results.get("wall", 0.0) or 0.0)
    throttle_events = results.get("throttle_events") or []

    md: list[str] = [
        f"# RTL 优化 Agent {manifest.get('candidate_label', 'v2.3+')}（V23P vs V23）同批配对评测报告",
        "",
        f"- 运行目录：`{run_dir}` · 模式：`{manifest.get('mode')}` · 初始并发：`jobs={manifest.get('jobs')}`（结束时 `active_jobs={results.get('active_jobs', manifest.get('jobs'))}`，降并发事件：`{len(throttle_events)}`）",
        f"- 固定配置：`deepseek-flash`、`reasoning_effort=none`、`INIT_BEAM_K=2`、`use_cache=False`、`DEEPSEEK_MAX_TOKENS=16384`、`VERILATOR_BIN=unset`",
        f"- 完成状态：`complete={results.get('complete')}` · 任务行：`{len(rows)}/56` · 完整配对：`{len(complete_pairs)}/28` · 残缺配对：`{len(incomplete_pairs)}`",
        f"- 端到端墙钟时间：**`{wall_s:.2f}s`** · 离线门禁：`{manifest.get('passed', '缺失')}`",
        f"- 账本费用：已结算 **`¥{ledger['spent_cny']:.5f}`** + 待核预留 `¥{ledger['reserved_cny']:.5f}` = `¥{ledger['total_committed_cny']:.5f}` / 上限 `¥{max_cost_cap:.2f}`（`halted={ledger['halted']}`）",
        "- 原始证据：`manifest.json`、`results.json`、`calls.jsonl`、`pairs.csv`、逐题 `summary.json`/`report.md`/`optimized.v`",
        "",
        "## 1. 快照完整性核查",
        "",
        *_snapshot_lines(manifest),
        "",
        "## 2. 按套件汇总（V23P vs V23 同批配对）",
        "",
    ]

    for exp, suite, title in [
        ("A", "public", "公开 8 题 (`public`)"),
        ("A", "hidden_sim", "自建模拟 4 题 (`hidden_sim`)"),
        ("B", "blind", "自建盲测 4 题 (`blind`)"),
    ]:
        pks = sorted(pk for pk in complete_pairs if pk[0] == exp and pk[1] == suite)
        md.append(f"### {title}")
        md.append("")
        if not pks:
            md.append("无完整配对。")
            md.append("")
            continue
        repeats = sorted({pk[3] for pk in pks})
        md.append(
            "| 重复 | 版本 | 题数 | 优化率 | 均值 J | 中位 J | 最差 J | 面积均变% | 延时均变% | Token (入/出/总) | 累计秒 | 费用 (¥) | 补丁截断率 | 生成截断率 | 终审否决/回滚 |"
        )
        md.append("| :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |")
        for r_idx in [*repeats, "汇总"]:
            for v in ("V23", "V23P"):
                sub = [
                    audits[_task_key(complete_pairs[pk][v])]
                    for pk in pks
                    if r_idx == "汇总" or pk[3] == r_idx
                ]
                st = _suite_stats(sub)
                md.append(
                    f"| {r_idx} | {v} | {st['n']} | {_ratio(st['opt_n'], st['n'])} | "
                    f"{_fmt(st['mean_j'])} | {_fmt(st['median_j'])} | {_fmt(st['worst_j'])} | "
                    f"{_fmt_pct(st['mean_d_area'])} | {_fmt_pct(st['mean_d_delay'])} | "
                    f"{st['prompt_tokens']}/{st['completion_tokens']}/{st['total_tokens']} | "
                    f"{st['elapsed']:.2f} | {st['est_cost']:.4f} | "
                    f"{_ratio(st['patch_trunc'], st['patch_calls'])} | {_ratio(st['gen_trunc'], st['gen_calls'])} | "
                    f"{st['rejected_attempts']}/{st['quarantined']} |"
                )
        w, t, l, deltas = _wtl(complete_pairs, pks, audits)
        if deltas:
            md.append("")
            md.append(
                f"同批配对 `V23P − V23`（共 `{len(deltas)}` 对）：均值 `{statistics.mean(deltas):+.5f}`、"
                f"中位 `{statistics.median(deltas):+.5f}`、最差 `{max(deltas):+.5f}`、"
                f"**胜/平/负 = `{w}/{t}/{l}`**。"
            )
        md.append("")

    # Public 8 target verdict + historical D non-same-batch reference
    md.extend(["## 3. 公开 8 题达标判定与历史 D 非同批参考", ""])
    pub_pks = sorted(pk for pk in complete_pairs if pk[0] == "A" and pk[1] == "public")
    pub_reps = sorted({pk[3] for pk in pub_pks})
    if pub_reps:
        md.append("| 重复 | 版本 | 改善数 (目标 ≥7/8) | 均值 J (目标 ≤0.720) | Token (目标 ≤145,000) | 累计秒 | 达标? |")
        md.append("| :---: | :---: | :---: | :---: | :---: | :---: | :---: |")
        for r_idx in pub_reps:
            for v in ("V23", "V23P"):
                sub = [audits[_task_key(complete_pairs[pk][v])] for pk in pub_pks if pk[3] == r_idx]
                st = _suite_stats(sub)
                ok_opt = st["opt_n"] >= 7 if st["n"] == 8 else False
                ok_j = (st["mean_j"] is not None and st["mean_j"] <= 0.720) if st["n"] == 8 else False
                ok_t = st["total_tokens"] <= 145_000 if st["n"] == 8 else False
                ok_all = ok_opt and ok_j and ok_t
                tag = "是" if ok_all else "否"
                md.append(
                    f"| r{r_idx} | {v} | {st['opt_n']}/{st['n']} ({'✓' if ok_opt else '✗'}) | "
                    f"{_fmt(st['mean_j'])} ({'✓' if ok_j else '✗'}) | "
                    f"{st['total_tokens']} ({'✓' if ok_t else '✗'}) | {st['elapsed']:.2f} | **{tag}** |"
                )
        md.append("")
    else:
        md.append("无完整公开 8 题配对。")
        md.append("")

    hist_d = _load_hist_d_public()
    md.append("### 历史 `output/v23_live_paired/` D 组（**非同批参考**）")
    md.append("")
    md.append("> **说明**：以下 D 组数据取自历史归档 [output/v23_live_paired/](../output/v23_live_paired)，与本次 `V23P vs V23` 评测**非同批、非配对采样**，仅作趋势参考。")
    md.append("")
    if hist_d:
        md.append("| 重复 | 版本 | 改善数 | 均值 J | 中位 J | 最差 J | 面积均变% | 延时均变% | Token (入/出/总) | 累计秒 |")
        md.append("| :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |")
        for h in hist_d:
            md.append(
                f"| r{h['repeat']} | D *(非同批)* | {h['opt_n']}/{h['n']} | {h['mean_j']:.5f} | "
                f"{h['median_j']:.5f} | {h['worst_j']:.5f} | {h['mean_d_area']:+.2f}% | {h['mean_d_delay']:+.2f}% | "
                f"{h['prompt_tokens']}/{h['completion_tokens']}/{h['total_tokens']} | {h['elapsed']:.2f} |"
            )
    else:
        md.append("未读取到历史 D 组记录。")
    md.append("")

    # Feature trigger statistics (all tasks + focus cases)
    md.extend(["## 4. 新特性触发与拦截统计（全部任务 vs 重点 5 题）", ""])
    md.append("| 范围 | 版本 | 任务数 | `pareto_repair` 触发次数 | `block_patch` 启用轮 / S/R输出 / 截断 / 失败 | `sync_reset_xz_guard` 事件 (PASS/FAIL/INC) | `bounded_4state_k10` 回退任务数 (ys文件数) |")
    md.append("| :--- | :---: | :---: | :---: | :---: | :---: | :---: |")
    for scope_name, pred in [
        ("全部任务", lambda a: True),
        ("重点 5 题", lambda a: a["row"]["case"] in FOCUS_CASES),
    ]:
        for v in ("V23", "V23P"):
            sub = [a for a in audits.values() if a["row"]["variant"] == v and pred(a)]
            pr_cnt = sum(len(a["features"].get("pareto_repair", [])) for a in sub)
            bp_en = sum(a["features"].get("block_patch", {}).get("enabled", 0) for a in sub)
            bp_em = sum(a["features"].get("block_patch", {}).get("sr_emitted", 0) for a in sub)
            bp_tr = sum(a["features"].get("block_patch", {}).get("sr_trunc", 0) for a in sub)
            bp_fl = sum(a["features"].get("block_patch", {}).get("sr_fail", 0) for a in sub)
            xz_sc = Counter()
            for a in sub:
                xz_sc.update(a["features"].get("sync_reset_xz_guard", {}).get("status_counts", {}))
            xz_tot = sum(xz_sc.values())
            xz_txt = (
                f"{xz_tot} ({xz_sc.get('SIM_PASS', 0)}/{xz_sc.get('FAIL', 0)}/{xz_sc.get('INCONCLUSIVE', 0)})"
                if xz_tot else "0"
            )
            k10_tasks = sum(bool(a["features"].get("bounded_4state_k10", {}).get("triggered")) for a in sub)
            k10_ys = sum(len(a["features"].get("bounded_4state_k10", {}).get("ys_files", [])) for a in sub)
            md.append(
                f"| {scope_name} | {v} | {len(sub)} | {pr_cnt} | {bp_en}/{bp_em}/{bp_tr}/{bp_fl} | {xz_txt} | {k10_tasks} ({k10_ys}) |"
            )
    md.append("")

    # Focus cases per-round tracking
    md.extend(["## 5. 重点 5 题（`case2` / `case5` / `case6` / `opcode_mac` / `protocol_arbiter`）逐轮追踪", ""])
    for cid in FOCUS_CASES:
        sub = sorted(
            [a for a in audits.values() if a["row"]["case"] == cid],
            key=lambda x: (x["row"]["repeat"], x["row"]["variant"]),
        )
        if not sub:
            continue
        md.append(f"### `{cid}`")
        md.append("")
        md.append("| 重复/版本 | 最终 J | `ΔArea%` | `ΔDelay%` | Gold | 终审尝试/否决 | Token (入/出) | 秒 | 终止原因 |")
        md.append("| :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |")
        for a in sub:
            r = a["row"]
            md.append(
                f"| r{r['repeat']}/{r['variant']} | {_fmt(a['recomp_j'])} | "
                f"{_fmt_pct(a['d_area_pct'])} | {_fmt_pct(a['d_delay_pct'])} | {a['is_gold']} | "
                f"{len(a['attempts'])}/{a['rejected_attempts']} | {a['prompt_tokens']}/{a['completion_tokens']} | "
                f"{a['elapsed']:.2f} | `{a['stop_reason']}` |"
            )
        md.append("")
        md.append("| 重复/版本 | 轮 | 父本 | 策略 | 检查 | 失败类 | 决策/J | 本轮调用 | 累计Token(in/out) | 秒 | 停止 |")
        md.append("| :---: | :---: | :--- | :--- | :--- | :--- | :--- | :---: | :---: | :---: | :--- |")
        for a in sub:
            r = a["row"]
            for ev in a["events"]:
                chks = ",".join(
                    f"{k}:{v[0]}" if isinstance(v, list) else f"{k}:{v}"
                    for k, v in (ev.get("checks") or {}).items()
                ) or "-"
                dec = ev.get("decision") or {}
                dj = f"{dec.get('status', '-')}/{_fmt(ev.get('score_j'), 4)}" if ev.get("kind") == "attempt" else ev.get("kind", "-")
                ctok = ev.get("cumulative_tokens")
                ctok_s = f"{ctok[0]}/{ctok[1]}" if isinstance(ctok, list) and len(ctok) == 2 else "-"
                md.append(
                    f"| r{r['repeat']}/{r['variant']} | {ev.get('round', '-')} | `{ev.get('parent', '-')}` | "
                    f"`{ev.get('strategy', ev.get('kind', '-'))}` | `{chks}` | {ev.get('failure', '-')} | "
                    f"{dj} | {ev.get('round_calls', '-')} | {ctok_s} | {_fmt(ev.get('elapsed'), 2)} | {ev.get('stop', '-')} |"
                )
        md.append("")

    # Incomplete pairs
    md.extend(["## 6. 残缺/中断配对", ""])
    if not incomplete_pairs:
        md.append("无残缺配对。")
    else:
        md.append("| 实验 | 套件 | 题目 | 重复 | 原因 |")
        md.append("| :---: | :---: | :--- | :---: | :--- |")
        for p in incomplete_pairs:
            md.append(f"| {p['exp']} | {p['suite']} | `{p['case']}` | {p['repeat']} | {'; '.join(p['reasons'])} |")
    md.append("")

    # Full per-case audit table
    md.extend(["## 7. 全部任务逐题审计明细", ""])
    md.append("| 任务 | 重算 J | 归档差 | `ΔArea%` | `ΔDelay%` | 轮数 | Token(入/出) | 秒 | 终审尝试/否决 | Gold/原因 | 终止原因 | 失败类 | RTL SHA256 |")
    md.append("| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- | :--- | :--- | :--- |")
    for tk in sorted(audits):
        a = audits[tk]
        r = a["row"]
        f_desc = ",".join(f"{k}:{v}" for k, v in sorted(a["failures"].items())) or "-"
        md.append(
            f"| `{r['suite']}/{r['case']}/r{r['repeat']}/{r['variant']}` | {_fmt(a['recomp_j'])} | "
            f"{_fmt(a['j_diff'], 6)} | {_fmt_pct(a['d_area_pct'])} | {_fmt_pct(a['d_delay_pct'])} | "
            f"{_fmt(a['rounds'], 0)} | {a['prompt_tokens']}/{a['completion_tokens']} | {a['elapsed']:.2f} | "
            f"{len(a['attempts'])}/{a['rejected_attempts']} | {a['is_gold']}/{a['gold_reason'] or '-'} | "
            f"`{a['stop_reason']}` | {f_desc} | `{a['rtl_hash']}` |"
        )
    md.append("")

    # Ledger reconciliation
    sum_req_cny = sum(ledger["request_costs_micro"]) / 1_000_000.0
    sum_case_est_cny = sum(a["est_cost_cny"] for a in audits.values())
    md.extend([
        "## 8. 账本与费用核对",
        "",
        f"- 账本存在：`{ledger['exists']}` · 熔断：`{ledger['halted']}`（原因：{', '.join(ledger['halt_reasons']) or '无'}）",
        f"- 物理请求数：总计 `{ledger['total_requests']}`、已结算 `{ledger['settled_requests']}`、待核 `{ledger['total_requests'] - ledger['settled_requests']}`",
        f"- 账本已结算：`¥{sum_req_cny:.6f}`（微元 `{ledger['settled_micro']}`）· 待核预留：`¥{ledger['reserved_cny']:.6f}`（微元 `{ledger['reserved_micro']}`）",
        f"- 逐题 `summary.json` 估算合计：`¥{sum_case_est_cny:.6f}` · 差额：`¥{sum_req_cny - sum_case_est_cny:+.6f}`",
        f"- 总承诺费用：`¥{ledger['total_committed_cny']:.6f}` / 上限 `¥{max_cost_cap:.2f}`",
        "",
    ])
    if throttle_events:
        md.append("## 9. 并发降级事件")
        md.append("")
        for ev in throttle_events:
            md.append(f"- `{ev['at']}s`: `jobs {ev['old_jobs']} -> {ev['new_jobs']}` ({ev['reason']}, task={ev['task']})")
        md.append("")

    out_md.parent.mkdir(parents=True, exist_ok=True)
    out_md.write_text("\n".join(md), encoding="utf-8", newline="\n")
    return out_md


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    out = generate_report(args.run, args.out)
    print(f"Wrote report: {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
