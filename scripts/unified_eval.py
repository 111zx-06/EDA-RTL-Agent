#!/usr/bin/env python3
"""Unified testbench simulation, formal equivalence, synthesis metrics, and redline audit.

Upgraded per Architecture v2.0 (M0-Fix U1-U8):
  - U1: Optional --eqy runs manifest EQY scripts (subchecks.eqy)
  - U2: --tb-mode unified|official|both|auto
  - U3: Strict irreversible lattice FAIL > ERROR > INCONCLUSIVE > TIMEOUT > PASS;
        explicit separation of TimeoutExpired (TIMEOUT), counterexample (FAIL), and tool crash (ERROR)
  - U4: --strict-exit + overall_verdict (rc: 0=PASS, 2=FAIL, 3=TIMEOUT/ERROR/INCONCLUSIVE, 4=DISQUALIFIED)
  - U5: Static audit redline violations mark DISQUALIFIED and block PPA scoring
  - U6: Parameter default value + signed port attribute verification
  - U7: 5 anti-fake-PASS liveness checks + global earliest mismatch t_min + multi-cycle snapshot
  - U8: Manifest-free single-case mode (--gold / --rtl / --top / --auto-tb) for hidden circuits
"""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
from pathlib import Path
from string import Template
from typing import Any

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from src.utils.config import DEFAULT_ABC_CONSTR, DEFAULT_MANIFEST, DEFAULT_TECHLIB, load_config
from src.utils.rtl_analyzer import analyze_rtl
from src.utils.schemas import VerificationStatus
from src.utils.verilog_utils import (
    audit_candidate_static as _audit_candidate_static_core,
    extract_module_interface,
)
from src.verifier.l2_sim import (
    check_vcd_liveness,
    compare_vcd_four_state_global,
    parse_vcd_scope,
    run_l2_simulation,
)
from src.verifier.pipeline import verify_candidate

DEFAULT_CONSTR = DEFAULT_ABC_CONSTR


def audit_candidate_static(
    gold_text: str, cand_text: str, top: str, case_meta: dict[str, Any] | None = None
) -> dict[str, Any]:
    param_flag = case_meta.get("parameterized") if case_meta else None
    return _audit_candidate_static_core(gold_text, cand_text, top, parameterized=param_flag)


def aggregate_statuses(statuses: list[str]) -> str:
    """Strict irreversible aggregation: DISQUALIFIED/FAIL > ERROR > INCONCLUSIVE > TIMEOUT > PASS."""
    valid = [s for s in statuses if s and s not in {"N/A", "SKIPPED"}]
    if not valid:
        return "N/A"
    if "DISQUALIFIED" in valid:
        return "DISQUALIFIED"
    if "FAIL" in valid:
        return "FAIL"
    if "ERROR" in valid:
        return "ERROR"
    if "INCONCLUSIVE" in valid:
        return "INCONCLUSIVE"
    if "TIMEOUT" in valid:
        return "TIMEOUT"
    if "MISSING" in valid:
        return "MISSING"
    if all(s in {"PASS", "PROVEN", "BOUNDED_PASS", "SIM_PASS"} for s in valid):
        return "PASS"
    return "INCONCLUSIVE"


def run_vcd_sim(
    gold_rtl: Path,
    cand_rtl: Path,
    top: str,
    tb_path: Path,
    out_ports: list[str],
    in_ports: list[str],
    work_dir: Path,
    seed: int = 0xDEADBEEF,
    timeout: int = 120,
    profile: Any | None = None,
    check_liveness: bool = True,
) -> dict[str, Any]:
    work_dir.mkdir(parents=True, exist_ok=True)
    tb_text = tb_path.read_text(encoding="utf-8-sig")
    tb_mod_m = re.search(r"\bmodule\s+([A-Za-z_]\w*)\s*[;(]", tb_text)
    if not tb_mod_m:
        return {"status": "ERROR", "detail": f"No testbench module found in {tb_path}"}
    tb_top = tb_mod_m.group(1)

    def _sim_one(label: str, rtl: Path) -> tuple[dict[str, list[tuple[int, str]]], int]:
        vcd = work_dir / f"{label}.vcd"
        vcd.unlink(missing_ok=True)
        tb_file = work_dir / f"tb_{label}.v"
        rendered = re.sub(r'"__VCD__"|__VCD__', f'"{vcd.name}"', tb_text)
        rendered = rendered.replace("__SEED__", f"32'h{seed & 0xFFFFFFFF:08X}")
        tb_file.write_text(rendered, encoding="utf-8", newline="\n")
        vvp_out = f"{label}.vvp"
        comp = subprocess.run(
            ["iverilog", "-g2012", "-s", tb_top, "-o", vvp_out, tb_file.name, str(rtl.resolve())],
            cwd=work_dir,
            capture_output=True,
            text=True,
            errors="replace",
            timeout=timeout,
        )
        if comp.returncode != 0:
            raise RuntimeError(f"{label} compile error: {(comp.stderr or comp.stdout).strip()[:400]}")
        sim = subprocess.run(
            ["vvp", vvp_out],
            cwd=work_dir,
            capture_output=True,
            text=True,
            errors="replace",
            timeout=timeout,
        )
        if sim.returncode != 0:
            raise RuntimeError(f"{label} vvp error: {(sim.stderr or sim.stdout).strip()[:400]}")
        if not vcd.is_file():
            raise RuntimeError(f"{label} did not produce {vcd.name}")
        return parse_vcd_scope(vcd, instance="dut")

    try:
        g_ev, g_end = _sim_one("gold", gold_rtl)
        c_ev, c_end = _sim_one("cand", cand_rtl)
    except subprocess.TimeoutExpired:
        return {"status": "TIMEOUT", "detail": f"Simulation timed out after {timeout}s"}
    except (OSError, ValueError, RuntimeError) as exc:
        return {"status": "ERROR", "detail": str(exc)}

    cmp_res = compare_vcd_four_state_global(g_ev, g_end, c_ev, c_end, out_ports, in_ports)
    if not cmp_res["match"]:
        if cmp_res.get("error"):
            return {"status": "ERROR", "detail": cmp_res["detail"]}
        return {
            "status": "FAIL",
            "detail": cmp_res["detail"],
            "first_diff_time": cmp_res["first_diff_time"],
            "diff_ports": cmp_res["diff_ports"],
            "window_lines": cmp_res["window_lines"],
        }

    if check_liveness and profile is not None:
        live_ok, live_stats, live_fails = check_vcd_liveness(
            g_ev, g_end, profile, min_edges=10, min_active_cycles=10, min_input_toggle_ratio=0.4
        )
        if not live_ok:
            return {
                "status": "INCONCLUSIVE",
                "detail": f"Liveness self-check failed: {'; '.join(live_fails)}",
                "liveness": live_stats,
            }
        return {"status": "PASS", "detail": cmp_res["detail"], "liveness": live_stats}

    return {"status": "PASS", "detail": cmp_res["detail"]}


def run_yosys_metrics(
    rtl_path: Path,
    top: str,
    techlib: Path,
    constr_path: Path,
    work_dir: Path,
    label: str,
    timeout: int = 120,
) -> dict[str, Any]:
    """Run unified Yosys + ABC synthesis and extract Area, mapped LTP depth, and Delay (ps)."""
    work_dir.mkdir(parents=True, exist_ok=True)
    ys_script = "\n".join(
        [
            f"read_verilog -sv {rtl_path.resolve().as_posix()}",
            f"hierarchy -check -top {top}",
            f"synth -flatten -top {top} -noabc",
            "check -assert",
            f"dfflibmap -liberty {techlib.resolve().as_posix()}",
            f"abc -liberty {techlib.resolve().as_posix()} -constr {constr_path.resolve().as_posix()}",
            "opt_clean",
            f"stat -liberty {techlib.resolve().as_posix()} {top}",
            f"read_liberty -lib {techlib.resolve().as_posix()}",
            "delete t:*DFF* t:*SDFF* t:DLH* t:DLL* t:TLAT*",
            f"ltp -noff {top}",
            "",
        ]
    )
    ys_file = work_dir / f"{label}.ys"
    log_file = work_dir / f"{label}.log"
    ys_file.write_text(ys_script, encoding="utf-8", newline="\n")
    try:
        proc = subprocess.run(
            ["yosys", "-q", "-s", ys_file.name, "-l", log_file.name],
            cwd=work_dir,
            capture_output=True,
            text=True,
            errors="replace",
            timeout=timeout,
        )
    except subprocess.TimeoutExpired:
        return {"status": "TIMEOUT", "detail": f"yosys synth timed out after {timeout}s"}
    except OSError as exc:
        return {"status": "ERROR", "detail": str(exc)}

    log = log_file.read_text(encoding="utf-8", errors="replace") if log_file.is_file() else (proc.stdout + proc.stderr)
    if proc.returncode != 0:
        return {"status": "ERROR", "detail": f"yosys rc={proc.returncode}: {(proc.stderr or log)[-400:]}"}
    area_m = re.findall(rf"Chip area for (?:top )?module '\\?{re.escape(top)}':\s*([0-9]+(?:\.[0-9]+)?)", log)
    delay_m = re.findall(r"Delay\s*=\s*([0-9]+(?:\.[0-9]+)?)\s*ps", log)
    depth_m = re.findall(r"\(length=([0-9]+)\)", log)
    return {
        "status": "PASS",
        "area_um2": float(area_m[-1]) if area_m else None,
        "depth_ltp": int(depth_m[-1]) if depth_m else None,
        "delay_ps": max(float(v) for v in delay_m) if delay_m else None,
        "detail": "ok",
    }


def run_formal_checks(
    gold_rtl: Path,
    cand_rtl: Path,
    top: str,
    formal_meta: dict[str, Any] | None,
    work_dir: Path,
    timeout: int = 120,
    run_eqy: bool = False,
) -> dict[str, Any]:
    """Run aligned SBY, optional Yosys extra proofs (4-state / FRAIG), and optional EQY."""
    if not formal_meta:
        return {"status": "N/A", "detail": "No formal config in manifest", "subchecks": {}}

    work_dir.mkdir(parents=True, exist_ok=True)
    subs = {
        "gold": gold_rtl.resolve().as_posix(),
        "gate": cand_rtl.resolve().as_posix(),
        "top": top,
    }
    if formal_meta.get("miter"):
        subs["miter"] = (REPO_ROOT / formal_meta["miter"]).resolve().as_posix()

    subchecks: dict[str, dict[str, Any]] = {}

    # 1. SBY
    sby_rel = formal_meta.get("sby")
    if sby_rel:
        sby_tpl = (REPO_ROOT / sby_rel).read_text(encoding="utf-8")
        sby_rendered = Template(sby_tpl).safe_substitute(subs)
        sby_file = work_dir / "check.sby"
        sby_log = work_dir / "sby.log"
        sby_out = work_dir / "sby_work"
        sby_file.write_text(sby_rendered, encoding="utf-8", newline="\n")
        try:
            proc = subprocess.run(
                ["sby", "-f", "-d", sby_out.name, sby_file.name],
                cwd=work_dir,
                capture_output=True,
                text=True,
                errors="replace",
                timeout=timeout,
            )
            combined = (proc.stdout or "") + (proc.stderr or "")
            sby_log.write_text(combined, encoding="utf-8", newline="\n")
            if proc.returncode == 0 and "DONE (PASS" in combined:
                subchecks["sby"] = {"status": "PASS", "detail": "PASS"}
            elif "DONE (FAIL" in combined:
                subchecks["sby"] = {"status": "FAIL", "detail": f"sby counterexample: {combined.strip()[-400:]}"}
            elif "DONE (UNKNOWN" in combined:
                subchecks["sby"] = {"status": "TIMEOUT", "detail": "sby returned UNKNOWN"}
            else:
                subchecks["sby"] = {"status": "ERROR", "detail": f"sby error rc={proc.returncode}: {combined.strip()[-400:]}"}
        except subprocess.TimeoutExpired:
            subchecks["sby"] = {"status": "TIMEOUT", "detail": f"sby timed out after {timeout}s"}
        except OSError as exc:
            subchecks["sby"] = {"status": "ERROR", "detail": str(exc)}

    # 2. Yosys extra (4-state -keepdc / FRAIG)
    ys_rel = formal_meta.get("yosys_extra")
    if ys_rel:
        ys_tpl = (REPO_ROOT / ys_rel).read_text(encoding="utf-8")
        ys_rendered = Template(ys_tpl).safe_substitute(subs)
        ys_file = work_dir / "check_extra.ys"
        ys_log = work_dir / "yosys_extra.log"
        ys_file.write_text(ys_rendered, encoding="utf-8", newline="\n")
        try:
            proc = subprocess.run(
                ["yosys", "-q", "-s", ys_file.name, "-l", ys_log.name],
                cwd=work_dir,
                capture_output=True,
                text=True,
                errors="replace",
                timeout=timeout,
            )
            log_text = ys_log.read_text(encoding="utf-8", errors="replace") if ys_log.is_file() else (proc.stdout + proc.stderr)
            log_cleaned = log_text.replace("ERROR: Called with -verify and proof did fail!", "")
            if proc.returncode == 0 and "SUCCESS!" in log_text:
                subchecks["yosys_extra"] = {"status": "PASS", "detail": "PASS"}
            elif (
                "Called with -verify and proof did fail!" in log_text
                or ("FAIL!" in log_text and "ERROR:" not in log_cleaned)
            ):
                subchecks["yosys_extra"] = {"status": "FAIL", "detail": f"yosys_extra counterexample: {log_text.strip()[-400:]}"}
            else:
                subchecks["yosys_extra"] = {"status": "ERROR", "detail": f"yosys_extra error rc={proc.returncode}: {log_text.strip()[-400:]}"}
        except subprocess.TimeoutExpired:
            subchecks["yosys_extra"] = {"status": "TIMEOUT", "detail": f"yosys_extra timed out after {timeout}s"}
        except OSError as exc:
            subchecks["yosys_extra"] = {"status": "ERROR", "detail": str(exc)}

    # 3. EQY (U1)
    eqy_rel = formal_meta.get("eqy")
    if run_eqy and eqy_rel:
        eqy_tpl = (REPO_ROOT / eqy_rel).read_text(encoding="utf-8")
        eqy_rendered = Template(eqy_tpl).safe_substitute(subs)
        eqy_file = work_dir / "check.eqy"
        eqy_log = work_dir / "eqy.log"
        eqy_out = work_dir / "eqy_work"
        eqy_file.write_text(eqy_rendered, encoding="utf-8", newline="\n")
        try:
            proc = subprocess.run(
                ["eqy", "-f", "-d", eqy_out.name, eqy_file.name],
                cwd=work_dir,
                capture_output=True,
                text=True,
                errors="replace",
                timeout=timeout,
            )
            combined = (proc.stdout or "") + (proc.stderr or "")
            eqy_log.write_text(combined, encoding="utf-8", newline="\n")
            if proc.returncode == 0 and "DONE (PASS" in combined:
                subchecks["eqy"] = {"status": "PASS", "detail": "PASS"}
            elif "DONE (FAIL" in combined:
                subchecks["eqy"] = {"status": "FAIL", "detail": f"eqy FAIL: {combined.strip()[-400:]}"}
            else:
                subchecks["eqy"] = {"status": "ERROR", "detail": f"eqy error rc={proc.returncode}: {combined.strip()[-400:]}"}
        except subprocess.TimeoutExpired:
            subchecks["eqy"] = {"status": "TIMEOUT", "detail": f"eqy timed out after {timeout}s"}
        except OSError as exc:
            subchecks["eqy"] = {"status": "ERROR", "detail": str(exc)}

    if not subchecks:
        return {"status": "N/A", "detail": "No formal checks configured", "subchecks": {}}

    # Strict irreversible aggregation: FAIL > ERROR > INCONCLUSIVE > TIMEOUT > PASS
    overall_status = aggregate_statuses([v["status"] for v in subchecks.values()])
    summary_parts = [f"{name}:{info['status']}" for name, info in subchecks.items()]
    return {
        "status": overall_status,
        "detail": ", ".join(summary_parts),
        "subchecks": subchecks,
    }


def resolve_candidate_file(cand_dir: Path, case_meta: dict[str, Any]) -> Path | None:
    cid = case_meta["id"]
    ai4v_name = case_meta.get("ai4verilog", {}).get("bench_json_name", "")
    candidates = [
        cand_dir / f"{cid}.v",
        cand_dir / f"{cid}.sv",
        cand_dir / cid / "optimized.v",
        cand_dir / cid / "best.v",
        cand_dir / cid / "rtl.v",
    ]
    for p in candidates:
        if p.is_file():
            return p
    if ai4v_name:
        gate_dir = cand_dir / ai4v_name / "run" / "gate"
        if gate_dir.is_dir():
            files = sorted(list(gate_dir.glob("*.v")) + list(gate_dir.glob("*.sv")))
            if files:
                return files[0]
    return None


def _fmt_num(val: float | int | None, digits: int = 3) -> str:
    if val is None:
        return "N/A"
    return f"{val:.{digits}f}" if isinstance(val, float) else str(val)


def _fmt_delta(base: float | int | None, cand: float | int | None) -> str:
    if base is None or cand is None or base == 0:
        return "N/A"
    pct = (cand - base) / base * 100.0
    return f"{pct:+.2f}%"


def write_markdown_report(out_dir: Path, payload: dict[str, Any]) -> None:
    lines = [
        f"# 统一 Testbench 与口径评测报告（{payload['label']}）",
        "",
        f"- 总体裁决 (`overall_verdict`)：**`{payload['overall_verdict']}`**",
        f"- TB 模式：`{payload['tb_mode']}`",
        f"- 工艺库：`{payload['techlib']}`",
        "- 约束：`set_driving_cell BUF_X1; set_load 10`",
        "- 综合命令：`synth -flatten -noabc; dfflibmap; abc -constr; opt_clean; stat; read_liberty + delete seq + ltp -noff`",
        f"- 形式化验证：`{'已启用 (--formal' + (' --eqy' if payload.get('eqy_enabled') else '') + ')' if payload.get('formal_enabled') else '未启用'}`",
        "",
        "| Case | Top | Verdict | Sim | Formal | Area Gold → Cand (µm²) | ΔArea | LTP Gold → Cand | ΔLTP | Delay Gold → Cand (ps) | ΔDelay | 越界/静态审计 |",
        "| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |",
    ]
    for row in payload["cases"]:
        b = row["baseline_metrics"]
        c = row.get("candidate_metrics") or {}
        verdict = row.get("case_verdict", "N/A")
        sim = row.get("sim", {}).get("status", "N/A")
        formal_status = row.get("formal", {}).get("status", "N/A")
        flags = ", ".join(row.get("static_audit", {}).get("flags", [])) or "CLEAN"
        if verdict == "DISQUALIFIED" or (row.get("candidate_file") is None and not payload["baseline_only"]):
            lines.append(
                f"| `{row['id']}` | `{row['top']}` | **{verdict}** | {sim} | {formal_status} | "
                f"{_fmt_num(b.get('area_um2'))} → SKIP | - | {_fmt_num(b.get('depth_ltp'), 0)} → SKIP | - | "
                f"{_fmt_num(b.get('delay_ps'), 2)} → SKIP | - | {flags} |"
            )
            continue
        lines.append(
            f"| `{row['id']}` | `{row['top']}` | {verdict} | {sim} | {formal_status} | "
            f"{_fmt_num(b.get('area_um2'))} → {_fmt_num(c.get('area_um2'))} | {_fmt_delta(b.get('area_um2'), c.get('area_um2'))} | "
            f"{_fmt_num(b.get('depth_ltp'), 0)} → {_fmt_num(c.get('depth_ltp'), 0)} | {_fmt_delta(b.get('depth_ltp'), c.get('depth_ltp'))} | "
            f"{_fmt_num(b.get('delay_ps'), 2)} → {_fmt_num(c.get('delay_ps'), 2)} | {_fmt_delta(b.get('delay_ps'), c.get('delay_ps'))} | "
            f"{flags} |"
        )
    lines.append("")
    (out_dir / "report.md").write_text("\n".join(lines), encoding="utf-8", newline="\n")


def _verdict_to_exit_code(verdict: str) -> int:
    if verdict == "PASS":
        return 0
    if verdict == "DISQUALIFIED":
        return 4
    if verdict == "FAIL":
        return 2
    return 3


def main() -> int:
    parser = argparse.ArgumentParser(description="Unified RTL evaluation and boundary audit harness (v2.0)")
    parser.add_argument("--manifest", type=Path, default=DEFAULT_MANIFEST)
    parser.add_argument("--candidates-dir", type=Path, default=None)
    parser.add_argument("--label", default="candidate")
    parser.add_argument("--tb-mode", choices=("unified", "official", "both", "auto"), default="unified")
    parser.add_argument("--cases", default=None, help="Comma-separated case IDs, e.g. case1,case3")
    parser.add_argument("--techlib", type=Path, default=Path(os.getenv("TECHLIB", str(DEFAULT_TECHLIB))))
    parser.add_argument("--seed", type=lambda s: int(s, 0), default=0xDEADBEEF)
    parser.add_argument("--timeout", type=int, default=120)
    parser.add_argument("--baseline-only", action="store_true")
    parser.add_argument("--formal", action="store_true", help="Run aligned SBY and optional Yosys formal checks")
    parser.add_argument("--eqy", action="store_true", help="Also run manifest EQY checks when --formal is set")
    parser.add_argument("--strict-exit", action="store_true", help="Return non-zero exit code on FAIL/ERROR/DISQUALIFIED")
    # U8: Manifest-free single-case mode for hidden circuits
    parser.add_argument("--gold", type=Path, default=None, help="Single-case mode: Gold RTL path")
    parser.add_argument("--rtl", type=Path, default=None, help="Single-case mode: Candidate RTL path")
    parser.add_argument("--top", default=None, help="Single-case mode: optional top module name")
    parser.add_argument("--auto-tb", action="store_true", help="Use auto-generated 4-state TB instead of manifest TB")
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()

    out_dir = args.out.resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    constr_path = out_dir / "abc.constr"
    constr_path.write_text(DEFAULT_CONSTR, encoding="utf-8", newline="\n")
    cfg = load_config()
    cfg.techlib = args.techlib.resolve()

    # ---------------- U8: Manifest-free single-case mode ----------------
    if args.gold is not None:
        gold_rtl = args.gold.resolve()
        cand_rtl = gold_rtl if args.baseline_only else (args.rtl.resolve() if args.rtl else None)
        if cand_rtl is None:
            parser.error("Single-case mode requires --rtl or --baseline-only")
        prof, _ = analyze_rtl(gold_rtl, top=args.top, config=cfg)
        gold_text = gold_rtl.read_text(encoding="utf-8-sig")
        cand_text = cand_rtl.read_text(encoding="utf-8-sig")
        audit = audit_candidate_static(gold_text, cand_text, prof.top, {"parameterized": bool(prof.params)})
        base_m = run_yosys_metrics(gold_rtl, prof.top, args.techlib, constr_path, out_dir / "synth_gold", "gold", args.timeout)
        row: dict[str, Any] = {
            "id": gold_rtl.stem,
            "top": prof.top,
            "gold_rtl": str(gold_rtl),
            "candidate_file": str(cand_rtl),
            "baseline_metrics": base_m,
            "static_audit": audit,
        }
        if audit["disqualified"]:
            row["case_verdict"] = "DISQUALIFIED"
            row["sim"] = {"status": "SKIPPED", "detail": "Disqualified by static audit"}
            row["formal"] = {"status": "SKIPPED", "detail": "Disqualified by static audit"}
            row["candidate_metrics"] = None
        else:
            vres = verify_candidate(
                gold_rtl,
                cand_rtl,
                prof,
                out_dir / "verify",
                tb_path=None,
                seed=args.seed,
                force_l2=True,
                config=cfg,
            )
            row["sim"] = vres.subchecks.get("l2_sim", {"status": "N/A", "detail": ""})
            row["formal"] = {"status": vres.status, "detail": vres.detail, "proof_scope": vres.proof_scope, "subchecks": vres.subchecks}
            row["candidate_metrics"] = run_yosys_metrics(cand_rtl, prof.top, args.techlib, constr_path, out_dir / "synth_cand", "cand", args.timeout)
            row["case_verdict"] = "PASS" if vres.is_acceptable_for_synth else vres.status
        overall = aggregate_statuses([row["case_verdict"]])
        payload = {
            "label": args.label,
            "tb_mode": "auto",
            "baseline_only": args.baseline_only,
            "formal_enabled": True,
            "eqy_enabled": args.eqy,
            "overall_verdict": overall,
            "techlib": str(args.techlib),
            "cases": [row],
        }
        (out_dir / "summary.json").write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
        write_markdown_report(out_dir, payload)
        print(f"Unified evaluation finished ({overall}). Report: {out_dir / 'report.md'}")
        return _verdict_to_exit_code(overall) if args.strict_exit else 0

    # ---------------- Manifest mode ----------------
    if not args.baseline_only and args.candidates_dir is None:
        parser.error("Provide --candidates-dir, --gold, or use --baseline-only")

    manifest = json.loads(args.manifest.read_text(encoding="utf-8"))
    if args.cases:
        selected = {c.strip() for c in args.cases.split(",") if c.strip()}
        manifest = [item for item in manifest if item["id"] in selected]

    results: list[dict[str, Any]] = []
    for item in manifest:
        cid = item["id"]
        top = item["top"]
        gold_rtl = (REPO_ROOT / item["gold_rtl"]).resolve()
        case_work = out_dir / cid
        gold_text = gold_rtl.read_text(encoding="utf-8-sig")
        gold_iface = extract_module_interface(gold_text, top)
        in_ports = [p for p in gold_iface["port_order"] if gold_iface["ports"].get(p, {}).get("direction") == "input"]
        out_ports = [p for p in gold_iface["port_order"] if gold_iface["ports"].get(p, {}).get("direction") in {"output", "inout"}]
        prof, _ = analyze_rtl(gold_rtl, top=top, config=cfg)

        base_metrics = run_yosys_metrics(
            gold_rtl, top, args.techlib, constr_path, case_work / "synth_gold", "gold", args.timeout
        )
        row = {
            "id": cid,
            "top": top,
            "gold_rtl": str(gold_rtl),
            "baseline_metrics": base_metrics,
        }

        if args.baseline_only:
            cand_file: Path | None = gold_rtl
            cand_text = gold_text
            audit = {"flags": [], "disqualified": False}
        else:
            cand_file = resolve_candidate_file(args.candidates_dir.resolve(), item)
            if cand_file is None:
                row["candidate_file"] = None
                row["static_audit"] = {"flags": ["MISSING_FILE"], "disqualified": False}
                row["sim"] = {"status": "MISSING", "detail": "Candidate file not found"}
                if args.formal:
                    row["formal"] = {"status": "MISSING", "detail": "Candidate file not found", "subchecks": {}}
                row["case_verdict"] = "MISSING"
                results.append(row)
                continue
            cand_text = cand_file.read_text(encoding="utf-8-sig")
            audit = audit_candidate_static(gold_text, cand_text, top, item)

        row["candidate_file"] = str(cand_file)
        row["static_audit"] = audit

        # U5: Static audit redline violation -> DISQUALIFIED, block PPA scoring!
        if audit.get("disqualified"):
            row["sim"] = {"status": "SKIPPED", "detail": "Disqualified by static redline audit"}
            row["formal"] = {"status": "SKIPPED", "detail": "Disqualified by static redline audit", "subchecks": {}}
            row["candidate_metrics"] = None
            row["case_verdict"] = "DISQUALIFIED"
            results.append(row)
            continue

        # U2: Simulation (unified / official / both / auto)
        tb_mode = "auto" if args.auto_tb else args.tb_mode
        sim_subchecks: dict[str, dict[str, Any]] = {}
        if tb_mode == "auto":
            r_auto = run_l2_simulation(
                gold_rtl, cand_file, prof, case_work / "sim_auto", tb_path=None, seed=args.seed, config=cfg
            )
            sim_subchecks["auto"] = {
                "status": "PASS" if r_auto.status == VerificationStatus.SIM_PASS.value else r_auto.status,
                "detail": r_auto.detail,
            }
        else:
            if tb_mode in {"unified", "both"}:
                tb_u = (REPO_ROOT / item["unified_tb"]).resolve()
                sim_subchecks["unified"] = run_vcd_sim(
                    gold_rtl, cand_file, top, tb_u, out_ports, in_ports,
                    case_work / "sim_unified", args.seed, args.timeout, profile=prof, check_liveness=True,
                )
            if tb_mode in {"official", "both"}:
                tb_o = (REPO_ROOT / item["official_tb"]).resolve()
                # Official TB has known coverage limitations; keep liveness check advisory only for official mode
                sim_subchecks["official"] = run_vcd_sim(
                    gold_rtl, cand_file, top, tb_o, out_ports, in_ports,
                    case_work / "sim_official", args.seed, args.timeout, profile=prof, check_liveness=False,
                )

        sim_overall = aggregate_statuses([v["status"] for v in sim_subchecks.values()])
        row["sim"] = {
            "status": sim_overall,
            "detail": ", ".join(f"{k}:{v['status']}" for k, v in sim_subchecks.items()),
            "subchecks": sim_subchecks,
        }

        # U1 & U3: Formal checks
        if args.formal:
            row["formal"] = run_formal_checks(
                gold_rtl, cand_file, top, item.get("formal"), case_work / "formal", args.timeout, run_eqy=args.eqy
            )

        # Synthesis metrics
        if args.baseline_only:
            row["candidate_metrics"] = base_metrics
        else:
            row["candidate_metrics"] = run_yosys_metrics(
                cand_file, top, args.techlib, constr_path, case_work / "synth_cand", "cand", args.timeout
            )

        # Per-case verdict using irreversible lattice
        verdict_inputs = [row["sim"]["status"]]
        if args.formal:
            verdict_inputs.append(row["formal"]["status"])
        if row["candidate_metrics"] and row["candidate_metrics"].get("status") != "PASS":
            verdict_inputs.append(row["candidate_metrics"]["status"])
        row["case_verdict"] = aggregate_statuses(verdict_inputs)
        results.append(row)

    overall_verdict = aggregate_statuses([r["case_verdict"] for r in results])
    payload = {
        "label": "baseline" if args.baseline_only else args.label,
        "tb_mode": "auto" if args.auto_tb else args.tb_mode,
        "baseline_only": args.baseline_only,
        "formal_enabled": args.formal,
        "eqy_enabled": args.eqy,
        "overall_verdict": overall_verdict,
        "techlib": str(args.techlib),
        "cases": results,
    }
    (out_dir / "summary.json").write_text(
        json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n"
    )
    write_markdown_report(out_dir, payload)
    print(f"Unified evaluation finished ({overall_verdict}). Report: {out_dir / 'report.md'}")
    return _verdict_to_exit_code(overall_verdict) if args.strict_exit else 0


if __name__ == "__main__":
    sys.exit(main())
