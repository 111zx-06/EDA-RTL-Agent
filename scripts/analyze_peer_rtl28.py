#!/usr/bin/env python3
"""0-Token reproducible analysis and local codebase probe for benchmarks/peer_rtl28."""

from __future__ import annotations

import argparse
import csv
import json
import math
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from src.synthesis.evaluator import run_synthesis
from src.utils.arithmetic import recognize_arithmetic
from src.utils.config import load_config
from src.utils.rtl_analyzer import analyze_rtl
from src.verifier.sync_reset_guard import (
    _control_names,
    has_explicit_reset_else_guard,
    needs_xz_guard,
)

PEER_DIR = REPO_ROOT / "benchmarks" / "peer_rtl28"


def _to_float(val: str) -> float | None:
    if val is None or val == "":
        return None
    try:
        return float(val)
    except ValueError:
        return None


def _to_int(val: str) -> int | None:
    if val is None or val == "":
        return None
    try:
        return int(val)
    except ValueError:
        try:
            f = float(val)
            return int(f) if f.is_integer() else None
        except ValueError:
            return None


def _pearson(xs: list[float], ys: list[float]) -> float | None:
    n = len(xs)
    if n < 2:
        return None
    mx = sum(xs) / n
    my = sum(ys) / n
    num = sum((x - mx) * (y - my) for x, y in zip(xs, ys))
    dx = math.sqrt(sum((x - mx) ** 2 for x in xs))
    dy = math.sqrt(sum((y - my) ** 2 for y in ys))
    if dx == 0 or dy == 0:
        return None
    return num / (dx * dy)


def _ranks(vals: list[float]) -> list[float]:
    indexed = sorted(enumerate(vals), key=lambda p: p[1])
    ranks = [0.0] * len(vals)
    i = 0
    while i < len(indexed):
        j = i
        while j + 1 < len(indexed) and indexed[j + 1][1] == indexed[i][1]:
            j += 1
        avg_rank = (i + j) / 2.0 + 1.0
        for k in range(i, j + 1):
            ranks[indexed[k][0]] = avg_rank
        i = j + 1
    return ranks


def _spearman(xs: list[float], ys: list[float]) -> float | None:
    if len(xs) < 2:
        return None
    return _pearson(_ranks(xs), _ranks(ys))


def _load_csv(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def _stim_port_map(profile: Any, reset_name: str) -> list[dict[str, Any]]:
    """Build exact stimulus bit ordering: reset first (if any), then non-clock inputs in port order."""
    inp_ports = [p for p in profile.ports if p.direction in {"input", "inout"}]
    clock_names = {c.name for c in profile.clocks}
    ordered = []
    if reset_name:
        for p in inp_ports:
            if p.name == reset_name:
                ordered.append(p)
    for p in inp_ports:
        if p.name in clock_names or p.name == reset_name:
            continue
        ordered.append(p)
    cursor = 0
    result = []
    for p in ordered:
        result.append(
            {
                "name": p.name,
                "width": p.width,
                "start": cursor,
                "end": cursor + p.width,
                "is_reset": p.name == reset_name,
                "is_1bit_control": (p.name != reset_name and p.width == 1),
            }
        )
        cursor += p.width
    return result


def _attribute_xz_stim(first_mismatch: str, port_map: list[dict[str, Any]]) -> dict[str, Any]:
    """Map x/z positions in first_mismatch stim= back to port names and bit offsets."""
    m = re.search(r"stim=([01xzXZ]+)", first_mismatch or "")
    if not m:
        return {"stim": None, "total_bits": sum(p["width"] for p in port_map), "matched_width": False, "xz_hits": []}
    stim = m.group(1)
    total_bits = sum(p["width"] for p in port_map)
    hits = []
    for idx, ch in enumerate(stim):
        if ch.lower() in {"x", "z"}:
            port_info = None
            for pm in port_map:
                if pm["start"] <= idx < pm["end"]:
                    # MSB-first within each port slice
                    bit_from_msb = idx - pm["start"]
                    bit_idx = pm["width"] - 1 - bit_from_msb
                    port_info = {
                        "stim_pos": idx,
                        "value": ch.lower(),
                        "port": pm["name"],
                        "port_width": pm["width"],
                        "bit_index": bit_idx,
                        "is_reset": pm["is_reset"],
                        "is_1bit_control": pm["is_1bit_control"],
                    }
                    break
            hits.append(port_info or {"stim_pos": idx, "value": ch.lower(), "port": "UNKNOWN"})
    return {
        "stim": stim,
        "stim_len": len(stim),
        "total_bits": total_bits,
        "matched_width": len(stim) == total_bits,
        "xz_hits": hits,
    }


def _extract_yosys_mapped_cell_count(mapped_json_path: str | None, top: str) -> tuple[int, int]:
    """Return (total_cells, seq_cells) from Yosys write_json mapped netlist if present."""
    if not mapped_json_path:
        return 0, 0
    p = Path(mapped_json_path)
    if not p.is_file():
        return 0, 0
    try:
        data = json.loads(p.read_text(encoding="utf-8", errors="replace"))
        cells = data.get("modules", {}).get(top, {}).get("cells", {})
        seq = sum(
            1
            for c in cells.values()
            if str(c.get("type", "")).startswith(("DFF", "SDFF", "DLH", "DLL", "TLAT"))
        )
        return len(cells), seq
    except (OSError, json.JSONDecodeError):
        return 0, 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Analyze peer RTL28 dataset and run 0-Token local probes")
    parser.add_argument("--write-manifest", action="store_true", help="Write benchmarks/peer_rtl28/manifest.json")
    parser.add_argument(
        "--out",
        default="output/peer_rtl28_analysis/analysis.json",
        help="Path for output analysis JSON",
    )
    args = parser.parse_args()

    cfg = load_config()
    manifest_rows = _load_csv(PEER_DIR / "manifest.csv")
    cases_rows = _load_csv(PEER_DIR / "data" / "cases.csv")
    summary_rows = _load_csv(PEER_DIR / "data" / "summary.csv")
    paired_rows = _load_csv(PEER_DIR / "data" / "paired.csv")

    synth_root = REPO_ROOT / "output" / "peer_rtl28_analysis" / "baseline_synth"
    synth_root.mkdir(parents=True, exist_ok=True)

    # Index peer baseline metrics from onlineD (all 28 rows have valid A_orig_*)
    peer_orig: dict[str, dict[str, float | None]] = {}
    cases_by_track_top: dict[tuple[str, str], dict[str, str]] = {}
    for r in cases_rows:
        cases_by_track_top[(r["track"], r["top"])] = r
        if r["track"] == "onlineD":
            peer_orig[r["top"]] = {
                "A_orig_area": _to_float(r["A_orig_area"]),
                "A_orig_seq": _to_float(r["A_orig_seq"]),
                "A_orig_ps": _to_float(r["A_orig_ps"]),
                "orig_ABC_ps": _to_float(r["orig_ABC_ps"]),
            }

    manifest_json: list[dict[str, Any]] = []
    probe_a_profiles: list[dict[str, Any]] = []
    probe_b_synth: list[dict[str, Any]] = []
    probe_c_structures: list[dict[str, Any]] = []
    profiles_by_top: dict[str, Any] = {}
    texts_by_top: dict[str, str] = {}

    for m in manifest_rows:
        top = m["top"]
        rtl_path = PEER_DIR / m["file"]
        rtl_text = rtl_path.read_text(encoding="utf-8-sig")
        texts_by_top[top] = rtl_text
        line_count = len(rtl_text.splitlines())

        # Probe A: analyze_rtl()
        profile, _guardrails = analyze_rtl(rtl_path, top, config=cfg)
        profiles_by_top[top] = profile

        in_bits = sum(p.width for p in profile.ports if p.direction in {"input", "inout"})
        out_bits = sum(p.width for p in profile.ports if p.direction == "output")
        param_names = [p.name for p in getattr(profile, "params", [])]

        manifest_json.append(
            {
                "id": top,
                "top": top,
                "cohort": m["cohort"],
                "type": "sequential" if m["kind"] == "seq" else "combinational",
                "kind": m["kind"],
                "clock": m["clock"],
                "reset": m["reset"],
                "reset_level": _to_int(m["reset_level"]) if m["reset_level"] != "" else None,
                "rtl": f"benchmarks/peer_rtl28/{m['file']}",
                "sha256": m["sha256"],
                "lines": line_count,
                "ports": len(profile.ports),
                "input_bits": in_bits,
                "output_bits": out_bits,
                "params": param_names,
                "has_4state_literals": bool(profile.has_4state_literals),
            }
        )

        expected_seq = m["kind"] == "seq"
        det_clks = [c.name for c in profile.clocks]
        det_rsts = [
            {"name": r.name, "active_high": bool(r.active_high), "is_async": bool(r.is_async)}
            for r in profile.resets
        ]
        clk_ok = (det_clks == [m["clock"]]) if expected_seq else (len(det_clks) == 0)
        rst_ok = True
        if expected_seq and m["reset"]:
            expected_active_high = m["reset_level"] == "1"
            rst_ok = any(r["name"] == m["reset"] and r["active_high"] == expected_active_high for r in det_rsts)
        elif not expected_seq:
            rst_ok = len(det_rsts) == 0

        probe_a_profiles.append(
            {
                "top": top,
                "cohort": m["cohort"],
                "expected_kind": m["kind"],
                "detected_seq": bool(profile.is_sequential),
                "kind_match": bool(profile.is_sequential) == expected_seq,
                "expected_clock": m["clock"],
                "detected_clocks": det_clks,
                "clock_match": clk_ok,
                "expected_reset": m["reset"],
                "expected_reset_level": m["reset_level"],
                "detected_resets": det_rsts,
                "reset_match": rst_ok,
                "has_4state_literals": bool(profile.has_4state_literals),
                "signal_confidence": profile.signal_confidence,
                "unreset_registers": list(profile.unreset_registers),
                "control_1bit_inputs": _control_names(profile),
            }
        )

        # Probe B: run_synthesis() under local Yosys 0.72
        case_synth_dir = synth_root / top
        metrics, artifacts = run_synthesis(
            rtl_path,
            top,
            case_synth_dir,
            label="base",
            config=cfg,
            export_diag_json=True,
        )
        json_cells, json_seq_cells = _extract_yosys_mapped_cell_count(artifacts.get("mapped_json_path"), top)
        po = peer_orig.get(top, {})
        area_diff = (
            round(metrics.area_um2 - po["A_orig_area"], 4)
            if metrics.area_um2 is not None and po.get("A_orig_area") is not None
            else None
        )
        abc_diff = (
            round(metrics.delay_ps - po["orig_ABC_ps"], 4)
            if metrics.delay_ps is not None and po.get("orig_ABC_ps") is not None
            else None
        )
        probe_b_synth.append(
            {
                "top": top,
                "cohort": m["cohort"],
                "kind": m["kind"],
                "status": metrics.status,
                "y72_area_um2": metrics.area_um2,
                "y72_seq_area_um2": metrics.seq_area_um2,
                "y72_cell_count": metrics.cell_count,
                "y72_json_cell_count": json_cells,
                "y72_json_seq_cells": json_seq_cells,
                "y72_abc_delay_ps": metrics.delay_ps,
                "y72_depth_ltp": metrics.depth_ltp,
                "y33_area_um2": po.get("A_orig_area"),
                "y33_seq_area_um2": po.get("A_orig_seq"),
                "y33_abc_delay_ps": po.get("orig_ABC_ps"),
                "y33_sta_arrival_ps": po.get("A_orig_ps"),
                "area_delta_y72_minus_y33": area_diff,
                "abc_delta_y72_minus_y33": abc_diff,
                "detail": metrics.detail,
            }
        )

        # Probe C: recognize_arithmetic() using pre_techmap JSON
        pre_json_path = artifacts.get("pre_techmap_json_path")
        ir = None
        err = None
        if pre_json_path and Path(pre_json_path).is_file():
            try:
                pre_data = json.loads(Path(pre_json_path).read_text(encoding="utf-8", errors="replace"))
                mod = pre_data.get("modules", {}).get(top)
                if mod is not None:
                    ir = recognize_arithmetic(mod, rtl_text, profile)
            except Exception as exc:  # noqa: BLE001
                err = str(exc)
        probe_c_structures.append(
            {
                "top": top,
                "cohort": m["cohort"],
                "kind": m["kind"],
                "matched": bool(ir),
                "ir_kind": ir.get("kind") if ir else None,
                "ir_width": ir.get("width") if ir else None,
                "error": err,
            }
        )

    if args.write_manifest:
        manifest_path = PEER_DIR / "manifest.json"
        manifest_path.write_text(
            json.dumps(manifest_json, indent=2, ensure_ascii=False) + "\n",
            encoding="utf-8",
            newline="\n",
        )

    # ---- Quantitative analysis from peer CSVs ----
    # 1. Track summaries
    tracks_summary = []
    for s in summary_rows:
        tracks_summary.append(
            {
                "group": s["group"],
                "mode": s["mode"],
                "N": _to_int(s["N"]),
                "correct": _to_int(s["correct"]),
                "changed": _to_int(s["changed"]),
                "passed": _to_int(s["passed"]),
                "unchanged": _to_int(s["unchanged"]),
                "xz_fail": _to_int(s["xz_fail"]),
                "binary_fail": _to_int(s["binary_fail"]),
                "error": _to_int(s["error"]),
                "timeout": _to_int(s["timeout"]),
                "formal_unresolved": _to_int(s["formal_unresolved"]),
                "g": _to_float(s["g"]),
                "area_pct": _to_float(s["area_pct"]),
                "delay_pct": _to_float(s["delay_pct"]),
                "defined_g": _to_float(s["defined_g"]),
                "safe_g": _to_float(s["safe_g"]),
                "robust_g": _to_float(s["robust_g"]),
                "B_g": _to_float(s["B_g"]),
                "tokens": _to_int(s["tokens"]),
                "calls": _to_int(s["calls"]),
                "reserved": _to_int(s["reserved"]),
                "wall_s": _to_float(s["wall_s"]),
                "mean_s": _to_float(s["mean_s"]),
                "median_s": _to_float(s["median_s"]),
                "p90_s": _to_float(s["p90_s"]),
            }
        )

    # 2. Paired comparison table (28 cases onlineD vs onlineH)
    paired_cases = []
    d_strict_wins = h_strict_wins = strict_ties = 0
    for m in manifest_rows:
        top = m["top"]
        rd = cases_by_track_top[("onlineD", top)]
        rh = cases_by_track_top[("onlineH", top)]
        dg = _to_float(rd["g"]) or 0.0
        hg = _to_float(rh["g"]) or 0.0
        if abs(dg - hg) <= 1e-6:
            strict_ties += 1
            winner = "tie"
        elif dg > hg:
            d_strict_wins += 1
            winner = "onlineD"
        else:
            h_strict_wins += 1
            winner = "onlineH"
        paired_cases.append(
            {
                "top": top,
                "cohort": m["cohort"],
                "kind": m["kind"],
                "strict_winner": winner,
                "D_status": rd["status"],
                "D_internal": rd["internal"],
                "D_proof": rd["proof"],
                "D_area_pct": _to_float(rd["area_pct"]),
                "D_delay_pct": _to_float(rd["delay_pct"]),
                "D_g": _to_float(rd["g"]),
                "D_defined_g": _to_float(rd["defined_g"]),
                "D_safe_g": _to_float(rd["safe_g"]),
                "D_robust_g": _to_float(rd["robust_g"]),
                "D_B_g": _to_float(rd["B_g"]),
                "D_tokens": _to_int(rd["tokens"]),
                "D_calls": _to_int(rd["calls"]),
                "D_wall_s": _to_float(rd["wall_s"]),
                "H_status": rh["status"],
                "H_internal": rh["internal"],
                "H_proof": rh["proof"],
                "H_area_pct": _to_float(rh["area_pct"]),
                "H_delay_pct": _to_float(rh["delay_pct"]),
                "H_g": _to_float(rh["g"]),
                "H_defined_g": _to_float(rh["defined_g"]),
                "H_safe_g": _to_float(rh["safe_g"]),
                "H_robust_g": _to_float(rh["robust_g"]),
                "H_B_g": _to_float(rh["B_g"]),
                "H_tokens": _to_int(rh["tokens"]),
                "H_calls": _to_int(rh["calls"]),
                "H_wall_s": _to_float(rh["wall_s"]),
            }
        )

    # 3. Token & runtime breakdown for onlineD
    token_breakdown: dict[str, dict[str, Any]] = defaultdict(
        lambda: {"count": 0, "tokens": 0, "calls": 0, "wall_s": 0.0, "cases": []}
    )
    for m in manifest_rows:
        rd = cases_by_track_top[("onlineD", m["top"])]
        st = rd["status"]
        b = token_breakdown[st]
        b["count"] += 1
        b["tokens"] += _to_int(rd["tokens"]) or 0
        b["calls"] += _to_int(rd["calls"]) or 0
        b["wall_s"] = round(b["wall_s"] + (_to_float(rd["wall_s"]) or 0.0), 3)
        b["cases"].append(m["top"])
    total_d_tokens = sum(b["tokens"] for b in token_breakdown.values())
    for b in token_breakdown.values():
        b["token_share_pct"] = round(100.0 * b["tokens"] / total_d_tokens, 2) if total_d_tokens else 0.0

    # 4. Deep root-cause analysis of 16 onlineD xz_fail cases + Probe D coverage gap
    xz_failures = []
    comb_xz_total = comb_covered_by_current = 0
    seq_xz_total = seq_covered_by_current = seq_guard_active = 0
    lost_defined_g_sum = 0.0
    pure_x_repro_count = 0
    bin_diff_zero_count = 0
    port_category_counts: Counter[str] = Counter()

    for m in manifest_rows:
        top = m["top"]
        rd = cases_by_track_top[("onlineD", top)]
        if rd["status"] != "xz_fail":
            continue
        profile = profiles_by_top[top]
        rtl_text = texts_by_top[top]
        port_map = _stim_port_map(profile, m["reset"])
        attr = _attribute_xz_stim(rd["first_mismatch"], port_map)
        hits = attr["xz_hits"]
        first_hit = hits[0] if hits else None

        bin_diff = _to_int(rd["binary_diff"])
        xz_diff = _to_int(rd["xz_diff"])
        x_only = _to_int(rd["x_only_diff"])
        def_g = _to_float(rd["defined_g"]) or 0.0
        lost_defined_g_sum += def_g
        if bin_diff == 0:
            bin_diff_zero_count += 1
        if xz_diff is not None and x_only is not None and xz_diff == x_only:
            pure_x_repro_count += 1

        # Classify triggering port category
        if not attr["matched_width"] or not first_hit or first_hit.get("port") == "UNKNOWN":
            category = "unmapped"
        elif first_hit.get("is_reset"):
            category = "reset_port"
        elif first_hit.get("is_1bit_control"):
            category = "1bit_control"
        else:
            category = "multibit_port"
        port_category_counts[category] += 1

        # Probe D: current codebase X/Z coverage
        if m["kind"] == "comb":
            comb_xz_total += 1
            current_covered = bool(profile.has_4state_literals)
            if current_covered:
                comb_covered_by_current += 1
            current_gap = (
                "covered_by_l1_comb_xprop"
                if current_covered
                else "uncovered:run_l1_formal_skips_xprop_when_has_4state_literals_is_False"
            )
        else:
            seq_xz_total += 1
            guard_active = needs_xz_guard(rtl_text, profile)
            ctrl_names = _control_names(profile)
            rst_else = has_explicit_reset_else_guard(rtl_text, profile)
            if guard_active:
                seq_guard_active += 1
            if category == "1bit_control" and first_hit and first_hit["port"] in ctrl_names:
                current_covered = True
                current_gap = "covered_by_control_xz_1bit"
            elif category == "reset_port" and first_hit and first_hit["port"] in rst_else:
                current_covered = True
                current_gap = "covered_by_sync_reset_xz"
            elif category == "reset_port":
                current_covered = False
                current_gap = "uncovered_or_partial:reset_xz_only_auto_for_explicit_else_if_reset"
            elif category == "multibit_port":
                current_covered = False
                current_gap = "uncovered:control_xz_only_perturbs_1bit_inputs"
            else:
                current_covered = False
                current_gap = "uncovered_or_unmapped"
            if current_covered:
                seq_covered_by_current += 1

        xz_failures.append(
            {
                "top": top,
                "cohort": m["cohort"],
                "kind": m["kind"],
                "internal": rd["internal"],
                "proof": rd["proof"],
                "binary_diff": bin_diff,
                "xz_diff": xz_diff,
                "x_only_diff": x_only,
                "defined_g": def_g,
                "area_pct_if_defined": round(100.0 * (1.0 - (_to_float(rd["A_out_area"]) or 0) / (_to_float(rd["A_orig_area"]) or 1)), 4),
                "delay_pct_if_defined": round(100.0 * (1.0 - (_to_float(rd["A_out_ps"]) or 0) / (_to_float(rd["A_orig_ps"]) or 1)), 4),
                "has_4state_literals": bool(profile.has_4state_literals),
                "stim_attribution": attr,
                "trigger_category": category,
                "trigger_port": first_hit.get("port") if first_hit else None,
                "trigger_port_width": first_hit.get("port_width") if first_hit else None,
                "trigger_bit_index": first_hit.get("bit_index") if first_hit else None,
                "current_xz_covered": current_covered,
                "current_xz_gap": current_gap,
                "first_mismatch": rd["first_mismatch"],
            }
        )

    # 5. ABC Delay vs OpenSTA Actual Arrival divergence (21 changed onlineD deliveries)
    delay_compare = []
    abc_pcts = []
    sta_pcts = []
    abs_diffs = []
    sign_flips = []
    neg_defined_g = []
    for m in manifest_rows:
        rd = cases_by_track_top[("onlineD", m["top"])]
        if rd["changed"] != "True" and rd["changed"] != "1":
            continue
        o_area = _to_float(rd["A_orig_area"])
        n_area = _to_float(rd["A_out_area"])
        o_ps = _to_float(rd["A_orig_ps"])
        n_ps = _to_float(rd["A_out_ps"])
        o_abc = _to_float(rd["orig_ABC_ps"])
        n_abc = _to_float(rd["out_ABC_ps"])
        if None in (o_area, n_area, o_ps, n_ps, o_abc, n_abc) or o_ps == 0 or o_abc == 0:
            continue
        area_pct = 100.0 * (1.0 - n_area / o_area)
        sta_pct = 100.0 * (1.0 - n_ps / o_ps)
        abc_pct = 100.0 * (1.0 - n_abc / o_abc)
        abc_g = (5.0 * area_pct + 3.0 * abc_pct) / 8.0
        def_g = _to_float(rd["defined_g"]) or 0.0
        diff = abc_pct - sta_pct
        flip = (abc_pct > 0 and sta_pct < 0) or (abc_pct < 0 and sta_pct > 0)
        abc_pcts.append(abc_pct)
        sta_pcts.append(sta_pct)
        abs_diffs.append(abs(diff))
        row = {
            "top": m["top"],
            "cohort": m["cohort"],
            "kind": m["kind"],
            "status": rd["status"],
            "area_pct": round(area_pct, 4),
            "sta_delay_pct": round(sta_pct, 4),
            "abc_delay_pct": round(abc_pct, 4),
            "abc_minus_sta_pp": round(diff, 4),
            "sign_flip": flip,
            "defined_g_sta": round(def_g, 4),
            "defined_g_abc": round(abc_g, 4),
            "orig_sta_ps": o_ps,
            "out_sta_ps": n_ps,
            "orig_abc_ps": o_abc,
            "out_abc_ps": n_abc,
        }
        delay_compare.append(row)
        if flip:
            sign_flips.append(m["top"])
        if def_g < 0:
            neg_defined_g.append(row)

    # Probe summaries
    probe_a_summary = {
        "total": len(probe_a_profiles),
        "kind_matches": sum(1 for x in probe_a_profiles if x["kind_match"]),
        "clock_matches": sum(1 for x in probe_a_profiles if x["clock_match"]),
        "reset_matches": sum(1 for x in probe_a_profiles if x["reset_match"]),
        "has_4state_literals_count": sum(1 for x in probe_a_profiles if x["has_4state_literals"]),
        "mismatches": [
            x for x in probe_a_profiles if not (x["kind_match"] and x["clock_match"] and x["reset_match"])
        ],
    }

    synth_ok = [x for x in probe_b_synth if x["status"] == "PASS"]
    y72_areas = [x["y72_area_um2"] for x in synth_ok if x["y72_area_um2"] is not None]
    y33_areas = [x["y33_area_um2"] for x in synth_ok if x["y33_area_um2"] is not None]
    y72_abc = [x["y72_abc_delay_ps"] for x in synth_ok if x["y72_abc_delay_ps"] is not None]
    y33_abc = [x["y33_abc_delay_ps"] for x in synth_ok if x["y33_abc_delay_ps"] is not None]
    probe_b_summary = {
        "total": len(probe_b_synth),
        "synth_pass": len(synth_ok),
        "cell_count_gt0": sum(1 for x in synth_ok if (x["y72_cell_count"] or 0) > 0),
        "seq_area_gt0_for_seq": sum(
            1 for x in synth_ok if x["kind"] == "seq" and (x["y72_seq_area_um2"] or 0) > 0
        ),
        "seq_total": sum(1 for x in probe_b_synth if x["kind"] == "seq"),
        "mean_area_y72": round(sum(y72_areas) / len(y72_areas), 3) if y72_areas else None,
        "mean_area_y33": round(sum(y33_areas) / len(y33_areas), 3) if y33_areas else None,
        "max_abs_area_delta": round(
            max(abs(x["area_delta_y72_minus_y33"]) for x in synth_ok if x["area_delta_y72_minus_y33"] is not None), 3
        )
        if synth_ok
        else None,
        "area_pearson_y72_y33": round(_pearson(y72_areas, y33_areas), 6) if _pearson(y72_areas, y33_areas) else None,
        "abc_pearson_y72_y33": round(_pearson(y72_abc, y33_abc), 6) if _pearson(y72_abc, y33_abc) else None,
        "y33_abc_vs_sta_pearson": round(
            _pearson(
                [x["y33_abc_delay_ps"] for x in synth_ok if x["y33_abc_delay_ps"] and x["y33_sta_arrival_ps"]],
                [x["y33_sta_arrival_ps"] for x in synth_ok if x["y33_abc_delay_ps"] and x["y33_sta_arrival_ps"]],
            )
            or 0.0,
            6,
        ),
    }

    probe_c_summary = {
        "total": len(probe_c_structures),
        "matched_count": sum(1 for x in probe_c_structures if x["matched"]),
        "matched_cases": [x for x in probe_c_structures if x["matched"]],
        "errors": [x for x in probe_c_structures if x["error"]],
    }

    probe_d_summary = {
        "total_xz_fail": len(xz_failures),
        "binary_diff_zero_count": bin_diff_zero_count,
        "pure_x_repro_count": pure_x_repro_count,
        "lost_defined_g_sum_pp": round(lost_defined_g_sum, 4),
        "lost_defined_g_mean_pp_over_28": round(lost_defined_g_sum / 28.0, 4),
        "port_category_counts": dict(port_category_counts),
        "comb_xz_total": comb_xz_total,
        "comb_covered_by_current": comb_covered_by_current,
        "seq_xz_total": seq_xz_total,
        "seq_guard_active": seq_guard_active,
        "seq_covered_by_current": seq_covered_by_current,
        "total_covered_by_current": comb_covered_by_current + seq_covered_by_current,
    }

    result = {
        "dataset": {
            "path": "benchmarks/peer_rtl28",
            "total_cases": len(manifest_rows),
            "T16": sum(1 for m in manifest_rows if m["cohort"] == "T16"),
            "S12": sum(1 for m in manifest_rows if m["cohort"] == "S12"),
            "comb": sum(1 for m in manifest_rows if m["kind"] == "comb"),
            "seq": sum(1 for m in manifest_rows if m["kind"] == "seq"),
            "peer_v23p_commit": "3e937906484cfd07fde33a12f21f54a929e89d99",
            "local_yosys_bin": cfg.yosys_bin,
        },
        "tracks_summary": tracks_summary,
        "paired_stats_csv": paired_rows,
        "paired_strict_counts_D_vs_H": {
            "onlineD_wins": d_strict_wins,
            "onlineH_wins": h_strict_wins,
            "ties": strict_ties,
        },
        "paired_cases_onlineD_vs_onlineH": paired_cases,
        "onlineD_token_breakdown": dict(token_breakdown),
        "abc_vs_opensta_delay": {
            "changed_count": len(delay_compare),
            "pearson": round(_pearson(abc_pcts, sta_pcts), 6) if _pearson(abc_pcts, sta_pcts) is not None else None,
            "spearman": round(_spearman(abc_pcts, sta_pcts), 6) if _spearman(abc_pcts, sta_pcts) is not None else None,
            "mae_pp": round(sum(abs_diffs) / len(abs_diffs), 4) if abs_diffs else None,
            "max_abs_diff_pp": round(max(abs_diffs), 4) if abs_diffs else None,
            "sign_flip_cases": sign_flips,
            "negative_defined_g_cases": neg_defined_g,
            "rows": delay_compare,
        },
        "xz_failure_root_cause_and_probe_d": {
            "summary": probe_d_summary,
            "rows": xz_failures,
        },
        "probe_a_profile_rtl": {
            "summary": probe_a_summary,
            "rows": probe_a_profiles,
        },
        "probe_b_yosys072_vs_yosys033": {
            "summary": probe_b_summary,
            "rows": probe_b_synth,
        },
        "probe_c_structural_coverage": {
            "summary": probe_c_summary,
            "rows": probe_c_structures,
        },
    }

    out_path = REPO_ROOT / args.out
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
    print(f"Wrote analysis to {out_path}")
    print(json.dumps(
        {
            "probe_a": probe_a_summary,
            "probe_b": probe_b_summary,
            "probe_c": {k: v for k, v in probe_c_summary.items() if k != "matched_cases"},
            "probe_c_matched": [x["top"] + ":" + str(x["ir_kind"]) for x in probe_c_summary["matched_cases"]],
            "probe_d": probe_d_summary,
            "abc_vs_sta": {
                k: v
                for k, v in result["abc_vs_opensta_delay"].items()
                if k not in {"rows", "negative_defined_g_cases"}
            },
            "token_breakdown": {
                k: {kk: vv for kk, vv in v.items() if kk != "cases"}
                for k, v in token_breakdown.items()
            },
        },
        indent=2,
        ensure_ascii=False,
    ))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
