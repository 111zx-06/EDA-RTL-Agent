"""Offline Step 1 check: verify backward compatibility and Nangate45 path_stats on v23p_live_xz Gold logs."""

from __future__ import annotations

from collections import Counter
import json
from pathlib import Path
import re
import sys

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from src.synthesis.bottleneck import _ABC_DELAY_RE, _ABC_EP_RE, _ABC_ROW_RE, _parse_abc_critical_path

LIVE_XZ = REPO_ROOT / "output/v23p_live_xz"
OUT_JSON = REPO_ROOT / "output/reuse_step1_check/summary.json"


def _legacy_parse(log_text: str) -> dict:
    def _clean_ep(raw: str) -> str:
        s = raw.partition("(")[2].removesuffix(")").strip() if "(" in raw else raw.strip()
        return s.lstrip("\\")

    blocks = []
    rec = None
    step = 0
    valid = True
    reported = False
    for line in log_text.splitlines():
        dm = _ABC_DELAY_RE.search(line)
        rm = _ABC_ROW_RE.search(line)
        if dm or (rm and int(rm.group(1)) == 0 and step > 0):
            if rec is not None:
                blocks.append(rec)
            rec = {"delay": float(dm.group(1)) if dm else 0.0, "start": "", "end": "", "gates": [], "complete": False, "max_slew": 0.0, "peak": 0, "peak_gate": ""}
            step = 0
            valid = True
            reported = bool(dm)
        if rm:
            if rec is None:
                rec = {"delay": 0.0, "start": "", "end": "", "gates": [], "complete": False, "max_slew": 0.0, "peak": 0, "peak_gate": ""}
            idx, fo, gate, df, slew = int(rm.group(1)), int(rm.group(2)), rm.group(3), float(rm.group(4)), float(rm.group(5))
            valid = valid and (idx == step) and ((idx == 0) == (gate == "pi"))
            step += 1
            if idx > 0:
                rec["gates"].append(gate)
                if slew > rec["max_slew"]:
                    rec["max_slew"] = slew
                if fo > rec["peak"]:
                    rec["peak"] = fo
                    rec["peak_gate"] = gate
                if not reported:
                    rec["delay"] = df
        elif "ABC:" in line and re.search(r"\bPath\s+\d+", line):
            valid = False
        em = _ABC_EP_RE.search(line)
        if em and rec is not None:
            rec["start"] = _clean_ep(em.group(1))
            rec["end"] = _clean_ep(em.group(2))
            rec["complete"] = bool(valid and rec["gates"] and rec["start"] and rec["end"])
            blocks.append(rec)
            rec = None
            step = 0
            valid = True
            reported = False
    if rec is not None:
        blocks.append(rec)
    chosen = max((b for b in blocks if b["complete"]), key=lambda b: b["delay"], default=None)
    if chosen is None:
        return {"start": "", "end": "", "gate_count": 0, "gates": [], "all_gates": [], "max_slew_ps": 0.0, "max_fanout_node": ""}
    gates = chosen["gates"]
    compact = gates if len(gates) <= 8 else (gates[:4] + [f"...({len(gates) - 6})..."] + gates[-2:])
    return {
        "start": chosen["start"],
        "end": chosen["end"],
        "gate_count": len(gates),
        "gates": compact,
        "all_gates": gates,
        "max_slew_ps": round(chosen["max_slew"], 1),
        "max_fanout_node": f"{chosen['peak_gate']}(fo={chosen['peak']})" if chosen["peak"] else "",
    }


def main() -> int:
    logs = sorted(LIVE_XZ.glob("*/*/V23P/*/baseline_synth/gold.log"))
    assert len(logs) == 28, f"Expected 28 logs, found {len(logs)}"
    mismatches = []
    first_repeat_groups = Counter()
    first_repeat_rows = []
    total_gates_r1 = 0
    rtltimer_5_r1 = 0
    for log_path in logs:
        txt = log_path.read_text(encoding="utf-8", errors="replace")
        old = _legacy_parse(txt)
        new = _parse_abc_critical_path(txt)
        for key in old:
            if new.get(key) != old[key]:
                mismatches.append((str(log_path), key, old[key], new.get(key)))
        suite = log_path.parents[4].name
        rep = log_path.parents[3].name
        case = log_path.parents[1].name
        ps = new["path_stats"]
        if rep == "1":
            total_gates_r1 += ps["effective_stages"]
            for g, cnt in ps["gate_groups"].items():
                first_repeat_groups[g] += cnt
            rtltimer_5_r1 += sum(
                1 for g in new["all_gates"] if g.split("_X")[0] in {"AND2", "OR2", "INV", "XOR2", "MUX2"}
            )
            summary = json.loads((log_path.parents[1] / "summary.json").read_text(encoding="utf-8"))
            base = summary.get("baseline_metrics") or {}
            first_repeat_rows.append(
                {
                    "suite": suite,
                    "case": case,
                    "area_um2": base.get("area_um2"),
                    "delay_ps": base.get("delay_ps"),
                    "stages": ps["effective_stages"],
                    "fanout_mean": ps["fanout"]["mean"],
                    "fanout_pvar": ps["fanout"]["pvar"],
                    "slew_mean": ps["slew_ps"]["mean"],
                    "cout_mean": ps["abc_cout_ff"]["mean"],
                    "gate_groups": ps["gate_groups"],
                }
            )

    named_5_groups = sum(v for k, v in first_repeat_groups.items() if k != "other")
    result = {
        "logs_checked": len(logs),
        "legacy_mismatches": mismatches,
        "first_repeat_designs": len(first_repeat_rows),
        "first_repeat_total_gates": total_gates_r1,
        "first_repeat_rtltimer_5_covered": rtltimer_5_r1,
        "first_repeat_rtltimer_5_pct": round(rtltimer_5_r1 / total_gates_r1 * 100.0, 2) if total_gates_r1 else 0.0,
        "first_repeat_nangate45_groups": dict(first_repeat_groups),
        "first_repeat_named_5_groups_covered": named_5_groups,
        "first_repeat_named_5_groups_pct": round(named_5_groups / total_gates_r1 * 100.0, 2) if total_gates_r1 else 0.0,
        "first_repeat_feature_ranges": {
            "fanout_mean": [min(r["fanout_mean"] for r in first_repeat_rows), max(r["fanout_mean"] for r in first_repeat_rows)],
            "slew_mean": [min(r["slew_mean"] for r in first_repeat_rows), max(r["slew_mean"] for r in first_repeat_rows)],
            "cout_mean": [min(r["cout_mean"] for r in first_repeat_rows), max(r["cout_mean"] for r in first_repeat_rows)],
        },
        "first_repeat_rows": first_repeat_rows,
    }
    OUT_JSON.parent.mkdir(parents=True, exist_ok=True)
    OUT_JSON.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
    print(f"CHECKED={len(logs)} MISMATCHES={len(mismatches)}")
    print(f"R1_GATES={total_gates_r1} RTLTIMER_5={rtltimer_5_r1} ({result['first_repeat_rtltimer_5_pct']}%)")
    print(f"R1_NG45_NAMED={named_5_groups} ({result['first_repeat_named_5_groups_pct']}%) GROUPS={dict(first_repeat_groups)}")
    print(f"RANGES={result['first_repeat_feature_ranges']}")
    assert not mismatches, mismatches
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
