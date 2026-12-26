"""Generic Verilog/RTLIL static analyzer (zero public-case hardcoding)."""

from __future__ import annotations

import json
import re
import subprocess
import tempfile
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

from src.utils.config import AppConfig, load_config
from src.utils.arithmetic import recognize_arithmetic
from src.utils.schemas import (
    ClockSpec,
    ParamSpec,
    PortSpec,
    RTLProfile,
    ResetSpec,
    SemanticGuardrails,
    SignalConfidence,
)
from src.utils.verilog_utils import (
    extract_module_interface,
    find_module_names,
    rtl_sha256,
    scan_4state_sites,
    strip_comments,
)

FF_TYPES = {
    "$dff",
    "$dffe",
    "$adff",
    "$adffe",
    "$sdff",
    "$sdffe",
    "$sdffce",
    "$aldff",
    "$aldffe",
    "$dffsr",
    "$dffsre",
}
LATCH_TYPES = {"$dlatch", "$adlatch", "$dlatchsr"}
ASYNC_RST_TYPES = {"$adff", "$adffe", "$aldff", "$aldffe", "$dffsr", "$dffsre"}
SYNC_RST_TYPES = {"$sdff", "$sdffe", "$sdffce"}


def _int_param(cell: dict[str, Any], key: str, default: int = 1) -> int:
    raw = cell.get("parameters", {}).get(key)
    if raw is None:
        return default
    if isinstance(raw, int):
        return raw
    s = str(raw).strip()
    if re.fullmatch(r"[01]+", s):
        return int(s, 2)
    try:
        return int(s, 0)
    except ValueError:
        return default


def _is_const_bits(bits: list[Any]) -> bool:
    return bool(bits) and all(isinstance(b, str) and b in {"0", "1", "x", "z"} for b in bits)


def _has_xz_bits(bits: list[Any]) -> bool:
    return any(isinstance(b, str) and b in {"x", "z"} for b in bits)


def _build_bit_maps(mod: dict[str, Any]) -> tuple[dict[int, tuple[str, int]], dict[int, tuple[str, dict[str, Any]]], dict[int, str]]:
    """Map net bit IDs to (port_name, idx), driving cell, and best public wire name."""
    port_bit_map: dict[int, tuple[str, int]] = {}
    for pname, pinfo in mod.get("ports", {}).items():
        if pinfo.get("direction") in {"input", "inout"}:
            for idx, b in enumerate(pinfo.get("bits", [])):
                if isinstance(b, int):
                    port_bit_map[b] = (pname, idx)

    driver_map: dict[int, tuple[str, dict[str, Any]]] = {}
    for cname, cell in mod.get("cells", {}).items():
        pdirs = cell.get("port_directions", {})
        conns = cell.get("connections", {})
        for pn, bits in conns.items():
            if pdirs.get(pn) == "output":
                for b in bits:
                    if isinstance(b, int):
                        driver_map[b] = (cname, cell)

    wire_name_map: dict[int, str] = {}
    for wname, winfo in mod.get("netnames", {}).items():
        if winfo.get("hide_name", 0):
            continue
        for b in winfo.get("bits", []):
            if isinstance(b, int) and b not in wire_name_map:
                wire_name_map[b] = wname

    return port_bit_map, driver_map, wire_name_map


def _trace_bit_to_input(
    bit: Any,
    port_bit_map: dict[int, tuple[str, int]],
    driver_map: dict[int, tuple[str, dict[str, Any]]],
    max_hops: int = 8,
) -> tuple[str, bool] | None:
    """Trace a 1-bit net backward through buffers/inverters to a top-level input port.

    Returns (port_name, inverted) or None.
    """
    inverted = False
    cur = bit
    seen: set[int] = set()
    for _ in range(max_hops):
        if not isinstance(cur, int) or cur in seen:
            return None
        seen.add(cur)
        if cur in port_bit_map:
            pname, _ = port_bit_map[cur]
            return pname, inverted
        drv = driver_map.get(cur)
        if not drv:
            return None
        _, cell = drv
        ctype = cell.get("type", "")
        conns = cell.get("connections", {})
        if ctype in {"$pos", "$buf", "$_BUF_"}:
            a = conns.get("A", [])
            if len(a) == 1:
                cur = a[0]
                continue
        elif ctype in {"$not", "$logic_not", "$_NOT_"}:
            a = conns.get("A", [])
            if len(a) == 1:
                inverted = not inverted
                cur = a[0]
                continue
        elif ctype == "$eq":
            a, b = conns.get("A", []), conns.get("B", [])
            if len(a) == 1 and len(b) == 1:
                if _is_const_bits(b) and b[0] in {"0", "1"}:
                    if b[0] == "0":
                        inverted = not inverted
                    cur = a[0]
                    continue
                if _is_const_bits(a) and a[0] in {"0", "1"}:
                    if a[0] == "0":
                        inverted = not inverted
                    cur = b[0]
                    continue
        elif ctype == "$ne":
            a, b = conns.get("A", []), conns.get("B", [])
            if len(a) == 1 and len(b) == 1:
                if _is_const_bits(b) and b[0] in {"0", "1"}:
                    if b[0] == "1":
                        inverted = not inverted
                    cur = a[0]
                    continue
        return None
    return None


def _detect_sync_mux_resets(
    ff_cells: list[tuple[str, dict[str, Any]]],
    port_bit_map: dict[int, tuple[str, int]],
    driver_map: dict[int, tuple[str, dict[str, Any]]],
    clk_names: set[str],
    existing_rst_names: set[str],
    wire_name_map: dict[int, str],
) -> tuple[list[ResetSpec], set[str]]:
    """Detect structural synchronous resets implemented via $mux trees feeding FF D-pins."""
    # Map (rst_port, active_high, gate_port, gate_active_high) -> set of FF wire names reset to const
    candidates: dict[tuple[str, bool, str | None, bool], set[str]] = defaultdict(set)
    # Also track per-candidate bit count
    cand_bits: Counter[tuple[str, bool, str | None, bool]] = Counter()

    def _ff_label(cname: str, cell: dict[str, Any]) -> str:
        q_bits = cell.get("connections", {}).get("Q", [])
        for b in q_bits:
            if isinstance(b, int) and b in wire_name_map:
                return wire_name_map[b]
        return cname

    def _inspect_mux_tree(
        d_bits: list[Any],
        ff_lbl: str,
        depth: int,
        gate_info: tuple[str, bool] | None,
        q_set: set[int],
    ) -> None:
        if depth > 3 or not d_bits:
            return
        # Find common driving $mux / $pmux cells across d_bits
        mux_cells: dict[str, dict[str, Any]] = {}
        for b in d_bits:
            if isinstance(b, int) and b in driver_map:
                cn, c = driver_map[b]
                if c.get("type") in {"$mux", "$pmux"}:
                    mux_cells[cn] = c
        gate_name = gate_info[0] if gate_info else None
        for _, mcell in mux_cells.items():
            ctype = mcell.get("type", "")
            conns = mcell.get("connections", {})
            s_bits = conns.get("S", [])
            a_bits = conns.get("A", [])
            b_bits = conns.get("B", [])
            w = len(a_bits)
            if ctype == "$pmux" and w > 0 and s_bits:
                for idx, sb in enumerate(s_bits):
                    traced = _trace_bit_to_input(sb, port_bit_map, driver_map)
                    if not traced:
                        continue
                    sname, inv = traced
                    if sname in clk_names or sname in existing_rst_names or sname == gate_name:
                        continue
                    slc = b_bits[idx * w : (idx + 1) * w]
                    if _is_const_bits(slc) and not _has_xz_bits(slc):
                        active_high = not inv
                        key = (sname, active_high, gate_name, gate_info[1] if gate_info else True)
                        candidates[key].add(ff_lbl)
                        cand_bits[key] += len(slc)
                continue

            if len(s_bits) != 1:
                continue
            traced = _trace_bit_to_input(s_bits[0], port_bit_map, driver_map)
            if not traced:
                continue
            sname, inv = traced
            if sname in clk_names or sname in existing_rst_names:
                continue
            # Check if B (S=1) or A (S=0) drives known constants (not 'x'/'z')
            a_const = _is_const_bits(a_bits) and not _has_xz_bits(a_bits)
            b_const = _is_const_bits(b_bits) and not _has_xz_bits(b_bits)
            a_hold = bool(a_bits) and all((isinstance(x, int) and x in q_set) for x in a_bits)
            b_hold = bool(b_bits) and all((isinstance(x, int) and x in q_set) for x in b_bits)
            if b_const and not a_const and sname != gate_name:
                active_high = not inv
                key = (sname, active_high, gate_name, gate_info[1] if gate_info else True)
                candidates[key].add(ff_lbl)
                cand_bits[key] += len(b_bits)
            elif a_const and not b_const and sname != gate_name:
                active_high = inv
                key = (sname, active_high, gate_name, gate_info[1] if gate_info else True)
                candidates[key].add(ff_lbl)
                cand_bits[key] += len(a_bits)
            elif depth <= 1 and (a_hold or b_hold):
                if a_hold and not b_hold:
                    _inspect_mux_tree(b_bits, ff_lbl, depth + 1, (sname, not inv), q_set)
                elif b_hold and not a_hold:
                    _inspect_mux_tree(a_bits, ff_lbl, depth + 1, (sname, inv), q_set)
            elif depth <= 1:
                # Non-hold outer mux (e.g. if (Rst==0) else ...) — recurse into non-constant branch
                if not b_const:
                    _inspect_mux_tree(b_bits, ff_lbl, depth + 1, gate_info, q_set)
                if not a_const:
                    _inspect_mux_tree(a_bits, ff_lbl, depth + 1, gate_info, q_set)

    for cname, cell in ff_cells:
        if cell.get("type") in ASYNC_RST_TYPES | SYNC_RST_TYPES:
            continue
        q_bits = cell.get("connections", {}).get("Q", [])
        d_bits = cell.get("connections", {}).get("D", [])
        q_set = {b for b in q_bits if isinstance(b, int)}
        _inspect_mux_tree(d_bits, _ff_label(cname, cell), 0, None, q_set)

    # Also inspect $dffe (EN pin directly acts as outer gate!)
    for cname, cell in ff_cells:
        if cell.get("type") != "$dffe":
            continue
        en_bits = cell.get("connections", {}).get("EN", [])
        en_pol = bool(_int_param(cell, "EN_POLARITY", 1))
        gate_info: tuple[str, bool] | None = None
        if len(en_bits) == 1:
            traced_en = _trace_bit_to_input(en_bits[0], port_bit_map, driver_map)
            if traced_en and traced_en[0] not in clk_names:
                gate_info = (traced_en[0], (not traced_en[1]) if en_pol else traced_en[1])
        q_bits = cell.get("connections", {}).get("Q", [])
        d_bits = cell.get("connections", {}).get("D", [])
        q_set = {b for b in q_bits if isinstance(b, int)}
        _inspect_mux_tree(d_bits, _ff_label(cname, cell), 1, gate_info, q_set)

    detected: list[ResetSpec] = []
    reset_ff_names: set[str] = set()
    total_ffs = max(1, len(ff_cells))

    # Rank candidates by number of distinct FF registers driven to constants
    ranked = sorted(
        candidates.items(),
        key=lambda kv: (len(kv[1]), cand_bits[kv[0]]),
        reverse=True,
    )
    seen_ports: set[str] = set()
    for (rname, active_high, gname, gactive), reg_set in ranked:
        if rname in seen_ports:
            continue
        # Require resetting at least 2 distinct registers or >= 50% of all FFs (or >= 4 bits)
        if len(reg_set) >= 2 or len(reg_set) / total_ffs >= 0.5 or cand_bits[(rname, active_high, gname, gactive)] >= 4:
            seen_ports.add(rname)
            reset_ff_names.update(reg_set)
            detected.append(
                ResetSpec(
                    name=rname,
                    active_high=active_high,
                    is_async=False,
                    gated_by=gname,
                    gate_active_high=gactive,
                    confidence=SignalConfidence.HIGH.value if len(reg_set) >= 2 else SignalConfidence.MEDIUM.value,
                )
            )
    return detected, reset_ff_names


def _run_yosys_elaborate_json(
    rtl_path: Path,
    top: str | None,
    yosys_bin: str = "yosys",
    timeout: int = 30,
) -> tuple[str, dict[str, Any]]:
    """Run Yosys proc + opt_clean + write_json to extract authoritative RTLIL structure."""
    with tempfile.TemporaryDirectory() as td:
        td_path = Path(td)
        json_out = td_path / "design.json"
        hier_cmd = f"hierarchy -check -top {top}" if top else "hierarchy -check -auto-top"
        ys = "\n".join(
            [
                f"read_verilog -sv {rtl_path.resolve().as_posix()}",
                hier_cmd,
                "proc",
                "flatten",
                "opt_expr -keepdc",
                "opt_muxtree",
                "opt_clean",
                f"write_json {json_out.as_posix()}",
                "",
            ]
        )
        ys_file = td_path / "analyze.ys"
        ys_file.write_text(ys, encoding="utf-8", newline="\n")
        proc = subprocess.run(
            [yosys_bin, "-q", "-s", ys_file.name],
            cwd=td_path,
            capture_output=True,
            text=True,
            errors="replace",
            timeout=timeout,
        )
        if proc.returncode != 0 or not json_out.is_file():
            raise RuntimeError(
                f"Yosys analysis failed (rc={proc.returncode}): {(proc.stderr or proc.stdout).strip()[-400:]}"
            )
        data = json.loads(json_out.read_text(encoding="utf-8"))
        modules = data.get("modules", {})
        resolved_top = top
        if not resolved_top or resolved_top not in modules:
            for mname, mdata in modules.items():
                if mdata.get("attributes", {}).get("top"):
                    resolved_top = mname
                    break
            if not resolved_top and modules:
                resolved_top = next(iter(modules.keys()))
        if not resolved_top or resolved_top not in modules:
            raise RuntimeError(f"Top module not found in Yosys JSON for {rtl_path}")
        return resolved_top, modules[resolved_top]


def _has_reachable_rtlil_xz(
    rtl_path: Path,
    top: str,
    is_sequential: bool,
    yosys_bin: str = "yosys",
    timeout: int = 8,
) -> bool:
    """Return True iff RTLIL 'x/'z bits can affect observable outputs under 2-state inputs.

    Compares `setundef -zero` vs `setundef -one` via a miter; rc==0 proves all
    RTLIL X constants are unreachable/don't-care (e.g. dead $pmux arms).
    Conservatively returns True on SAT failure, timeout, or tool error.
    """
    sat_cmd = (
        "sat -verify -seq 3 -set-init-zero -prove trigger 0 -timeout 5 miter"
        if is_sequential
        else "sat -verify -prove trigger 0 -timeout 5 miter"
    )
    with tempfile.TemporaryDirectory() as td:
        td_path = Path(td)
        ys = "\n".join(
            [
                f"read_verilog -sv {rtl_path.resolve().as_posix()}",
                f"hierarchy -check -top {top}",
                "proc",
                "flatten",
                "memory_map",
                "opt_dff -keepdc",
                "opt_expr -keepdc",
                "opt_muxtree",
                "opt_clean",
                "rename -top __rtlo_xchk_base",
                "design -stash __rtlo_xchk_d",
                "design -copy-from __rtlo_xchk_d -as copy0 __rtlo_xchk_base",
                "select copy0",
                "setundef -zero",
                "select -clear",
                "design -copy-from __rtlo_xchk_d -as copy1 __rtlo_xchk_base",
                "select copy1",
                "setundef -one",
                "select -clear",
                "miter -equiv -flatten copy0 copy1 miter",
                "hierarchy -top miter",
                "opt_clean",
                sat_cmd,
                "",
            ]
        )
        ys_file = td_path / "xchk.ys"
        ys_file.write_text(ys, encoding="utf-8", newline="\n")
        try:
            proc = subprocess.run(
                [yosys_bin, "-q", "-s", ys_file.name],
                cwd=td_path,
                capture_output=True,
                text=True,
                errors="replace",
                timeout=timeout,
            )
        except (OSError, subprocess.TimeoutExpired):
            return True
        return proc.returncode != 0


def analyze_rtl(
    rtl_path: Path,
    top: str | None = None,
    config: AppConfig | None = None,
) -> tuple[RTLProfile, SemanticGuardrails]:
    """Perform deterministic zero-Token structural analysis of an arbitrary Verilog/SV RTL."""
    cfg = config or load_config()
    rtl_path = rtl_path.resolve()
    rtl_text = rtl_path.read_text(encoding="utf-8-sig")
    clean = strip_comments(rtl_text)
    line_count = len(rtl_text.splitlines())
    rhash = rtl_sha256(rtl_text)

    if top is None:
        mods = find_module_names(rtl_text)
        # Let Yosys auto-top resolve when multiple modules exist
        resolved_top, mod_json = _run_yosys_elaborate_json(rtl_path, None, cfg.yosys_bin)
        if not resolved_top and mods:
            resolved_top = mods[0]
    else:
        resolved_top, mod_json = _run_yosys_elaborate_json(rtl_path, top, cfg.yosys_bin)

    src_iface = extract_module_interface(rtl_text, resolved_top)
    json_ports = mod_json.get("ports", {})

    # Build ordered PortSpecs combining source metadata (signed, range expr) with JSON widths
    port_order = src_iface["port_order"] if src_iface["found"] else list(json_ports.keys())
    ports: list[PortSpec] = []
    for pname in port_order:
        jp = json_ports.get(pname, {})
        sp = src_iface["ports"].get(pname, {})
        direction = jp.get("direction") or sp.get("direction") or "input"
        width = len(jp.get("bits", [])) or 1
        signed = bool(sp.get("signed", False))
        ports.append(
            PortSpec(
                name=pname,
                direction=direction,
                width=width,
                signed=signed,
                range_expr=sp.get("range", ""),
                dims_expr=sp.get("dims", ""),
            )
        )

    params: list[ParamSpec] = []
    for pname in src_iface.get("params", []):
        pdef = src_iface["param_defs"].get(pname, {})
        params.append(
            ParamSpec(
                name=pname,
                default_expr=pdef.get("default_expr", ""),
                default_int=pdef.get("default_int"),
            )
        )

    cells = mod_json.get("cells", {})
    ff_cells: list[tuple[str, dict[str, Any]]] = []
    latch_cells: list[tuple[str, dict[str, Any]]] = []
    has_signed_ops = any(p.signed for p in ports)
    has_div_mod = bool(re.search(r"[^/]/[^/*]|%", clean))
    rtlil_has_xz = False

    for cname, cell in cells.items():
        ctype = cell.get("type", "")
        if ctype in FF_TYPES:
            ff_cells.append((cname, cell))
        elif ctype in LATCH_TYPES:
            latch_cells.append((cname, cell))
        if ctype in {"$div", "$mod", "$divfloor", "$modfloor"}:
            has_div_mod = True
        p = cell.get("parameters", {})
        if _int_param(cell, "A_SIGNED", 0) or _int_param(cell, "B_SIGNED", 0):
            has_signed_ops = True
        for port_bits in cell.get("connections", {}).values():
            if _has_xz_bits(port_bits):
                rtlil_has_xz = True

    is_sequential = bool(ff_cells or latch_cells)
    ff_bit_count = sum(len(c.get("connections", {}).get("Q", [])) for _, c in ff_cells)

    port_bit_map, driver_map, wire_name_map = _build_bit_maps(mod_json)

    # 1. Trace clocks from FF CLK pins
    clk_counts: Counter[tuple[str, bool]] = Counter()
    for _, cell in ff_cells:
        clk_bits = cell.get("connections", {}).get("CLK", [])
        pol = bool(_int_param(cell, "CLK_POLARITY", 1))
        if len(clk_bits) == 1:
            traced = _trace_bit_to_input(clk_bits[0], port_bit_map, driver_map)
            if traced:
                pname, inv = traced
                effective_posedge = (not inv) if pol else inv
                clk_counts[(pname, effective_posedge)] += len(cell.get("connections", {}).get("Q", []))

    clocks: list[ClockSpec] = []
    seen_clks: set[str] = set()
    for (cname, posedge), cnt in clk_counts.most_common():
        if cname in seen_clks:
            continue
        seen_clks.add(cname)
        clocks.append(
            ClockSpec(
                name=cname,
                posedge=posedge,
                ff_count=cnt,
                confidence=SignalConfidence.HIGH.value,
            )
        )

    # 2. Trace async and dedicated sync resets from FF ARST/SRST pins
    rst_map: dict[tuple[str, bool, bool], int] = Counter()
    reset_ff_names: set[str] = set()
    for cname, cell in ff_cells:
        ctype = cell.get("type", "")
        q_bits = cell.get("connections", {}).get("Q", [])
        ff_lbl = next((wire_name_map[b] for b in q_bits if isinstance(b, int) and b in wire_name_map), cname)
        if ctype in ASYNC_RST_TYPES:
            arst_bits = cell.get("connections", {}).get("ARST", [])
            pol = bool(_int_param(cell, "ARST_POLARITY", 1))
            if len(arst_bits) == 1:
                traced = _trace_bit_to_input(arst_bits[0], port_bit_map, driver_map)
                if traced:
                    pname, inv = traced
                    active_high = (not inv) if pol else inv
                    rst_map[(pname, active_high, True)] += len(q_bits)
                    reset_ff_names.add(ff_lbl)
        elif ctype in SYNC_RST_TYPES:
            srst_bits = cell.get("connections", {}).get("SRST", [])
            pol = bool(_int_param(cell, "SRST_POLARITY", 1))
            if len(srst_bits) == 1:
                traced = _trace_bit_to_input(srst_bits[0], port_bit_map, driver_map)
                if traced:
                    pname, inv = traced
                    active_high = (not inv) if pol else inv
                    rst_map[(pname, active_high, False)] += len(q_bits)
                    reset_ff_names.add(ff_lbl)

    resets: list[ResetSpec] = []
    seen_rsts: set[str] = set()
    for (rname, active_high, is_async), _ in sorted(rst_map.items(), key=lambda kv: kv[1], reverse=True):
        if rname in seen_rsts or rname in seen_clks:
            continue
        seen_rsts.add(rname)
        resets.append(
            ResetSpec(
                name=rname,
                active_high=active_high,
                is_async=is_async,
                confidence=SignalConfidence.HIGH.value,
            )
        )

    # 3. Structural sync/gated-sync reset detection via $mux trees
    if is_sequential and not resets:
        mux_rsts, mux_rst_ffs = _detect_sync_mux_resets(
            ff_cells, port_bit_map, driver_map, seen_clks, seen_rsts, wire_name_map
        )
        resets.extend(mux_rsts)
        reset_ff_names.update(mux_rst_ffs)

    # 4. Identify unreset registers (purely structural)
    unreset_regs: list[str] = []
    seen_unreset: set[str] = set()
    for cname, cell in ff_cells:
        q_bits = cell.get("connections", {}).get("Q", [])
        ff_lbl = next((wire_name_map[b] for b in q_bits if isinstance(b, int) and b in wire_name_map), cname)
        if ff_lbl not in reset_ff_names and ff_lbl not in seen_unreset:
            seen_unreset.add(ff_lbl)
            unreset_regs.append(ff_lbl)

    # Signal confidence assessment
    if not is_sequential:
        sig_conf = SignalConfidence.HIGH.value
    elif clocks and (not resets or all(r.confidence == SignalConfidence.HIGH.value for r in resets)):
        sig_conf = SignalConfidence.HIGH.value
    elif clocks:
        sig_conf = SignalConfidence.MEDIUM.value
    else:
        sig_conf = SignalConfidence.LOW.value

    four_state_sites = scan_4state_sites(rtl_text)
    has_casex_casez = any("casex" in s or "casez" in s for s in four_state_sites)
    has_4state = bool(four_state_sites) or (
        rtlil_has_xz
        and _has_reachable_rtlil_xz(rtl_path, resolved_top, is_sequential, cfg.yosys_bin)
    )

    # A scalar registered beside a wider datapath can be a delayed flag.
    # Also follow scalar mux/enable/comparison dependencies, without name heuristics.
    outputs = [p for p in ports if p.direction in {"output", "inout"}]
    controls = {b for cell in mod_json.get("cells", {}).values()
                for pin in ("S", "EN", "ARST", "SRST")
                for b in cell.get("connections", {}).get(pin, ()) if isinstance(b, int)}
    control_outputs = []
    for p in outputs:
        if p.width != 1:
            continue
        bit = mod_json["ports"][p.name]["bits"][0]
        driver = driver_map.get(bit, ("", {}))[1]
        kind = driver.get("type", "")
        if (bit in controls or kind.startswith(("$logic", "$reduce", "$eq", "$ne", "$lt", "$gt"))
                or (driver and any(q.width > 1 for q in outputs))):
            control_outputs.append(p.name)

    profile = RTLProfile(
        top=resolved_top,
        rtl_path=str(rtl_path),
        rtl_hash=rhash,
        line_count=line_count,
        is_sequential=is_sequential,
        ports=ports,
        params=params,
        clocks=clocks,
        resets=resets,
        signal_confidence=sig_conf,
        has_4state_literals=has_4state,
        four_state_sites=four_state_sites,
        has_casex_casez=has_casex_casez,
        unreset_registers=sorted(unreset_regs),
        has_latches=bool(latch_cells),
        has_signed_ops=has_signed_ops,
        has_div_mod=has_div_mod,
        control_output_candidates=control_outputs,
        ff_bit_count=ff_bit_count,
    )

    profile.arithmetic = recognize_arithmetic(mod_json, rtl_text, profile)
    param_summary = ", ".join(
        f"{p.name}={p.default_expr}" if p.default_expr else p.name for p in params
    )
    port_summary = ", ".join(
        f"{p.direction} {'signed ' if p.signed else ''}[{p.width}] {p.name}" for p in ports
    )
    guardrails = SemanticGuardrails(
        preserve_interface=f"top={resolved_top}; params=[{param_summary}]; ports=[{port_summary}]",
        detected_4state_sites=four_state_sites[:8],
        unreset_registers=sorted(unreset_regs)[:12],
        reset_summary=[r.to_dict() for r in resets],
        signed_ports=[p.name for p in ports if p.signed],
    )
    return profile, guardrails
