"""Structured synthesis bottleneck diagnosis and strategy recommendation (zero hardcoding)."""

from __future__ import annotations

import json
import re
from collections import Counter
from pathlib import Path
from typing import Any

from src.utils.schemas import BottleneckReport, RTLProfile, SynthMetrics

CARRY_GATE_RE = re.compile(r"^(?:NOR4|NAND4|AOI21|OAI21|AOI22|OAI22|FA|HA|XOR2|XNOR2)_X[24]$")
SEQ_CELL_PREFIXES = ("DFF", "SDFF", "DLH", "DLL", "TLAT")
RST_FF_RE = re.compile(r"^(?:S?DFF)(?:R|S|RS)_")
NORST_FF_RE = re.compile(r"^(?:S?DFF)_")
RTLIL_FF_TYPES = {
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


def _compute_reset_ff_overhead(
    log_text: str,
    mapped_json_path: str | None,
    top: str,
    total_area_um2: float | None,
) -> str:
    """Break down reset-bearing (DFFR*/DFFS*) vs non-reset (DFF_*) FFs from stat/mapped netlist."""
    rst_cnt = 0
    norst_cnt = 0
    rst_area = 0.0
    norst_area = 0.0

    # Primary: parse complete cell area table from Yosys stat log (authoritative Nangate45 cell areas)
    in_stat = False
    for line in log_text.splitlines():
        if line.strip() == f"=== {top} ===":
            in_stat = True
            rst_cnt = norst_cnt = 0
            rst_area = norst_area = 0.0
            continue
        if in_stat:
            if "Chip area for" in line:
                in_stat = False
                continue
            cm = re.match(r"^\s+(\d+)\s+([0-9]+(?:\.[0-9]+)?)\s+([A-Za-z0-9_]+)\s*$", line)
            if cm:
                cnt, area, ctype = int(cm.group(1)), float(cm.group(2)), cm.group(3)
                if RST_FF_RE.match(ctype):
                    rst_cnt += cnt
                    rst_area += area
                elif NORST_FF_RE.match(ctype):
                    norst_cnt += cnt
                    norst_area += area

    # Fallback: count directly from mapped_json if stat log lacked the table
    if rst_cnt == 0 and norst_cnt == 0 and mapped_json_path and Path(mapped_json_path).is_file():
        try:
            data = json.loads(Path(mapped_json_path).read_text(encoding="utf-8"))
            cells = data.get("modules", {}).get(top, {}).get("cells", {})
            for cell in cells.values():
                ctype = cell.get("type", "")
                if RST_FF_RE.match(ctype):
                    rst_cnt += 1
                elif NORST_FF_RE.match(ctype):
                    norst_cnt += 1
        except (OSError, json.JSONDecodeError):
            pass

    if rst_cnt <= 0:
        return ""
    area_pct = (rst_area / total_area_um2 * 100.0) if (total_area_um2 and total_area_um2 > 0 and rst_area > 0) else 0.0
    if area_pct > 0:
        return (
            f"{rst_cnt} DFFR({area_pct:.0f}% area) vs {norst_cnt} DFF "
            f"(~0.80um2/FF savable on reset-protected internal stages)"
        )
    return f"{rst_cnt} DFFR vs {norst_cnt} DFF (~0.80um2/FF savable on reset-protected internal stages)"


_ABC_ROW_RE = re.compile(
    r"ABC:\s+Path\s+(\d+)\s+--\s*\d+\s*:\s*\d+\s+(\d+)\s+(\S+).*?"
    r"Df\s*=\s*([\d.]+).*?\bS\s*=\s*([\d.]+)"
)
_ABC_COUT_RE = re.compile(r"\bCout\s*=\s*([+-]?\d+(?:\.\d+)?)\s*ff\b", re.I)
_ABC_EP_RE = re.compile(r"Start-point\s*=\s*(.+?)\.\s+End-point\s*=\s*(.+?)\.\s*$")
_ABC_DELAY_RE = re.compile(r"Delay\s*=\s*([\d.]+)\s*ps")

_NANGATE45_GATE_GROUPS = ("NAND/NOR", "AOI/OAI", "XOR/XNOR", "MUX", "BUF/INV", "other")


def _classify_nangate45_gate(gate: str) -> str:
    """Group mapped Nangate45 cell names into local timing-diagnostic families."""
    base = re.sub(r"_X\d+$", "", gate.strip()).upper()
    if base.startswith(("NAND", "NOR")):
        return "NAND/NOR"
    if base.startswith(("AOI", "OAI")):
        return "AOI/OAI"
    if base.startswith(("XOR", "XNOR")):
        return "XOR/XNOR"
    if base.startswith("MUX"):
        return "MUX"
    if base.startswith(("BUF", "INV", "CLKBUF")):
        return "BUF/INV"
    return "other"


def _summarize_path_series(values: list[float | int], int_sum: bool = False) -> dict[str, Any]:
    """Compute count/sum/mean/population-variance preserving real zeros and avoiding NaN."""
    if not values:
        return {"count": 0, "sum": None, "mean": None, "pvar": None}
    n = len(values)
    total = sum(values)
    mean = total / n
    pvar = sum((v - mean) ** 2 for v in values) / n
    return {
        "count": n,
        "sum": int(total) if int_sum else round(total, 3),
        "mean": round(mean, 3),
        "pvar": round(pvar, 3),
    }


def _compute_path_stats(rows: list[tuple[str, int, float, float | None]]) -> dict[str, Any]:
    """Compute diagnostic statistics over non-PI gates of a single selected ABC path block."""
    gate_groups = {k: 0 for k in _NANGATE45_GATE_GROUPS}
    fo_vals: list[int] = []
    slew_vals: list[float] = []
    cout_vals: list[float] = []
    for gate, fo, slew, cout in rows:
        gate_groups[_classify_nangate45_gate(gate)] += 1
        fo_vals.append(fo)
        slew_vals.append(slew)
        if cout is not None:
            cout_vals.append(cout)
    return {
        "effective_stages": len(rows),
        "gate_groups": gate_groups,
        "fanout": _summarize_path_series(fo_vals, int_sum=True),
        "slew_ps": _summarize_path_series(slew_vals),
        "abc_cout_ff": _summarize_path_series(cout_vals),
    }


def _parse_abc_critical_path(log_text: str) -> dict[str, Any]:
    """Parse ABC `stime -p` path blocks atomically and pick the max-delay complete block."""
    def _clean_ep(raw: str) -> str:
        s = raw.partition("(")[2].removesuffix(")").strip() if "(" in raw else raw.strip()
        return s.lstrip("\\")

    def _new_block(delay: float = 0.0) -> dict[str, Any]:
        return {
            "delay": delay,
            "start": "",
            "end": "",
            "gates": [],
            "rows": [],
            "complete": False,
            "max_slew": 0.0,
            "peak": 0,
            "peak_gate": "",
        }

    blocks: list[dict[str, Any]] = []
    rec: dict[str, Any] | None = None
    step = 0
    valid = True
    reported = False

    for line in log_text.splitlines():
        dm = _ABC_DELAY_RE.search(line)
        rm = _ABC_ROW_RE.search(line)
        if dm or (rm and int(rm.group(1)) == 0 and step > 0):
            if rec is not None:
                blocks.append(rec)
            rec = _new_block(float(dm.group(1)) if dm else 0.0)
            step = 0
            valid = True
            reported = bool(dm)
        if rm:
            if rec is None:
                rec = _new_block(0.0)
            idx = int(rm.group(1))
            fo = int(rm.group(2))
            gate = rm.group(3)
            df = float(rm.group(4))
            slew = float(rm.group(5))
            valid = valid and (idx == step) and ((idx == 0) == (gate == "pi"))
            step += 1
            if idx > 0:
                cm = _ABC_COUT_RE.search(line)
                cout = float(cm.group(1)) if cm else None
                rec["gates"].append(gate)
                rec["rows"].append((gate, fo, slew, cout))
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
        return {
            "start": "",
            "end": "",
            "gate_count": 0,
            "gates": [],
            "all_gates": [],
            "max_slew_ps": 0.0,
            "max_fanout_node": "",
            "path_stats": _compute_path_stats([]),
        }
    gates: list[str] = chosen["gates"]
    compact_gates = gates if len(gates) <= 8 else (gates[:4] + [f"...({len(gates) - 6})..."] + gates[-2:])
    return {
        "start": chosen["start"],
        "end": chosen["end"],
        "gate_count": len(gates),
        "gates": compact_gates,
        "all_gates": gates,
        "max_slew_ps": round(chosen["max_slew"], 1),
        "max_fanout_node": f"{chosen['peak_gate']}(fo={chosen['peak']})" if chosen["peak"] else "",
        "path_stats": _compute_path_stats(chosen["rows"]),
    }


def _find_dead_registers(pre_json_path: str | None, top: str) -> list[str]:
    """Identify sequential registers whose Q bits never influence any observable output port."""
    if not pre_json_path or not Path(pre_json_path).is_file():
        return []
    try:
        data = json.loads(Path(pre_json_path).read_text(encoding="utf-8"))
        mod = data.get("modules", {}).get(top, {})
    except (OSError, json.JSONDecodeError):
        return []

    ports = mod.get("ports", {})
    cells = mod.get("cells", {})
    netnames = mod.get("netnames", {})
    if not ports or not cells:
        return []

    observable: set[int] = set()
    for pinfo in ports.values():
        if pinfo.get("direction") in {"output", "inout"}:
            for b in pinfo.get("bits", []):
                if isinstance(b, int):
                    observable.add(b)
    if not observable:
        return []

    rev: dict[int, set[int]] = {}
    for cell in cells.values():
        conns = cell.get("connections", {})
        pdirs = cell.get("port_directions", {})
        if pdirs:
            outs = [b for pn, bits in conns.items() if pdirs.get(pn) in {"output", "inout"} for b in bits if isinstance(b, int)]
            ins = [b for pn, bits in conns.items() if pdirs.get(pn) in {"input", "inout"} for b in bits if isinstance(b, int)]
            for ob in outs:
                rev.setdefault(ob, set()).update(ins)
        else:
            # Conservative fallback for blackboxes / cells lacking port_directions
            all_bits = [b for bits in conns.values() for b in bits if isinstance(b, int)]
            for ob in all_bits:
                rev.setdefault(ob, set()).update(all_bits)

    stack = list(observable)
    while stack:
        cur = stack.pop()
        for prev in rev.get(cur, ()):
            if prev not in observable:
                observable.add(prev)
                stack.append(prev)

    bit_to_pub_sig: dict[int, tuple[str, int]] = {}
    for wname, winfo in netnames.items():
        if winfo.get("hide_name", 0):
            continue
        clean_name = wname.lstrip("\\")
        for idx, b in enumerate(winfo.get("bits", [])):
            if isinstance(b, int) and b not in bit_to_pub_sig:
                bit_to_pub_sig[b] = (clean_name, idx)

    dead_bits_by_reg: dict[str, set[int]] = {}
    for cell in cells.values():
        if cell.get("type", "") not in RTLIL_FF_TYPES:
            continue
        q_bits = [b for b in cell.get("connections", {}).get("Q", []) if isinstance(b, int)]
        if not q_bits or any(b in observable for b in q_bits):
            continue
        for b in q_bits:
            info = bit_to_pub_sig.get(b)
            if info:
                dead_bits_by_reg.setdefault(info[0], set()).add(info[1])

    ranked = sorted(dead_bits_by_reg.items(), key=lambda kv: (-len(kv[1]), kv[0]))
    return [f"{name}({len(bits)}b)" for name, bits in ranked[:4]]


def _back_annotate_endpoints(
    crit: dict[str, Any],
    mapped_json_path: str | None,
    top: str,
) -> tuple[dict[str, Any], list[str]]:
    """Map anonymous Yosys endpoints to FF D/Q pins and find high-fanout nets."""
    high_fanout: list[str] = []
    if not mapped_json_path or not Path(mapped_json_path).is_file():
        return crit, high_fanout
    try:
        data = json.loads(Path(mapped_json_path).read_text(encoding="utf-8"))
        mod = data.get("modules", {}).get(top, {})
    except (OSError, json.JSONDecodeError):
        return crit, high_fanout

    netnames = mod.get("netnames", {})
    cells = mod.get("cells", {})

    # Build bit -> netname & fanout count
    bit_to_pub: dict[int, str] = {}
    bit_to_all: dict[int, str] = {}
    bit_to_src: dict[int, str] = {}
    for wname, winfo in netnames.items():
        src = winfo.get("attributes", {}).get("src", "")
        for idx, b in enumerate(winfo.get("bits", [])):
            if not isinstance(b, int):
                continue
            label = f"{wname}[{idx}]" if len(winfo.get("bits", [])) > 1 else wname
            bit_to_all.setdefault(b, label)
            if not winfo.get("hide_name", 0):
                bit_to_pub.setdefault(b, label)
            if src and b not in bit_to_src:
                bit_to_src[b] = src

    # Map FF D-pin bits and Q-pin bits to register names
    ff_d_map: dict[int, str] = {}
    ff_q_map: dict[int, str] = {}
    bit_sinks: Counter[int] = Counter()

    for cname, cell in cells.items():
        ctype = cell.get("type", "")
        conns = cell.get("connections", {})
        pdirs = cell.get("port_directions", {})
        for pn, bits in conns.items():
            if pdirs.get(pn, "input") == "input":
                for b in bits:
                    if isinstance(b, int):
                        bit_sinks[b] += 1
        if any(ctype.startswith(p) for p in SEQ_CELL_PREFIXES):
            q_bits = conns.get("Q", [])
            d_bits = conns.get("D", [])
            q_lbl = next((bit_to_pub[b] for b in q_bits if isinstance(b, int) and b in bit_to_pub), cname)
            for b in d_bits:
                if isinstance(b, int):
                    ff_d_map[b] = f"reg:{q_lbl}.D"
            for b in q_bits:
                if isinstance(b, int):
                    ff_q_map[b] = f"reg:{q_lbl}.Q"

    # Try resolving anonymous endpoint like $auto$rtlil.cc:3445:MuxGate$1157 (may carry $abc$N$ prefix in mapped.json)
    end_name = crit.get("end", "")
    if end_name.startswith("$"):
        winfo = netnames.get(end_name)
        if not winfo:
            for k, v in netnames.items():
                if k.endswith(end_name):
                    winfo = v
                    break
        if winfo:
            for b in winfo.get("bits", []):
                if isinstance(b, int) and b in ff_d_map:
                    crit["end"] = f"{ff_d_map[b]} (via {end_name})"
                    break

    start_name = crit.get("start", "")
    if start_name.startswith("$"):
        winfo = netnames.get(start_name)
        if winfo:
            for b in winfo.get("bits", []):
                if isinstance(b, int) and b in ff_q_map:
                    crit["start"] = f"{ff_q_map[b]} (via {start_name})"
                    break

    for b, fo in bit_sinks.most_common(6):
        if fo >= 8:
            lbl = bit_to_pub.get(b) or bit_to_all.get(b, f"net#{b}")
            high_fanout.append(f"{lbl}(fo={fo})")

    return crit, high_fanout[:4]


def _mine_rtlil_patterns(
    pre_json_path: str | None,
    top: str,
    profile: RTLProfile,
    metrics: SynthMetrics,
    crit: dict[str, Any],
    dead_regs: list[str] | None = None,
) -> tuple[list[str], list[str]]:
    """Mine general pre-techmap RTLIL structural patterns and map to optimization strategies."""
    patterns: list[str] = []
    strategies: list[str] = []

    cell_counts: Counter[str] = Counter()
    max_arith_width = 0
    max_sub_width = 0
    max_ord_cmp_width = 0
    mux_count = 0
    add_sub_count = 0
    sub_count = 0
    cmp_count = 0
    ord_cmp_count = 0

    # Generic structural feature counters for v2.1 probes (zero case hardcoding)
    wide_ff_banks = 0
    total_ff_bits = 0
    pipe_ff_chain_hits = 0
    small_mem_entries = 0
    small_mem_width = 0
    has_wide_addsub_zero_detect = False
    feedback_add = False

    if pre_json_path and Path(pre_json_path).is_file():
        try:
            data = json.loads(Path(pre_json_path).read_text(encoding="utf-8"))
            mod = data.get("modules", {}).get(top, {})
            cells = mod.get("cells", {})
            ports = mod.get("ports", {})

            # Bit maps for structural dataflow probing
            input_bits: set[int] = set()
            for pinfo in ports.values():
                if pinfo.get("direction") in {"input", "inout"}:
                    for b in pinfo.get("bits", []):
                        if isinstance(b, int):
                            input_bits.add(b)

            bit_to_driver: dict[int, tuple[str, dict[str, Any]]] = {}
            bit_to_sinks: dict[int, list[tuple[str, dict[str, Any]]]] = {}
            ff_q_bits: set[int] = set()
            ff_banks_by_width: dict[int, list[tuple[str, set[int]]]] = {}
            arith_y_bits: list[tuple[int, set[int]]] = []

            for cname, cell in cells.items():
                ctype = cell.get("type", "")
                cell_counts[ctype] += 1
                conns = cell.get("connections", {})
                pdirs = cell.get("port_directions", {})

                for pn, bits in conns.items():
                    pdir = pdirs.get(pn, "input")
                    for b in bits:
                        if not isinstance(b, int):
                            continue
                        if pdir == "output":
                            bit_to_driver[b] = (cname, cell)
                        else:
                            bit_to_sinks.setdefault(b, []).append((cname, cell))

                if ctype in {"$add", "$sub", "$alu"}:
                    add_sub_count += 1
                    y_bits = conns.get("Y", [])
                    w = len(y_bits)
                    if ctype == "$sub":
                        sub_count += 1
                        max_sub_width = max(max_sub_width, w)
                    max_arith_width = max(max_arith_width, w)
                    if w >= 8:
                        arith_y_bits.append((w, {b for b in y_bits if isinstance(b, int)}))
                elif ctype in {"$lt", "$le", "$gt", "$ge", "$eq", "$ne"}:
                    cmp_count += 1
                    if ctype in {"$lt", "$le", "$gt", "$ge"}:
                        ord_cmp_count += 1
                        cw = max(len(conns.get("A", [])), len(conns.get("B", [])))
                        max_ord_cmp_width = max(max_ord_cmp_width, cw)
                elif ctype in {"$mux", "$pmux"}:
                    mux_count += 1
                elif ctype in RTLIL_FF_TYPES:
                    q_bits = conns.get("Q", [])
                    w = len(q_bits)
                    total_ff_bits += w
                    q_int = {b for b in q_bits if isinstance(b, int)}
                    ff_q_bits.update(q_int)
                    if w >= 12:
                        wide_ff_banks += 1
                    if w >= 4:
                        ff_banks_by_width.setdefault(w, []).append((cname, q_int))
                elif ctype in {"$mem", "$mem_v2"}:
                    raw_sz = cell.get("parameters", {}).get("SIZE", 0)
                    raw_w = cell.get("parameters", {}).get("WIDTH", 0)
                    sz = int(raw_sz, 2) if isinstance(raw_sz, str) and re.fullmatch(r"[01]+", raw_sz) else int(raw_sz or 0)
                    mw = int(raw_w, 2) if isinstance(raw_w, str) and re.fullmatch(r"[01]+", raw_w) else int(raw_w or 0)
                    if 2 <= sz <= 8 and mw >= 2:
                        small_mem_entries = sz
                        small_mem_width = mw

            # Probe 1: Multi-stage pipeline repeatedly registering wide inputs/FF buses
            for cname, cell in cells.items():
                if cell.get("type", "") not in RTLIL_FF_TYPES:
                    continue
                d_bits = [b for b in cell.get("connections", {}).get("D", []) if isinstance(b, int)]
                if len(d_bits) < 12:
                    continue
                direct_hits = 0
                for b in d_bits:
                    if b in input_bits or b in ff_q_bits:
                        direct_hits += 1
                    elif b in bit_to_driver:
                        _, drv = bit_to_driver[b]
                        if drv.get("type", "") in {"$mux", "$pmux"}:
                            m_in = [
                                x
                                for k in ("A", "B")
                                for x in drv.get("connections", {}).get(k, [])
                                if isinstance(x, int)
                            ]
                            if any((x in input_bits or x in ff_q_bits) for x in m_in):
                                direct_hits += 1
                if direct_hits >= len(d_bits) * 0.6:
                    pipe_ff_chain_hits += 1

            # Probe 2: Small-depth storage array (2..8 identical-width FF banks feeding read mux/pmux)
            if small_mem_entries == 0:
                for w, banks in ff_banks_by_width.items():
                    if not (2 <= len(banks) <= 10):
                        continue
                    # Count how many same-width FF banks feed into $pmux or multi-stage $mux
                    mux_fed_banks = 0
                    for _, q_int in banks:
                        feeds_mux = any(
                            sc.get("type", "") in {"$pmux", "$mux"}
                            for b in q_int
                            for _, sc in bit_to_sinks.get(b, [])
                        )
                        if feeds_mux:
                            mux_fed_banks += 1
                    has_pmux_or_eq = cell_counts.get("$pmux", 0) >= 1 or (
                        cell_counts.get("$eq", 0) >= 2 and mux_count >= len(banks)
                    )
                    if 2 <= mux_fed_banks <= 8 and has_pmux_or_eq:
                        small_mem_entries = mux_fed_banks
                        small_mem_width = w
                        break

            # Follow muxes backwards from a register D to an adder fed by its Q.
            for reg in cells.values():
                if reg["type"] not in RTLIL_FF_TYPES:
                    continue
                q = set(reg["connections"].get("Q", [])) & ff_q_bits
                frontier = set(reg["connections"].get("D", []))
                for _ in range(4):
                    nxt = set()
                    for name in {bit_to_driver[b][0] for b in frontier if b in bit_to_driver}:
                        op = cells[name]
                        ins = set(op["connections"].get("A", []) + op["connections"].get("B", []))
                        if op["type"] in {"$mux", "$pmux"}:
                            nxt.update(ins)
                        if op["type"] in {"$add", "$sub"} and len(q & ins) >= 3:
                            feedback_add = True
                    frontier = nxt

            # Probe 4: Wide add/sub followed by zero detection ($reduce_or/$logic_not/$eq 0/$ne 0)
            def _is_zero_const(bits: list[Any]) -> bool:
                return bool(bits) and all(b == "0" for b in bits)

            def _cell_is_zero_check(c: dict[str, Any]) -> bool:
                ct = c.get("type", "")
                if ct in {"$reduce_or", "$reduce_bool", "$logic_not"}:
                    return True
                if ct in {"$eq", "$ne"}:
                    cc = c.get("connections", {})
                    return _is_zero_const(cc.get("A", [])) or _is_zero_const(cc.get("B", []))
                return False

            for _w, y_set in arith_y_bits:
                if has_wide_addsub_zero_detect:
                    break
                # Direct or 1-hop through $mux/$pmux into zero detector
                for b in y_set:
                    for _, sc in bit_to_sinks.get(b, []):
                        if _cell_is_zero_check(sc):
                            has_wide_addsub_zero_detect = True
                            break
                        if sc.get("type", "") in {"$mux", "$pmux"}:
                            for mb in sc.get("connections", {}).get("Y", []):
                                if isinstance(mb, int):
                                    for _, sc2 in bit_to_sinks.get(mb, []):
                                        if _cell_is_zero_check(sc2):
                                            has_wide_addsub_zero_detect = True
                                            break
                                if has_wide_addsub_zero_detect:
                                    break
                        if has_wide_addsub_zero_detect:
                            break
                    if has_wide_addsub_zero_detect:
                        break
        except (OSError, json.JSONDecodeError):
            pass

    # 1. Multi-stage wide input pipeline registers (Probe 1)
    if profile.is_sequential and total_ff_bits >= 64 and (metrics.seq_ratio or 0.0) >= 0.45 and (
        pipe_ff_chain_hits >= 2 or wide_ff_banks >= 4
    ):
        patterns.append(f"wide_pipe_input_regs(ff_bits={total_ff_bits},wide={wide_ff_banks})")
        strategies.extend(["state_reg_pruning", "carry_select_precompute"])

    # 2. Small-depth storage array -> shift-register stack/buffer (Probe 2)
    if profile.is_sequential and 2 <= small_mem_entries <= 8:
        patterns.append(f"small_storage_array(entries={small_mem_entries},w={small_mem_width})")
        strategies.extend(["state_reg_pruning", "mux_tree_restructure"])

    # 3. High sequential area ratio on shallow-depth sequential circuits -> prioritize register pruning first!
    if profile.is_sequential and (metrics.seq_ratio or 0.0) >= 0.28:
        patterns.append(f"high_seq_area_ratio({round((metrics.seq_ratio or 0.0) * 100, 1)}%)")
        if (metrics.depth_ltp or 0) <= 14:
            strategies.extend(["state_reg_pruning", "fsm_encoding_opt"])

    # 4. Late narrow control feeding wide increment/carry chain
    start_sig = re.sub(r"\s*\[.*\]$", "", crit.get("start", "")).strip()
    end_sig = re.sub(r"\s*\[.*\]$", "", crit.get("end", "")).strip()
    port_widths = {p.name: p.width for p in profile.ports}
    start_w = port_widths.get(start_sig, 0)
    end_w = port_widths.get(end_sig, 0)
    all_gates = crit.get("all_gates", [])
    carry_chain_hits = sum(1 for g in all_gates if CARRY_GATE_RE.match(g))

    if start_w and start_w <= 4 and end_w >= 8 and carry_chain_hits >= 4:
        patterns.append("late_control_into_wide_inc_chain")
        strategies.extend(["control_data_decouple", "carry_select_precompute"])

    # 5. Comparator + subtractor restore chain (Probe 3)
    if (
        (ord_cmp_count >= 4 and (sub_count >= 4 or add_sub_count >= 4))
        or (ord_cmp_count >= 2 and sub_count >= 2 and (metrics.depth_ltp or 0) >= 24)
    ) and (not profile.is_sequential or max_sub_width >= 6):
        patterns.append(f"cmp_sub_restore_chain(cmp={ord_cmp_count},sub={max(sub_count, add_sub_count)})")
        strategies.append("cmp_sub_fusion")
    elif ord_cmp_count >= 1 and (sub_count >= 1 or (ord_cmp_count >= 2 and add_sub_count >= 1)):
        if (
            not profile.is_sequential
            or (max_sub_width >= 8 and max_ord_cmp_width >= 8)
            or (sub_count >= 2 and ord_cmp_count >= 2 and max_sub_width >= 6)
        ):
            patterns.append(f"cmp_sub_chain(cmp={ord_cmp_count},sub={max(sub_count, add_sub_count)})")
            strategies.append("cmp_sub_fusion")

    # 6. Wide add/sub followed by zero detection (Probe 4)
    if has_wide_addsub_zero_detect:
        patterns.append(f"wide_addsub_zero_detect(w={max_arith_width})")
        strategies.extend(["carry_chain_prefix_tree", "cond_arith_refactor"])

    # 7. Wide arithmetic / long carry chain
    if max_arith_width >= 16 or carry_chain_hits >= 5 or (metrics.depth_ltp or 0) >= 16:
        patterns.append(f"wide_arith_or_carry_chain(w={max_arith_width},ltp={metrics.depth_ltp})")
        strategies.extend(["carry_chain_prefix_tree", "carry_select_precompute"])

    # 8. Repeated arithmetic + muxes (resource sharing / CSE / conditional negator refactoring)
    if add_sub_count >= 2 and mux_count >= 4:
        patterns.append(f"multi_arith_mux_sharing(arith={add_sub_count},mux={mux_count})")
        strategies.extend(["resource_sharing_cse", "cond_arith_refactor"])

    # 9. Deep mux / pmux cascade
    if mux_count >= 8 or cell_counts.get("$pmux", 0) >= 2:
        patterns.append(f"mux_cascade(mux={mux_count},pmux={cell_counts.get('$pmux', 0)})")
        strategies.append("mux_tree_restructure")

    # 10. Sequential optimization for deep sequential circuits (lower priority than critical comb path)
    if profile.is_sequential and (metrics.seq_ratio or 0.0) >= 0.28 and (metrics.depth_ltp or 0) > 14:
        strategies.extend(["state_reg_pruning", "fsm_encoding_opt"])

    if not profile.is_sequential and has_wide_addsub_zero_detect and sub_count and ord_cmp_count:
        strategies[:0] = ["cond_arith_refactor", "resource_sharing_cse"]
    if feedback_add:
        patterns.insert(0, "gated_feedback_arithmetic")
        strategies[:0] = ["resource_sharing_cse", "control_data_decouple"]
    if (
        profile.is_sequential
        and sub_count
        and ord_cmp_count
        and not small_mem_entries
        and (
            (max_sub_width >= 8 and max_ord_cmp_width >= 8)
            or (sub_count >= 2 and ord_cmp_count >= 2 and max_sub_width >= 6)
        )
    ):
        strategies[:0] = ["cmp_sub_fusion", "cond_arith_refactor"]
    if dead_regs:
        patterns.insert(0, f"dead_unobservable_regs({','.join(dead_regs[:3])})")
        strategies[:0] = ["state_reg_pruning", "safe_equiv_cleanup"]

    # Default fallback strategy
    if not strategies:
        strategies.extend(["boolean_algebra_simplify", "bitwidth_pruning"])

    # Deduplicate while preserving order
    dedup_strats: list[str] = []
    for s in strategies:
        if s not in dedup_strats:
            dedup_strats.append(s)

    ir = profile.arithmetic
    if ir.get("kind") == "restore":
        patterns.insert(0, f"gold_restore({len(ir['stages'])}x{ir['width']},unsigned,{'>' if ir['strict'] else '>='})")
    elif ir.get("kind") == "presum":
        patterns.insert(0, f"gold_pipe({ir['latency']}x{ir['width']},hold_invalid)")
    elif ir.get("kind") == "cmp_sub_pair":
        patterns.insert(0, f"gold_cmp_sub({len(ir['pairs'])}x{ir['width']})")
    elif ir.get("kind") == "reset_trim":
        patterns.insert(0, f"gold_reset_trim({len(ir['trim_regs'])}regs,{ir['total_bits']}b)")
    elif ir.get("kind") == "scalar_inc":
        tag = f"gold_scalar_inc({ir['width']}b" + (",xprop)" if ir.get("needs_xprop") else ")")
        patterns.insert(0, tag)
    elif ir.get("kind") == "shared_addsub":
        patterns.insert(0, f"gold_shared_addsub({ir['width']}b,a={ir['add_count']},s={ir['sub_count']})")
    elif ir.get("kind") == "shift_stack":
        patterns.insert(0, f"gold_shift_stack({ir['depth']}x{ir['width']}b)")

    kept = patterns[:6]
    for must_keep in ("wide_addsub_zero_detect", "small_storage_array"):
        if not any(must_keep in p for p in kept):
            for p in patterns[6:]:
                if must_keep in p:
                    kept[-1] = p
                    break
    return kept, dedup_strats[:5]


def _detect_duplicate_rtlil_ops(
    pre_techmap_json_path: str | Path | None,
    top: str,
) -> str:
    """Detect duplicate pre-techmap arithmetic/comparison ops with exact bit/signed keys."""
    if not pre_techmap_json_path:
        return ""
    jp = Path(pre_techmap_json_path)
    if not jp.is_file():
        return ""
    try:
        data = json.loads(jp.read_text(encoding="utf-8"))
        cells = data.get("modules", {}).get(top, {}).get("cells", {})
    except (OSError, json.JSONDecodeError, KeyError, TypeError):
        return ""

    target_ops = {"$add", "$sub", "$mul", "$gt", "$ge", "$lt", "$le"}
    comm_ops = {"$add", "$mul"}

    def _p_int(raw: Any) -> int:
        if isinstance(raw, int):
            return raw
        s = str(raw).strip()
        if re.fullmatch(r"[01]+", s):
            return int(s, 2)
        return int(s)

    counts: dict[tuple[Any, ...], int] = {}
    for cell in cells.values():
        ctype = cell.get("type", "")
        if ctype not in target_ops:
            continue
        params = cell.get("parameters", {})
        try:
            aw = _p_int(params.get("A_WIDTH", 0))
            bw = _p_int(params.get("B_WIDTH", 0))
            yw = _p_int(params.get("Y_WIDTH", 0))
            a_sgn = _p_int(params.get("A_SIGNED", 0))
            b_sgn = _p_int(params.get("B_SIGNED", 0))
        except (TypeError, ValueError):
            continue
        max_w = max(aw, bw, yw)
        if max_w < 4:
            continue
        conns = cell.get("connections", {})
        a_bits = tuple(str(b) for b in conns.get("A", []))
        b_bits = tuple(str(b) for b in conns.get("B", []))
        op_key = tuple(sorted((a_bits, b_bits))) if ctype in comm_ops else (a_bits, b_bits)
        key = (ctype, aw, bw, yw, a_sgn, b_sgn, op_key)
        counts[key] = counts.get(key, 0) + 1

    dups = [
        (cnt, max(k[1], k[2], k[3]), k[0])
        for k, cnt in counts.items()
        if cnt >= 2
    ]
    if not dups:
        return ""
    dups.sort(key=lambda x: (-x[0], -x[1], x[2]))
    parts = [f"{cnt}x{ctype}({mw}b)" for cnt, mw, ctype in dups[:2]]
    out = ",".join(parts)
    return out[:45]


def _format_compact_path_stats(ps: dict[str, Any]) -> str:
    """Render compact (<=120 chars) high-signal ABC path stats for BottleneckReport."""
    def _pair(metric: dict[str, Any], unit: str = "") -> str:
        n = metric.get("count", 0)
        mean = metric.get("mean")
        pvar = metric.get("pvar")
        if not n or mean is None or pvar is None:
            return f"na(n={n})"
        return f"{mean:.1f}/{pvar:.1f}{unit}(n={n})"

    groups = ",".join(f"{k}:{v}" for k, v in (ps.get("gate_groups") or {}).items() if v)
    parts = [
        f"n={ps.get('effective_stages', 0)}",
        f"fo={_pair(ps.get('fanout') or {})}",
        f"slew={_pair(ps.get('slew_ps') or {}, 'ps')}",
        f"cout={_pair(ps.get('abc_cout_ff') or {}, 'ff')}",
    ]
    if groups:
        parts.append(f"g={groups}")
    return ";".join(parts)


def diagnose_bottleneck(
    profile: RTLProfile,
    metrics: SynthMetrics,
    artifacts: dict[str, Any],
) -> BottleneckReport:
    """Build compact (<= 450 token) structured BottleneckReport for LLM & StrategySelector."""
    log_text = artifacts.get("log_text", "")
    crit = _parse_abc_critical_path(log_text)
    crit, high_fo = _back_annotate_endpoints(crit, artifacts.get("mapped_json_path"), profile.top)
    dead_regs = (
        _find_dead_registers(artifacts.get("pre_techmap_json_path"), profile.top)
        if profile.is_sequential
        else []
    )
    patterns, strategies = _mine_rtlil_patterns(
        artifacts.get("pre_techmap_json_path"),
        profile.top,
        profile,
        metrics,
        crit,
        dead_regs=dead_regs,
    )
    reset_overhead = _compute_reset_ff_overhead(
        log_text, artifacts.get("mapped_json_path"), profile.top, metrics.area_um2
    )
    dup_ops_summary = _detect_duplicate_rtlil_ops(
        artifacts.get("pre_techmap_json_path"), profile.top
    )
    j_sens = "Area -10%=>dJ-0.050; Delay -10%=>dJ-0.030"
    crit_compact = {
        "start": crit["start"],
        "end": crit["end"],
        "gate_count": crit["gate_count"],
        "gates": crit["gates"],
        "max_slew_ps": crit["max_slew_ps"],
        "max_fanout_node": crit["max_fanout_node"],
    }
    if crit["gate_count"] > 0 and crit.get("path_stats"):
        crit_compact["path_stats"] = _format_compact_path_stats(crit["path_stats"])
    top_cells = [[name, cnt, round(area, 2)] for name, cnt, area in metrics.top_cells_by_area[:4]]
    return BottleneckReport(
        area_um2=round(metrics.area_um2, 3) if metrics.area_um2 is not None else None,
        comb_area_um2=round(metrics.comb_area_um2, 3) if metrics.comb_area_um2 is not None else None,
        seq_area_um2=round(metrics.seq_area_um2, 3) if metrics.seq_area_um2 is not None else None,
        seq_ratio=metrics.seq_ratio,
        delay_ps=round(metrics.delay_ps, 2) if metrics.delay_ps is not None else None,
        ltp_depth=metrics.depth_ltp,
        top_cells_by_area=top_cells,
        critical_path=crit_compact,
        rtlil_patterns=patterns,
        recommended_strategies=strategies,
        high_fanout_nodes=high_fo[:3],
        reset_ff_overhead=reset_overhead,
        j_sensitivity=j_sens,
        dead_registers=dead_regs,
        dup_ops_summary=dup_ops_summary,
    )
