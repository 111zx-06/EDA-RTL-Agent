"""Verilog extraction, SEARCH/REPLACE local patcher, and 8-class failure repair router."""

from __future__ import annotations

from dataclasses import dataclass, field
import json
from pathlib import Path
import re
import subprocess
import tempfile
from typing import Any

from src.utils.schemas import FailureClass
from src.utils.verilog_utils import NON_SYNTH_4STATE_OP_RE, raw_bytes_sha256, restore_module_header

VERILOG_FENCE_RE = re.compile(r"```(?:systemverilog|verilog|sv|v)?\s*\n(.*?)```", re.S | re.I)
PATCH_MARKER = re.compile(r"<{7}|>{7}|(?m:^[ \t]*={7}[ \t]*\r?$)")

# Classes eligible for LLM-driven SEARCH/REPLACE repair
LLM_REPAIRABLE_CLASSES = {
    FailureClass.SYNTAX_ERROR.value,
    FailureClass.INTERFACE_ERROR.value,
    FailureClass.COMB_NEQ.value,
    FailureClass.SEQ_NEQ.value,
    FailureClass.X_STATE_MISMATCH.value,
}


def extract_plan_block(response_text: str) -> str:
    """Extract optional structured `PLAN:` header lines preceding the Verilog code fence."""
    fence_pos = response_text.find("```")
    head = response_text[:fence_pos] if fence_pos >= 0 else response_text
    lines: list[str] = []
    in_plan = False
    for raw in head.splitlines():
        s = raw.strip()
        if not s:
            if in_plan:
                break
            continue
        if s.upper().startswith("PLAN:"):
            in_plan = True
            lines.append(s)
        elif in_plan and (s.startswith("-") or ":" in s):
            lines.append(s)
        elif in_plan:
            break
    return "\n".join(lines[:8])


def extract_verilog_block(response_text: str) -> str | None:
    """Extract the longest valid Verilog/SV code block containing `module ... endmodule`.

    Fully compatible with an optional leading `PLAN:` structured planning header.
    """
    if PATCH_MARKER.search(response_text):
        return None
    matches = VERILOG_FENCE_RE.findall(response_text)
    valid = [m.strip() for m in matches if re.search(r"\bmodule\b", m) and re.search(r"\bendmodule\b", m)]
    if valid:
        return max(valid, key=len) + "\n"
    # Fallback: strip leading PLAN lines before raw module..endmodule scan so PLAN prose cannot confuse extraction
    body = re.sub(r"(?is)^\s*PLAN:.*?(?=(?:`timescale|\bmodule\b))", "", response_text)
    raw_m = re.search(r"(`timescale[^\n]*\n)?\s*module\b.*\bendmodule\b", body, re.S)
    if raw_m:
        return raw_m.group(0).strip() + "\n"
    return None


def parse_search_replace_strict(response_text: str) -> tuple[bool, list[tuple[str, str]], str]:
    """Strictly parse SEARCH/REPLACE blocks with a line-based state machine.

    Returns (ok, blocks, error_kind) where error_kind is one of:
      - "NONE": parsed >= 1 valid block
      - "NO_BLOCKS": no patch markers appeared anywhere in response_text
      - "PATCH_PARSE_ERROR": markers appeared but were malformed/nested/unclosed/empty-search
    """
    if not PATCH_MARKER.search(response_text):
        return False, [], "NO_BLOCKS"
    blocks: list[tuple[str, str]] = []
    phase = "idle"
    search: list[str] = []
    replacement: list[str] = []
    for line in response_text.splitlines():
        marker = line.strip()
        if re.fullmatch(r"<<<<<<<\s*SEARCH", marker):
            if phase != "idle":
                return False, [], FailureClass.PATCH_PARSE_ERROR.value
            search, replacement = [], []
            phase = "search"
        elif marker == "=======":
            if phase != "search" or not any(s.strip() for s in search):
                return False, [], FailureClass.PATCH_PARSE_ERROR.value
            phase = "replace"
        elif re.fullmatch(r">>>>>>>\s*REPLACE", marker):
            if phase != "replace":
                return False, [], FailureClass.PATCH_PARSE_ERROR.value
            blocks.append(("\n".join(search), "\n".join(replacement)))
            phase = "idle"
        elif PATCH_MARKER.search(line):
            return False, [], FailureClass.PATCH_PARSE_ERROR.value
        elif phase != "idle":
            (search if phase == "search" else replacement).append(line)
    if phase != "idle" or not blocks:
        return False, [], FailureClass.PATCH_PARSE_ERROR.value
    return True, blocks, "NONE"


def parse_search_replace_blocks(response_text: str) -> list[tuple[str, str]]:
    """Parse all <<<<<<< SEARCH / ======= / >>>>>>> REPLACE blocks from LLM output."""
    ok, blocks, _ = parse_search_replace_strict(response_text)
    return blocks if ok else []


def apply_search_replace(source_text: str, blocks: list[tuple[str, str]]) -> tuple[bool, str, str]:
    """Apply exact SEARCH/REPLACE blocks atomically.

    Returns (ok, patched_text, detail).
    """
    if not blocks:
        return False, source_text, "No SEARCH/REPLACE blocks found"
    updated = source_text.replace("\r\n", "\n")
    applied = 0
    for idx, (target, replacement) in enumerate(blocks, 1):
        if not target.strip() or PATCH_MARKER.search(replacement):
            return False, source_text, f"Malformed patch block #{idx}"
        count = updated.count(target)
        if count == 1 and updated.find(target) != updated.rfind(target):
            count = 2
        if count == 0:
            return False, source_text, f"Block #{idx} SEARCH snippet not found in candidate RTL"
        if count > 1:
            return False, source_text, f"Block #{idx} SEARCH snippet is ambiguous ({count} matches)"
        updated = updated.replace(target, replacement, 1)
        applied += 1
    if PATCH_MARKER.search(updated):
        return False, source_text, "Residual patch marker"
    return True, updated, f"Applied {applied} SEARCH/REPLACE block(s)"


def valid_local_change(parent: str, candidate: str) -> bool:
    """Allow only arithmetic RHS edits in simple, declared vector assignments."""
    if parent == candidate or len(parent.splitlines()) != len(candidate.splitlines()):
        return False
    types = {}
    for decl in re.finditer(r"\b(?:wire|reg|logic|input)\s+(?:wire\s+)?(signed\s+)?(\[[^]]+\])\s+([^;\n)]+)", parent):
        for item in decl[3].split(","):
            name = re.match(r"\s*(\w+)", item)
            if name:
                types[name[1]] = (bool(decl[1]), re.sub(r"\s+", "", decl[2]))
    assignment = re.compile(r"([^;]*?\b(\w+)\s*(?<![<>=!])=(?!=))\s*([^;]+)(;.*)")
    for old, new in zip(parent.splitlines(), candidate.splitlines()):
        if old == new:
            continue
        a, b = assignment.fullmatch(old), assignment.fullmatch(new)
        if not a or not b or a[1] != b[1] or a[4] != b[4] or a[2] not in types:
            return False
        if not re.search(r"[+-]", a[3]) or re.search(r"[?:<>=!@#/\[\]]", a[3]+b[3]):
            return False
        def shape(expr):
            nums = re.findall(r"\b\d+(?:'[bhd]\w+)?", expr)
            names = set(re.findall(r"\b[A-Za-z_]\w*", re.sub(r"\d+'[bhd]\w+", "", expr)))
            return nums, names
        literals, operands = shape(a[3])
        if not operands or not operands <= types.keys() or len({types[x] for x in operands}) != 1:
            return False
        if shape(b[3]) != (literals, operands):
            return False
    return True


_BOUNDED_ADD_RHS_RE = re.compile(r"^[A-Za-z0-9_$\s+()]+$")
_BOUNDED_IDENT_RE = re.compile(r"[A-Za-z_][A-Za-z0-9_$]*")
_CONTINUOUS_ASSIGN_RE = re.compile(
    r"^\s*assign\s+(?P<lhs>[A-Za-z_][A-Za-z0-9_$]*)\s*=\s*(?P<rhs>.+?)\s*;$"
)
_NUMERIC_TOKEN_RE = re.compile(r"\b\d+\b|'")


@dataclass
class LocalRHSCheckResult:
    ok: bool
    reason: str
    patched_bytes: bytes | None = None
    old_rhs: str = ""
    new_rhs: str = ""
    lhs_name: str = ""
    elaborated_lhs_width: int | None = None
    elaborated_rhs_width: int | None = None
    details: dict[str, Any] = field(default_factory=dict)


def _yosys_param_int(raw: Any) -> int:
    if isinstance(raw, int):
        return raw
    s = str(raw).strip()
    if re.fullmatch(r"[01]+", s):
        return int(s, 2)
    return int(s)


def _elaborate_rtl_json(
    source_bytes: bytes,
    top: str,
    params: dict[str, Any] | None,
    yosys_bin: str,
    td: Path,
    tag: str,
) -> tuple[dict[str, Any] | None, str]:
    rtl_file = td / f"{tag}.sv"
    json_file = td / f"{tag}.json"
    ys_file = td / f"{tag}.ys"
    rtl_file.write_bytes(source_bytes)
    chp = (
        f"chparam {' '.join(f'-set {k} {v}' for k, v in params.items())} {top}\n"
        if params
        else ""
    )
    ys_file.write_text(
        f"read_verilog -sv {rtl_file.name}\n"
        f"{chp}"
        f"hierarchy -check -top {top}\n"
        f"proc\n"
        f"opt_clean\n"
        f"write_json {json_file.name}\n",
        encoding="utf-8",
        newline="\n",
    )
    try:
        proc = subprocess.run(
            [yosys_bin, "-q", "-s", ys_file.name],
            cwd=td,
            capture_output=True,
            text=True,
            errors="replace",
            timeout=20,
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        return None, f"yosys_{tag}_error:{exc}"
    if proc.returncode != 0 or not json_file.is_file():
        tail = ((proc.stderr or "") + (proc.stdout or "")).strip().splitlines()[-3:]
        return None, f"yosys_{tag}_elab_failed:{' | '.join(tail)}"
    try:
        data = json.loads(json_file.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        return None, f"yosys_{tag}_json_error:{exc}"
    mod = data.get("modules", {}).get(top)
    if not isinstance(mod, dict):
        return None, f"missing_top_module:{top}"
    return mod, ""


def _top_port_signature(mod: dict[str, Any]) -> dict[str, tuple[str, int]]:
    return {
        pname: (str(pinfo.get("direction", "")), len(pinfo.get("bits", [])))
        for pname, pinfo in (mod.get("ports") or {}).items()
    }


def _extract_public_bit_map(mod: dict[str, Any]) -> dict[tuple[int, ...], str]:
    bit_map: dict[tuple[int, ...], str] = {}
    for section in ("ports", "netnames"):
        for name, info in (mod.get(section) or {}).items():
            if section == "netnames" and info.get("hide_name", 0):
                continue
            bits = info.get("bits", [])
            if bits and all(isinstance(b, int) for b in bits):
                key = tuple(bits)
                if key not in bit_map:
                    bit_map[key] = name.lstrip("\\")
    return bit_map


def _inspect_unsigned_add_scalar_carry(
    mod: dict[str, Any],
    lhs_name: str,
    expected_width: int,
) -> tuple[dict[str, Any] | None, str]:
    net_info = (mod.get("netnames") or {}).get(lhs_name) or (mod.get("ports") or {}).get(lhs_name)
    if not net_info:
        return None, f"lhs_net_missing:{lhs_name}"
    lhs_bits = list(net_info.get("bits", []))
    if len(lhs_bits) != expected_width:
        return None, f"lhs_width_mismatch:expected={expected_width},got={len(lhs_bits)}"
    if not all(isinstance(b, int) for b in lhs_bits):
        return None, "lhs_contains_constant_bits"

    cells = mod.get("cells") or {}
    drivers = [
        (cname, cinfo)
        for cname, cinfo in cells.items()
        if cinfo.get("connections", {}).get("Y") == lhs_bits
    ]
    if len(drivers) != 1:
        # Also reject partial-bit drivers overwriting parts of lhs_bits
        partial = [
            cname
            for cname, cinfo in cells.items()
            if any(b in lhs_bits for b in cinfo.get("connections", {}).get("Y", []))
        ]
        return None, f"lhs_driver_not_unique:full={len(drivers)},partial={len(partial)}"

    cname, cell = drivers[0]
    if cell.get("type") != "$add":
        return None, f"lhs_driver_not_add:{cell.get('type')}"
    cell_params = cell.get("parameters") or {}
    if _yosys_param_int(cell_params.get("A_SIGNED", 0)) != 0 or _yosys_param_int(cell_params.get("B_SIGNED", 0)) != 0:
        return None, "signed_add_unsupported"

    conns = cell.get("connections") or {}
    pub_map = _extract_public_bit_map(mod)
    vec_ops: list[tuple[str, int]] = []
    carry_ops: list[tuple[str, int]] = []

    for pin in ("A", "B"):
        raw_bits = list(conns.get(pin, []))
        if not raw_bits:
            return None, f"empty_operand_{pin}"
        if len(raw_bits) > expected_width:
            return None, f"operand_{pin}_wider_than_lhs"
        # Strip LSB-first trailing MSB zero-extension padding only.
        trimmed = list(raw_bits)
        while trimmed and trimmed[-1] == "0":
            trimmed.pop()
        if not trimmed:
            return None, f"operand_{pin}_constant_zero"
        if any(not isinstance(b, int) for b in trimmed):
            return None, f"operand_{pin}_contains_const_or_xz"
        if len(set(trimmed)) != len(trimmed):
            return None, f"operand_{pin}_repeated_bits"
        name = pub_map.get(tuple(trimmed))
        if not name:
            return None, f"operand_{pin}_not_public_signal"
        if len(trimmed) == expected_width:
            vec_ops.append((name, len(trimmed)))
        elif len(trimmed) == 1:
            carry_ops.append((name, 1))
        else:
            return None, f"operand_{pin}_width_unsupported:{len(trimmed)}"

    if len(vec_ops) != 1 or len(carry_ops) != 1:
        return None, f"operand_shape_unsupported:vec={len(vec_ops)},carry={len(carry_ops)}"

    cell_types: dict[str, int] = {}
    other_outputs: dict[str, list[Any]] = {}
    for _, cinfo in cells.items():
        ct = str(cinfo.get("type", ""))
        cell_types[ct] = cell_types.get(ct, 0) + 1
    for pname, pinfo in (mod.get("ports") or {}).items():
        if pinfo.get("direction") in {"output", "inout"} and pname != lhs_name:
            other_outputs[pname] = list(pinfo.get("bits", []))

    return (
        {
            "cell_name": cname,
            "lhs_width": len(lhs_bits),
            "vector_operand": vec_ops[0],
            "carry_operand": carry_ops[0],
            "cell_types": cell_types,
            "other_output_widths": {k: len(v) for k, v in other_outputs.items()},
        },
        "",
    )


def _extract_enclosing_statement(data: bytes, begin: int, end: int) -> tuple[bytes | None, int, int]:
    semi_before = data.rfind(b";", 0, begin)
    nl_before = data.rfind(b"\n", 0, begin)
    stmt_start = max(semi_before, nl_before) + 1
    semi_after = data.find(b";", end)
    if semi_after < 0:
        return None, -1, -1
    stmt_end = semi_after + 1
    return data[stmt_start:stmt_end], stmt_start, stmt_end


def _balanced_parens(expr: str) -> bool:
    depth = 0
    for ch in expr:
        if ch == "(":
            depth += 1
        elif ch == ")":
            depth -= 1
            if depth < 0:
                return False
    return depth == 0


def validate_bounded_rhs_edit(
    parent_bytes: bytes,
    parent_raw_sha256: str,
    top: str,
    begin: int,
    end: int,
    lhs_width: int | None,
    lhs_signed: bool,
    new_rhs: str,
    params: dict[str, Any] | None = None,
    yosys_bin: str = "yosys",
    work_dir: Path | None = None,
) -> LocalRHSCheckResult:
    """Validate a single-span RHS edit on an unsigned continuous-assign addition with scalar carry.

    Strictly binds raw-byte SHA-256 (never normalized rtl_sha256), enforces exact byte invariance
    outside [begin, end), and verifies elaborated RTLIL width/sign/carry/driver preservation.
    """
    actual_sha = raw_bytes_sha256(parent_bytes)
    if actual_sha != parent_raw_sha256:
        return LocalRHSCheckResult(False, "parent_hash_mismatch", details={"expected": parent_raw_sha256, "actual": actual_sha})
    if not (isinstance(begin, int) and isinstance(end, int) and 0 <= begin < end <= len(parent_bytes)):
        return LocalRHSCheckResult(False, "invalid_byte_span")
    if lhs_signed:
        return LocalRHSCheckResult(False, "signed_lhs_unsupported")
    if not isinstance(lhs_width, int) or isinstance(lhs_width, bool) or lhs_width < 2:
        return LocalRHSCheckResult(False, "unknown_or_narrow_lhs_width")

    try:
        old_rhs_raw = parent_bytes[begin:end].decode("utf-8")
    except UnicodeDecodeError:
        return LocalRHSCheckResult(False, "non_utf8_span")

    if not new_rhs or not new_rhs.strip():
        return LocalRHSCheckResult(False, "empty_new_rhs", old_rhs=old_rhs_raw)
    if "\n" in new_rhs or "\r" in new_rhs:
        return LocalRHSCheckResult(False, "multiline_rhs_unsupported", old_rhs=old_rhs_raw, new_rhs=new_rhs)
    if "//" in new_rhs or "/*" in new_rhs or "*/" in new_rhs:
        return LocalRHSCheckResult(False, "comment_in_rhs_unsupported", old_rhs=old_rhs_raw, new_rhs=new_rhs)
    if NON_SYNTH_4STATE_OP_RE.search(new_rhs):
        return LocalRHSCheckResult(False, "nonsynth_4state_op_in_rhs", old_rhs=old_rhs_raw, new_rhs=new_rhs)
    if not _BOUNDED_ADD_RHS_RE.fullmatch(new_rhs):
        return LocalRHSCheckResult(False, "unsupported_rhs_syntax", old_rhs=old_rhs_raw, new_rhs=new_rhs)
    if _NUMERIC_TOKEN_RE.search(new_rhs):
        return LocalRHSCheckResult(False, "literal_in_rhs_unsupported", old_rhs=old_rhs_raw, new_rhs=new_rhs)
    if not _balanced_parens(new_rhs):
        return LocalRHSCheckResult(False, "unbalanced_parens_in_rhs", old_rhs=old_rhs_raw, new_rhs=new_rhs)
    new_terms = [t.strip() for t in new_rhs.split("+")]
    if len(new_terms) != 2 or not all(t for t in new_terms):
        return LocalRHSCheckResult(False, "expected_binary_addition", old_rhs=old_rhs_raw, new_rhs=new_rhs)
    if len(_BOUNDED_IDENT_RE.findall(new_rhs)) != 2:
        return LocalRHSCheckResult(False, "expected_two_identifier_operands", old_rhs=old_rhs_raw, new_rhs=new_rhs)

    new_rhs_bytes = new_rhs.encode("utf-8")
    patched_bytes = parent_bytes[:begin] + new_rhs_bytes + parent_bytes[end:]
    # Exact byte-preservation invariant outside [begin, end)
    if patched_bytes[:begin] != parent_bytes[:begin] or patched_bytes[begin + len(new_rhs_bytes):] != parent_bytes[end:]:
        return LocalRHSCheckResult(False, "byte_boundary_violation", old_rhs=old_rhs_raw, new_rhs=new_rhs)

    p_stmt_b, p_st_lo, p_st_hi = _extract_enclosing_statement(parent_bytes, begin, end)
    c_stmt_b, _, _ = _extract_enclosing_statement(patched_bytes, begin, begin + len(new_rhs_bytes))
    if p_stmt_b is None or c_stmt_b is None:
        return LocalRHSCheckResult(False, "missing_enclosing_statement", old_rhs=old_rhs_raw, new_rhs=new_rhs)

    try:
        p_stmt = p_stmt_b.decode("utf-8")
        c_stmt = c_stmt_b.decode("utf-8")
    except UnicodeDecodeError:
        return LocalRHSCheckResult(False, "non_utf8_statement", old_rhs=old_rhs_raw, new_rhs=new_rhs)

    # Reject if span extends before '=' or after ';'
    prefix_before_span = parent_bytes[p_st_lo:begin]
    suffix_after_span = parent_bytes[end:p_st_hi]
    if b"=" not in prefix_before_span or not suffix_after_span.rstrip().endswith(b";"):
        return LocalRHSCheckResult(False, "span_outside_rhs", old_rhs=old_rhs_raw, new_rhs=new_rhs)
    if not re.fullmatch(r"\s*;", suffix_after_span.decode("utf-8", errors="replace")):
        return LocalRHSCheckResult(False, "span_does_not_cover_full_rhs", old_rhs=old_rhs_raw, new_rhs=new_rhs)
    if not re.fullmatch(r"\s*assign\s+[A-Za-z_][A-Za-z0-9_$]*\s*=\s*", prefix_before_span.decode("utf-8", errors="replace")):
        return LocalRHSCheckResult(False, "not_scalar_continuous_assign", old_rhs=old_rhs_raw, new_rhs=new_rhs)

    mp = _CONTINUOUS_ASSIGN_RE.fullmatch(p_stmt)
    mc = _CONTINUOUS_ASSIGN_RE.fullmatch(c_stmt)
    if not mp or not mc:
        return LocalRHSCheckResult(False, "not_scalar_continuous_assign", old_rhs=old_rhs_raw, new_rhs=new_rhs)
    if mp.group("lhs") != mc.group("lhs"):
        return LocalRHSCheckResult(False, "lhs_modified", old_rhs=old_rhs_raw, new_rhs=new_rhs, lhs_name=mp.group("lhs"))
    if old_rhs_raw.strip() != mp.group("rhs").strip() or new_rhs.strip() != mc.group("rhs").strip():
        return LocalRHSCheckResult(False, "span_rhs_alignment_mismatch", old_rhs=old_rhs_raw, new_rhs=new_rhs, lhs_name=mp.group("lhs"))

    lhs_name = mp.group("lhs")

    def _run_elab(td: Path) -> LocalRHSCheckResult:
        p_mod, p_err = _elaborate_rtl_json(parent_bytes, top, params, yosys_bin, td, "parent")
        if p_mod is None:
            return LocalRHSCheckResult(False, p_err, old_rhs=old_rhs_raw, new_rhs=new_rhs, lhs_name=lhs_name)
        c_mod, c_err = _elaborate_rtl_json(patched_bytes, top, params, yosys_bin, td, "patched")
        if c_mod is None:
            return LocalRHSCheckResult(False, c_err, old_rhs=old_rhs_raw, new_rhs=new_rhs, lhs_name=lhs_name)

        p_ports = _top_port_signature(p_mod)
        c_ports = _top_port_signature(c_mod)
        if p_ports != c_ports:
            return LocalRHSCheckResult(False, "elaborated_port_mismatch", old_rhs=old_rhs_raw, new_rhs=new_rhs, lhs_name=lhs_name)

        p_info, p_ierr = _inspect_unsigned_add_scalar_carry(p_mod, lhs_name, lhs_width)
        if p_info is None:
            return LocalRHSCheckResult(False, f"parent_{p_ierr}", old_rhs=old_rhs_raw, new_rhs=new_rhs, lhs_name=lhs_name)
        c_info, c_ierr = _inspect_unsigned_add_scalar_carry(c_mod, lhs_name, lhs_width)
        if c_info is None:
            return LocalRHSCheckResult(False, f"patched_{c_ierr}", old_rhs=old_rhs_raw, new_rhs=new_rhs, lhs_name=lhs_name)

        if p_info["vector_operand"] != c_info["vector_operand"] or p_info["carry_operand"] != c_info["carry_operand"]:
            return LocalRHSCheckResult(
                False,
                "operand_or_carry_changed",
                old_rhs=old_rhs_raw,
                new_rhs=new_rhs,
                lhs_name=lhs_name,
                elaborated_lhs_width=p_info["lhs_width"],
                elaborated_rhs_width=c_info["lhs_width"],
                details={"parent": p_info, "patched": c_info},
            )
        if p_info["cell_types"] != c_info["cell_types"]:
            return LocalRHSCheckResult(
                False,
                "cell_type_mix_changed",
                old_rhs=old_rhs_raw,
                new_rhs=new_rhs,
                lhs_name=lhs_name,
                details={"parent_cells": p_info["cell_types"], "patched_cells": c_info["cell_types"]},
            )
        if p_info["other_output_widths"] != c_info["other_output_widths"]:
            return LocalRHSCheckResult(False, "other_output_widths_changed", old_rhs=old_rhs_raw, new_rhs=new_rhs, lhs_name=lhs_name)

        return LocalRHSCheckResult(
            ok=True,
            reason="accepted_unsigned_add_scalar_carry",
            patched_bytes=patched_bytes,
            old_rhs=old_rhs_raw,
            new_rhs=new_rhs,
            lhs_name=lhs_name,
            elaborated_lhs_width=p_info["lhs_width"],
            elaborated_rhs_width=c_info["lhs_width"],
            details={"vector_operand": c_info["vector_operand"], "carry_operand": c_info["carry_operand"]},
        )

    if work_dir is not None:
        work_dir.mkdir(parents=True, exist_ok=True)
        return _run_elab(work_dir)
    with tempfile.TemporaryDirectory() as td:
        return _run_elab(Path(td))


def decide_repair_action(
    failure_class: str,
    repair_count: int,
    max_repairs: int,
) -> str:
    """Route verification failure according to the 8-class failure routing table.

    Returns one of: 'deterministic_header_fix', 'llm_patch', 'abandon'.
    """
    if repair_count >= max_repairs:
        return "abandon"
    if failure_class == FailureClass.INTERFACE_ERROR.value and repair_count == 0:
        return "deterministic_header_fix"
    if failure_class in LLM_REPAIRABLE_CLASSES:
        return "llm_patch"
    # NETLIST_REDLINE, VERIFY_TIMEOUT, PPA_REGRESSION, TOOL_ERROR -> never blindly patch via LLM
    return "abandon"


def try_deterministic_header_fix(gold_text: str, cand_text: str, top: str) -> tuple[bool, str]:
    """Attempt zero-Token restoration of Gold's exact module header."""
    restored = restore_module_header(gold_text, cand_text, top)
    if restored is None or restored == cand_text:
        return False, cand_text
    return True, restored
