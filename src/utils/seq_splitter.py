"""Conservative recursive-descent splitter for sequential Verilog always blocks.

Only rewrites clean non-blocking sequential blocks whose reset condition is a
single top-level if/else guarding the specified reset signal. Any block with
blocking assignments, loops, task calls, or unrecognized syntax is marked
unsplittable and left untouched.
"""
from __future__ import annotations

import re
from dataclasses import dataclass

from src.utils.verilog_utils import strip_comments

_KEYWORDS = {
    "always",
    "begin",
    "end",
    "if",
    "else",
    "case",
    "casex",
    "casez",
    "endcase",
    "default",
    "for",
}

_TOKEN_RE = re.compile(
    r"""
      (?P<ws>\s+)
    | (?P<num>\d*'[sS]?[bBoOdDhH][0-9a-fA-F_xXzZ?]+|\d+)
    | (?P<id>[A-Za-z_][A-Za-z0-9_$]*)
    | (?P<op><=|>=|==|!=|===|!==|&&|\|\||<<|>>|<<<|>>>|\+=|-=|[@();:,{}\[\]=~!&|^+\-*/%<>?])
    | (?P<other>.)
    """,
    re.VERBOSE,
)

_CONST_EXPR_RE = re.compile(
    r"""^(?:
          \d*'[sS]?[bBoOdDhH][0-9a-fA-F_]+
        | \d+
        | \{\s*(?:[A-Za-z_]\w*|\d+|\(\s*[A-Za-z_]\w*\s*[+\-]\s*\d+\s*\))\s*\{\s*(?:\d*'[sS]?[bBoOdDhH][0-9a-fA-F_]+|\d+)\s*\}\s*\}
    )$""",
    re.VERBOSE,
)


@dataclass(frozen=True)
class _Tok:
    kind: str  # kw | id | num | op | other
    val: str
    start: int
    end: int


def _tokenize(text: str) -> list[_Tok]:
    toks: list[_Tok] = []
    for m in _TOKEN_RE.finditer(text):
        if m.group("ws") is not None:
            continue
        if m.group("num") is not None:
            toks.append(_Tok("num", m.group("num"), m.start(), m.end()))
        elif m.group("id") is not None:
            v = m.group("id")
            toks.append(_Tok("kw" if v in _KEYWORDS else "id", v, m.start(), m.end()))
        elif m.group("op") is not None:
            toks.append(_Tok("op", m.group("op"), m.start(), m.end()))
        else:
            toks.append(_Tok("other", m.group("other"), m.start(), m.end()))
    return toks


def _is_const_rhs(expr: str) -> bool:
    s = expr.strip()
    while s.startswith("(") and s.endswith(")"):
        # Check outer parens actually match each other
        depth = 0
        ok = True
        for i, ch in enumerate(s):
            if ch == "(":
                depth += 1
            elif ch == ")":
                depth -= 1
                if depth == 0 and i != len(s) - 1:
                    ok = False
                    break
        if ok and depth == 0:
            s = s[1:-1].strip()
        else:
            break
    if re.search(r"[xXzZ?]", s):
        return False
    return bool(_CONST_EXPR_RE.match(s))


class _Stmt:
    pass


@dataclass
class _Block(_Stmt):
    stmts: list[_Stmt]


@dataclass
class _NBAssign(_Stmt):
    lhs_reg: str
    lhs_text: str
    rhs_text: str
    rhs_is_const: bool


@dataclass
class _IfStmt(_Stmt):
    cond: str
    then_s: _Stmt
    else_s: _Stmt | None


@dataclass
class _CaseStmt(_Stmt):
    kind: str  # case | casex | casez
    expr: str
    items: list[tuple[str, _Stmt]]


@dataclass
class _SeqBlock:
    span_start: int
    span_end: int
    orig_sens: str
    clk_sens: str
    rst_cond: str
    rst_body: _Stmt
    upd_body: _Stmt
    rst_regs: set[str]
    upd_regs: set[str]


class _ParseFail(Exception):
    pass


class _Parser:
    def __init__(self, text: str, toks: list[_Tok], start: int):
        self.text = text
        self.toks = toks
        self.pos = start

    def peek(self, off: int = 0) -> _Tok | None:
        idx = self.pos + off
        if 0 <= idx < len(self.toks):
            return self.toks[idx]
        return None

    def next(self) -> _Tok:
        t = self.peek()
        if t is None:
            raise _ParseFail("eof")
        self.pos += 1
        return t

    def expect_op(self, op: str) -> _Tok:
        t = self.next()
        if t.kind != "op" or t.val != op:
            raise _ParseFail(f"expected {op}")
        return t

    def expect_kw(self, kw: str) -> _Tok:
        t = self.next()
        if t.kind != "kw" or t.val != kw:
            raise _ParseFail(f"expected {kw}")
        return t

    def read_balanced_paren(self) -> str:
        open_t = self.expect_op("(")
        depth = 1
        while depth > 0:
            t = self.next()
            if t.kind == "op" and t.val == "(":
                depth += 1
            elif t.kind == "op" and t.val == ")":
                depth -= 1
                if depth == 0:
                    return self.text[open_t.end : t.start].strip()
        raise _ParseFail("unbalanced paren")

    def _read_optional_slice_end(self) -> int | None:
        t = self.peek()
        if t and t.kind == "op" and t.val == "[":
            self.next()
            depth = 1
            last_end = t.end
            while depth > 0:
                nt = self.next()
                if nt.kind == "op" and nt.val == "[":
                    depth += 1
                elif nt.kind == "op" and nt.val == "]":
                    depth -= 1
                    last_end = nt.end
            return last_end
        return None

    def parse_stmt(self) -> _Stmt:
        t = self.peek()
        if t is None:
            raise _ParseFail("eof in stmt")
        if t.kind == "kw" and t.val == "begin":
            self.next()
            # Reject named begin blocks with local decls conservatively
            nt = self.peek()
            if nt and nt.kind == "op" and nt.val == ":":
                raise _ParseFail("named begin")
            stmts: list[_Stmt] = []
            while True:
                cur = self.peek()
                if cur is None:
                    raise _ParseFail("unclosed begin")
                if cur.kind == "kw" and cur.val == "end":
                    self.next()
                    break
                stmts.append(self.parse_stmt())
            return _Block(stmts)
        if t.kind == "kw" and t.val == "if":
            self.next()
            cond = self.read_balanced_paren()
            then_s = self.parse_stmt()
            else_s: _Stmt | None = None
            nxt = self.peek()
            if nxt and nxt.kind == "kw" and nxt.val == "else":
                self.next()
                else_s = self.parse_stmt()
            return _IfStmt(cond, then_s, else_s)
        if t.kind == "kw" and t.val in {"case", "casex", "casez"}:
            kind = self.next().val
            expr = self.read_balanced_paren()
            items: list[tuple[str, _Stmt]] = []
            while True:
                cur = self.peek()
                if cur is None:
                    raise _ParseFail("unclosed case")
                if cur.kind == "kw" and cur.val == "endcase":
                    self.next()
                    break
                lbl_start = cur.start
                if cur.kind == "kw" and cur.val == "default":
                    self.next()
                    lbl = "default"
                    if self.peek() and self.peek().kind == "op" and self.peek().val == ":":
                        self.next()
                else:
                    # Read label up to top-level ':'
                    pdepth = bdepth = cdepth = 0
                    colon_tok: _Tok | None = None
                    while True:
                        lt = self.next()
                        if lt.kind == "op" and lt.val == "(":
                            pdepth += 1
                        elif lt.kind == "op" and lt.val == ")":
                            pdepth -= 1
                        elif lt.kind == "op" and lt.val == "[":
                            bdepth += 1
                        elif lt.kind == "op" and lt.val == "]":
                            bdepth -= 1
                        elif lt.kind == "op" and lt.val == "{":
                            cdepth += 1
                        elif lt.kind == "op" and lt.val == "}":
                            cdepth -= 1
                        elif lt.kind == "op" and lt.val == ":" and pdepth == 0 and bdepth == 0 and cdepth == 0:
                            colon_tok = lt
                            break
                        elif lt.kind == "op" and lt.val == ";":
                            raise _ParseFail("malformed case label")
                    lbl = self.text[lbl_start : colon_tok.start].strip()
                body = self.parse_stmt()
                items.append((lbl, body))
            return _CaseStmt(kind, expr, items)
        if t.kind == "id":
            id_tok = self.next()
            slc_end = self._read_optional_slice_end()
            lhs_end = slc_end if slc_end is not None else id_tok.end
            # Require non-blocking assignment `<=`
            op_tok = self.next()
            if op_tok.kind != "op" or op_tok.val != "<=":
                raise _ParseFail("not nbassign")
            rhs_start = op_tok.end
            pdepth = bdepth = cdepth = 0
            while True:
                rt = self.next()
                if rt.kind == "op" and rt.val == "(":
                    pdepth += 1
                elif rt.kind == "op" and rt.val == ")":
                    pdepth -= 1
                elif rt.kind == "op" and rt.val == "[":
                    bdepth += 1
                elif rt.kind == "op" and rt.val == "]":
                    bdepth -= 1
                elif rt.kind == "op" and rt.val == "{":
                    cdepth += 1
                elif rt.kind == "op" and rt.val == "}":
                    cdepth -= 1
                elif rt.kind == "op" and rt.val == ";" and pdepth == 0 and bdepth == 0 and cdepth == 0:
                    rhs = self.text[rhs_start : rt.start].strip()
                    lhs = self.text[id_tok.start : lhs_end].strip()
                    return _NBAssign(id_tok.val, lhs, rhs, _is_const_rhs(rhs))
        raise _ParseFail(f"unsupported stmt token {t.val}")


def _collect_regs(stmt: _Stmt | None) -> set[str]:
    if stmt is None:
        return set()
    if isinstance(stmt, _NBAssign):
        return {stmt.lhs_reg}
    if isinstance(stmt, _Block):
        out: set[str] = set()
        for s in stmt.stmts:
            out.update(_collect_regs(s))
        return out
    if isinstance(stmt, _IfStmt):
        return _collect_regs(stmt.then_s) | _collect_regs(stmt.else_s)
    if isinstance(stmt, _CaseStmt):
        out = set()
        for _, body in stmt.items:
            out.update(_collect_regs(body))
        return out
    return set()


def _collect_assigns(stmt: _Stmt | None) -> list[_NBAssign]:
    if stmt is None:
        return []
    if isinstance(stmt, _NBAssign):
        return [stmt]
    if isinstance(stmt, _Block):
        out: list[_NBAssign] = []
        for s in stmt.stmts:
            out.extend(_collect_assigns(s))
        return out
    if isinstance(stmt, _IfStmt):
        return _collect_assigns(stmt.then_s) + _collect_assigns(stmt.else_s)
    if isinstance(stmt, _CaseStmt):
        out = []
        for _, body in stmt.items:
            out.extend(_collect_assigns(body))
        return out
    return []


def _parse_clk_rst_sens(
    sens: str,
    clk: str,
    posedge: bool,
    rst: str,
    active_high: bool,
    is_async: bool,
) -> str | None:
    edge_clk = "posedge" if posedge else "negedge"
    edge_rst = "posedge" if active_high else "negedge"
    norm = re.sub(r"\s+", " ", sens.strip())
    if is_async:
        m = re.fullmatch(
            rf"(?:({edge_clk}\s+{re.escape(clk)})\s*(?:or|,)\s*{edge_rst}\s+{re.escape(rst)}"
            rf"|{edge_rst}\s+{re.escape(rst)}\s*(?:or|,)\s*({edge_clk}\s+{re.escape(clk)}))",
            norm,
        )
        if not m:
            return None
        return m.group(1) or m.group(2)
    if re.fullmatch(rf"{edge_clk}\s+{re.escape(clk)}", norm):
        return f"{edge_clk} {clk}"
    return None


def _is_reset_cond(cond: str, rst: str, active_high: bool) -> bool:
    s = cond.strip()
    while s.startswith("(") and s.endswith(")"):
        depth = 0
        ok = True
        for i, ch in enumerate(s):
            if ch == "(":
                depth += 1
            elif ch == ")":
                depth -= 1
                if depth == 0 and i != len(s) - 1:
                    ok = False
                    break
        if ok and depth == 0:
            s = s[1:-1].strip()
        else:
            break
    r = re.escape(rst)
    if active_high:
        return bool(
            re.fullmatch(rf"{r}", s)
            or re.fullmatch(rf"{r}\s*==\s*(?:1'b1|1'd1|1)", s)
            or re.fullmatch(rf"(?:1'b1|1'd1|1)\s*==\s*{r}", s)
            or re.fullmatch(rf"{r}\s*!=\s*(?:1'b0|1'd0|0)", s)
            or re.fullmatch(rf"(?:1'b0|1'd0|0)\s*!=\s*{r}", s)
        )
    return bool(
        re.fullmatch(rf"[!~]\s*{r}", s)
        or re.fullmatch(rf"{r}\s*==\s*(?:1'b0|1'd0|0)", s)
        or re.fullmatch(rf"(?:1'b0|1'd0|0)\s*==\s*{r}", s)
        or re.fullmatch(rf"{r}\s*!=\s*(?:1'b1|1'd1|1)", s)
        or re.fullmatch(rf"(?:1'b1|1'd1|1)\s*!=\s*{r}", s)
    )


def _unwrap_single_block(stmt: _Stmt) -> _Stmt:
    cur = stmt
    while isinstance(cur, _Block) and len(cur.stmts) == 1:
        cur = cur.stmts[0]
    return cur


def _scan_always_blocks(
    clean_text: str,
    clk: str,
    posedge: bool,
    rst: str,
    active_high: bool,
    is_async: bool,
) -> tuple[list[_SeqBlock], set[str]]:
    """Return (splittable_seq_blocks, regs_in_unsplittable_always_blocks)."""
    toks = _tokenize(clean_text)
    blocks: list[_SeqBlock] = []
    unsafe_regs: set[str] = set()
    i = 0
    while i < len(toks):
        t = toks[i]
        if t.kind != "kw" or t.val != "always":
            i += 1
            continue
        start_pos = t.start
        p = _Parser(clean_text, toks, i + 1)
        try:
            at_tok = p.next()
            if at_tok.kind != "op" or at_tok.val != "@":
                raise _ParseFail("no @")
            sens = p.read_balanced_paren()
            clk_sens = _parse_clk_rst_sens(sens, clk, posedge, rst, active_high, is_async)
            if clk_sens is None:
                # Non-matching always block (comb or other clk/rst): mark any assigned regs unsafe
                raw_end = _find_always_block_end_idx(toks, p.pos)
                snippet = clean_text[t.start : (toks[raw_end].end if raw_end < len(toks) else len(clean_text))]
                unsafe_regs.update(_rough_assigned_regs(snippet))
                i = max(i + 1, raw_end + 1)
                continue
            body = p.parse_stmt()
            end_pos = toks[p.pos - 1].end
            top = _unwrap_single_block(body)
            if not isinstance(top, _IfStmt) or top.else_s is None or not _is_reset_cond(top.cond, rst, active_high):
                unsafe_regs.update(_collect_regs(body))
                i = p.pos
                continue
            rst_regs = _collect_regs(top.then_s)
            upd_regs = _collect_regs(top.else_s)
            if not rst_regs and not upd_regs:
                i = p.pos
                continue
            blocks.append(
                _SeqBlock(
                    span_start=start_pos,
                    span_end=end_pos,
                    orig_sens=sens,
                    clk_sens=clk_sens,
                    rst_cond=top.cond,
                    rst_body=top.then_s,
                    upd_body=top.else_s,
                    rst_regs=rst_regs,
                    upd_regs=upd_regs,
                )
            )
            i = p.pos
        except _ParseFail:
            raw_end = _find_always_block_end_idx(toks, p.pos)
            snippet = clean_text[t.start : (toks[raw_end].end if raw_end < len(toks) else len(clean_text))]
            unsafe_regs.update(_rough_assigned_regs(snippet))
            i = max(i + 1, raw_end + 1)
    return blocks, unsafe_regs


def _find_always_block_end_idx(toks: list[_Tok], start_idx: int) -> int:
    """Best-effort scan to end of an unparseable always block (used only to taint regs)."""
    depth = 0
    seen_begin = False
    j = start_idx
    while j < len(toks):
        tk = toks[j]
        if tk.kind == "kw" and tk.val == "always" and depth == 0 and j > start_idx:
            return j - 1
        if tk.kind == "kw" and tk.val == "endmodule" and depth == 0:
            return j - 1
        if tk.kind == "kw" and tk.val in {"begin", "case", "casex", "casez"}:
            depth += 1
            seen_begin = True
        elif tk.kind == "kw" and tk.val in {"end", "endcase"}:
            depth = max(0, depth - 1)
            if seen_begin and depth == 0:
                return j
        elif tk.kind == "op" and tk.val == ";" and not seen_begin and depth == 0:
            return j
        j += 1
    return len(toks) - 1


def _rough_assigned_regs(snippet: str) -> set[str]:
    regs: set[str] = set()
    for m in re.finditer(r"(?<![A-Za-z0-9_$])([A-Za-z_][A-Za-z0-9_$]*)\s*(?:\[[^\]]*\])?\s*(?:<=|(?<![=!<>])=(?!=))", snippet):
        name = m.group(1)
        if name not in _KEYWORDS:
            regs.add(name)
    return regs


def _filter_stmt(
    stmt: _Stmt | None,
    keep_regs: set[str],
    drop_sync_clear: bool,
    sync_clear_hit: list[bool] | None = None,
) -> _Stmt | None:
    if stmt is None:
        return None
    if isinstance(stmt, _NBAssign):
        return stmt if stmt.lhs_reg in keep_regs else None
    if isinstance(stmt, _Block):
        filtered: list[_Stmt] = []
        for s in stmt.stmts:
            fs = _filter_stmt(s, keep_regs, drop_sync_clear, sync_clear_hit)
            if fs is not None:
                if isinstance(fs, _Block):
                    filtered.extend(fs.stmts)
                else:
                    filtered.append(fs)
        if not filtered:
            return None
        if len(filtered) == 1:
            return filtered[0]
        return _Block(filtered)
    if isinstance(stmt, _IfStmt):
        t2 = _filter_stmt(stmt.then_s, keep_regs, drop_sync_clear, sync_clear_hit)
        e2 = _filter_stmt(stmt.else_s, keep_regs, drop_sync_clear, sync_clear_hit)
        if t2 is not None and e2 is not None:
            t_assigns = _collect_assigns(t2)
            e_assigns = _collect_assigns(e2)
            if t_assigns and all(a.rhs_is_const for a in t_assigns) and any(not a.rhs_is_const for a in e_assigns):
                if sync_clear_hit is not None:
                    sync_clear_hit[0] = True
                if drop_sync_clear:
                    t2 = None
        if t2 is None and e2 is None:
            return None
        if t2 is None and e2 is not None:
            return _IfStmt(f"!({stmt.cond})", e2, None)
        return _IfStmt(stmt.cond, t2, e2)
    if isinstance(stmt, _CaseStmt):
        items2: list[tuple[str, _Stmt]] = []
        for lbl, body in stmt.items:
            fb = _filter_stmt(body, keep_regs, drop_sync_clear, sync_clear_hit)
            if fb is not None:
                items2.append((lbl, fb))
        if not items2:
            return None
        return _CaseStmt(stmt.kind, stmt.expr, items2)
    return None


def _emit_stmt(stmt: _Stmt, indent: str = "        ") -> list[str]:
    if isinstance(stmt, _NBAssign):
        return [f"{indent}{stmt.lhs_text} <= {stmt.rhs_text};"]
    if isinstance(stmt, _Block):
        out: list[str] = []
        for s in stmt.stmts:
            out.extend(_emit_stmt(s, indent))
        return out
    if isinstance(stmt, _IfStmt):
        lines = [f"{indent}if ({stmt.cond}) begin"]
        lines.extend(_emit_stmt(stmt.then_s, indent + "    "))
        if stmt.else_s is not None:
            if isinstance(stmt.else_s, _IfStmt):
                sub = _emit_stmt(stmt.else_s, indent)
                sub[0] = f"{indent}end else " + sub[0].lstrip()
                lines.extend(sub)
                return lines
            lines.append(f"{indent}end else begin")
            lines.extend(_emit_stmt(stmt.else_s, indent + "    "))
        lines.append(f"{indent}end")
        return lines
    if isinstance(stmt, _CaseStmt):
        lines = [f"{indent}{stmt.kind} ({stmt.expr})"]
        for lbl, body in stmt.items:
            if isinstance(body, _NBAssign):
                lines.append(f"{indent}    {lbl}: {body.lhs_text} <= {body.rhs_text};")
            else:
                lines.append(f"{indent}    {lbl}: begin")
                lines.extend(_emit_stmt(body, indent + "        "))
                lines.append(f"{indent}    end")
        lines.append(f"{indent}endcase")
        return lines
    return []


def inspect_splittable_reset_regs(
    text: str,
    clk: str,
    posedge: bool,
    rst: str,
    active_high: bool,
    is_async: bool,
    candidate_regs: set[str],
) -> tuple[list[str], bool]:
    """Return (splittable_regs, has_sync_clear) for candidate registers."""
    if not candidate_regs:
        return [], False
    clean = strip_comments(text)
    blocks, unsafe_regs = _scan_always_blocks(clean, clk, posedge, rst, active_high, is_async)
    if not blocks:
        return [], False

    # Also disallow registers driven by continuous `assign`
    cont_assigned = set(re.findall(r"\bassign\s+([A-Za-z_][A-Za-z0-9_$]*)\s*(?:\[[^\]]*\])?\s*=", clean))

    splittable: list[str] = []
    for r in sorted(candidate_regs):
        if r in unsafe_regs or r in cont_assigned:
            continue
        owning = [b for b in blocks if r in b.rst_regs or r in b.upd_regs]
        if not owning:
            continue
        # Every owning block must reset `r` and update `r` cleanly
        if all(r in b.rst_regs for b in owning):
            splittable.append(r)

    if not splittable:
        return [], False

    trim_set = set(splittable)
    sync_clear_hit = [False]
    for b in blocks:
        if b.rst_regs & trim_set:
            _filter_stmt(b.upd_body, trim_set, drop_sync_clear=False, sync_clear_hit=sync_clear_hit)
    return splittable, sync_clear_hit[0]


def rewrite_reset_trim(
    text: str,
    clk: str,
    posedge: bool,
    rst: str,
    active_high: bool,
    is_async: bool,
    trim_regs: set[str],
    drop_sync_clear: bool = False,
) -> str:
    """Split affected always blocks so trim_regs drop their reset (and optional sync clear)."""
    clean = strip_comments(text)
    blocks, unsafe_regs = _scan_always_blocks(clean, clk, posedge, rst, active_high, is_async)
    if not blocks or (trim_regs & unsafe_regs):
        raise ValueError("reset_trim: target registers not safely splittable")

    replacements: list[tuple[int, int, str]] = []
    for b in blocks:
        all_regs = b.rst_regs | b.upd_regs
        hit = all_regs & trim_regs
        if not hit:
            continue
        keep_regs = all_regs - trim_regs
        parts: list[str] = []

        if keep_regs:
            k_rst = _filter_stmt(b.rst_body, keep_regs, drop_sync_clear=False)
            k_upd = _filter_stmt(b.upd_body, keep_regs, drop_sync_clear=False)
            if k_rst is not None or k_upd is not None:
                lines = [f"always @({b.orig_sens}) begin", f"        if ({b.rst_cond}) begin"]
                if k_rst is not None:
                    lines.extend(_emit_stmt(k_rst, "            "))
                if k_upd is not None:
                    lines.append("        end else begin")
                    lines.extend(_emit_stmt(k_upd, "            "))
                lines.append("        end")
                lines.append("    end")
                parts.append("\n".join(lines))

        t_upd = _filter_stmt(b.upd_body, trim_regs, drop_sync_clear=drop_sync_clear)
        if t_upd is not None:
            lines = [f"always @({b.clk_sens}) begin"]
            lines.extend(_emit_stmt(t_upd, "        "))
            lines.append("    end")
            parts.append("\n".join(lines))

        replacements.append((b.span_start, b.span_end, "\n\n    ".join(parts)))

    if not replacements:
        raise ValueError("reset_trim: no matching always blocks rewritten")

    out = clean
    for s, e, rep in sorted(replacements, key=lambda x: x[0], reverse=True):
        out = out[:s] + rep + out[e:]
    return out
