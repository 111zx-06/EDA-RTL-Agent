"""Independent P1/P2 audit: comb xprop re-check, rollback J tables, P1/P2 telemetry, truncation rate, and ledger."""

from __future__ import annotations

from collections import Counter, defaultdict
import csv
import json
from pathlib import Path
import sys
import tempfile
from typing import Any

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from scripts.v22_matrix import inventory
from scripts.v23_report import recompute_j, reconcile_ledger
from src.utils.config import AppConfig
from src.utils.rtl_analyzer import analyze_rtl
from src.verifier.l1_formal import run_comb_xprop_check

LIVE_RUN = REPO_ROOT / "output/v23p_live_p1p2"
HIST_RUN = REPO_ROOT / "output/v23p_live_step1"
OUT_DIR = REPO_ROOT / "output/v23p_p1p2_review"
CONTROLS_JSON = OUT_DIR / "controls.json"


def _summarize_group(pairs: list[dict[str, Any]], key_v23: str, key_v23p: str) -> dict[str, Any]:
    n = len(pairs)
    if n == 0:
        return {"pairs": 0}
    j_v23 = [p[key_v23] for p in pairs]
    j_v23p = [p[key_v23p] for p in pairs]
    imp_v23 = sum(1 for x in j_v23 if x < 0.8 - 1e-6)
    imp_v23p = sum(1 for x in j_v23p if x < 0.8 - 1e-6)
    win = tie = loss = 0
    for a, b in zip(j_v23p, j_v23):
        if abs(a - b) <= 1e-6:
            tie += 1
        elif a < b:
            win += 1
        else:
            loss += 1
    return {
        "pairs": n,
        "v23_improved": imp_v23,
        "v23p_improved": imp_v23p,
        "v23_mean_j": round(sum(j_v23) / n, 6),
        "v23p_mean_j": round(sum(j_v23p) / n, 6),
        "delta_mean_j": round((sum(j_v23p) - sum(j_v23)) / n, 6),
        "v23p_win": win,
        "tie": tie,
        "v23p_loss": loss,
        "v23_tokens": sum(p["v23_tokens"] for p in pairs),
        "v23p_tokens": sum(p["v23p_tokens"] for p in pairs),
        "v23_elapsed_s": round(sum(p["v23_elapsed_s"] for p in pairs), 2),
        "v23p_elapsed_s": round(sum(p["v23p_elapsed_s"] for p in pairs), 2),
    }


def _collect_telemetry(run_dir: Path) -> dict[str, Any]:
    res = json.loads((run_dir / "results.json").read_text(encoding="utf-8"))
    by_variant: dict[str, dict[str, Any]] = {}
    for variant in ("V23", "V23P"):
        x_events_raw = 0
        x_unique_cands: set[tuple[Any, ...]] = set()
        by_suite_raw: Counter[str] = Counter()
        by_suite_uniq: dict[str, set[tuple[Any, ...]]] = defaultdict(set)
        neg_fired_cases: list[dict[str, Any]] = []
        xprop_counts: Counter[str] = Counter()
        xprop_hits: list[dict[str, Any]] = []
        guard_counts: Counter[str] = Counter()
        patch_logs_total = 0
        patch_logs_trunc = 0
        gen_logs_trunc = 0
        trunc_by_suite: Counter[str] = Counter()
        trunc_files: list[str] = []
        patch_trunc_events = 0
        struct_plans_used: list[dict[str, Any]] = []

        for row in res["rows"]:
            if row["variant"] != variant:
                continue
            wd = run_dir / row["suite"] / str(row["repeat"]) / variant / row["case"]
            summary = json.loads((wd / "summary.json").read_text(encoding="utf-8"))
            events = summary.get("events") or []
            seen_case_x: set[str] = set()
            for ev in events:
                chks = ev.get("checks") or {}
                for k, v in chks.items():
                    st = v[0] if isinstance(v, list) and v else str(v)
                    if "xprop" in k:
                        xprop_counts[f"{k}:{st}"] += 1
                        if st == "FAIL":
                            xprop_hits.append({
                                "suite": row["suite"], "case": row["case"], "repeat": row["repeat"],
                                "kind": ev.get("kind"), "round": ev.get("round"), "check": k, "status": st,
                            })
                    if k == "sync_reset_xz_guard":
                        guard_counts[st] += 1
                if ev.get("kind") == "counterexample" and ev.get("failure") == "X_STATE_MISMATCH":
                    x_events_raw += 1
                    by_suite_raw[row["suite"]] += 1
                    ch = str(ev.get("cand_hash") or f"{ev.get('round')}_{ev.get('repair')}")
                    key = (row["suite"], row["case"], row["repeat"], ch)
                    x_unique_cands.add(key)
                    by_suite_uniq[row["suite"]].add(key)
                    seen_case_x.add(ch)
                if ev.get("mode") == "structure" or ev.get("strategy") in {
                    "inc_split3", "inc_latemux", "shared_addsub_csa2", "shared_addsub_ripple",
                }:
                    struct_plans_used.append({
                        "suite": row["suite"], "case": row["case"], "repeat": row["repeat"],
                        "round": ev.get("round"), "strategy": ev.get("strategy"),
                        "verify_status": ev.get("verify_status"), "score_j": ev.get("score_j"),
                    })
            for h in summary.get("sliding_history") or []:
                if h.get("status") == "PATCH_TRUNCATED":
                    patch_trunc_events += 1
            llm_logs = wd / "llm_logs"
            if llm_logs.is_dir():
                for lp in sorted(llm_logs.glob("*.txt")):
                    first = lp.read_text(encoding="utf-8", errors="ignore").splitlines()[:1]
                    is_patch = "patch" in lp.name
                    if is_patch:
                        patch_logs_total += 1
                    if first and "finish_reason=length" in first[0]:
                        rel = str(lp.relative_to(run_dir))
                        trunc_files.append(rel)
                        if is_patch:
                            patch_logs_trunc += 1
                            trunc_by_suite[row["suite"]] += 1
                        else:
                            gen_logs_trunc += 1

            fv = summary.get("final_verdict") or {}
            for att in fv.get("attempts") or []:
                for k, info in (att.get("checks") or {}).items():
                    if "xprop" in k:
                        st = info.get("status") if isinstance(info, dict) else str(info)
                        xprop_counts[f"fv:{k}:{st}"] += 1
                        if st == "FAIL":
                            xprop_hits.append({
                                "suite": row["suite"], "case": row["case"], "repeat": row["repeat"],
                                "kind": "final_verify", "cand_id": att.get("cand_id"), "check": k, "status": st,
                            })
            negs = summary.get("xz_negative_constraints") or []
            if negs:
                neg_fired_cases.append({
                    "suite": row["suite"], "case": row["case"], "repeat": row["repeat"],
                    "count": len(negs), "rules": negs,
                    "final_is_gold": bool(fv.get("delivered_is_gold", True)),
                    "score_j": row.get("score"),
                    "x_unique_cands_in_task": len(seen_case_x),
                })

        by_variant[variant] = {
            "x_state_mismatch_events_raw": x_events_raw,
            "x_state_mismatch_unique_cands": len(x_unique_cands),
            "by_suite_raw": dict(by_suite_raw),
            "by_suite_unique": {k: len(v) for k, v in by_suite_uniq.items()},
            "xprop_counts": dict(sorted(xprop_counts.items())),
            "xprop_fails": xprop_hits,
            "sync_reset_xz_guard_counts": dict(sorted(guard_counts.items())),
            "xz_negative_constraints_cases": neg_fired_cases,
            "xz_negative_constraints_total_rules": sum(x["count"] for x in neg_fired_cases),
            "patch_logs_total": patch_logs_total,
            "patch_logs_truncated": patch_logs_trunc,
            "patch_trunc_rate": round(patch_logs_trunc / patch_logs_total, 4) if patch_logs_total else 0.0,
            "gen_logs_truncated": gen_logs_trunc,
            "patch_trunc_by_suite": dict(trunc_by_suite),
            "patch_trunc_events_in_history": patch_trunc_events,
            "truncated_files": trunc_files,
            "proven_plans_hits": struct_plans_used,
        }
    return by_variant


def main() -> int:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    res = json.loads((LIVE_RUN / "results.json").read_text(encoding="utf-8"))
    controls = json.loads(CONTROLS_JSON.read_text(encoding="utf-8"))
    cases = inventory()
    cfg = AppConfig(use_cache=False)

    seq_ctrl_fail: dict[tuple[str, str, int, str], list[dict[str, Any]]] = defaultdict(list)
    seq_ctrl_summary = Counter()
    for c in controls:
        seq_ctrl_summary[(c["variant"], c["status"])] += 1
        if c["status"] != "SIM_PASS":
            seq_ctrl_fail[(c["suite"], c["case"], c["repeat"], c["variant"])].append(c)

    comb_xprop_checks: list[dict[str, Any]] = []
    comb_xprop_fail: dict[tuple[str, str, int, str], list[dict[str, Any]]] = defaultdict(list)
    for row in res["rows"]:
        suite, cid, rep, ver = row["suite"], row["case"], row["repeat"], row["variant"]
        if suite == "blind":
            continue
        gold = cases[cid][1]
        profile, _ = analyze_rtl(gold, config=cfg)
        if profile.is_sequential or not profile.has_4state_literals:
            continue
        wd = LIVE_RUN / suite / str(rep) / ver / cid
        summary = json.loads((wd / "summary.json").read_text(encoding="utf-8"))
        param_settings = [None] + [
            r["params"] for r in summary.get("parameter_checks", []) if r.get("status") == "valid"
        ]
        for setting in param_settings:
            with tempfile.TemporaryDirectory() as td:
                chk = run_comb_xprop_check(
                    gold, wd / "optimized.v", profile, Path(td),
                    params=setting, timeout=10, yosys_bin=cfg.yosys_bin,
                )
            entry = {
                "suite": suite, "case": cid, "repeat": rep, "variant": ver,
                "gold": bool(row.get("gold")), "params": setting,
                "status": chk.status, "scope": chk.proof_scope,
                "detail": chk.detail, "elapsed_s": chk.elapsed_s,
            }
            comb_xprop_checks.append(entry)
            if chk.status != "PROVEN":
                comb_xprop_fail[(suite, cid, rep, ver)].append(entry)

    deliveries: list[dict[str, Any]] = []
    pair_buckets: dict[tuple[str, str, int], dict[str, dict[str, Any]]] = defaultdict(dict)
    p1_case_summary: list[dict[str, Any]] = []
    for row in res["rows"]:
        suite, cid, rep, ver = row["suite"], row["case"], row["repeat"], row["variant"]
        wd = LIVE_RUN / suite / str(rep) / ver / cid
        summary = json.loads((wd / "summary.json").read_text(encoding="utf-8"))
        base = summary.get("baseline_metrics") or {}
        fv = summary.get("final_verdict") or {}
        j_raw = recompute_j(
            base.get("area_um2"), base.get("delay_ps"),
            fv.get("area_um2"), fv.get("delay_ps"),
            bool(fv.get("delivered_is_gold", True)),
        )
        tok = summary.get("tokens") or {}
        k = (suite, cid, rep, ver)
        ctrl_bad = bool(seq_ctrl_fail.get(k))
        xp_bad = bool(comb_xprop_fail.get(k))
        item = {
            "suite": suite, "case": cid, "repeat": rep, "variant": ver,
            "gold": bool(fv.get("delivered_is_gold", True)),
            "j_raw": j_raw,
            "j_ctrl_rb": 0.8 if ctrl_bad else j_raw,
            "j_all_rb": 0.8 if (ctrl_bad or xp_bad) else j_raw,
            "seq_ctrl_fail": ctrl_bad,
            "comb_xprop_fail": xp_bad,
            "area_base": base.get("area_um2"),
            "area_deliv": fv.get("area_um2"),
            "delay_base": base.get("delay_ps"),
            "delay_deliv": fv.get("delay_ps"),
            "prompt_tokens": int(tok.get("prompt_tokens", 0)),
            "completion_tokens": int(tok.get("completion_tokens", 0)),
            "total_tokens": int(tok.get("total_tokens", 0)),
            "elapsed_s": float(summary.get("elapsed_seconds", 0.0)),
            "calls": int(summary.get("llm_calls_used", 0)),
            "stop_reason": summary.get("stop_reason", ""),
            "verify_status": fv.get("verify_status", ""),
            "proof_scope": fv.get("proof_scope", ""),
            "neg_constraints": len(summary.get("xz_negative_constraints") or []),
            "proven_plans": ",".join(summary.get("proven_plans") or []),
        }
        deliveries.append(item)
        pair_buckets[(suite, cid, rep)][ver] = item
        if cid in {"case2", "case3"} and ver == "V23P":
            p1_case_summary.append({
                "case": cid, "repeat": rep, "j_raw": round(j_raw, 5),
                "area_base": base.get("area_um2"), "area_deliv": fv.get("area_um2"),
                "delay_base": base.get("delay_ps"), "delay_deliv": fv.get("delay_ps"),
                "total_tokens": item["total_tokens"], "calls": item["calls"],
                "proven_plans": summary.get("proven_plans") or [],
                "delivered_cand_id": fv.get("delivered_cand_id"),
                "comb_xprop_fail": xp_bad,
            })

    csv_path = OUT_DIR / "deliveries.csv"
    with csv_path.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=list(deliveries[0].keys()), lineterminator="\n")
        writer.writeheader()
        writer.writerows(sorted(deliveries, key=lambda d: (d["suite"], d["repeat"], d["case"], d["variant"])))

    pairs: list[dict[str, Any]] = []
    for (suite, cid, rep), sides in sorted(pair_buckets.items()):
        a, b = sides["V23"], sides["V23P"]
        pairs.append({
            "suite": suite, "case": cid, "repeat": rep,
            "v23_raw": a["j_raw"], "v23p_raw": b["j_raw"],
            "v23_ctrl_rb": a["j_ctrl_rb"], "v23p_ctrl_rb": b["j_ctrl_rb"],
            "v23_all_rb": a["j_all_rb"], "v23p_all_rb": b["j_all_rb"],
            "v23_tokens": a["total_tokens"], "v23p_tokens": b["total_tokens"],
            "v23_elapsed_s": a["elapsed_s"], "v23p_elapsed_s": b["elapsed_s"],
        })

    suites = ("public", "hidden_sim", "blind")
    tables = {}
    for mode, ka, kb in [
        ("raw", "v23_raw", "v23p_raw"),
        ("rollback_seq_ctrl", "v23_ctrl_rb", "v23p_ctrl_rb"),
        ("rollback_seq_and_comb_xprop", "v23_all_rb", "v23p_all_rb"),
    ]:
        tables[mode] = {s: _summarize_group([p for p in pairs if p["suite"] == s], ka, kb) for s in suites}
        tables[mode]["total"] = _summarize_group(pairs, ka, kb)

    public_acceptance = {}
    for rep in (1, 2):
        sub = [p for p in pairs if p["suite"] == "public" and p["repeat"] == rep]
        s_raw = _summarize_group(sub, "v23_raw", "v23p_raw")
        s_rb = _summarize_group(sub, "v23_all_rb", "v23p_all_rb")
        public_acceptance[f"r{rep}"] = {
            "raw": s_raw, "rollback_all": s_rb,
            "pass_improved_ge_7": s_raw["v23p_improved"] >= 7,
            "pass_mean_j_le_0720": s_raw["v23p_mean_j"] <= 0.720,
            "pass_tokens_le_145k": s_raw["v23p_tokens"] <= 145_000,
        }

    p1p2_tel = _collect_telemetry(LIVE_RUN)
    hist_tel = _collect_telemetry(HIST_RUN) if HIST_RUN.is_dir() else None

    ledger = reconcile_ledger(LIVE_RUN / "calls.jsonl")
    spend_by_variant: Counter[str] = Counter()
    reqs_by_variant: Counter[str] = Counter()
    calls_jsonl = LIVE_RUN / "calls.jsonl"
    if calls_jsonl.is_file():
        for ln in calls_jsonl.read_text(encoding="utf-8").splitlines():
            if not ln.strip():
                continue
            rec = json.loads(ln)
            if rec.get("event") in ("settle", "settled") or rec.get("status") == "settled":
                t = rec.get("task") or {}
                v = t.get("variant") or rec.get("variant") or "unknown"
                spend_by_variant[v] += int(rec.get("cost_micro_cny", rec.get("actual_micro", rec.get("cost_micro", 0))))
                reqs_by_variant[v] += 1

    seq_failures = [c for c in controls if c["status"] != "SIM_PASS"]
    comb_failures = [c for c in comb_xprop_checks if c["status"] != "PROVEN"]

    audit = {
        "complete": bool(res.get("complete")),
        "total_tasks": len(res.get("rows", [])),
        "wall_seconds": res.get("wall"),
        "throttle_events": res.get("throttle_events", []),
        "seq_controls_summary": {f"{v}:{s}": cnt for (v, s), cnt in sorted(seq_ctrl_summary.items())},
        "seq_controls_total": len(controls),
        "seq_controls_failures": seq_failures,
        "comb_xprop_total": len(comb_xprop_checks),
        "comb_xprop_checks": comb_xprop_checks,
        "comb_xprop_failures": comb_failures,
        "tables": tables,
        "public_acceptance": public_acceptance,
        "p1_case2_case3": sorted(p1_case_summary, key=lambda x: (x["case"], x["repeat"])),
        "telemetry_p1p2": p1p2_tel,
        "telemetry_hist_step1": hist_tel,
        "ledger": {
            "exists": ledger["exists"], "halted": ledger["halted"],
            "total_requests": ledger["total_requests"],
            "settled_requests": ledger["settled_requests"],
            "reserved_micro": ledger["reserved_micro"],
            "settled_cny": round(ledger["settled_micro"] / 1_000_000.0, 6),
            "spend_by_variant_cny": {k: round(v / 1_000_000.0, 6) for k, v in sorted(spend_by_variant.items())},
            "reqs_by_variant": dict(sorted(reqs_by_variant.items())),
        },
    }
    out_json = OUT_DIR / "p1p2_audit.json"
    out_json.write_text(json.dumps(audit, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
    print("AUDIT_OK")
    print("SEQ_CTRL:", audit["seq_controls_summary"], "fails=", len(seq_failures))
    print("COMB_XPROP:", len(comb_xprop_checks), "fails=", len(comb_failures))
    print("RAW_TOTAL:", tables["raw"]["total"])
    print("RB_ALL_TOTAL:", tables["rollback_seq_and_comb_xprop"]["total"])
    print("PUB_ACC:", public_acceptance)
    print("P1_CASES:", audit["p1_case2_case3"])
    print("PATCH_TRUNC_P1P2:", p1p2_tel["V23P"]["patch_logs_truncated"], "/", p1p2_tel["V23P"]["patch_logs_total"], p1p2_tel["V23P"]["patch_trunc_by_suite"])
    if hist_tel:
        print("PATCH_TRUNC_STEP1:", hist_tel["V23P"]["patch_logs_truncated"], "/", hist_tel["V23P"]["patch_logs_total"], hist_tel["V23P"]["patch_trunc_by_suite"])
    print("LEDGER:", audit["ledger"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
