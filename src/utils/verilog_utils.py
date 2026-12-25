"""Verilog/SystemVerilog parsing, hashing, interface comparison, and redline auditing."""

from __future__ import annotations

import hashlib
import re
from typing import Any

IDENT_RE = r"[A-Za-z_][A-Za-z0-9_$]*"
YOSYS_WIRE_RE = re.compile(r"\b_\d+_\b")
YOSYS_CELL_RE = re.compile(
    r"\$_(?:AND|NAND|OR|NOR|XOR|XNOR|NOT|BUF|MUX|NMUX|AOI|OAI|DFF|SDFF|ADFF|DLATCH)\w*"
)
BITBLAST_ASSIGN_RE = re.compile(r"^\s*assign\s+_\d+_\s*=", re.M)
WRAPPER_MOD_RE = re.compile(
    r"\bmodule\s+(?:[A-Za-z_]\w*__(?:mapped|generic|core2s)|eda_(?:opt|gold)_\w+)\b"
)
GEN_PARAM_WRAP_RE = re.compile(r"generate\s+if\s*\([^)]*\$bits\s*\(")
FOUR_STATE_LIT_RE = re.compile(r"\b(?:\d+)?'[sS]?[bBoOdDhH][0-9a-fA-F_]*[xXzZ?][0-9a-fA-F_xXzZ?]*\b")
CASEXZ_RE = re.compile(r"\b(?:casex|casez)\b")
NON_SYNTH_4STATE_OP_RE = re.compile(r"(?<![=!<>])(?:===|!==)(?!=)|\$isunknown\b")

REDLINE_FLAGS_PREFIX = (
    "MISSING_TOP:",
    "PORT_SIGNATURE_MISMATCH",
    "PARAM_HEADER_MISMATCH",
    "PARAM_DEFAULT_MISMATCH",
    "SIGNED_SIGNATURE_MISMATCH",
    "MAPPED_WRAPPER_MODULE",
    "YOSYS_INTERNAL_CELLS:",
    "BITBLAST_NETLIST_ASSIGNS:",
    "HIGH_AUTOGEN_WIRE_DENSITY:",
    "NON_DEFAULT_PARAM_HAZARD",
)


def strip_comments(text: str) -> str:
    text = re.sub(r"//.*", "", text)
    text = re.sub(r"/\*.*?\*/", "", text, flags=re.S)
    return text


def normalize_rtl(text: str) -> str:
    clean = strip_comments(text)
    lines = [re.sub(r"\s+", " ", ln).strip() for ln in clean.splitlines()]
    return "\n".join(ln for ln in lines if ln)


def rtl_sha256(text: str) -> str:
    return hashlib.sha256(normalize_rtl(text).encode("utf-8")).hexdigest()


def raw_bytes_sha256(data: bytes) -> str:
    """Exact raw-byte SHA-256 for source byte-span binding (never interchangeable with rtl_sha256)."""
    return hashlib.sha256(data).hexdigest()


def split_top_level_commas(segment: str) -> list[str]:
    parts: list[str] = []
    depth = 0
    buf: list[str] = []
    for ch in segment:
        if ch in "([{":
            depth += 1
        elif ch in ")]}":
            depth = max(0, depth - 1)
        elif ch == "," and depth == 0:
            item = "".join(buf).strip()
            if item:
                parts.append(item)
            buf = []
            continue
        buf.append(ch)
    tail = "".join(buf).strip()
    if tail:
        parts.append(tail)
    return parts


def normalize_expr(expr: str) -> str:
    return re.sub(r"\s+", "", expr.strip())


def _parse_int_literal(expr: str) -> int | None:
    s = normalize_expr(expr)
    if re.fullmatch(r"-?\d+", s):
        return int(s)
    m = re.fullmatch(r"(?:\d+)?'([bBdDhHoO])([0-9a-fA-F_]+)", s)
    if m:
        base_map = {"b": 2, "d": 10, "h": 16, "o": 8}
        try:
            return int(m.group(2).replace("_", ""), base_map[m.group(1).lower()])
        except ValueError:
            return None
    return None


def find_module_names(rtl_text: str) -> list[str]:
    clean = strip_comments(rtl_text)
    return re.findall(rf"\bmodule\s+({IDENT_RE})\b", clean)


def _extract_param_items(raw_params: str) -> list[dict[str, Any]]:
    items: list[dict[str, Any]] = []
    for item in split_top_level_commas(raw_params):
        cleaned = re.sub(r"\s+", " ", item.strip())
        m = re.search(
            rf"(?:\bparameter\b(?:\s+(?:integer|int|real|logic|reg|bit|signed|unsigned|\[\s*[^\]]+\s*\]))*\s*)?({IDENT_RE})\s*(?:=\s*(.+))?$",
            cleaned,
        )
        if not m:
            continue
        name = m.group(1)
        if name in {"parameter", "localparam", "integer", "signed", "unsigned"}:
            continue
        default_raw = (m.group(2) or "").strip()
        items.append(
            {
                "name": name,
                "default_expr": normalize_expr(default_raw),
                "default_int": _parse_int_literal(default_raw) if default_raw else None,
            }
        )
    return items


def extract_module_interface(rtl_text: str, top: str) -> dict[str, Any]:
    """Extract top module existence, ordered params (with defaults), and ports (with signedness)."""
    clean = strip_comments(rtl_text)
    mod_re = re.compile(
        rf"\bmodule\s+{re.escape(top)}\b\s*(?:#\s*\((?P<params>.*?)\)\s*)?\((?P<ports>.*?)\)\s*;",
        re.S,
    )
    match = mod_re.search(clean)
    if not match:
        return {
            "found": False,
            "params": [],
            "param_defs": {},
            "ports": {},
            "port_order": [],
        }

    param_entries: list[dict[str, Any]] = []
    params_raw = match.group("params") or ""
    if params_raw:
        param_entries = _extract_param_items(params_raw)

    body_re = re.compile(rf"\bmodule\s+{re.escape(top)}\b.*?\bendmodule\b", re.S)
    body_match = body_re.search(clean)
    body = body_match.group(0) if body_match else ""
    if not param_entries and body:
        for pm in re.finditer(r"^\s*parameter\b([^;]+);", body, re.M):
            param_entries.extend(_extract_param_items(pm.group(1)))

    params = [p["name"] for p in param_entries]
    param_defs = {
        p["name"]: {"default_expr": p["default_expr"], "default_int": p["default_int"]}
        for p in param_entries
    }

    ports: dict[str, dict[str, Any]] = {}
    port_order: list[str] = []
    ansi_style = False
    cur_dir = "input"
    cur_signed = False
    cur_range = ""

    port_items = split_top_level_commas(match.group("ports"))
    for item in port_items:
        norm = re.sub(r"\s+", " ", item.strip())
        pm = re.match(
            rf"^(input|output|inout)\s+"
            rf"(?:(?:wire|reg|logic)\s+)?"
            rf"(?:(signed|unsigned)\s+)?"
            rf"(?:(?:wire|reg|logic)\s+)?"
            rf"(\[[^\]]+\])?\s*"
            rf"({IDENT_RE})(?:\s*(\[[^\]]+\]))?$",
            norm,
        )
        if pm:
            ansi_style = True
            cur_dir = pm.group(1)
            cur_signed = pm.group(2) == "signed"
            cur_range = normalize_expr(pm.group(3) or "")
            pname = pm.group(4)
            dims = normalize_expr(pm.group(5) or "")
            shape = f"{'signed ' if cur_signed else ''}{cur_range}".strip()
            ports[pname] = {
                "direction": cur_dir,
                "signed": cur_signed,
                "range": cur_range,
                "shape": shape,
                "dims": dims,
            }
            port_order.append(pname)
        elif ansi_style:
            nm = re.match(rf"^({IDENT_RE})(?:\s*(\[[^\]]+\]))?$", norm)
            if nm:
                pname = nm.group(1)
                dims = normalize_expr(nm.group(2) or "")
                shape = f"{'signed ' if cur_signed else ''}{cur_range}".strip()
                ports[pname] = {
                    "direction": cur_dir,
                    "signed": cur_signed,
                    "range": cur_range,
                    "shape": shape,
                    "dims": dims,
                }
                port_order.append(pname)
        else:
            nm = re.match(rf"^({IDENT_RE})$", norm)
            if nm:
                port_order.append(nm.group(1))

    if not ansi_style and body:
        decl_re = re.compile(
            r"\b(input|output|inout)\s+"
            r"(?:(?:wire|reg|logic)\s+)?"
            r"(?:(signed|unsigned)\s+)?"
            r"(?:(?:wire|reg|logic)\s+)?"
            r"(\[[^\]]+\])?\s*([^;]+);",
            re.S,
        )
        for dm in decl_re.finditer(body):
            direction = dm.group(1)
            signed = dm.group(2) == "signed"
            rng = normalize_expr(dm.group(3) or "")
            shape = f"{'signed ' if signed else ''}{rng}".strip()
            for part in split_top_level_commas(dm.group(4)):
                nm = re.match(rf"^({IDENT_RE})(?:\s*(\[[^\]]+\]))?$", part.strip())
                if nm and nm.group(1) in port_order:
                    pname = nm.group(1)
                    dims = normalize_expr(nm.group(2) or "")
                    ports[pname] = {
                        "direction": direction,
                        "signed": signed,
                        "range": rng,
                        "shape": shape,
                        "dims": dims,
                    }

    return {
        "found": True,
        "params": params,
        "param_defs": param_defs,
        "ports": ports,
        "port_order": port_order,
    }


def _param_defaults_equal(a: dict[str, Any], b: dict[str, Any]) -> bool:
    if a.get("default_int") is not None and b.get("default_int") is not None:
        return a["default_int"] == b["default_int"]
    return a.get("default_expr", "") == b.get("default_expr", "")


def audit_candidate_static(
    gold_text: str,
    cand_text: str,
    top: str,
    parameterized: bool | None = None,
) -> dict[str, Any]:
    """Static interface, parameter-default, signedness, and netlist-writeback audit."""
    gold_iface = extract_module_interface(gold_text, top)
    cand_iface = extract_module_interface(cand_text, top)
    clean = strip_comments(cand_text)
    flags: list[str] = []

    top_preserved = cand_iface["found"]
    if not top_preserved:
        flags.append(f"MISSING_TOP:{top}")

    port_match = False
    signed_match = True
    param_header_match = False
    param_defaults_match = True

    if gold_iface["found"] and cand_iface["found"]:
        order_eq = gold_iface["port_order"] == cand_iface["port_order"]
        sig_eq = order_eq
        if order_eq:
            for pname in gold_iface["port_order"]:
                gp = gold_iface["ports"].get(pname, {})
                cp = cand_iface["ports"].get(pname, {})
                if gp.get("direction") != cp.get("direction") or gp.get("range") != cp.get("range") or gp.get("dims") != cp.get("dims"):
                    sig_eq = False
                if bool(gp.get("signed")) != bool(cp.get("signed")):
                    signed_match = False
        port_match = sig_eq and signed_match
        if not sig_eq:
            flags.append("PORT_SIGNATURE_MISMATCH")
        if not signed_match:
            flags.append("SIGNED_SIGNATURE_MISMATCH")

        param_header_match = gold_iface["params"] == cand_iface["params"]
        if not param_header_match:
            flags.append(
                f"PARAM_HEADER_MISMATCH(gold={gold_iface['params']},cand={cand_iface['params']})"
            )
        else:
            for pname in gold_iface["params"]:
                gdef = gold_iface["param_defs"].get(pname, {})
                cdef = cand_iface["param_defs"].get(pname, {})
                if not _param_defaults_equal(gdef, cdef):
                    param_defaults_match = False
                    flags.append(
                        f"PARAM_DEFAULT_MISMATCH({pname}:gold={gdef.get('default_expr')},cand={cdef.get('default_expr')})"
                    )

    yosys_wire_hits = len(YOSYS_WIRE_RE.findall(clean))
    yosys_cell_hits = len(YOSYS_CELL_RE.findall(clean))
    bitblast_assign_hits = len(BITBLAST_ASSIGN_RE.findall(clean))
    wrapper_hits = WRAPPER_MOD_RE.findall(clean)
    gen_param_wrap = bool(GEN_PARAM_WRAP_RE.search(clean))
    lines = max(1, len(clean.splitlines()))

    is_netlist_like = bool(
        wrapper_hits
        or yosys_cell_hits > 0
        or bitblast_assign_hits >= 10
        or (yosys_wire_hits >= 20 and yosys_wire_hits / lines >= 0.25)
    )
    if wrapper_hits:
        flags.append("MAPPED_WRAPPER_MODULE")
    if yosys_cell_hits > 0:
        flags.append(f"YOSYS_INTERNAL_CELLS:{yosys_cell_hits}")
    if bitblast_assign_hits >= 10:
        flags.append(f"BITBLAST_NETLIST_ASSIGNS:{bitblast_assign_hits}")
    elif yosys_wire_hits >= 20 and yosys_wire_hits / lines >= 0.25:
        flags.append(f"HIGH_AUTOGEN_WIRE_DENSITY:{yosys_wire_hits}/{lines}")
    if gen_param_wrap:
        flags.append("PARAM_SPECIALIZATION_WRAPPER")

    is_param = parameterized if parameterized is not None else bool(gold_iface["params"])
    param_hazard = False
    if is_param and param_header_match and is_netlist_like and not gen_param_wrap:
        param_hazard = True
        flags.append("NON_DEFAULT_PARAM_HAZARD")

    disqualified = any(f.startswith(REDLINE_FLAGS_PREFIX) for f in flags)
    return {
        "top_preserved": top_preserved,
        "port_signature_match": port_match,
        "signed_signature_match": signed_match,
        "param_header_match": param_header_match,
        "param_defaults_match": param_defaults_match,
        "is_netlist_like": is_netlist_like,
        "non_default_param_hazard": param_hazard,
        "disqualified": disqualified,
        "metrics": {
            "lines": len(cand_text.splitlines()),
            "yosys_wire_hits": yosys_wire_hits,
            "yosys_cell_hits": yosys_cell_hits,
            "bitblast_assign_hits": bitblast_assign_hits,
        },
        "flags": flags,
    }


def extract_module_header(rtl_text: str, top: str) -> str | None:
    """Return the exact `module <top> ... ;` header substring from source."""
    m = re.search(
        rf"\bmodule\s+{re.escape(top)}\b\s*(?:#\s*\(.*?\)\s*)?\(.*?\)\s*;",
        rtl_text,
        flags=re.S,
    )
    return m.group(0) if m else None


def restore_module_header(gold_text: str, cand_text: str, top: str) -> str | None:
    """Deterministically replace candidate's module header with Gold's header if top exists."""
    gold_hdr = extract_module_header(gold_text, top)
    if not gold_hdr:
        return None
    cand_hdr_re = re.compile(
        rf"\bmodule\s+{IDENT_RE}\b\s*(?:#\s*\(.*?\)\s*)?\(.*?\)\s*;",
        flags=re.S,
    )
    if not cand_hdr_re.search(cand_text):
        return None
    # Prefer replacing the matching top module header if present; else first module.
    top_re = re.compile(
        rf"\bmodule\s+{re.escape(top)}\b\s*(?:#\s*\(.*?\)\s*)?\(.*?\)\s*;",
        flags=re.S,
    )
    if top_re.search(cand_text):
        return top_re.sub(lambda _: gold_hdr, cand_text, count=1)
    return cand_hdr_re.sub(lambda _: gold_hdr, cand_text, count=1)


def scan_4state_sites(rtl_text: str) -> list[str]:
    """Scan non-comment RTL lines for explicit 4-state literals or casex/casez."""
    hits: list[str] = []
    in_block = False
    for idx, raw in enumerate(rtl_text.splitlines(), 1):
        line = raw
        if in_block:
            if "*/" in line:
                line = line.split("*/", 1)[1]
                in_block = False
            else:
                continue
        if "/*" in line:
            before, after = line.split("/*", 1)
            if "*/" in after:
                line = before + after.split("*/", 1)[1]
            else:
                line = before
                in_block = True
        line = re.sub(r"//.*", "", line)
        lit = FOUR_STATE_LIT_RE.search(line)
        if lit:
            hits.append(f"line {idx}: 4-state literal '{lit.group(0)}'")
        cx = CASEXZ_RE.search(line)
        if cx:
            hits.append(f"line {idx}: '{cx.group(0)}' statement")
    return hits


def find_nonsynth_4state_ops(rtl_text: str) -> list[str]:
    """Scan non-comment RTL lines for non-synthesizable 4-state equality or $isunknown ops."""
    hits: list[str] = []
    in_block = False
    for idx, raw in enumerate(rtl_text.splitlines(), 1):
        line = raw
        if in_block:
            if "*/" in line:
                line = line.split("*/", 1)[1]
                in_block = False
            else:
                continue
        if "/*" in line:
            before, after = line.split("/*", 1)
            if "*/" in after:
                line = before + after.split("*/", 1)[1]
            else:
                line = before
                in_block = True
        line = re.sub(r"//.*", "", line)
        m = NON_SYNTH_4STATE_OP_RE.search(line)
        if m:
            hits.append(f"line {idx}: non-synthesizable '{m.group(0)}'")
    return hits
