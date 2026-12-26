"""Unified Yosys + ABC + Nangate45 synthesis evaluator matching scripts/unified_eval.py."""

from __future__ import annotations

import json
import re
import subprocess
from pathlib import Path
from typing import Any

from src.utils.cache import ResultCache
from src.utils.config import AppConfig, DEFAULT_ABC_CONSTR, load_config
from src.utils.schemas import SynthMetrics
from src.utils.verilog_utils import rtl_sha256

SEQ_CELL_PREFIXES = ("DFF", "SDFF", "DLH", "DLL", "TLAT")
SYNTH_SCHEMA_VER = "v2.0_nangate45_constr_bufx1_load10"
_LIBERTY_AREA_CACHE: dict[str, dict[str, float]] = {}
_LIBERTY_CELL_RE = re.compile(
    r"(?ms)^\s*cell\s*\(\s*([A-Za-z0-9_]+)\s*\)\s*\{.*?^\s*area\s*:\s*([0-9]+(?:\.[0-9]+)?)"
)


def _is_seq_cell_type(ctype: str) -> bool:
    return any(ctype.startswith(pref) for pref in SEQ_CELL_PREFIXES)


def _load_liberty_cell_areas(techlib: Path) -> dict[str, float]:
    key = str(techlib.resolve())
    cached = _LIBERTY_AREA_CACHE.get(key)
    if cached is not None:
        return cached
    try:
        text = techlib.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return {}
    areas = {name: float(val) for name, val in _LIBERTY_CELL_RE.findall(text)}
    _LIBERTY_AREA_CACHE[key] = areas
    return areas


def _parse_stat_metrics(
    log_text: str,
    top: str,
    stat_data: dict[str, Any],
    mapped_data: dict[str, Any] | None,
    techlib: Path,
) -> dict[str, Any]:
    area_m = re.findall(
        rf"Chip area for (?:top )?module '\\?{re.escape(top)}':\s*([0-9]+(?:\.[0-9]+)?)",
        log_text,
    )
    seq_m = re.findall(
        r"of which used for sequential elements:\s*([0-9]+(?:\.[0-9]+)?)\s*\(([0-9]+(?:\.[0-9]+)?)%\)",
        log_text,
    )
    delay_m = re.findall(r"Delay\s*=\s*([0-9]+(?:\.[0-9]+)?)\s*ps", log_text)
    depth_m = re.findall(r"\(length=([0-9]+)\)", log_text)

    area_um2 = float(area_m[-1]) if area_m else None
    seq_area_um2 = float(seq_m[-1][0]) if seq_m else 0.0
    delay_ps = max(float(v) for v in delay_m) if delay_m else None
    depth_ltp = int(depth_m[-1]) if depth_m else None

    # Extract per-cell area breakdown from text stat table (authoritative Nangate45 area per cell)
    cell_area_rows: list[tuple[str, int, float]] = []
    in_stat = False
    for line in log_text.splitlines():
        if line.strip() == f"=== {top} ===":
            in_stat = True
            cell_area_rows = []
            continue
        if in_stat:
            if "Chip area for" in line:
                in_stat = False
                continue
            cm = re.match(r"^\s+(\d+)\s+([0-9]+(?:\.[0-9]+)?)\s+([A-Za-z0-9_]+)\s*$", line)
            if cm and cm.group(3) not in {"cells", "wires", "ports"}:
                cell_area_rows.append((cm.group(3), int(cm.group(1)), float(cm.group(2))))

    cell_area_rows.sort(key=lambda r: r[2], reverse=True)
    total_cells = sum(r[1] for r in cell_area_rows)

    modules_stat = stat_data.get("modules", {}) if isinstance(stat_data, dict) else {}
    stat_mod: dict[str, Any] = {}
    if isinstance(modules_stat, dict):
        stat_mod = modules_stat.get(f"\\{top}") or modules_stat.get(top) or {}
    if not stat_mod and isinstance(stat_data, dict) and isinstance(stat_data.get("design"), dict):
        stat_mod = stat_data["design"]

    if area_um2 is None and isinstance(stat_mod.get("area"), (int, float)):
        area_um2 = float(stat_mod["area"])

    lib_areas: dict[str, float] | None = None
    if not cell_area_rows and isinstance(stat_mod.get("num_cells_by_type"), dict):
        nct = stat_mod["num_cells_by_type"]
        if any(isinstance(qty, (int, float)) and int(qty) > 0 for qty in nct.values()):
            lib_areas = _load_liberty_cell_areas(techlib)
            cell_area_rows = [
                (ctype, int(qty), round(lib_areas.get(ctype, 0.0) * int(qty), 6))
                for ctype, qty in nct.items()
                if isinstance(qty, (int, float)) and int(qty) > 0
            ]
            cell_area_rows.sort(key=lambda r: (r[2], r[1]), reverse=True)
            total_cells = sum(r[1] for r in cell_area_rows)

    if total_cells == 0 and isinstance(mapped_data, dict):
        mapped_mod = mapped_data.get("modules", {}).get(top, {})
        cells_dict = mapped_mod.get("cells", {}) if isinstance(mapped_mod, dict) else {}
        if isinstance(cells_dict, dict) and cells_dict:
            counts: dict[str, int] = {}
            for cinfo in cells_dict.values():
                if isinstance(cinfo, dict):
                    ctype = str(cinfo.get("type", ""))
                    if ctype:
                        counts[ctype] = counts.get(ctype, 0) + 1
            if counts:
                if lib_areas is None:
                    lib_areas = _load_liberty_cell_areas(techlib)
                cell_area_rows = [
                    (ctype, qty, round(lib_areas.get(ctype, 0.0) * qty, 6))
                    for ctype, qty in counts.items()
                ]
                cell_area_rows.sort(key=lambda r: (r[2], r[1]), reverse=True)
                total_cells = sum(r[1] for r in cell_area_rows)

    if seq_area_um2 == 0.0 and any(_is_seq_cell_type(ct) for ct, _, _ in cell_area_rows):
        seq_area_um2 = round(sum(a for ct, _, a in cell_area_rows if _is_seq_cell_type(ct)), 6)

    comb_area_um2 = round(area_um2 - seq_area_um2, 4) if area_um2 is not None else None
    seq_ratio = round(seq_area_um2 / area_um2, 4) if area_um2 and area_um2 > 0 else 0.0
    unmapped_cells = sorted({ct for ct, _, _ in cell_area_rows if ct.startswith("$")})

    return {
        "area_um2": area_um2,
        "comb_area_um2": comb_area_um2,
        "seq_area_um2": seq_area_um2,
        "seq_ratio": seq_ratio,
        "cell_count": total_cells,
        "depth_ltp": depth_ltp,
        "delay_ps": delay_ps,
        "cell_area_rows": cell_area_rows,
        "unmapped_cells": unmapped_cells,
    }


def compute_score_j(
    area_um2: float,
    delay_ps: float,
    base_area_um2: float,
    base_delay_ps: float,
) -> float:
    if base_area_um2 <= 0 or base_delay_ps <= 0:
        return float("inf")
    return 0.5 * (area_um2 / base_area_um2) + 0.3 * (delay_ps / base_delay_ps)


def run_synthesis(
    rtl_path: Path,
    top: str,
    work_dir: Path,
    label: str = "cand",
    params: dict[str, Any] | None = None,
    config: AppConfig | None = None,
    cache: ResultCache | None = None,
    export_diag_json: bool = True,
) -> tuple[SynthMetrics, dict[str, Any]]:
    """Run unified Yosys+ABC synthesis and return (SynthMetrics, artifacts_dict).

    artifacts_dict contains paths/text useful for BottleneckAnalyzer:
    log_text, stat_json, mapped_json_path, pre_techmap_json_path.
    """
    cfg = config or load_config()
    rtl_path = rtl_path.resolve()
    rtl_text = rtl_path.read_text(encoding="utf-8-sig")
    rhash = rtl_sha256(rtl_text)
    param_key = json.dumps(params or {}, sort_keys=True)
    cache_keys = [SYNTH_SCHEMA_VER, top, rhash, param_key, str(cfg.techlib.resolve())]

    if cache is not None and not export_diag_json:
        cached = cache.get("synth", cache_keys)
        if cached is not None:
            m = SynthMetrics(**cached["metrics"])
            return m, cached.get("artifacts", {})

    work_dir.mkdir(parents=True, exist_ok=True)
    constr_path = work_dir / "abc.constr"
    constr_path.write_text(DEFAULT_ABC_CONSTR, encoding="utf-8", newline="\n")

    pre_json = work_dir / f"{label}_pre_techmap.json"
    mapped_json = work_dir / f"{label}_mapped.json"
    stat_json_path = work_dir / f"{label}_stat.json"
    ys_file = work_dir / f"{label}.ys"
    log_file = work_dir / f"{label}.log"

    chparam_lines = [f"chparam -set {k} {v} {top}" for k, v in (params or {}).items()]
    lines = [
        f"read_verilog -sv {rtl_path.as_posix()}",
        *chparam_lines,
        f"hierarchy -check -top {top}",
    ]
    if export_diag_json:
        lines.extend(
            [
                "design -save orig_pre_synth",
                "proc; flatten; opt_expr -keepdc; opt_clean",
                f"write_json {pre_json.resolve().as_posix()}",
                "design -load orig_pre_synth",
            ]
        )
    lines.extend(
        [
            f"synth -flatten -top {top} -noabc",
            "check -assert",
            f"dfflibmap -liberty {cfg.techlib.resolve().as_posix()}",
            f"abc -liberty {cfg.techlib.resolve().as_posix()} -constr {constr_path.resolve().as_posix()}",
            "opt_clean",
            f"tee -o {stat_json_path.resolve().as_posix()} stat -json -liberty {cfg.techlib.resolve().as_posix()} {top}",
            f"stat -liberty {cfg.techlib.resolve().as_posix()} {top}",
        ]
    )
    if export_diag_json:
        lines.append(f"write_json {mapped_json.resolve().as_posix()}")
    lines.extend(
        [
            f"read_liberty -lib {cfg.techlib.resolve().as_posix()}",
            "delete t:*DFF* t:*SDFF* t:DLH* t:DLL* t:TLAT*",
            f"ltp -noff {top}",
            "",
        ]
    )

    ys_file.write_text("\n".join(lines), encoding="utf-8", newline="\n")

    try:
        proc = subprocess.run(
            [cfg.yosys_bin, "-q", "-s", ys_file.name, "-l", log_file.name],
            cwd=work_dir,
            capture_output=True,
            text=True,
            errors="replace",
            timeout=cfg.synth_timeout_s,
        )
    except subprocess.TimeoutExpired:
        return (
            SynthMetrics(status="TIMEOUT", detail=f"yosys synth timed out after {cfg.synth_timeout_s}s"),
            {"log_text": ""},
        )
    except OSError as exc:
        return SynthMetrics(status="ERROR", detail=str(exc)), {"log_text": ""}

    log_text = (
        log_file.read_text(encoding="utf-8", errors="replace")
        if log_file.is_file()
        else (proc.stdout + proc.stderr)
    )
    if proc.returncode != 0:
        return (
            SynthMetrics(
                status="ERROR",
                detail=f"yosys rc={proc.returncode}: {(proc.stderr or log_text)[-400:]}",
            ),
            {"log_text": log_text},
        )

    stat_data: dict[str, Any] = {}
    if stat_json_path.is_file():
        try:
            raw_stat = stat_json_path.read_text(encoding="utf-8", errors="replace")
            brace_idx = raw_stat.find("{")
            if brace_idx >= 0:
                stat_data = json.loads(raw_stat[brace_idx:])
        except (OSError, json.JSONDecodeError):
            stat_data = {}

    parsed = _parse_stat_metrics(
        log_text=log_text,
        top=top,
        stat_data=stat_data,
        mapped_data=None,
        techlib=cfg.techlib,
    )
    if parsed["cell_count"] == 0 and mapped_json.is_file():
        mapped_data: dict[str, Any] | None = None
        try:
            mapped_data = json.loads(mapped_json.read_text(encoding="utf-8", errors="replace"))
        except (OSError, json.JSONDecodeError):
            mapped_data = None
        if mapped_data is not None:
            parsed = _parse_stat_metrics(
                log_text=log_text,
                top=top,
                stat_data=stat_data,
                mapped_data=mapped_data,
                techlib=cfg.techlib,
            )

    metrics = SynthMetrics(
        status="PASS",
        area_um2=parsed["area_um2"],
        comb_area_um2=parsed["comb_area_um2"],
        seq_area_um2=parsed["seq_area_um2"],
        seq_ratio=parsed["seq_ratio"],
        cell_count=parsed["cell_count"],
        depth_ltp=parsed["depth_ltp"],
        delay_ps=parsed["delay_ps"],
        detail="ok",
        top_cells_by_area=parsed["cell_area_rows"][:8],
    )
    artifacts = {
        "log_text": log_text,
        "stat_json": stat_data,
        "mapped_json_path": str(mapped_json) if mapped_json.is_file() else None,
        "pre_techmap_json_path": str(pre_json) if pre_json.is_file() else None,
    }
    if cache is not None:
        cache.set(
            "synth",
            cache_keys,
            {"metrics": metrics.to_dict(), "artifacts": {"stat_json": stat_data}},
        )
    return metrics, artifacts
