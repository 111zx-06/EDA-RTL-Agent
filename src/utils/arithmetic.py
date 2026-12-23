"""Conservative arithmetic recognition on Yosys bit identities, before mapping.

Only emit a rewrite when widths, operands, controls and observable paths can be
recovered. Unknown shapes use the normal optimizer, even if operator counts match.
"""
from __future__ import annotations

import re

from src.utils.verilog_utils import strip_comments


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
            source = names[delayed(add[key], i)]
            w, expr = views[source]
            operands.append(dict(name=source, width=w, expr=expr, delay=i, register=names[add[key]]))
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


def recognize_arithmetic(mod, rtl, profile):
    text = strip_comments(rtl)
    if (profile.has_4state_literals or profile.has_latches or profile.has_signed_ops
            or any(p.signed or p.direction == "inout" for p in profile.ports)
            or len(re.findall(r"\bmodule\b", text)) != 1 or re.search(r"\brtlo_", text)):
        return {}
    try:
        if profile.is_sequential:
            return _presum(mod, text, profile)
        if not profile.params:
            return _restore(mod, text)
    except (KeyError, ValueError, IndexError, TypeError):
        pass
    return {}
