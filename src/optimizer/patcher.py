"""Verilog extraction, SEARCH/REPLACE local patcher, and 8-class failure repair router."""

from __future__ import annotations

import re
from typing import Any

from src.utils.schemas import FailureClass
from src.utils.verilog_utils import restore_module_header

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
