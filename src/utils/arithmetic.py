"""Conservative arithmetic recognition on Yosys bit identities, before mapping.

Only emit a rewrite when widths, operands, controls and observable paths can be
recovered. Unknown shapes use the normal optimizer, even if operator counts match.
"""
from __future__ import annotations

import re

from src.utils.seq_splitter import inspect_splittable_reset_regs
from src.utils.verilog_utils import strip_comments

_FF_TYPES = {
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
_RST_FF_TYPES = {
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
_EN_FF_TYPES = {"$dffe", "$adffe", "$sdffe", "$sdffce", "$aldffe", "$dffsre"}


class Unsupported(ValueError):
    pass


def require(condition):
    if not condition:
        raise Unsupported


def _unsigned(cell):
    return all("1" not in str(cell["parameters"].get(k, 0)) for k in ("A_SIGNED", "B_SIGNED"))


def _names(mod):
    return {tuple(v["bits"]): name for name, v in mod["netnames"].items()
            if not v["hide_name"] and re.fullmatch(r"[a-zA-Z_]\w*", name)
            and not any(v.get(k) for k in ("signed", "upto", "offset"))}


def _restore(mod, text):
    cells = list(mod["cells"].values())
    names = _names(mod)
    in_bits = {bit: [name, i] for name, port in mod["ports"].items() if port["direction"] == "input"
               for i, bit in enumerate(port["bits"])}
    out_bits = {bit: [name, i] for name, port in mod["ports"].items() if port["direction"] == "output"
                for i, bit in enumerate(port["bits"])}
    drivers = {tuple(c["connections"]["Y"]): c for c in cells if "Y" in c["connections"]}
    stages = []
    for mux in cells:
        if mux["type"] != "$mux":
            continue
        m = mux["connections"]
        # A W+1 arithmetic expression may be truncated on assignment, after
        # the mux. Match its named W-bit destination, ignoring only that MSB.
        if tuple(m["Y"]) not in names and tuple(m["Y"][:-1]) in names:
            m = {key: bits[:-1] if key in {"Y", "A", "B"} else bits for key, bits in m.items()}
        w = len(m["Y"])
        if w < 2 or w > 128:
            continue
        cmp = drivers.get(tuple(m["S"]))
        if not cmp or cmp["type"] not in {"$lt", "$le", "$gt", "$ge"}:
            continue
        a, b = (cmp["connections"][k] for k in ("A", "B"))
        x, y = (b, a) if cmp["type"] in {"$lt", "$le"} else (a, b)
        if len(x) not in (w, w + 1) or len(y) < w or any(i != "0" for i in y[w:]):
            continue
        sub = next((c for c in cells if c["type"] == "$sub" and c["connections"]["Y"][:w] == m["B"]), None)
        if not sub or not _unsigned(cmp) or not _unsigned(sub):
            continue
        sc = sub["connections"]
        if x[:w] != m["A"] or sc["A"][:w] != x[:w] or sc["B"][:w] != y[:w]:
            continue
        if not all(tuple(bits) in names for bits in (x, y[:w], m["Y"])):
            continue
        rem = names[tuple(m["Y"])]
        select = names.get(tuple(m["S"]))
        if not all(len(re.findall(rf"\bassign\s+{name}\s*=", text)) == 1 for name in (rem, select) if name):
            continue
        # A second comparator may drive a quotient bit through a boolean identity mux.
        predicates = [c["connections"]["Y"] for c in cells if c["type"] == cmp["type"] and _unsigned(c)
                      and c["connections"]["A"] == a and c["connections"]["B"] == b]
        flags = [c["connections"]["Y"] for c in cells if c["type"] == "$mux"
                 and c["connections"]["A"] == ["0"] and c["connections"]["B"] == ["1"]
                 and c["connections"]["S"] in predicates]
        aliases = [names[tuple(bits)] for bits in flags if tuple(bits) in names
                   and len(re.findall(rf"\bassign\s+{names[tuple(bits)]}\s*=", text)) == 1]
        q_bits = [v[0] for v in predicates + flags]
        for c in cells:
            if c["type"] == "$mux" and len(c["connections"]["Y"]) > 1:
                z = c["connections"]
                q_bits.extend(ybit for abit, bbit, ybit in zip(z["A"], z["B"], z["Y"])
                              if abit == "0" and bbit in q_bits)
        stages.append(dict(x=names[tuple(x)], divisor=names[tuple(y[:w])], rem=rem, select=select,
                           aliases=aliases, quotient=next((out_bits[b] for b in q_bits if b in out_bits), None),
                           x_inputs=[in_bits.get(b) for b in x], b_inputs=[in_bits.get(b) for b in y[:w]],
                           x_width=len(x), width=w, strict=cmp["type"] in {"$lt", "$gt"},
                           signed=False, bypass="low", _x=x, _y=m["Y"]))
    require(stages)
    # Establish a single connected chain, ordered from its input stage.
    ordered = []
    while stages:
        roots = [s for s in stages if not any(p["_y"] == s["_x"][-s["width"]:] for p in stages)]
        require(len(roots) == 1)
        stage = roots[0]
        if ordered:
            require(ordered[-1]["_y"] == stage["_x"][1:])
        stages.remove(stage)
        ordered.append(stage)
    require(len({(s["divisor"], s["width"], s["strict"]) for s in ordered}) == 1)
    for stage in ordered:
        del stage["_x"], stage["_y"]
    return dict(kind="restore", stages=ordered, width=ordered[0]["width"], strict=ordered[0]["strict"])


def _presum(mod, text, profile):
    require(len(profile.clocks) == len(profile.resets) == 1 and len(profile.output_ports) == 2)
    clk, rst = profile.clocks[0], profile.resets[0]
    require(not rst.gated_by)
    ports = mod["ports"]
    valid, data = sorted(profile.output_ports, key=lambda p: p.width)
    require(valid.width == 1 < data.width)
    names = _names(mod)
    ff, mux, adds = {}, {}, {}
    raw_dff = []
    for c in mod["cells"].values():
        p, cn = c["parameters"], c["connections"]
        if c["type"] == "$adff" and rst.is_async:
            require(cn["CLK"] == ports[clk.name]["bits"] and cn["ARST"] == ports[rst.name]["bits"])
            require(int(p["CLK_POLARITY"], 2) == clk.posedge and int(p["ARST_POLARITY"], 2) == rst.active_high)
            require(set(p["ARST_VALUE"]) == {"0"})
            ff[tuple(cn["Q"])] = tuple(cn["D"])
        elif c["type"] == "$sdff" and not rst.is_async:
            require(cn["CLK"] == ports[clk.name]["bits"] and cn["SRST"] == ports[rst.name]["bits"])
            require(int(p["CLK_POLARITY"], 2) == clk.posedge and int(p["SRST_POLARITY"], 2) == rst.active_high)
            require(set(p["SRST_VALUE"]) == {"0"})
            ff[tuple(cn["Q"])] = tuple(cn["D"])
        elif c["type"] == "$dff" and not rst.is_async:
            require(cn["CLK"] == ports[clk.name]["bits"])
            require(int(p["CLK_POLARITY"], 2) == clk.posedge)
            raw_dff.append((tuple(cn["Q"]), tuple(cn["D"])))
        elif c["type"] == "$mux":
            mux[tuple(cn["Y"])] = {k: tuple(v) for k, v in cn.items()}
        elif c["type"] == "$add" and _unsigned(c):
            adds[tuple(cn["Y"])] = {k: tuple(v) for k, v in cn.items()}
        else:
            raise Unsupported
    if raw_dff:
        rst_bits = tuple(ports[rst.name]["bits"])
        for q_key, d_key in raw_dff:
            sel = mux.get(d_key)
            require(sel is not None and sel["S"] == rst_bits)
            if rst.active_high:
                require(set(sel["B"]) == {"0"})
                ff[q_key] = sel["A"]
            else:
                require(set(sel["A"]) == {"0"})
                ff[q_key] = sel["B"]

    gates = []
    v = tuple(ports[valid.name]["bits"])
    while v in ff:
        v = ff[v]
        require(v not in gates and len(gates) < 16)
        gates.insert(0, v)
    n = len(gates)
    require(n >= 2 and (data.width - 1) % n == 0)
    width = (data.width - 1) // n
    inputs = {tuple(ports[p.name]["bits"]): p.name for p in profile.input_ports}
    require(v in inputs and width >= 2)
    in_bit_pos = {
        bit: (pname, idx)
        for pname, port in ports.items()
        if port["direction"] == "input"
        for idx, bit in enumerate(port["bits"])
        if isinstance(bit, int)
    }

    def _recover_port_slice(bits):
        if not bits or any(b not in in_bit_pos for b in bits):
            return None
        pname0, idx0 = in_bit_pos[bits[0]]
        if any(in_bit_pos[b] != (pname0, idx0 + k) for k, b in enumerate(bits)):
            return None
        hi = idx0 + len(bits) - 1
        return str(len(bits)), f"{pname0}[{hi}:{idx0}]"

    views = {}
    for name, expr in re.findall(r"\bassign\s+(\w+)\s*=\s*(\w+\s*\[[^\];]+\])\s*;", text):
        if expr.split("[")[0].strip() not in inputs.values():
            continue
        decl = re.search(rf"\b(?:wire|logic)\s*\[\s*([\w]+)\s*-\s*1\s*:\s*0\s*\]\s*{name}\s*;", text)
        fixed = re.search(rf"\b(?:wire|logic)\s*\[\s*{width-1}\s*:\s*0\s*\]\s*{name}\s*;", text)
        if decl or fixed:
            views[name] = (decl.group(1) if decl else str(width), expr)
    for wexpr, name, expr in re.findall(
        r"\b(?:wire|logic)\s*\[\s*([\w]+)\s*-\s*1\s*:\s*0\s*\]\s*(\w+)\s*=\s*(\w+\s*\[[^\];]+\])\s*;",
        text,
    ):
        if expr.split("[")[0].strip() in inputs.values():
            views.setdefault(name, (wexpr, expr))
    for name, expr in re.findall(
        rf"\b(?:wire|logic)\s*\[\s*{width-1}\s*:\s*0\s*\]\s*(\w+)\s*=\s*(\w+\s*\[[^\];]+\])\s*;",
        text,
    ):
        if expr.split("[")[0].strip() in inputs.values():
            views.setdefault(name, (str(width), expr))
    result = tuple(ports[data.name]["bits"])

    def delayed(bits, count):
        for _ in range(count):
            bits = ff[bits]
        return bits

    def gated(bits, enable):
        sel = mux[ff[bits]]
        require(sel["A"] == bits and sel["S"] == enable)
        return sel["B"]

    stages = []
    for i, gate in enumerate(gates):
        # Follow the observable sum backwards through all alignment FFs.
        low = delayed(result[i * width:(i + 1) * width], n - i - 1)
        sum_bits = gated(low, gate)
        y, = [y for y in adds if len(y) == width + 1 and y[:-1] == sum_bits]
        carry, = [q for q, d in ff.items() if len(q) == 1 and d in mux and mux[d]["B"] == y[-1:]]
        require(gated(carry, gate) == y[-1:])
        add = adds[y]
        if i:
            require(add["B"] == previous and len(add["A"]) == width + 1)
            add = adds[add["A"]]
        previous = carry
        operands = []
        for key in ("A", "B"):
            require(len(add[key]) == width)
            src_bits = delayed(add[key], i)
            source = names.get(src_bits)
            if source in views:
                w, expr = views[source]
            else:
                recovered = _recover_port_slice(src_bits)
                require(recovered is not None)
                w, expr = recovered
                source = f"rtlo_in_{i}_{key.lower()}"
            operands.append(dict(name=source, width=w, expr=expr, delay=i, register=names.get(add[key], "")))
        stages.append(dict(operands=operands, enable=names[gate], carry=names[carry],
                           sum=names[low], carry_width=1, output_delay=n-i-1))
    require(previous == result[-1:])
    widths = {op["width"] for s in stages for op in s["operands"]}
    require(len(widths) == 1)
    width_expr = widths.pop()
    require(width_expr.isdigit() or any(p.name == width_expr and p.default_int == width for p in profile.params))
    return dict(kind="presum", stages=stages, width=width, width_expr=width_expr, latency=n,
                clk=clk.name, posedge=clk.posedge, rst=rst.name, active_high=rst.active_high,
                is_async=rst.is_async, enable=inputs[v], valid=valid.name, data=data.name,
                hold_invalid=True, reset="async_zero" if rst.is_async else "sync_zero",
                internal_masked=True, signed=False)


def _has_unique_cont_driver(text: str, name: str) -> bool:
    esc = re.escape(name)
    assign_hits = len(re.findall(rf"\bassign\s+{esc}\s*=", text))
    wire_hits = len(re.findall(rf"\b(?:wire|logic)\s+(?:\[[^\]]+\]\s*)?{esc}\s*=", text))
    if assign_hits + wire_hits != 1:
        return False
    # Reject if any procedural assignment also targets `name`
    if re.search(rf"(?<![A-Za-z0-9_$]){esc}\s*(?:\[[^\]]*\])?\s*(?:<=|(?<![=!<>])=(?!=))", re.sub(
        rf"\b(?:assign|(?:wire|logic)\s+(?:\[[^\]]+\]\s*)?)\s*{esc}\s*=", "", text
    )):
        return False
    return True


def _cmp_sub_pair(mod, text, profile):
    require(not profile.params)
    cells = list(mod["cells"].values())
    names = _names(mod)
    op_map = {"$ge": "ge", "$gt": "gt", "$le": "le", "$lt": "lt"}
    pairs = []
    seen = set()
    for cmp_c in cells:
        ctype = cmp_c["type"]
        if ctype not in op_map or not _unsigned(cmp_c):
            continue
        a_bits = cmp_c["connections"].get("A", [])
        b_bits = cmp_c["connections"].get("B", [])
        y_bits = cmp_c["connections"].get("Y", [])
        if len(a_bits) != len(b_bits) or len(a_bits) < 6 or len(y_bits) != 1:
            continue
        w = len(a_bits)
        a_key, b_key, y_key = tuple(a_bits), tuple(b_bits), tuple(y_bits)
        if a_key not in names or b_key not in names or y_key not in names:
            continue
        a_name, b_name, cmp_name = names[a_key], names[b_key], names[y_key]
        if (a_name, b_name) in seen:
            continue
        # Match unsigned subtractor on (A, B)
        sub_c = next(
            (
                c for c in cells
                if c["type"] == "$sub" and _unsigned(c)
                and c["connections"]["A"][:w] == a_bits
                and c["connections"]["B"][:w] == b_bits
                and len(c["connections"]["A"]) in (w, w + 1)
                and len(c["connections"]["B"]) in (w, w + 1)
                and len(c["connections"]["Y"]) in (w, w + 1)
                and all(bit == "0" for bit in c["connections"]["A"][w:])
                and all(bit == "0" for bit in c["connections"]["B"][w:])
                and tuple(c["connections"]["Y"][:w]) in names
            ),
            None,
        )
        if sub_c is None:
            continue
        sub_name = names[tuple(sub_c["connections"]["Y"][:w])]
        # Optional reverse subtractor on (B, A)
        rev_c = next(
            (
                c for c in cells
                if c["type"] == "$sub" and _unsigned(c)
                and c["connections"]["A"][:w] == b_bits
                and c["connections"]["B"][:w] == a_bits
                and len(c["connections"]["A"]) in (w, w + 1)
                and len(c["connections"]["B"]) in (w, w + 1)
                and len(c["connections"]["Y"]) in (w, w + 1)
                and all(bit == "0" for bit in c["connections"]["A"][w:])
                and all(bit == "0" for bit in c["connections"]["B"][w:])
                and tuple(c["connections"]["Y"][:w]) in names
            ),
            None,
        )
        rev_name = names[tuple(rev_c["connections"]["Y"][:w])] if rev_c is not None else None
        if rev_name == sub_name or rev_name == cmp_name or cmp_name == sub_name:
            continue
        targets = [cmp_name, sub_name] + ([rev_name] if rev_name else [])
        if not all(_has_unique_cont_driver(text, tn) for tn in targets):
            continue
        seen.add((a_name, b_name))
        pairs.append(
            dict(
                a=a_name,
                b=b_name,
                width=w,
                cmp_op=op_map[ctype],
                cmp_name=cmp_name,
                sub_name=sub_name,
                rev_name=rev_name,
            )
        )
    require(pairs)
    return dict(kind="cmp_sub_pair", pairs=pairs, width=max(p["width"] for p in pairs))


def _reset_trim(mod, text, profile):
    require(profile.is_sequential and len(profile.clocks) == 1 and len(profile.resets) == 1)
    clk, rst = profile.clocks[0], profile.resets[0]
    require(not rst.gated_by)
    ports = mod["ports"]
    cells = mod["cells"]
    clk_bits = list(ports[clk.name]["bits"])
    rst_bits = list(ports[rst.name]["bits"])
    rst_bit_set = {b for b in rst_bits if isinstance(b, int)}
    out_port_names = {p.name for p in profile.output_ports}

    # Exact vector name map (matching full Q bus)
    vec_names = {}
    for wn, wi in mod["netnames"].items():
        if wi.get("hide_name", 0) or not re.fullmatch(r"[a-zA-Z_]\w*", wn):
            continue
        if any(wi.get(k) for k in ("signed", "upto", "offset")):
            continue
        vec_names.setdefault(tuple(wi["bits"]), wn)

    comb_rev = {}
    driver_cell = {}
    for cell in cells.values():
        pdirs = cell.get("port_directions", {})
        for pn, bs in cell["connections"].items():
            if pdirs.get(pn) == "output":
                for b in bs:
                    if isinstance(b, int):
                        driver_cell[b] = cell

    ff_by_qbit = {}
    ff_regs = {}
    for cell in cells.values():
        ct = cell["type"]
        conns = cell["connections"]
        pdirs = cell.get("port_directions", {})
        if ct in _FF_TYPES:
            p = cell.get("parameters", {})
            require(conns.get("CLK") == clk_bits)
            require(int(p.get("CLK_POLARITY", "1"), 2) == int(clk.posedge))
            q_list = conns.get("Q", [])
            q_bits = [b for b in q_list if isinstance(b, int)]
            d_bits = [b for b in conns.get("D", []) if isinstance(b, int)]
            rname = vec_names.get(tuple(q_list))
            if not rname or not q_bits:
                continue
            is_rst = False
            if ct in _RST_FF_TYPES:
                if ct in {"$adff", "$adffe"} and rst.is_async:
                    is_rst = (
                        conns.get("ARST") == rst_bits
                        and int(p.get("ARST_POLARITY", "1"), 2) == int(rst.active_high)
                    )
                elif ct in {"$sdff", "$sdffe", "$sdffce"} and not rst.is_async:
                    is_rst = (
                        conns.get("SRST") == rst_bits
                        and int(p.get("SRST_POLARITY", "1"), 2) == int(rst.active_high)
                    )
            info = ff_regs.setdefault(rname, {"q": set(), "d": set(), "is_rst": False, "cells": []})
            info["q"].update(q_bits)
            info["d"].update(d_bits)
            info["is_rst"] = info["is_rst"] or is_rst
            info["cells"].append(cell)
            for b in q_bits:
                ff_by_qbit[b] = rname
        else:
            outs = [b for pn, bs in conns.items() if pdirs.get(pn) == "output" for b in bs if isinstance(b, int)]
            ins = [b for pn, bs in conns.items() if pdirs.get(pn) == "input" for b in bs if isinstance(b, int)]
            for ob in outs:
                comb_rev.setdefault(ob, set()).update(ins)

    # Detect sync reset via $mux on D pin for $dff/$dffe
    if not rst.is_async:
        for rname, info in ff_regs.items():
            if info["is_rst"]:
                continue
            for db in info["d"]:
                drv = driver_cell.get(db)
                if drv and drv["type"] == "$mux":
                    s_set = {b for b in drv["connections"].get("S", []) if isinstance(b, int)}
                    if s_set == rst_bit_set:
                        a_c = all(isinstance(x, str) and x in {"0", "1"} for x in drv["connections"].get("A", []))
                        b_c = all(isinstance(x, str) and x in {"0", "1"} for x in drv["connections"].get("B", []))
                        if a_c or b_c:
                            info["is_rst"] = True
                            break

    # 1. Direct combinational fanin cone to any output port
    direct_out = set()
    stack = [b for p in profile.output_ports for b in ports[p.name]["bits"] if isinstance(b, int)]
    while stack:
        cur = stack.pop()
        if cur in direct_out:
            continue
        direct_out.add(cur)
        for prev in comb_rev.get(cur, ()):
            if prev not in direct_out:
                stack.append(prev)
    direct_out_regs = {ff_by_qbit[b] for b in direct_out if b in ff_by_qbit} | out_port_names

    # 2. Non-trivial self-feedback (ignoring pure self-hold arms of $mux and $pmux)
    self_fb_regs = set()
    for rname, info in ff_regs.items():
        qset = info["q"]
        vis = set()
        stk = list(info["d"])
        while stk:
            cur = stk.pop()
            if cur in vis:
                continue
            vis.add(cur)
            drv = driver_cell.get(cur)
            if not drv or drv["type"] in _FF_TYPES:
                continue
            ct = drv["type"]
            conns = drv["connections"]
            if ct == "$mux":
                a_set = {b for b in conns.get("A", []) if isinstance(b, int)}
                b_set = {b for b in conns.get("B", []) if isinstance(b, int)}
                s_set = {b for b in conns.get("S", []) if isinstance(b, int)}
                if a_set and a_set <= qset and not (b_set <= qset):
                    next_ins = b_set | s_set
                elif b_set and b_set <= qset and not (a_set <= qset):
                    next_ins = a_set | s_set
                else:
                    next_ins = a_set | b_set | s_set
                for nb in next_ins:
                    if nb in qset:
                        self_fb_regs.add(rname)
                    elif nb not in vis:
                        stk.append(nb)
            elif ct == "$pmux":
                a_raw = conns.get("A", [])
                b_raw = conns.get("B", [])
                s_set = {b for b in conns.get("S", []) if isinstance(b, int)}
                mw = len(a_raw)
                next_ins = set(s_set)
                a_set = {b for b in a_raw if isinstance(b, int)}
                if a_set and not (a_set <= qset):
                    next_ins.update(a_set)
                if mw > 0:
                    for idx in range(0, len(b_raw), mw):
                        slc = {b for b in b_raw[idx : idx + mw] if isinstance(b, int)}
                        if slc and not (slc <= qset):
                            next_ins.update(slc)
                for nb in next_ins:
                    if nb in qset:
                        self_fb_regs.add(rname)
                    elif nb not in vis:
                        stk.append(nb)
            else:
                pdirs = drv.get("port_directions", {})
                for pn, bs in conns.items():
                    if pdirs.get(pn) == "input":
                        for nb in bs:
                            if not isinstance(nb, int):
                                continue
                            if nb in qset:
                                self_fb_regs.add(rname)
                            elif nb not in vis:
                                stk.append(nb)

    # 3. Control registers feeding EN pins or the hold-reaching mux spine of any FF
    def _reaches_q_via_mux(bits, qset, memo):
        key = tuple(sorted({b for b in bits if isinstance(b, int)}))
        if not key:
            return False
        if key in memo:
            return memo[key]
        if any(b in qset for b in key):
            memo[key] = True
            return True
        memo[key] = False  # cycle guard
        for b in key:
            drv = driver_cell.get(b)
            if not drv or drv["type"] != "$mux":
                continue
            conns = drv["connections"]
            sub_ins = list(conns.get("A", [])) + list(conns.get("B", []))
            if _reaches_q_via_mux(sub_ins, qset, memo):
                memo[key] = True
                return True
        return False

    ctrl_seeds = set()
    for rname, info in ff_regs.items():
        qset = info["q"]
        for c in info["cells"]:
            if c["type"] in _EN_FF_TYPES:
                ctrl_seeds.update(b for b in c["connections"].get("EN", []) if isinstance(b, int))
        memo = {}
        vis = set()
        stk = list(info["d"])
        while stk:
            cur = stk.pop()
            if cur in vis:
                continue
            vis.add(cur)
            drv = driver_cell.get(cur)
            if not drv or drv["type"] not in {"$mux", "$pmux"}:
                continue
            conns = drv["connections"]
            a_raw = conns.get("A", [])
            b_raw = conns.get("B", [])
            s_set = {b for b in conns.get("S", []) if isinstance(b, int)}
            if drv["type"] == "$mux":
                a_hit = _reaches_q_via_mux(a_raw, qset, memo)
                b_hit = _reaches_q_via_mux(b_raw, qset, memo)
                if a_hit or b_hit:
                    ctrl_seeds.update(s_set)
                    if a_hit:
                        stk.extend(b for b in a_raw if isinstance(b, int))
                    if b_hit:
                        stk.extend(b for b in b_raw if isinstance(b, int))
            else:
                mw = len(a_raw)
                any_hit = _reaches_q_via_mux(a_raw, qset, memo)
                if mw > 0:
                    for idx in range(0, len(b_raw), mw):
                        slc = b_raw[idx : idx + mw]
                        if _reaches_q_via_mux(slc, qset, memo):
                            any_hit = True
                            stk.extend(b for b in slc if isinstance(b, int))
                if any_hit:
                    ctrl_seeds.update(s_set)
                    stk.extend(b for b in a_raw if isinstance(b, int))

    ctrl_regs = set()
    vis_b = set()
    stk = list(ctrl_seeds)
    while stk:
        cur = stk.pop()
        if cur in vis_b:
            continue
        vis_b.add(cur)
        if cur in ff_by_qbit:
            rn = ff_by_qbit[cur]
            if rn not in ctrl_regs:
                ctrl_regs.add(rn)
                stk.extend(ff_regs[rn]["d"])
        else:
            for prev in comb_rev.get(cur, ()):
                if prev not in vis_b:
                    stk.append(prev)

    # 4. Reject candidates that feed an observable register/output (direct_out or self_fb)
    # without ANY reset-cleared control register gating that destination (e.g. probe72_08.previous).
    comb_fwd: dict[int, set[int]] = {}
    for ob, ins in comb_rev.items():
        for ib in ins:
            comb_fwd.setdefault(ib, set()).add(ob)

    def _dst_has_reset_ctrl_gate(dst_name: str) -> bool:
        info = ff_regs.get(dst_name)
        if not info:
            return False
        seeds: set[int] = set()
        for c in info["cells"]:
            if c["type"] in _EN_FF_TYPES:
                seeds.update(b for b in c["connections"].get("EN", []) if isinstance(b, int))
        vis_s: set[int] = set()
        stk_s = list(info["d"])
        while stk_s:
            cur = stk_s.pop()
            if cur in vis_s:
                continue
            vis_s.add(cur)
            drv = driver_cell.get(cur)
            if not drv or drv["type"] not in {"$mux", "$pmux"}:
                continue
            conns = drv["connections"]
            seeds.update(b for b in conns.get("S", []) if isinstance(b, int))
            stk_s.extend(b for b in conns.get("A", []) if isinstance(b, int))
            stk_s.extend(b for b in conns.get("B", []) if isinstance(b, int))
        vis_b2: set[int] = set()
        stk_b = list(seeds)
        while stk_b:
            cur = stk_b.pop()
            if cur in vis_b2:
                continue
            vis_b2.add(cur)
            if cur in ff_by_qbit:
                rn = ff_by_qbit[cur]
                if rn in ctrl_regs and ff_regs[rn]["is_rst"]:
                    return True
            else:
                for prev in comb_rev.get(cur, ()):
                    if prev not in vis_b2:
                        stk_b.append(prev)
        return False

    out_port_bits = {b for p in profile.output_ports for b in ports[p.name]["bits"] if isinstance(b, int)}
    dst_gate_cache: dict[str, bool] = {}
    ungated_expose: set[str] = set()
    for rname, info in ff_regs.items():
        if not info["is_rst"] or rname in direct_out_regs or rname in self_fb_regs or rname in ctrl_regs:
            continue
        vis_f: set[int] = set()
        stk_f = list(info["q"])
        while stk_f:
            cur = stk_f.pop()
            for nb in comb_fwd.get(cur, ()):
                if nb in out_port_bits:
                    ungated_expose.add(rname)
                    stk_f.clear()
                    break
                if nb in vis_f:
                    continue
                vis_f.add(nb)
                stk_f.append(nb)
        if rname in ungated_expose:
            continue
        for dst_name, dst_info in ff_regs.items():
            if dst_name == rname or (dst_name not in direct_out_regs and dst_name not in self_fb_regs):
                continue
            if any(db in vis_f for db in dst_info["d"]):
                if dst_name not in dst_gate_cache:
                    dst_gate_cache[dst_name] = _dst_has_reset_ctrl_gate(dst_name)
                if not dst_gate_cache[dst_name]:
                    ungated_expose.add(rname)
                    break

    raw_cands = {
        r for r, info in ff_regs.items()
        if (
            info["is_rst"]
            and r not in direct_out_regs
            and r not in self_fb_regs
            and r not in ctrl_regs
            and r not in ungated_expose
        )
    }
    trim_regs, has_sync_clear = inspect_splittable_reset_regs(
        text, clk.name, clk.posedge, rst.name, rst.active_high, rst.is_async, raw_cands
    )
    total_bits = sum(len(ff_regs[r]["q"]) for r in trim_regs)
    require(total_bits >= 8)
    return dict(
        kind="reset_trim",
        clk=clk.name,
        posedge=clk.posedge,
        rst=rst.name,
        active_high=rst.active_high,
        is_async=rst.is_async,
        trim_regs=sorted(trim_regs),
        total_bits=total_bits,
        has_sync_clear=has_sync_clear,
    )


def _strip_outer_parens(expr: str) -> str:
    s = expr.strip()
    while s.startswith("(") and s.endswith(")"):
        depth = 0
        wraps = True
        for idx, ch in enumerate(s):
            if ch == "(":
                depth += 1
            elif ch == ")":
                depth -= 1
                if depth == 0 and idx < len(s) - 1:
                    wraps = False
                    break
        if wraps and depth == 0:
            s = s[1:-1].strip()
        else:
            break
    return s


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


def _width_expr_from_hi(hi_raw: str) -> str:
    hi = hi_raw.strip()
    if any(ch in hi for ch in ";,:"):
        raise Unsupported
    if not _balanced_parens(hi):
        raise Unsupported
    m = re.fullmatch(r"([A-Za-z_]\w*)\s*-\s*1", hi)
    if m:
        return m.group(1)
    m = re.fullmatch(r"([A-Za-z_]\w*)\s*-\s*2", hi)
    if m:
        return f"{m.group(1)} - 1"
    if re.fullmatch(r"\d+", hi):
        val = int(hi)
        require(val > 0)
        return str(val + 1)
    return f"({hi}) + 1"


def _extract_decl_width_expr(text: str, sig_name: str) -> str:
    esc = re.escape(sig_name)
    for m in re.finditer(
        r"\b(?:input|output|wire|reg|logic)\s+(?:(?:wire|reg|logic)\s+)?\[([^\[\]]+?)\s*:\s*0\]\s*([^;\n)]+)",
        text,
    ):
        hi_raw, decl_list = m.group(1), m.group(2)
        for item in decl_list.split(","):
            if re.fullmatch(rf"\s*{esc}\s*", item):
                return _width_expr_from_hi(hi_raw)
    raise Unsupported


def _strip_msb_zero_ext(bits: list) -> list:
    out = list(bits)
    while len(out) > 1 and out[-1] == "0":
        out.pop()
    return out


def _param_int(cell: dict, key: str) -> int:
    raw = cell.get("parameters", {}).get(key, 0)
    if isinstance(raw, int):
        return raw
    s = str(raw).strip()
    if re.fullmatch(r"[01]+", s):
        return int(s, 2)
    return int(s)


def _match_paren_block(text: str, open_idx: int) -> int:
    depth = 0
    for i in range(open_idx, len(text)):
        ch = text[i]
        if ch == "(":
            depth += 1
        elif ch == ")":
            depth -= 1
            if depth == 0:
                return i
    raise Unsupported


def _match_begin_end(text: str, begin_idx: int) -> int:
    depth = 0
    for m in re.finditer(r"\b(?:begin|end)\b", text[begin_idx:]):
        tok = m.group(0)
        if tok == "begin":
            depth += 1
        else:
            depth -= 1
            if depth == 0:
                return begin_idx + m.end()
    raise Unsupported


_COMB_KW = {
    "begin", "end", "if", "else", "case", "casex", "casez", "endcase", "default",
    "for", "while", "repeat", "forever",
}

_COMB_TOK_RE = re.compile(
    r"""
      (?P<ws>\s+)
    | (?P<num>\d*'[sS]?[bBoOdDhH][0-9a-fA-F_xXzZ?]+|\d+)
    | (?P<id>[A-Za-z_][A-Za-z0-9_$]*)
    | (?P<op><=|>=|==|!=|===|!==|&&|\|\||<<|>>|<<<|>>>|\+=|-=|[();:,{}\[\]=~!&|^+\-*/%<>?])
    | (?P<other>.)
    """,
    re.VERBOSE,
)


def _extract_comb_always_blocks(text: str) -> list[tuple[int, int, str, int, int]]:
    """Return list of (stmt_start, stmt_end, sens_text, body_start, body_end) for combinational always blocks."""
    out: list[tuple[int, int, str, int, int]] = []
    for hm in re.finditer(r"\balways(?:_comb|\s*@)", text):
        matched = hm.group(0)
        if matched == "always_comb":
            sens = "*"
            after = hm.end()
        else:
            pos = hm.end()
            while pos < len(text) and text[pos].isspace():
                pos += 1
            if pos < len(text) and text[pos] == "(":
                close = _match_paren_block(text, pos)
                sens = text[pos + 1 : close].strip()
                after = close + 1
            else:
                m_tok = re.match(r"(\*|[A-Za-z_]\w*)", text[pos:])
                if m_tok is None:
                    continue
                sens = m_tok.group(1)
                after = pos + m_tok.end()
        if re.search(r"\b(?:posedge|negedge)\b", sens):
            continue
        while after < len(text) and text[after].isspace():
            after += 1
        if text[after:].startswith("begin"):
            b_start = after + len("begin")
            b_end_full = _match_begin_end(text, after)
            out.append((hm.start(), b_end_full, sens, b_start, b_end_full - len("end")))
    return out


def _comb_tokenize(text: str, offset: int = 0) -> list[tuple[str, str, int, int]]:
    toks: list[tuple[str, str, int, int]] = []
    for m in _COMB_TOK_RE.finditer(text):
        if m.group("ws") is not None:
            continue
        s, e = offset + m.start(), offset + m.end()
        if m.group("num") is not None:
            toks.append(("num", m.group("num"), s, e))
        elif m.group("id") is not None:
            v = m.group("id")
            toks.append(("kw" if v in _COMB_KW else "id", v, s, e))
        elif m.group("op") is not None:
            toks.append(("op", m.group("op"), s, e))
        else:
            toks.append(("other", m.group("other"), s, e))
    return toks


def parse_comb_always_ast(text: str, body_start: int, body_end: int) -> list[dict] | None:
    """Conservative recursive-descent parser for a combinational always block body."""
    toks = _comb_tokenize(text[body_start:body_end], offset=body_start)
    n = len(toks)
    i = 0

    def _match_delim(open_ch: str, close_ch: str) -> tuple[str, int] | None:
        nonlocal i
        if i >= n or toks[i][1] != open_ch:
            return None
        depth = 1
        lo = toks[i][3]
        j = i + 1
        while j < n and depth > 0:
            if toks[j][1] == open_ch:
                depth += 1
            elif toks[j][1] == close_ch:
                depth -= 1
                if depth == 0:
                    expr = text[lo : toks[j][2]].strip()
                    i = j + 1
                    return expr, toks[j][3]
            j += 1
        return None

    def _parse_stmt() -> dict | None:
        nonlocal i
        if i >= n:
            return None
        kind, val, s_pos, _ = toks[i]
        if kind == "kw" and val == "begin":
            i += 1
            stmts: list[dict] = []
            while i < n and not (toks[i][0] == "kw" and toks[i][1] == "end"):
                st = _parse_stmt()
                if st is None:
                    return None
                stmts.append(st)
            if i >= n:
                return None
            i += 1
            return {"kind": "block", "stmts": stmts}
        if kind == "kw" and val == "if":
            i += 1
            dm = _match_delim("(", ")")
            if dm is None:
                return None
            cond_expr = dm[0]
            then_s = _parse_stmt()
            if then_s is None:
                return None
            else_s = None
            if i < n and toks[i][0] == "kw" and toks[i][1] == "else":
                i += 1
                else_s = _parse_stmt()
                if else_s is None:
                    return None
            return {"kind": "if", "cond": cond_expr, "then": then_s, "else": else_s}
        if kind == "kw" and val == "case":
            i += 1
            dm = _match_delim("(", ")")
            if dm is None:
                return None
            case_expr = dm[0]
            items: list[dict] = []
            while i < n and not (toks[i][0] == "kw" and toks[i][1] == "endcase"):
                is_default = toks[i][0] == "kw" and toks[i][1] == "default"
                lbl_start = toks[i][2]
                while i < n and toks[i][1] != ":":
                    if toks[i][1] == ";":
                        return None
                    i += 1
                if i >= n:
                    return None
                lbl_text = text[lbl_start : toks[i][2]].strip()
                i += 1  # consume ':'
                body_s = _parse_stmt()
                if body_s is None:
                    return None
                items.append({"default": is_default, "label": lbl_text, "stmt": body_s})
            if i >= n:
                return None
            i += 1
            return {"kind": "case", "expr": case_expr, "items": items}
        if kind == "kw":
            return None  # reject casex/casez/for/while/repeat/forever
        # Simple blocking assignment: lhs = rhs;
        eq_idx = None
        paren = brack = brace = 0
        j = i
        while j < n:
            tv = toks[j][1]
            if tv == "(":
                paren += 1
            elif tv == ")":
                paren -= 1
            elif tv == "[":
                brack += 1
            elif tv == "]":
                brack -= 1
            elif tv == "{":
                brace += 1
            elif tv == "}":
                brace -= 1
            elif tv == ";" and paren == brack == brace == 0:
                break
            elif tv == "<=" and paren == brack == brace == 0:
                return None
            elif tv == "=" and paren == brack == brace == 0 and eq_idx is None:
                eq_idx = j
            j += 1
        if j >= n or eq_idx is None:
            return None
        lhs = text[toks[i][2] : toks[eq_idx][2]].strip()
        rhs = text[toks[eq_idx][3] : toks[j][2]].strip()
        end_pos = toks[j][3]
        i = j + 1
        return {"kind": "assign", "lhs": lhs, "rhs": rhs, "start": s_pos, "end": end_pos}

    stmts: list[dict] = []
    while i < n:
        st = _parse_stmt()
        if st is None:
            return None
        stmts.append(st)
    return stmts


def split_top_addsub(expr: str) -> tuple[str, str, str] | None:
    """Split a top-level binary unsigned `A + B` or `A - B` at delimiter depth 0."""
    s = _strip_outer_parens(expr)
    if not s:
        return None
    paren = brack = brace = 0
    ops: list[tuple[int, str]] = []
    for idx, ch in enumerate(s):
        if ch == "(":
            paren += 1
        elif ch == ")":
            paren -= 1
        elif ch == "[":
            brack += 1
        elif ch == "]":
            brack -= 1
        elif ch == "{":
            brace += 1
        elif ch == "}":
            brace -= 1
        elif paren == brack == brace == 0 and ch in "+-":
            ops.append((idx, ch))
    if len(ops) != 1:
        return None
    pos, op = ops[0]
    lhs = s[:pos].strip()
    rhs = s[pos + 1 :].strip()
    if not lhs or not rhs:
        return None
    # Reject any lower-precedence operators outside parens (e.g. ternary, compare, bitwise)
    if any(ch in s for ch in ("?", "<", ">", "=")):
        return None
    return op, lhs, rhs


def simplify_and_or_add(op: str, a: str, b: str) -> tuple[str, str]:
    """Provably 2-state & 4-state identical rewrite: (X & Y) + (X | Y) -> X + Y."""
    if op != "+":
        return a, b

    def _unwrap_ext(e: str) -> tuple[str, str]:
        s = _strip_outer_parens(e)
        m = re.fullmatch(r"\{\s*(1'b0)\s*,\s*(.+)\s*\}", s)
        if m and _balanced_parens(m.group(2)):
            return m.group(1), _strip_outer_parens(m.group(2))
        return "", s

    def _split_bin(e: str, sym: str) -> tuple[str, str] | None:
        s = _strip_outer_parens(e)
        p = br = bc = 0
        hits: list[int] = []
        idx = 0
        while idx < len(s):
            ch = s[idx]
            if ch == "(":
                p += 1
            elif ch == ")":
                p -= 1
            elif ch == "[":
                br += 1
            elif ch == "]":
                br -= 1
            elif ch == "{":
                bc += 1
            elif ch == "}":
                bc -= 1
            elif p == br == bc == 0 and ch == sym:
                if idx + 1 < len(s) and s[idx + 1] == sym:
                    idx += 2
                    continue
                if idx > 0 and s[idx - 1] == sym:
                    idx += 1
                    continue
                hits.append(idx)
            idx += 1
        if len(hits) != 1:
            return None
        return _strip_outer_parens(s[: hits[0]]), _strip_outer_parens(s[hits[0] + 1 :])

    ea, ia = _unwrap_ext(a)
    eb, ib = _unwrap_ext(b)
    if ea != eb:
        return a, b
    and_p = _split_bin(ia, "&")
    or_p = _split_bin(ib, "|")
    if and_p is None or or_p is None:
        and_p = _split_bin(ib, "&")
        or_p = _split_bin(ia, "|")
    if and_p is None or or_p is None:
        return a, b
    if {_norm_expr_ws(and_p[0]), _norm_expr_ws(and_p[1])} == {
        _norm_expr_ws(or_p[0]),
        _norm_expr_ws(or_p[1]),
    }:
        x, y = and_p
        if ea:
            return f"{{{ea}, {x}}}", f"{{{ea}, {y}}}"
        return x, y
    return a, b


def _mux_addsub(mod, text, profile):
    """Detect a combinational always block computing one unsigned reg via >=2 mutually exclusive add/sub branches."""
    require(not profile.has_4state_literals)
    wide_ops = [
        c for c in mod.get("cells", {}).values()
        if c.get("type") in {"$add", "$sub"} and _unsigned(c) and _param_int(c, "Y_WIDTH") >= 6
    ]
    require(len(wide_ops) >= 2)
    ports = {p.name for p in profile.ports}
    blocks = _extract_comb_always_blocks(text)
    require(blocks)

    for b_idx, (_, _, _, body_start, body_end) in enumerate(blocks):
        stmts = parse_comb_always_ast(text, body_start, body_end)
        if not stmts:
            continue
        # Collect all LHS names and matched add/sub statements per simple identifier LHS
        lhs_all: dict[str, int] = {}
        lhs_partial: set[str] = set()
        for node in _iter_comb_assigns(stmts):
            m_id = re.fullmatch(r"[A-Za-z_]\w*", node["lhs"])
            if m_id:
                lhs_all[node["lhs"]] = lhs_all.get(node["lhs"], 0) + 1
            else:
                m_base = re.match(r"([A-Za-z_]\w*)", node["lhs"])
                if m_base:
                    lhs_partial.add(m_base.group(1))

        # Check mutually exclusive branches per target candidate
        for target in sorted(lhs_all):
            if target in ports or target in lhs_partial:
                continue
            dm = re.search(
                rf"\breg\s*(signed\s+)?\[([^\[\]]+)\]\s*{re.escape(target)}\s*;",
                text,
            )
            if not dm or dm.group(1):
                continue
            decl_range = re.sub(r"\s+", "", dm.group(2))
            if ":" not in decl_range:
                continue
            # Ensure target is never written twice in the same branch and only collect ops from
            # top-level conditional branches (if/else/case), ignoring unconditional default init.
            matched_ops: list[dict] = []
            has_conflict = False

            def _scan(stmt_list: list[dict], in_branch: bool) -> bool:
                """Return True if any statement in stmt_list assigns `target`."""
                nonlocal has_conflict
                assigned_here = False
                for s in stmt_list:
                    if s["kind"] == "block":
                        if _scan(s["stmts"], in_branch):
                            if assigned_here:
                                has_conflict = True
                                return True
                            assigned_here = True
                    elif s["kind"] == "if":
                        if assigned_here:
                            has_conflict = True
                            return True
                        t_w = _scan([s["then"]], True)
                        e_w = _scan([s["else"]], True) if s["else"] is not None else False
                        if t_w or e_w:
                            assigned_here = True
                    elif s["kind"] == "case":
                        if assigned_here:
                            has_conflict = True
                            return True
                        any_w = False
                        for it in s["items"]:
                            if _scan([it["stmt"]], True):
                                any_w = True
                        if any_w:
                            assigned_here = True
                    elif s["kind"] == "assign" and s["lhs"] == target and in_branch:
                        if assigned_here:
                            has_conflict = True
                            return True
                        assigned_here = True
                        sp = split_top_addsub(s["rhs"])
                        if sp is not None:
                            op, lhs_e, rhs_e = sp
                            read_ids = set(re.findall(r"\b[A-Za-z_]\w*\b", f"{lhs_e} {rhs_e}"))
                            if target in read_ids or (read_ids & set(lhs_all)):
                                continue
                            matched_ops.append({"op": op, "a": lhs_e, "b": rhs_e, "start": s["start"], "end": s["end"]})
                return assigned_here

            _scan(stmts, False)
            if has_conflict or len(matched_ops) < 2:
                continue
            # Reject if condition expressions read variables assigned inside this block
            cond_ids: set[str] = set()
            for c_expr in _iter_comb_conds(stmts):
                cond_ids.update(re.findall(r"\b[A-Za-z_]\w*\b", c_expr))
            if cond_ids & set(lhs_all):
                continue
            return dict(
                kind="mux_addsub",
                target=target,
                decl_range=decl_range,
                block_index=b_idx,
                has_sub=any(m["op"] == "-" for m in matched_ops),
                op_count=len(matched_ops),
            )
    raise Unsupported


def _iter_comb_assigns(stmts: list[dict]):
    for s in stmts:
        if s["kind"] == "assign":
            yield s
        elif s["kind"] == "block":
            yield from _iter_comb_assigns(s["stmts"])
        elif s["kind"] == "if":
            yield from _iter_comb_assigns([s["then"]])
            if s["else"] is not None:
                yield from _iter_comb_assigns([s["else"]])
        elif s["kind"] == "case":
            for it in s["items"]:
                yield from _iter_comb_assigns([it["stmt"]])


def _iter_comb_conds(stmts: list[dict]):
    for s in stmts:
        if s["kind"] == "block":
            yield from _iter_comb_conds(s["stmts"])
        elif s["kind"] == "if":
            yield s["cond"]
            yield from _iter_comb_conds([s["then"]])
            if s["else"] is not None:
                yield from _iter_comb_conds([s["else"]])
        elif s["kind"] == "case":
            yield s["expr"]
            for it in s["items"]:
                yield from _iter_comb_conds([it["stmt"]])


def _extract_single_comb_always(text: str) -> tuple[int, int, str, int, int]:
    """Return (stmt_start, stmt_end, sens_text, body_start, body_end) for unique combinational always."""
    headers = list(re.finditer(r"\balways\s*@", text))
    require(len(headers) == 1)
    hm = headers[0]
    pos = hm.end()
    while pos < len(text) and text[pos].isspace():
        pos += 1
    if pos < len(text) and text[pos] == "(":
        close = _match_paren_block(text, pos)
        sens = text[pos + 1 : close].strip()
        after = close + 1
    else:
        m_tok = re.match(r"(\*|[A-Za-z_]\w*)", text[pos:])
        require(m_tok is not None)
        sens = m_tok.group(1)
        after = pos + m_tok.end()
    require(not re.search(r"\b(?:posedge|negedge)\b", sens))
    while after < len(text) and text[after].isspace():
        after += 1
    if text[after:].startswith("begin"):
        b_start = after + len("begin")
        b_end_full = _match_begin_end(text, after)
        return hm.start(), b_end_full, sens, b_start, b_end_full - len("end")
    raise Unsupported


def _scalar_inc(mod, text, profile):
    require(not profile.is_sequential)
    names = _names(mod)
    cands = []
    for cell in mod.get("cells", {}).values():
        if cell.get("type") != "$add" or not _unsigned(cell):
            continue
        yw = _param_int(cell, "Y_WIDTH")
        if yw < 8:
            continue
        conns = cell.get("connections", {})
        a_eff = _strip_msb_zero_ext(conns.get("A", []))
        b_eff = _strip_msb_zero_ext(conns.get("B", []))
        if len(a_eff) == yw and len(b_eff) == 1:
            vec_bits, cin_bits = a_eff, b_eff
        elif len(b_eff) == yw and len(a_eff) == 1:
            vec_bits, cin_bits = b_eff, a_eff
        else:
            continue
        if not isinstance(cin_bits[0], int):
            continue
        y_bits = conns.get("Y", [])
        if (tuple(y_bits) not in names or tuple(vec_bits) not in names
                or tuple(cin_bits) not in names):
            continue
        lhs = names[tuple(y_bits)]
        vec = names[tuple(vec_bits)]
        cin = names[tuple(cin_bits)]
        if lhs in {vec, cin} or vec == cin:
            continue
        cands.append((lhs, vec, cin, yw))

    require(len(cands) == 1)
    lhs, vec, cin, yw = cands[0]
    assigns = list(re.finditer(rf"\bassign\s+{re.escape(lhs)}\s*=\s*([^;]+);", text))
    require(len(assigns) == 1)
    rhs = _strip_outer_parens(assigns[0].group(1))
    add_match = re.fullmatch(
        r"([A-Za-z_]\w*)\s*\+\s*([A-Za-z_]\w*)", rhs
    )
    require(add_match is not None)
    op1, op2 = add_match.group(1), add_match.group(2)
    require({op1, op2} == {vec, cin})
    try:
        width_expr = _extract_decl_width_expr(text, lhs)
    except Unsupported:
        width_expr = _extract_decl_width_expr(text, vec)
    return dict(
        kind="scalar_inc",
        lhs=lhs,
        vec=vec,
        cin=cin,
        width=yw,
        width_expr=width_expr,
        needs_xprop=bool(profile.has_4state_literals),
    )


def _norm_expr_ws(expr: str) -> str:
    return re.sub(r"\s+", "", expr.strip())


def _bits_match_expr(mod: dict, bits: list, expr: str) -> bool:
    m = re.fullmatch(r"([A-Za-z_]\w*)(?:\[[^\[\]]+\])?", expr.strip())
    if not m:
        return False
    base = m.group(1)
    net = mod.get("netnames", {}).get(base)
    if not net:
        return False
    nbits = set(net.get("bits", []))
    return bool(bits) and all(b in nbits for b in bits if isinstance(b, int))


def _shared_addsub(mod, text, profile):
    require(not profile.is_sequential and not profile.has_4state_literals)
    groups: dict[frozenset, dict[str, list[dict]]] = {}
    for cell in mod.get("cells", {}).values():
        ctype = cell.get("type")
        if ctype not in {"$add", "$sub"} or not _unsigned(cell):
            continue
        aw = _param_int(cell, "A_WIDTH")
        bw = _param_int(cell, "B_WIDTH")
        yw = _param_int(cell, "Y_WIDTH")
        if not (aw == bw == yw and yw >= 8):
            continue
        conns = cell.get("connections", {})
        a_bits = tuple(conns.get("A", []))
        b_bits = tuple(conns.get("B", []))
        if len(a_bits) != yw or len(b_bits) != yw:
            continue
        key = frozenset((a_bits, b_bits))
        groups.setdefault(key, {"$add": [], "$sub": []})[ctype].append(cell)

    matched = [
        grp for grp in groups.values()
        if grp["$sub"] and grp["$add"]
    ]
    require(len(matched) == 1)
    grp = matched[0]
    sub_cell = grp["$sub"][0]
    a_bits = list(sub_cell["connections"]["A"])
    b_bits = list(sub_cell["connections"]["B"])
    w = len(a_bits)

    _, _, _, body_start, body_end = _extract_single_comb_always(text)
    body = text[body_start:body_end]

    # Match unique top-level if (<sub_cond>) begin ... end else ...
    m_if = re.search(r"\bif\s*\(", body)
    require(m_if is not None)
    cond_open = m_if.end() - 1
    cond_close = _match_paren_block(body, cond_open)
    sub_cond = body[cond_open + 1 : cond_close].strip()
    require(sub_cond)

    pos = cond_close + 1
    while pos < len(body) and body[pos].isspace():
        pos += 1
    if body[pos:].startswith("begin"):
        then_start = pos + len("begin")
        then_end_full = _match_begin_end(body, pos)
        then_body = body[then_start : then_end_full - len("end")]
        after_then = then_end_full
    else:
        semi = body.find(";", pos)
        require(semi > pos)
        then_body = body[pos : semi + 1]
        after_then = semi + 1

    while after_then < len(body) and body[after_then].isspace():
        after_then += 1
    m_else = re.match(r"else\b", body[after_then:])
    require(m_else is not None)
    else_body = body[after_then + m_else.end() :]

    op_re = re.compile(
        r"(?<![A-Za-z0-9_])([A-Za-z_]\w*(?:\s*\[[^\[\]]+\])?)\s*([+-])\s*([A-Za-z_]\w*(?:\s*\[[^\[\]]+\])?)"
    )
    then_subs = [
        (m.group(1).strip(), m.group(3).strip())
        for m in op_re.finditer(then_body) if m.group(2) == "-"
    ]
    require(len(then_subs) >= 1)
    norm_sub_pairs = {(_norm_expr_ws(x), _norm_expr_ws(y)) for x, y in then_subs}
    require(len(norm_sub_pairs) == 1)
    a_expr, b_expr = then_subs[0]
    a_norm, b_norm = _norm_expr_ws(a_expr), _norm_expr_ws(b_expr)
    require(_bits_match_expr(mod, a_bits, a_expr) and _bits_match_expr(mod, b_bits, b_expr))

    # Ensure then_body has no + on the same operand pair, and else_body has >=1 + and no -
    pair_set = {a_norm, b_norm}
    for m in op_re.finditer(then_body):
        if m.group(2) == "+" and {_norm_expr_ws(m.group(1)), _norm_expr_ws(m.group(3))} == pair_set:
            raise Unsupported
    else_adds = 0
    for m in op_re.finditer(else_body):
        x_n, y_n = _norm_expr_ws(m.group(1)), _norm_expr_ws(m.group(3))
        if m.group(2) == "-" and (x_n, y_n) == (a_norm, b_norm):
            raise Unsupported
        if m.group(2) == "+" and {x_n, y_n} == pair_set:
            else_adds += 1
    require(else_adds >= 1)

    # Ensure sub_cond, a_expr, b_expr do not reference variables assigned inside the always block
    lhs_vars = set(re.findall(r"(?<![A-Za-z0-9_])([A-Za-z_]\w*)\s*(?:\[[^\[\]]+\])?\s*(?:<=|=(?!=))", body))
    read_idents = set(re.findall(r"\b[A-Za-z_]\w*\b", f"{sub_cond} {a_expr} {b_expr}"))
    require(not (lhs_vars & read_idents))

    m_slice = re.fullmatch(r"([A-Za-z_]\w*)\s*\[([^\[\]]+?)\s*:\s*0\]", a_expr)
    if m_slice:
        width_expr = _width_expr_from_hi(m_slice.group(2))
    elif re.fullmatch(r"[A-Za-z_]\w*", a_expr):
        width_expr = _extract_decl_width_expr(text, a_expr)
    else:
        raise Unsupported

    # Optional general sub-features inside else_body (fail-closed)
    cmp_op = ""
    zero_lhs = ""
    if w >= 12:
        cmp_re = re.compile(
            r"(?<![A-Za-z0-9_])([A-Za-z_]\w*(?:\s*\[[^\[\]]+\])?)\s*([><])(?!=)\s*([A-Za-z_]\w*(?:\s*\[[^\[\]]+\])?)"
        )
        found_cmps = {
            m.group(2)
            for m in cmp_re.finditer(else_body)
            if _norm_expr_ws(m.group(1)) == a_norm and _norm_expr_ws(m.group(3)) == b_norm
        }
        if len(found_cmps) == 1:
            cmp_op = next(iter(found_cmps))

        add_assign_re = re.compile(
            r"(?<![A-Za-z0-9_])([A-Za-z_]\w*(?:\s*\[[^\[\]]+\])?)\s*=\s*"
            r"([A-Za-z_]\w*(?:\s*\[[^\[\]]+\])?)\s*\+\s*([A-Za-z_]\w*(?:\s*\[[^\[\]]+\])?)\s*;"
        )
        lhs_mags = {
            _norm_expr_ws(m.group(1)): m.group(1).strip()
            for m in add_assign_re.finditer(else_body)
            if {_norm_expr_ws(m.group(2)), _norm_expr_ws(m.group(3))} == pair_set
        }
        if len(lhs_mags) == 1:
            cand_norm, cand_raw = next(iter(lhs_mags.items()))
            # Ensure every assignment to cand_raw in else_body is that exact addition
            all_cand_assigns = list(re.finditer(
                rf"(?<![A-Za-z0-9_]){re.escape(cand_raw).replace(r'\ ', r'\s*')}\s*=(?!=)\s*([^;]+);",
                re.sub(r"\s+", " ", else_body),
            ))
            ok_all = True
            for am in all_cand_assigns:
                rhs_m = re.fullmatch(
                    r"([A-Za-z_]\w*(?:\s*\[[^\[\]]+\])?)\s*\+\s*([A-Za-z_]\w*(?:\s*\[[^\[\]]+\])?)",
                    am.group(1).strip(),
                )
                if not rhs_m or {_norm_expr_ws(rhs_m.group(1)), _norm_expr_ws(rhs_m.group(2))} != pair_set:
                    ok_all = False
                    break
            if ok_all:
                zero_pat = re.compile(
                    rf"(?<![A-Za-z0-9_]){re.escape(cand_norm).replace(r'\[', r'\s*\[').replace(r'\]', r'\s*\]')}\s*==\s*(?:\d*'d0|1'b0|0)\b"
                )
                if zero_pat.search(else_body):
                    zero_lhs = cand_raw

    return dict(
        kind="shared_addsub",
        width=w,
        width_expr=width_expr,
        a_expr=a_expr,
        b_expr=b_expr,
        sub_cond=sub_cond,
        add_count=len(grp["$add"]),
        sub_count=len(grp["$sub"]),
        cmp_op=cmp_op,
        zero_lhs=zero_lhs,
    )


def _lit_to_int(lit: str) -> int | None:
    s = lit.strip()
    if re.fullmatch(r"\d+", s):
        return int(s)
    m = re.fullmatch(r"\d*'([dDbBhH])([0-9a-fA-F_]+)", s)
    if not m:
        return None
    base = {"d": 10, "b": 2, "h": 16}[m.group(1).lower()]
    try:
        return int(m.group(2).replace("_", ""), base)
    except ValueError:
        return None


def _shift_stack(mod, text, profile):
    require(profile.is_sequential and len(profile.clocks) == 1 and not profile.params)
    ports = set(mod.get("ports", {}).keys())

    mem_decls = list(re.finditer(
        r"\breg\s*\[\s*(\d+)\s*:\s*0\s*\]\s*([A-Za-z_]\w*)\s*\[\s*0\s*:\s*(\d+)\s*\]\s*;",
        text,
    ))
    require(len(mem_decls) == 1)
    md = mem_decls[0]
    w_hi, mem, d_hi = int(md.group(1)), md.group(2), int(md.group(3))
    width, depth = w_hi + 1, d_hi + 1
    require(2 <= width <= 16 and depth in {2, 4, 8} and mem not in ports)

    # Require single edge-triggered always block on the single clock
    always_hdrs = list(re.finditer(r"\balways\s*@\s*\(([^)]*)\)\s*begin\b", text))
    require(len(always_hdrs) == 1)
    ah = always_hdrs[0]
    require(re.search(r"\b(?:posedge|negedge)\s+" + re.escape(profile.clocks[0].name) + r"\b", ah.group(1)))
    begin_idx = ah.end() - len("begin")
    always_end = _match_begin_end(text, begin_idx)
    always_body = text[ah.end() : always_end - len("end")]

    # Ensure mem appears ONLY inside its declaration and exactly 4 times inside always_body
    outside = text[: md.start()] + text[md.end() : ah.end()] + text[always_end:]
    require(not re.search(rf"\b{re.escape(mem)}\b", outside))
    require(len(re.findall(rf"\b{re.escape(mem)}\b", always_body)) == 4)

    # Match non-port stack pointer reg [SP_HI:0] <sp>; with (1 << (SP_W - 1)) == depth
    sp_cands = []
    for sd in re.finditer(r"\breg\s*\[\s*(\d+)\s*:\s*0\s*\]\s*([A-Za-z_]\w*)\s*;", text):
        sp_w = int(sd.group(1)) + 1
        sp_n = sd.group(2)
        if sp_n in ports or sp_n == mem:
            continue
        if (1 << (sp_w - 1)) == depth:
            sp_cands.append((sd, sp_w, sp_n))
    require(sp_cands)

    matched = None
    for sd, sp_w, sp in sp_cands:
        # Reset clear loop + pointer init
        loop_m = re.search(
            rf"\bfor\s*\(\s*([A-Za-z_]\w*)\s*=\s*0\s*;\s*\1\s*<\s*{depth}\s*;\s*\1\s*=\s*\1\s*\+\s*1\s*\)\s*begin\s*"
            rf"{re.escape(mem)}\s*\[\s*\1\s*\]\s*=\s*(?:0|\d*'d0|\d*'h0)\s*;\s*end",
            always_body,
        )
        if not loop_m:
            continue
        loop_var = loop_m.group(1)
        rst_sp_m = re.search(
            rf"\b{re.escape(sp)}\s*=\s*(\d*(?:'[dDbBhH][0-9a-fA-F_]+)?)\s*;",
            always_body,
        )
        if not rst_sp_m or _lit_to_int(rst_sp_m.group(1)) != depth:
            continue
        # Push: sp = sp - 1; ... mem[sp] = din;
        dec_m = re.search(
            rf"\b{re.escape(sp)}\s*=\s*{re.escape(sp)}\s*-\s*(?:1'b1|\d*'d1|1)\s*;",
            always_body,
        )
        push_m = re.search(
            rf"\b{re.escape(mem)}\s*\[\s*{re.escape(sp)}\s*\]\s*=\s*([A-Za-z_]\w*)\s*;",
            always_body,
        )
        if not dec_m or not push_m or dec_m.end() > push_m.start():
            continue
        din = push_m.group(1)
        if din in {mem, sp, loop_var}:
            continue
        # Pop: dout = mem[sp]; mem[sp] = 0; sp = sp + 1;
        pop_m = re.search(
            rf"\b([A-Za-z_]\w*)\s*=\s*{re.escape(mem)}\s*\[\s*{re.escape(sp)}\s*\]\s*;\s*"
            rf"{re.escape(mem)}\s*\[\s*{re.escape(sp)}\s*\]\s*=\s*(?:0|\d*'d0|\d*'h0)\s*;",
            always_body,
        )
        inc_m = re.search(
            rf"\b{re.escape(sp)}\s*=\s*{re.escape(sp)}\s*\+\s*(?:1'b1|\d*'d1|1)\s*;",
            always_body,
        )
        if not pop_m or not inc_m or pop_m.end() > inc_m.start():
            continue
        dout = pop_m.group(1)
        if dout in {mem, sp, din, loop_var}:
            continue
        # Ensure push and pop are disjoint and no extra mem[sp] exists
        if push_m.start() < pop_m.end() and pop_m.start() < push_m.end():
            continue

        # Check whether sp can be completely replaced by thermometer occupancy register
        scrub = text[: sd.start()] + text[sd.end() :]
        scrub = re.sub(
            rf"\b{re.escape(sp)}\s*=\s*(?:{re.escape(rst_sp_m.group(1))}|{re.escape(sp)}\s*[-+]\s*(?:1'b1|\d*'d1|1))\s*;",
            "",
            scrub,
        )
        scrub = re.sub(rf"\b{re.escape(mem)}\s*\[\s*{re.escape(sp)}\s*\]", mem, scrub)
        scrub = re.sub(rf"\b{re.escape(sp)}\s*\[\s*{sp_w - 1}\s*\]", "", scrub)
        scrub = re.sub(rf"\b{re.escape(sp)}\s*\?\s*(?:1'b)?0\s*:\s*(?:1'b)?1", "", scrub)
        can_therm = not re.search(rf"\b{re.escape(sp)}\b", scrub)
        matched = dict(
            kind="shift_stack",
            mem=mem,
            sp=sp,
            din=din,
            dout=dout,
            width=width,
            depth=depth,
            sp_width=sp_w,
            loop_var=loop_var,
            can_therm=can_therm,
        )
        break

    require(matched is not None)
    return matched


def recognize_arithmetic(mod, rtl, profile):
    text = strip_comments(rtl)
    if (profile.has_latches or profile.has_signed_ops
            or any(p.signed or p.direction == "inout" for p in profile.ports)
            or len(re.findall(r"\bmodule\b", text)) != 1 or re.search(r"\brtlo_", text)):
        return {}
    if profile.has_4state_literals:
        fn = _shift_stack if profile.is_sequential else _scalar_inc
        try:
            return fn(mod, text, profile)
        except (Unsupported, KeyError, ValueError, IndexError, TypeError):
            return {}
    if profile.is_sequential:
        recognizers = [_presum]
        if not profile.params:
            recognizers.extend([_cmp_sub_pair, _shift_stack])
        for fn in recognizers:
            try:
                return fn(mod, text, profile)
            except (Unsupported, KeyError, ValueError, IndexError, TypeError):
                continue
        mux_ir = None
        reset_ir = None
        try:
            mux_ir = _mux_addsub(mod, text, profile)
        except (Unsupported, KeyError, ValueError, IndexError, TypeError):
            pass
        try:
            reset_ir = _reset_trim(mod, text, profile)
        except (Unsupported, KeyError, ValueError, IndexError, TypeError):
            pass
        if mux_ir and reset_ir:
            return dict(mux_ir, composed_reset_trim=reset_ir)
        if mux_ir:
            return mux_ir
        if reset_ir:
            return reset_ir
        return {}
    if not profile.params:
        for fn in (_restore, _cmp_sub_pair):
            try:
                return fn(mod, text) if fn is _restore else fn(mod, text, profile)
            except (Unsupported, KeyError, ValueError, IndexError, TypeError):
                continue
    for fn in (_shared_addsub, _scalar_inc, _mux_addsub):
        try:
            return fn(mod, text, profile)
        except (Unsupported, KeyError, ValueError, IndexError, TypeError):
            continue
    return {}
