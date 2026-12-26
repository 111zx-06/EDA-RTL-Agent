"""Independent audit script for Step 3 single-variable online A/B (OFF vs ON)."""

from __future__ import annotations

import csv
import json
import statistics
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RUN_DIR = ROOT / "output/v23p_step3_ab"
OUT_DIR = ROOT / "output/v23p_step3_ab_review"
DOC_PATH = ROOT / "docs/v23p_step3_ab_review.md"


def load_ledger_costs(calls_path: Path) -> tuple[dict[tuple[str, str, str], int], int, int, bool]:
    reserve_map: dict[str, tuple[str, str, str]] = {}
    costs: dict[tuple[str, str, str], int] = {}
    pending = 0
    settled = 0
    halted = False
    if not calls_path.is_file():
        return costs, 0, 0, False
    open_ids: set[str] = set()
    for line in calls_path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        row = json.loads(line)
        op = row["op"]
        if op == "reserve":
            m = row["meta"]
            key = (m["suite"], m["case"], m["variant"])
            reserve_map[row["id"]] = key
            open_ids.add(row["id"])
        elif op == "settle":
            key = reserve_map.get(row["id"])
            if key is not None:
                costs[key] = costs.get(key, 0) + int(row["cost"])
            open_ids.discard(row["id"])
            settled += 1
        elif op == "halt":
            halted = True
    pending = len(open_ids)
    return costs, settled, pending, halted


def main() -> int:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    res_path = RUN_DIR / "results.json"
    if not res_path.is_file():
        print(f"Missing {res_path}", file=sys.stderr)
        return 1
    results = json.loads(res_path.read_text(encoding="utf-8"))
    manifest = json.loads((RUN_DIR / "manifest.json").read_text(encoding="utf-8"))
    costs, settled, pending, halted = load_ledger_costs(RUN_DIR / "calls.jsonl")

    deliveries: list[dict] = []
    by_key: dict[tuple[str, str, str], dict] = {}
    for t in manifest["tasks"]:
        wd = RUN_DIR / t["suite"] / str(t["repeat"]) / t["variant"] / t["case"]
        sf = wd / "summary.json"
        s = json.loads(sf.read_text(encoding="utf-8")) if sf.is_file() else {}
        fv = s.get("final_verdict") or {}
        tok = s.get("tokens") or {}
        evs = s.get("events") or []
        samp_events = [
            e["parent_sampling"]
            for e in evs
            if isinstance(e.get("parent_sampling"), dict)
        ]
        samp_used = sum(1 for se in samp_events if se.get("used"))
        samp_fallback = sum(1 for se in samp_events if not se.get("used"))
        key = (t["suite"], t["case"], t["variant"])
        cost_micro = costs.get(key, 0)
        attempts = fv.get("attempts") or []
        failed_final = [a for a in attempts if not a.get("passed")]
        row = dict(
            suite=t["suite"],
            case=t["case"],
            variant=t["variant"],
            gold=bool(fv.get("delivered_is_gold", True)),
            score_j=fv.get("score_j"),
            area_base=(s.get("baseline_metrics") or {}).get("area_um2"),
            area_deliv=fv.get("area_um2"),
            delay_base=(s.get("baseline_metrics") or {}).get("delay_ps"),
            delay_deliv=fv.get("delay_ps"),
            verify_status=fv.get("verify_status", ""),
            proof_scope=fv.get("proof_scope", ""),
            prompt_tokens=int(tok.get("prompt_tokens", 0)),
            completion_tokens=int(tok.get("completion_tokens", 0)),
            total_tokens=int(tok.get("total_tokens", 0)),
            calls=int(s.get("llm_calls_used", 0)),
            elapsed_s=float(s.get("elapsed_seconds", 0.0)),
            stop_reason=s.get("stop_reason", ""),
            cost_cny=round(cost_micro / 1_000_000.0, 6),
            sampling_used=samp_used,
            sampling_fallback=samp_fallback,
            final_attempts=len(attempts),
            final_failed=len(failed_final),
        )
        deliveries.append(row)
        by_key[key] = row

    csv_fields = list(deliveries[0].keys())
    with (OUT_DIR / "deliveries.csv").open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=csv_fields)
        w.writeheader()
        w.writerows(deliveries)

    suites = ["public", "hidden_sim", "blind", "total"]
    summary: dict[str, dict] = {}
    cases = sorted({(r["suite"], r["case"]) for r in deliveries})
    for sg in suites:
        sub_cases = cases if sg == "total" else [c for c in cases if c[0] == sg]
        arm_stats = {}
        wtl = {"on_win": 0, "tie": 0, "off_win": 0}
        for arm in ("OFF", "ON"):
            rows = [by_key[(su, ca, arm)] for su, ca in sub_cases]
            js = [r["score_j"] for r in rows if r["score_j"] is not None]
            arm_stats[arm] = dict(
                n=len(rows),
                mean_j=round(statistics.mean(js), 5) if js else None,
                j_opt_pct=round((0.8 - statistics.mean(js)) / 0.8 * 100.0, 2) if js else None,
                improved=sum(1 for r in rows if r["score_j"] is not None and r["score_j"] < 0.8 - 1e-6),
                gold_fallback=sum(1 for r in rows if r["gold"]),
                total_tokens=sum(r["total_tokens"] for r in rows),
                cost_cny=round(sum(r["cost_cny"] for r in rows), 6),
                calls=sum(r["calls"] for r in rows),
                elapsed_s=round(sum(r["elapsed_s"] for r in rows), 2),
                sampling_used=sum(r["sampling_used"] for r in rows),
                sampling_fallback=sum(r["sampling_fallback"] for r in rows),
                final_failed=sum(r["final_failed"] for r in rows),
            )
        for su, ca in sub_cases:
            jo = by_key[(su, ca, "OFF")]["score_j"]
            jn = by_key[(su, ca, "ON")]["score_j"]
            if jo is None or jn is None:
                continue
            if jn < jo - 1e-5:
                wtl["on_win"] += 1
            elif jo < jn - 1e-5:
                wtl["off_win"] += 1
            else:
                wtl["tie"] += 1
        delta_j = None
        if arm_stats["ON"]["mean_j"] is not None and arm_stats["OFF"]["mean_j"] is not None:
            delta_j = round(arm_stats["ON"]["mean_j"] - arm_stats["OFF"]["mean_j"], 5)
        summary[sg] = dict(OFF=arm_stats["OFF"], ON=arm_stats["ON"], delta_j_on_minus_off=delta_j, wtl=wtl)

    out_json = dict(
        complete=results.get("complete"),
        wall_s=results.get("wall"),
        ledger=dict(
            settled=settled,
            pending=pending,
            halted=halted,
            total_cny=round(results["balance"]["spent"] / 1_000_000.0, 6),
            cap_cny=round(results["balance"]["cap"] / 1_000_000.0, 6),
        ),
        groups=summary,
        case6={arm: by_key[("public", "case6", arm)] for arm in ("OFF", "ON")},
    )
    (OUT_DIR / "summary.json").write_text(json.dumps(out_json, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")

    lines = [
        "# Step 3 单变量在线 A/B 审计报告（`ENABLE_PARENT_SAMPLING=0 vs 1`）",
        "",
        f"- 完整度：`complete={out_json['complete']}`，总耗时 `{out_json['wall_s']}s`",
        f"- 账本：`settled={settled}`，`pending={pending}`，`halted={halted}`，总花费 `¥{out_json['ledger']['total_cny']:.6f} / ¥{out_json['ledger']['cap_cny']:.2f}`",
        "- 固定条件：同一份工作区代码（含 A1 `case6` Tier-2 polish 早停修复），`deepseek-flash`、`reasoning_effort=none`、`use_cache=False`、`agent_variant=D`、`init_beam_k=2`、`temperature=1.0`、`seed=42`，16 题交替先手。",
        "",
        "## 分组汇总",
        "",
        "| Suite | OFF 均分 J | ON 均分 J | ΔJ (ON−OFF) | ON 胜/平/负 | OFF 改进 | ON 改进 | OFF Tok | ON Tok | ON 触发采样 |",
        "| --- | ---: | ---: | ---: | :---: | :---: | :---: | ---: | ---: | ---: |",
    ]
    for sg in suites:
        g = summary[sg]
        w = g["wtl"]
        lines.append(
            f"| `{sg}` | {g['OFF']['mean_j']:.5f} | {g['ON']['mean_j']:.5f} | "
            f"{g['delta_j_on_minus_off']:+.5f} | {w['on_win']}/{w['tie']}/{w['off_win']} | "
            f"{g['OFF']['improved']}/{g['OFF']['n']} | {g['ON']['improved']}/{g['ON']['n']} | "
            f"{g['OFF']['total_tokens']:,} | {g['ON']['total_tokens']:,} | {g['ON']['sampling_used']} |"
        )

    c6o, c6n = out_json["case6"]["OFF"], out_json["case6"]["ON"]
    lines += [
        "",
        "## `case6` Tier-2 Polish 早停核查",
        "",
        f"- `OFF`: J=`{c6o['score_j']:.5f}`, calls=`{c6o['calls']}`, total_tokens=`{c6o['total_tokens']:,}`, stop=`{c6o['stop_reason']}`, verify=`{c6o['verify_status']}`",
        f"- `ON`:  J=`{c6n['score_j']:.5f}`, calls=`{c6n['calls']}`, total_tokens=`{c6n['total_tokens']:,}`, stop=`{c6n['stop_reason']}`, verify=`{c6n['verify_status']}`",
        "",
        "## 逐题明细",
        "",
        "| Suite | Case | OFF J | ON J | ΔJ | OFF Tok | ON Tok | ON 采样(used/fb) | OFF 状态 | ON 状态 |",
        "| --- | --- | ---: | ---: | ---: | ---: | ---: | :---: | --- | --- |",
    ]
    for su, ca in cases:
        ro, rn = by_key[(su, ca, "OFF")], by_key[(su, ca, "ON")]
        dj = rn["score_j"] - ro["score_j"] if (ro["score_j"] is not None and rn["score_j"] is not None) else 0.0
        lines.append(
            f"| `{su}` | `{ca}` | {ro['score_j']:.5f} | {rn['score_j']:.5f} | {dj:+.5f} | "
            f"{ro['total_tokens']:,} | {rn['total_tokens']:,} | {rn['sampling_used']}/{rn['sampling_fallback']} | "
            f"{ro['verify_status']} | {rn['verify_status']} |"
        )

    on_tot = summary["total"]["ON"]
    off_tot = summary["total"]["OFF"]
    rec = (
        "ON 在本轮单变量实测中未展现出一致且显著的净优势，维持默认 `ENABLE_PARENT_SAMPLING=0`。"
        if on_tot["mean_j"] >= off_tot["mean_j"] - 0.002 or on_tot["final_failed"] > 0
        else "ON 在本轮单变量实测中严格优于 OFF 且无安全回退，可考虑后续多重复验证后再决定是否开启。"
    )
    lines += ["", "## 结论与默认开关建议", "", f"- {rec}", ""]
    DOC_PATH.write_text("\n".join(lines), encoding="utf-8", newline="\n")
    print(json.dumps(out_json["groups"], indent=2, ensure_ascii=False))
    print(f"CASE6 OFF: J={c6o['score_j']} calls={c6o['calls']} tok={c6o['total_tokens']} stop={c6o['stop_reason']}")
    print(f"CASE6 ON:  J={c6n['score_j']} calls={c6n['calls']} tok={c6n['total_tokens']} stop={c6n['stop_reason']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
