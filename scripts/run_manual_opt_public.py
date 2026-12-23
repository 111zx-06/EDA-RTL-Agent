#!/usr/bin/env python3
"""Self-contained WSL2 runner for all 8 hand-optimized public benchmarks (case1-case8).

Usage inside WSL2 Ubuntu-24.04:
    source ~/eda-venv/bin/activate && cd /mnt/c/workspace/EDA && \
    python3 scripts/run_manual_opt_public.py
"""

from __future__ import annotations

import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parent.parent
OUT_ROOT = REPO_ROOT / "output" / "manual_opt_public"
SCRATCH = OUT_ROOT / "scratch"
CANDIDATES = OUT_ROOT / "candidates"
FINAL_EVAL = OUT_ROOT / "eval"
REPORT_PATH = OUT_ROOT / "comparison_report.md"

VARIANTS: dict[str, list[str]] = {
    "case1": ["c1_v1", "c1_v2", "c1_v3", "c1_v4", "c1_v5"],
    "case2": ["c2_v1", "c2_v2", "c2_v3", "c2_v4"],
    "case3": ["c3_v1", "c3_v2", "c3_v3"],
    "case4": ["c4_v1", "c4_v2", "c4_v3", "c4_v4", "c4_v5", "c4_v6"],
    "case5": ["c5_v1", "c5_v2", "c5_v3", "c5_v4", "c5_v5", "c5_v6"],
    "case6": ["c6_v1", "c6_v2", "c6_v3", "c6_v4", "c6_v5", "c6_v6"],
    "case7": ["c7_v1", "c7_v2", "c7_v3"],
    "case8": ["c8_v1", "c8_v2", "c8_v3", "c8_v4"],
}

TECHNIQUES: dict[str, str] = {
    "case1": "Barrel shifter stage-order & structure tuning (2->1->4 shift order)",
    "case2": "Shared LSB0/1 rounding decision + parallel 12-bit block incrementer + carry-select + 4-state 'x' preservation",
    "case3": "Zero-b_eff early ab_xor + folded bit-0 cin + 2-bit-grouped Sklansky (p=p_or) + shared carry-free sum_nz + binary-tree cmp",
    "case4": "Unified single MAJ3 gt_c carry chain shared into c_sub=gt_c|eq_p + XOR-gated remainder (zero MUX2)",
    "case5": "Dead reg removal + minimal FSM + zero post-adder 3:1 mux (is_add-gated raw Brent-Kung p=a^b carries + 2-bit top inc)",
    "case6": "24-FF Shift-Register Stack with cnt=4-SP encoding (FULL<=cnt_next[2], EMPTY=~|cnt) + unified tos_en shift + 4-state safety",
    "case7": "270-FF Stage-4-only enable + 201 unreset DFF_X1 (-160.8 um^2) + 5+5+6 CSel Stage-1 adders + 9+7 split inc",
    "case8": "30-FF merged 4-bit FSM (-3 FFs) + Sklansky (p=R|N) + ripple-OR cond_neg8 + unreset sign regs",
}


def compute_j(area: float, delay: float, base_area: float, base_delay: float) -> float:
    return 0.5 * (area / base_area) + 0.3 * (delay / base_delay)


def eval_variant(case_id: str, var_name: str) -> dict[str, Any]:
    vdir = SCRATCH / var_name
    eval_dir = SCRATCH / f"eval_{var_name}"
    cmd = [
        sys.executable,
        str(REPO_ROOT / "scripts" / "unified_eval.py"),
        "--candidates-dir",
        str(vdir),
        "--cases",
        case_id,
        "--tb-mode",
        "both",
        "--formal",
        "--eqy",
        "--strict-exit",
        "--out",
        str(eval_dir),
    ]
    proc = subprocess.run(cmd, cwd=REPO_ROOT, capture_output=True, text=True)
    summary_file = eval_dir / "summary.json"
    info: dict[str, Any] = {
        "variant": var_name,
        "rc": proc.returncode,
        "passed": False,
        "verdict": "ERROR",
        "flags": [],
        "area": None,
        "delay": None,
        "ltp": None,
        "score_j": None,
        "stderr": (proc.stderr or "").strip()[:300],
    }
    if summary_file.is_file():
        data = json.loads(summary_file.read_text(encoding="utf-8"))
        cases = data.get("cases", [])
        if cases:
            c = cases[0]
            bm = c.get("baseline_metrics") or {}
            cm = c.get("candidate_metrics") or {}
            flags = (c.get("static_audit") or {}).get("flags") or []
            verdict = c.get("case_verdict", "ERROR")
            info["verdict"] = verdict
            info["flags"] = flags
            if cm.get("status") == "PASS":
                info["area"] = cm.get("area_um2")
                info["delay"] = cm.get("delay_ps")
                info["ltp"] = cm.get("depth_ltp")
                if (
                    bm.get("area_um2")
                    and bm.get("delay_ps")
                    and info["area"] is not None
                    and info["delay"] is not None
                ):
                    info["score_j"] = round(
                        compute_j(info["area"], info["delay"], bm["area_um2"], bm["delay_ps"]), 5
                    )
            info["passed"] = (proc.returncode == 0 and verdict == "PASS" and not flags)
    return info


def run_non_default_param_sat() -> dict[str, str]:
    """Quick Yosys SAT equivalence checks on non-default parameters for case2 & case3."""
    checks = [
        ("case2 (DAT_WIDTH=16)", "case2", "fp_rounding", [("DAT_WIDTH", 16)], True),
        ("case3 (Q=7, N=16)", "case3", "fixed_point_subtractor", [("Q", 7), ("N", 16)], False),
    ]
    results: dict[str, str] = {}
    with tempfile.TemporaryDirectory() as td:
        td_p = Path(td)
        for label, cid, top, params, keepdc in checks:
            gold = (REPO_ROOT / "benchmarks" / "public" / cid / "rtl.v").resolve().as_posix()
            gate = (CANDIDATES / f"{cid}.v").resolve().as_posix()
            chp = "\n".join(f"chparam -set {k} {v} {top}" for k, v in params)
            opt_flags = "-keepdc" if keepdc else ""
            ys = f"""
read_verilog -sv {gold}
{chp}
hierarchy -check -top {top}
proc; flatten; opt_expr {opt_flags}; opt_clean
rename {top} gold
design -stash gold_d

read_verilog -sv {gate}
{chp}
hierarchy -check -top {top}
proc; flatten; opt_expr {opt_flags}; opt_clean
rename {top} gate
design -stash gate_d

design -copy-from gold_d gold
design -copy-from gate_d gate
miter -equiv -flatten gold gate miter
hierarchy -top miter
opt_expr {opt_flags}; opt_merge; opt_clean
sat -verify -set-def-inputs -prove trigger 0 -show-ports miter
"""
            ys_file = td_p / f"{cid}_param.ys"
            ys_file.write_text(ys, encoding="utf-8")
            proc = subprocess.run(["yosys", "-q", "-s", str(ys_file)], capture_output=True, text=True, timeout=60)
            results[label] = "PASS" if proc.returncode == 0 else f"FAIL (rc={proc.returncode})"
            print(f"  [PARAM SAT] {label}: {results[label]}")
    return results


def _pct(new: float | None, base: float | None) -> str:
    if new is None or base is None or base == 0:
        return "—"
    return f"{(new - base) / base * 100:+.2f}%"


def _fmt(val: float | None, nd: int = 2) -> str:
    return f"{val:.{nd}f}" if val is not None else "—"


def generate_comparison_report(
    variant_logs: dict[str, list[dict[str, Any]]],
    winners: dict[str, str],
    param_sat: dict[str, str],
) -> None:
    base_data = json.loads((REPO_ROOT / "output" / "all_baselines_metrics.json").read_text(encoding="utf-8"))
    base_map = {item["id"]: item["unified"] for item in base_data["public"]}
    r1_map = {
        c["case_id"]: c
        for c in json.loads((REPO_ROOT / "output" / "live_public_run1" / "batch_summary.json").read_text(encoding="utf-8"))["cases"]
    }
    r2_map = {
        c["case_id"]: c
        for c in json.loads((REPO_ROOT / "output" / "live_public_run2" / "batch_summary.json").read_text(encoding="utf-8"))["cases"]
    }
    eval_data = json.loads((FINAL_EVAL / "summary.json").read_text(encoding="utf-8"))
    man_map = {c["id"]: c for c in eval_data["cases"]}

    lines: list[str] = [
        "# 公开 8 题横向对比报告：Gold Baseline vs Agent (`run1`/`run2`) vs Manual Opt",
        "",
        f"- 终审总体裁决 (`overall_verdict`)：**`{eval_data.get('overall_verdict')}`**",
        f"- 评测口径：Nangate45 (`BUF_X1` / `load 10`)，`unified` + `official` 双 TB + `formal` + `eqy` + `--strict-exit`",
        f"- 代理目标：`J = 0.5 * (Area / Base_Area) + 0.3 * (Delay / Base_Delay)`（越低越优，Gold 基线 = `0.8000`）",
        "",
        "## 1. 逐题 PPA 与代理分数 `J` 对比",
        "",
        "| Case | Base Area / Delay / LTP | `run1` `J` | `run2` `J` | Manual Winner | Manual Area (Δ%) | Manual Delay (Δ%) | Manual LTP | Manual `J` (Δ%) | 裁决 |",
        "| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |",
    ]

    js_r1, js_r2, js_man = [], [], []
    sum_base_a = sum_man_a = sum_base_d = sum_man_d = 0.0
    for cid in [f"case{i}" for i in range(1, 9)]:
        b = base_map[cid]
        ba, bd, bl = b["area"], b["delay"], b["ltp"]
        r1j = r1_map[cid]["score_j"]
        r2j = r2_map[cid]["score_j"]
        js_r1.append(r1j)
        js_r2.append(r2j)

        mc = man_map[cid]
        cm = mc.get("candidate_metrics") or {}
        ma, md, ml = cm.get("area_um2"), cm.get("delay_ps"), cm.get("depth_ltp")
        mj = compute_j(ma, md, ba, bd) if (ma is not None and md is not None) else None
        if mj is not None:
            js_man.append(mj)
        sum_base_a += ba
        sum_base_d += bd
        if ma is not None and md is not None:
            sum_man_a += ma
            sum_man_d += md
        verdict = mc.get("case_verdict", "—")
        lines.append(
            f"| `{cid}` | `{ba:.3f}` / `{bd:.2f}` / `{bl}` "
            f"| `{r1j:.5f}` | `{r2j:.5f}` "
            f"| `{winners.get(cid, '—')}` "
            f"| `{_fmt(ma, 3)}` ({_pct(ma, ba)}) "
            f"| `{_fmt(md, 2)}` ({_pct(md, bd)}) "
            f"| `{ml if ml is not None else '—'}` "
            f"| **`{_fmt(mj, 5)}`** ({_pct(mj, 0.8)}) "
            f"| `{verdict}` |"
        )

    avg_r1 = sum(js_r1) / len(js_r1)
    avg_r2 = sum(js_r2) / len(js_r2)
    avg_man = sum(js_man) / len(js_man) if js_man else None
    lines += [
        "",
        "## 2. 全局汇总",
        "",
        "| 指标 | Gold Baseline | `live_public_run1` | `live_public_run2` | `manual_opt_public` |",
        "| :--- | :---: | :---: | :---: | :---: |",
        f"| 平均 `J` | `0.80000` | `{avg_r1:.5f}` ({_pct(avg_r1, 0.8)}) | `{avg_r2:.5f}` ({_pct(avg_r2, 0.8)}) | **`{_fmt(avg_man, 5)}`** ({_pct(avg_man, 0.8)}) |",
        f"| 总面积 (µm²) | `{sum_base_a:.3f}` | — | — | **`{sum_man_a:.3f}`** ({_pct(sum_man_a, sum_base_a)}) |",
        f"| 总关键路径延时 (ps) | `{sum_base_d:.2f}` | — | — | **`{sum_man_d:.2f}`** ({_pct(sum_man_d, sum_base_d)}) |",
        "",
        "## 3. 非默认参数 SAT 复验",
        "",
    ]
    for label, status in param_sat.items():
        lines.append(f"- **{label}**: `{status}`")

    lines += [
        "",
        "## 4. 各题变体实测明细与优化手法",
        "",
    ]
    for cid in [f"case{i}" for i in range(1, 9)]:
        lines.append(f"### `{cid}` — {TECHNIQUES[cid]}")
        lines.append("| 变体 | 裁决 | Flags | Area (µm²) | Delay (ps) | LTP | `J` |")
        lines.append("| :--- | :---: | :--- | ---: | ---: | ---: | ---: |")
        for info in variant_logs.get(cid, []):
            mark = " ★" if info["variant"] == winners.get(cid) else ""
            lines.append(
                f"| `{info['variant']}`{mark} | `{info['verdict']}` | `{','.join(info['flags']) or 'CLEAN'}` "
                f"| {_fmt(info['area'], 3)} | {_fmt(info['delay'], 2)} | {info['ltp'] if info['ltp'] is not None else '—'} "
                f"| {_fmt(info['score_j'], 5)} |"
            )
        lines.append("")

    REPORT_PATH.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
    print(f"Comparison report written to: {REPORT_PATH}")


def main() -> int:
    CANDIDATES.mkdir(parents=True, exist_ok=True)
    variant_logs: dict[str, list[dict[str, Any]]] = {}
    winners: dict[str, str] = {}

    for cid, vlist in VARIANTS.items():
        print(f"=== Evaluating {cid} ({len(vlist)} variants) ===")
        logs: list[dict[str, Any]] = []
        best: dict[str, Any] | None = None
        for vname in vlist:
            info = eval_variant(cid, vname)
            logs.append(info)
            print(
                f"  {vname}: verdict={info['verdict']} flags={info['flags']} "
                f"area={info['area']} delay={info['delay']} ltp={info['ltp']} J={info['score_j']}"
            )
            if info["passed"] and info["score_j"] is not None:
                if best is None or info["score_j"] < best["score_j"]:
                    best = info
        variant_logs[cid] = logs
        if best is not None:
            winners[cid] = best["variant"]
            shutil.copy2(SCRATCH / best["variant"] / f"{cid}.v", CANDIDATES / f"{cid}.v")
            print(f"  -> WINNER for {cid}: {best['variant']} (J={best['score_j']})")
        else:
            print(f"  -> WARNING: No passing variant found for {cid}; keeping existing candidates/{cid}.v")

    print("\n=== Running Final All-8-Case Unified Evaluation ===")
    final_cmd = [
        sys.executable,
        str(REPO_ROOT / "scripts" / "unified_eval.py"),
        "--label",
        "manual_opt_public",
        "--candidates-dir",
        str(CANDIDATES),
        "--tb-mode",
        "both",
        "--formal",
        "--eqy",
        "--strict-exit",
        "--out",
        str(FINAL_EVAL),
    ]
    final_proc = subprocess.run(final_cmd, cwd=REPO_ROOT)
    print(f"Final unified_eval exit code: {final_proc.returncode}")

    print("\n=== Running Non-Default Parameter Formal SAT Checks ===")
    param_sat = run_non_default_param_sat()

    generate_comparison_report(variant_logs, winners, param_sat)
    return final_proc.returncode


if __name__ == "__main__":
    sys.exit(main())
