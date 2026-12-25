"""Whitelisted structural plans. All signal identities come from the Gold dependency graph."""
from __future__ import annotations

import json
import re
from pathlib import Path

from src.utils.seq_splitter import rewrite_reset_trim
from src.utils.verilog_utils import extract_module_header, strip_comments
from src.verifier.l1_formal import _run_yosys_sat_script


def available_plans(ir: dict, passed: set[str], tried: set[str]) -> list[str]:
    plans = []
    if ir.get("kind") == "restore":
        plans = ["shared_mux", "shared_xor"]
    if ir.get("kind") == "presum":
        plans = ["presum_reset"]
        if "presum_reset" in passed:
            if ir.get("internal_masked"):
                plans.append("presum_trim")
            if ir["width"] >= 6:
                plans.append("presum_blocks")
                if {"presum_trim", "presum_blocks"} <= passed:
                    plans.append("presum_blocks_trim")
    if ir.get("kind") == "cmp_sub_pair":
        plans = ["cmp_sub_fuse"]
    if ir.get("kind") == "reset_trim":
        plans = ["reset_trim"]
        if "reset_trim" in passed and ir.get("has_sync_clear"):
            plans.append("reset_trim_noclr")
    return [name for name in plans if name not in tried]


def plan_messages(ir, options, history):
    return [
        {"role": "system", "content": 'Pick one legal transformation for the identified region. '
         'Return only JSON {"region":"...","transform":"..."}. Never supply code or signal names.'},
        {"role": "user", "content": json.dumps(dict(region=ir["kind"], options=options,
         width=ir["width"], stages=len(ir["stages"]), recent=history[-2:]), separators=(",", ":"))},
    ]


def read_plan(response, ir, options):
    try:
        obj = json.loads(response)
    except ValueError:
        return None
    if (isinstance(obj, dict) and set(obj) == {"region", "transform"}
            and obj["region"] == ir["kind"] and obj["transform"] in options):
        return obj["transform"]
    return None


def _restore_function(w, strict, xor):
    select = "u ^ ({%d{take}} & (nb ^ c_sub))" % w if xor else "(take ? (u ^ nb ^ c_sub) : u)"
    if strict:
        return f"""    // Carry with cin=0 encodes strict greater-than. Difference uses cin=1.
    function automatic [{w}:0] rtlo_step(input [{w}:0] x, input [{w-1}:0] nb);
        reg [{w-1}:0] u, p_or, p_eq, g0, eq_p, c_sub;
        reg [{w}:0] gt_c;
        reg take;
        integer i;
        begin
            u = x[{w-1}:0];
            p_or = u | nb;
            p_eq = u ^ nb;
            g0 = u & nb;
            gt_c[0] = 1'b0;
            for (i = 0; i < {w}; i = i + 1) gt_c[i+1] = g0[i] | (p_or[i] & gt_c[i]);
            eq_p[0] = 1'b1;
            for (i = 0; i < {w-1}; i = i + 1) eq_p[i+1] = eq_p[i] & p_eq[i];
            c_sub = gt_c[{w-1}:0] | eq_p;
            take = x[{w}] | gt_c[{w}];
            rtlo_step = {{take, {select}}};
        end
    endfunction
"""
    return f"""    // Carry with cin=1 encodes non-strict >= and supplies subtraction carries.
    function automatic [{w}:0] rtlo_step(input [{w}:0] x, input [{w-1}:0] nb);
        reg [{w-1}:0] u, p_or, g0, c_sub;
        reg [{w}:0] c_full;
        reg take;
        integer i;
        begin
            u = x[{w-1}:0];
            p_or = u | nb;
            g0 = u & nb;
            c_full[0] = 1'b1;
            for (i = 0; i < {w}; i = i + 1) c_full[i+1] = g0[i] | (p_or[i] & c_full[i]);
            c_sub = c_full[{w-1}:0];
            take = x[{w}] | c_full[{w}];
            rtlo_step = {{take, {select}}};
        end
    endfunction
"""


def _restore(text, ir, plan, work, cfg):
    w = ir["width"]
    func = _restore_function(w, ir["strict"], plan == "shared_xor")
    op = ">" if ir["strict"] else ">="
    work.mkdir(parents=True, exist_ok=True)
    (work / "stage.sv").write_text(f"""module stage(input [{w}:0] x, input [{w-1}:0] b, output bad);
{func}
    wire take = x {op} b;
    wire [{w-1}:0] r = take ? x-b : x;
    assign bad = rtlo_step(x, ~b) != {{take, r}};
endmodule
""", encoding="utf-8", newline="\n")
    check = _run_yosys_sat_script(
        "read_verilog -sv stage.sv\nprep -top stage\nsat -verify -prove bad 0 -show-inputs stage\n",
        work, "unit_sat", "2state_step", "PROVEN", min(10, cfg.l1_formal_timeout_s), cfg.yosys_bin,
    )
    (work / "proof.json").write_text(json.dumps(check.to_dict(), indent=2), encoding="utf-8")
    if check.status != "PROVEN":
        raise ValueError("local step SAT: " + check.status)
    # Replace only identified continuous drivers. Output predicates, bypass at
    # divide-by-zero, quotient aliases, high slices and interstage wiring stay intact.
    text = strip_comments(text)
    divisor = ir["stages"][0]["divisor"]
    func += f"    wire [{w-1}:0] rtlo_nb;\n"
    replacements = {}
    for i, stage in enumerate(ir["stages"]):
        x = stage["x"]
        operand = x if stage["x_width"] > w else "{1'b0, " + x + "}"
        name = f"rtlo_pair_{i}"
        func += f"    wire [{w}:0] {name};\n"
        replacements[stage["rem"]] = (
            f"assign {name} = rtlo_step({operand}, rtlo_nb);\n"
            f"    assign {stage['rem']} = {name}[{w-1}:0];"
        )
        if stage["select"]:
            replacements[stage["select"]] = f"assign {stage['select']} = {name}[{w}];"
        for alias in stage["aliases"]:
            replacements[alias] = f"assign {alias} = {name}[{w}];"
    for lhs, value in replacements.items():
        text, count = re.subn(rf"\bassign\s+{lhs}\s*=[^;]+;", lambda m: value, text)
        if count != 1:
            raise ValueError("non-unique assignment")
    # Declare the function and wires before any calls; assign rtlo_nb before endmodule.
    pos = text.index(";") + 1
    text = text[:pos] + "\n" + func + text[pos:]
    end_pos = text.rfind("endmodule")
    if end_pos < 0:
        raise ValueError("missing endmodule")
    return text[:end_pos] + f"    assign rtlo_nb = ~{divisor};\n" + text[end_pos:]


def _block_functions():
    return """    // Widths are local to a lane, including when module parameters change.
    localparam integer rtlo_L = (rtlo_W >= 6) ? (rtlo_W / 3) : 1;
    localparam integer rtlo_H = (rtlo_W >= 6) ? (rtlo_W - 2*rtlo_L) : 1;
    localparam integer rtlo_K = (rtlo_W >= 4) ? (rtlo_W * 2 / 3) : 1;
"""


def _presum(text, profile, ir, plan):
    header = extract_module_header(text, profile.top)
    if not header:
        raise ValueError("missing module header")
    n = ir["latency"]
    trim = plan.endswith("_trim")
    blocks = "blocks" in plan
    lines = [header, f"    localparam integer rtlo_W = {ir['width_expr']};"]
    if blocks:
        lines.append(_block_functions())
    lines += [f"    reg [{n-2}:0] rtlo_valid;", f"    reg [{n}*rtlo_W:0] rtlo_result;",
              f"    assign {ir['data']} = rtlo_result;"]
    clock = ("posedge " if ir["posedge"] else "negedge ") + ir["clk"]
    reset = ("posedge " if ir["active_high"] else "negedge ") + ir["rst"]
    cond = ("" if ir["active_high"] else "!") + ir["rst"]
    is_async = bool(ir.get("is_async", True))
    event = f"always @({clock} or {reset})" if is_async else f"always @({clock})"
    stages = ir["stages"]
    declared = set()
    for i, stage in enumerate(stages):
        a, b = [op["name"] for op in stage["operands"]]
        for op in stage["operands"]:
            if op["name"] not in declared:
                lines.append(f"    wire [rtlo_W-1:0] {op['name']} = {op['expr']};")
                declared.add(op["name"])
        if blocks:
            lines += [
                f"    wire [rtlo_W:0] rtlo_pre_{i};",
                f"    generate if (rtlo_W >= 6) begin : rtlo_add_{i}",
                f"        wire [rtlo_L:0] lo = {a}[rtlo_L-1:0] + {b}[rtlo_L-1:0];",
                f"        wire [rtlo_L:0] m0 = {a}[2*rtlo_L-1:rtlo_L] + {b}[2*rtlo_L-1:rtlo_L];",
                f"        wire [rtlo_L:0] m1 = {a}[2*rtlo_L-1:rtlo_L] + {b}[2*rtlo_L-1:rtlo_L] + 1'b1;",
                f"        wire [rtlo_H:0] h0 = {a}[rtlo_W-1:2*rtlo_L] + {b}[rtlo_W-1:2*rtlo_L];",
                f"        wire [rtlo_H:0] h1 = {a}[rtlo_W-1:2*rtlo_L] + {b}[rtlo_W-1:2*rtlo_L] + 1'b1;",
                "        wire mc = lo[rtlo_L] ? m1[rtlo_L] : m0[rtlo_L];",
                f"        assign rtlo_pre_{i} = {{mc ? h1 : h0, lo[rtlo_L] ? m1[rtlo_L-1:0] : m0[rtlo_L-1:0], lo[rtlo_L-1:0]}};",
                f"    end else begin : rtlo_add_p_{i}",
                f"        assign rtlo_pre_{i} = {{1'b0, {a}}} + {{1'b0, {b}}};",
                "    end endgenerate",
            ]
        else:
            lines.append(f"    wire [rtlo_W:0] rtlo_pre_{i} = {{1'b0, {a}}} + {{1'b0, {b}}};")

    updates = {}
    for t in range(n-1):
        lines += ["", f"    // Stage {t+1}: low result with carry, then aligned future lane sums.",
                  f"    reg [{t+1}*rtlo_W:0] rtlo_low_{t};"]
        for j in range(t+1, n):
            name = f"rtlo_p_{t}_{j}"
            lines.append(f"    reg [rtlo_W:0] {name};")
            updates[name] = f"rtlo_pre_{j}" if not t else f"rtlo_p_{t-1}_{j}"
        if t == 0:
            updates["rtlo_low_0"] = "rtlo_pre_0"
    for t in range(1, n):
        p = f"rtlo_p_{t-1}_{t}"
        c = f"rtlo_low_{t-1}[{t}*rtlo_W]"
        if blocks:
            lines += [
                f"    wire [rtlo_W:0] rtlo_sum_{t};",
                f"    generate if (rtlo_W >= 6) begin : rtlo_inc_{t}",
                f"        wire [rtlo_K-1:0] lo = {p}[rtlo_K-1:0];",
                f"        wire [rtlo_W-rtlo_K-1:0] hi = {p}[rtlo_W-1:rtlo_K];",
                f"        wire lo_all = &lo;",
                f"        wire inc_lo = {c};",
                f"        wire inc_hi = {c} & lo_all;",
                f"        assign rtlo_sum_{t} = {{{p}[rtlo_W] | (inc_hi & (&hi)), inc_hi ? (hi + 1'b1) : hi, inc_lo ? (lo + 1'b1) : lo}};",
                f"    end else begin : rtlo_inc_p_{t}",
                f"        assign rtlo_sum_{t} = {p} + {c};",
                "    end endgenerate",
            ]
        else:
            lines.append(f"    wire [rtlo_W:0] rtlo_sum_{t} = {p} + {c};")
        concat = f"{{rtlo_sum_{t}, rtlo_low_{t-1}[{t}*rtlo_W-1:0]}}"
        if t < n-1:
            updates[f"rtlo_low_{t}"] = concat

    if trim:
        lines.append(f"    always @({clock}) begin")
    else:
        lines += [f"    {event} begin", f"        if ({cond}) begin"]
        lines.extend(f"            {name} <= 'd0;" for name in updates)
        lines.append("        end else begin")
    indent = "        " if trim else "            "
    lines.extend(f"{indent}{name} <= {expr};" for name, expr in updates.items())
    if not trim:
        lines.append("        end")
    valid = ir["valid"]
    # A bitwise OR turns a high-impedance enable into X. Shift by wiring.
    next_valid = ir["enable"] if n == 2 else f"{{rtlo_valid[{n-3}:0], {ir['enable']}}}"
    lines += ["    end", "", "    // Commit an entire transaction only when its delayed enable arrives.",
              f"    {event} begin", f"        if ({cond}) begin", "            rtlo_valid <= 'd0;",
              f"            {valid} <= 1'b0;", "            rtlo_result <= 'd0;", "        end else begin",
              f"            rtlo_valid <= {next_valid};",
              f"            {valid} <= rtlo_valid[{n-2}];",
              f"            if (rtlo_valid[{n-2}]) rtlo_result <= {concat};",
              "        end", "    end", "endmodule", ""]
    return "\n".join(lines)


def _cmp_sub_pair(text, ir, plan, work, cfg):
    work.mkdir(parents=True, exist_ok=True)
    cmp_expr_map = {
        "ge": lambda s: f"~{s}[{{w}}]",
        "lt": lambda s: f"{s}[{{w}}]",
        "gt": lambda s: f"(~{s}[{{w}}]) & (|{s}[{{w}}-1:0])",
        "le": lambda s: f"{s}[{{w}}] | (~(|{s}[{{w}}-1:0]))",
    }
    op_sym = {"ge": ">=", "lt": "<", "gt": ">", "le": "<="}
    clean = strip_comments(text)
    replacements = []
    for i, p in enumerate(ir["pairs"]):
        w = p["width"]
        op = op_sym[p["cmp_op"]]
        rev_check = ""
        if p.get("rev_name"):
            rev_check = (
                f"    wire [{w-1}:0] ref_rev = b - a;\n"
                f"    wire [{w-1}:0] opt_rev = (~diff) + {w}'d1;\n"
                f"    wire bad_rev = (opt_rev != ref_rev);\n"
            )
            bad_expr = "bad_cmp | bad_sub | bad_rev"
        else:
            bad_expr = "bad_cmp | bad_sub"
        opt_cmp_expr = {
            "ge": "~borrow",
            "lt": "borrow",
            "gt": "(~borrow) & (|diff)",
            "le": "borrow | (~(|diff))",
        }[p["cmp_op"]]
        stage_dir = work / f"pair_{i}"
        stage_dir.mkdir(parents=True, exist_ok=True)
        (stage_dir / "stage.sv").write_text(
            f"""module stage(input [{w-1}:0] a, input [{w-1}:0] b, output bad);
    wire [{w}:0] s = {{1'b0, a}} - {{1'b0, b}};
    wire borrow = s[{w}];
    wire [{w-1}:0] diff = s[{w-1}:0];
    wire bad_cmp = (({opt_cmp_expr}) != (a {op} b));
    wire bad_sub = (diff != (a - b));
{rev_check}    assign bad = {bad_expr};
endmodule
""",
            encoding="utf-8",
            newline="\n",
        )
        check = _run_yosys_sat_script(
            "read_verilog -sv stage.sv\nprep -top stage\nsat -verify -prove bad 0 -show-inputs stage\n",
            stage_dir,
            "unit_sat",
            "2state_cmp_sub",
            "PROVEN",
            min(10, cfg.l1_formal_timeout_s),
            cfg.yosys_bin,
        )
        (stage_dir / "proof.json").write_text(json.dumps(check.to_dict(), indent=2), encoding="utf-8")
        if check.status != "PROVEN":
            raise ValueError("local cmp_sub_pair SAT: " + check.status)

        sub_sig = f"rtlo_sub_{i}"
        decl_line = f"wire [{w}:0] {sub_sig} = {{1'b0, {p['a']}}} - {{1'b0, {p['b']}}};\n"
        targets = [
            (p["cmp_name"], cmp_expr_map[p["cmp_op"]](sub_sig).format(w=w)),
            (p["sub_name"], f"{sub_sig}[{w-1}:0]"),
        ]
        if p.get("rev_name"):
            targets.append((p["rev_name"], f"(~{sub_sig}[{w-1}:0]) + {w}'d1"))

        matched_spans = []
        for tname, new_rhs in targets:
            esc = re.escape(tname)
            pat = re.compile(
                rf"(?P<prefix>\bassign\s+{esc}\s*=\s*|\b(?:wire|logic)\s+(?:\[[^\]]+\]\s*)?{esc}\s*=\s*)[^;]+;"
            )
            hits = list(pat.finditer(clean))
            if len(hits) != 1:
                raise ValueError(f"non-unique driver for {tname}")
            m = hits[0]
            matched_spans.append((m.start(), m.end(), f"{m.group('prefix')}{new_rhs};"))
        earliest_start = min(s for s, _, _ in matched_spans)
        # Insert declaration immediately before earliest matched statement of this pair
        for s, e, rep in matched_spans:
            if s == earliest_start:
                replacements.append((s, e, decl_line + "    " + rep))
            else:
                replacements.append((s, e, rep))

    out = clean
    for s, e, rep in sorted(replacements, key=lambda x: x[0], reverse=True):
        out = out[:s] + rep + out[e:]
    return out


def _reset_trim(text, profile, ir, plan):
    clean = strip_comments(text)
    out = rewrite_reset_trim(
        text,
        ir["clk"],
        bool(ir["posedge"]),
        ir["rst"],
        bool(ir["active_high"]),
        bool(ir["is_async"]),
        set(ir["trim_regs"]),
        drop_sync_clear=(plan == "reset_trim_noclr"),
    )
    if out == clean:
        raise ValueError("reset_trim produced no change")
    return out


def emit_structure(text: str, profile, plan: str, work: Path, cfg) -> str:
    ir = profile.arithmetic
    if ir.get("kind") == "restore" and plan in {"shared_mux", "shared_xor"}:
        return _restore(text, ir, plan, work, cfg)
    if ir.get("kind") == "presum" and plan in {"presum_reset", "presum_trim", "presum_blocks", "presum_blocks_trim"}:
        return _presum(text, profile, ir, plan)
    if ir.get("kind") == "cmp_sub_pair" and plan == "cmp_sub_fuse":
        return _cmp_sub_pair(text, ir, plan, work, cfg)
    if ir.get("kind") == "reset_trim" and plan in {"reset_trim", "reset_trim_noclr"}:
        return _reset_trim(text, profile, ir, plan)
    raise ValueError("unsupported structure")
