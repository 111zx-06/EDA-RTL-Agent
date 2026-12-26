"""Whitelisted structural plans. All signal identities come from the Gold dependency graph."""
from __future__ import annotations

import json
import re
from pathlib import Path

from src.utils.arithmetic import (
    _extract_comb_always_blocks,
    _extract_single_comb_always,
    _norm_expr_ws,
    parse_comb_always_ast,
    simplify_and_or_add,
    split_top_addsub,
)
from src.utils.seq_splitter import rewrite_reset_trim
from src.utils.verilog_utils import extract_module_header, strip_comments
from src.verifier.l1_formal import _run_yosys_sat_script

STRUCTURAL_PLAN_NAMES = frozenset({
    "shared_mux", "shared_xor",
    "presum_reset", "presum_trim", "presum_blocks", "presum_blocks_trim",
    "cmp_sub_fuse",
    "reset_trim", "reset_trim_noclr",
    "inc_latemux", "inc_split3",
    "shared_addsub_csa2_parz", "shared_addsub_csa2", "shared_addsub_ripple",
    "shift_stack_therm", "shift_stack_sp",
    "mux_addsub", "mux_addsub_reset_trim",
    "mux_addsub_csa2", "mux_addsub_csa2_reset_trim",
})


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
    if ir.get("kind") == "scalar_inc":
        plans = ["inc_latemux", "inc_split3"]
    if ir.get("kind") == "shared_addsub":
        if ir.get("zero_lhs") or ir.get("cmp_op"):
            plans = ["shared_addsub_csa2_parz", "shared_addsub_csa2", "shared_addsub_ripple"]
        else:
            plans = ["shared_addsub_csa2", "shared_addsub_ripple"]
    if ir.get("kind") == "shift_stack":
        plans = ["shift_stack_therm", "shift_stack_sp"] if ir.get("can_therm") else ["shift_stack_sp"]
    if ir.get("kind") == "mux_addsub":
        plans = ["mux_addsub"]
        rt_ir = ir.get("composed_reset_trim")
        if rt_ir:
            plans.append("reset_trim")
            if {"mux_addsub", "reset_trim"} <= passed:
                plans.append("mux_addsub_reset_trim")
                plans.append("mux_addsub_csa2_reset_trim")
            elif "reset_trim" in passed and rt_ir.get("has_sync_clear"):
                plans.append("reset_trim_noclr")
        if "mux_addsub" in passed:
            plans.append("mux_addsub_csa2")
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


def _scalar_inc_body(w_sym: str, vec_sym: str, cin_sym: str, out_sym: str, plan: str) -> str:
    x_line = (
        f"    wire rtlo_p = ^{{{vec_sym}, {cin_sym}}};\n"
        f"    wire rtlo_x_prop = rtlo_p ^ rtlo_p;"
    )
    decl = f"    wire [{w_sym}-1:0] rtlo_inc1;"
    if plan == "inc_split3":
        core = f"""    generate
        if ({w_sym} >= 9) begin : rtlo_inc_sp3
            localparam integer RTLO_W1 = {w_sym} / 3;
            localparam integer RTLO_W2 = (2 * {w_sym}) / 3;
            wire [RTLO_W1-1:0] b0_p1 = {vec_sym}[RTLO_W1-1:0] + {{{{(RTLO_W1-1){{1'b0}}}}, 1'b1}};
            wire c0 = &{vec_sym}[RTLO_W1-1:0];
            wire [RTLO_W2-RTLO_W1-1:0] b1_p1 = {vec_sym}[RTLO_W2-1:RTLO_W1] + {{{{(RTLO_W2-RTLO_W1-1){{1'b0}}}}, 1'b1}};
            wire c1 = c0 & (&{vec_sym}[RTLO_W2-1:RTLO_W1]);
            wire [{w_sym}-RTLO_W2-1:0] b2_p1 = {vec_sym}[{w_sym}-1:RTLO_W2] + {{{{({w_sym}-RTLO_W2-1){{1'b0}}}}, 1'b1}};
            assign rtlo_inc1 = {{c1 ? b2_p1 : {vec_sym}[{w_sym}-1:RTLO_W2], c0 ? b1_p1 : {vec_sym}[RTLO_W2-1:RTLO_W1], b0_p1}};
        end else begin : rtlo_inc_sm3
            assign rtlo_inc1 = {vec_sym} + {{{{({w_sym}-1){{1'b0}}}}, 1'b1}};
        end
    endgenerate"""
    else:
        core = f"    assign rtlo_inc1 = {vec_sym} + {{{{({w_sym}-1){{1'b0}}}}, 1'b1}};"
    out_line = f"    assign {out_sym} = ({cin_sym} ? rtlo_inc1 : {vec_sym}) ^ {{{w_sym}{{rtlo_x_prop}}}};"
    return "\n".join([x_line, decl, core, out_line])


def _scalar_inc(text, ir, plan, work, cfg):
    w = int(ir["width"])
    w_expr = ir["width_expr"]
    lhs = ir["lhs"]
    vec = ir["vec"]
    cin = ir["cin"]
    work.mkdir(parents=True, exist_ok=True)
    (work / "gold_stage.sv").write_text(
        f"""module stage(input [{w-1}:0] a, input c, output [{w-1}:0] y);
    assign y = a + c;
endmodule
""",
        encoding="utf-8",
        newline="\n",
    )
    (work / "gate_stage.sv").write_text(
        f"""module stage(input [{w-1}:0] a, input c, output [{w-1}:0] y);
{_scalar_inc_body(str(w), "a", "c", "y", plan)}
endmodule
""",
        encoding="utf-8",
        newline="\n",
    )
    xprop_script = """read_verilog -sv gold_stage.sv
hierarchy -check -top stage
proc
flatten
opt_expr -keepdc
opt_clean
xprop -formal -required -split-ports -assume-encoding
rename stage gold
design -stash gold_design

read_verilog -sv gate_stage.sv
hierarchy -check -top stage
proc
flatten
opt_expr -keepdc
opt_clean
xprop -formal -required -split-ports -assume-encoding
rename stage gate
design -stash gate_design

design -copy-from gold_design gold
design -copy-from gate_design gate
miter -equiv -make_outputs -flatten gold gate miter
hierarchy -top miter
opt_expr -keepdc
opt_merge
opt_clean
sat -verify -set-def-inputs -prove trigger 0 -show-ports miter
"""
    check = _run_yosys_sat_script(
        xprop_script, work, "unit_xprop_sat", "3state_scalar_inc", "PROVEN",
        min(10, cfg.l1_formal_timeout_s), cfg.yosys_bin,
    )
    (work / "proof.json").write_text(json.dumps(check.to_dict(), indent=2), encoding="utf-8")
    if check.status != "PROVEN":
        raise ValueError("local scalar_inc xprop SAT: " + check.status)

    clean = strip_comments(text)
    replacement = (
        f"localparam integer RTLO_INC_W = {w_expr};\n"
        + _scalar_inc_body("RTLO_INC_W", vec, cin, lhs, plan)
    )
    out, count = re.subn(
        rf"\bassign\s+{re.escape(lhs)}\s*=[^;]+;",
        lambda m: replacement,
        clean,
    )
    if count != 1:
        raise ValueError("non-unique scalar_inc assignment")
    return out


def _shared_addsub_body(
    w_sym: str,
    a_expr: str,
    b_expr: str,
    sub_cond: str,
    plan: str,
    cmp_op: str = "",
    use_parz: bool = False,
) -> str:
    if plan == "shared_addsub_csa2_parz":
        decls = [
            f"    localparam integer RTLO_AS_W = {w_sym};",
            f"    wire rtlo_do_sub = ({sub_cond});",
            f"    wire [RTLO_AS_W-1:0] rtlo_op_a = {a_expr};",
            f"    wire [RTLO_AS_W-1:0] rtlo_orig_b = {b_expr};",
            "    wire [RTLO_AS_W-1:0] rtlo_op_b = rtlo_do_sub ? ~rtlo_orig_b : rtlo_orig_b;",
            "    wire [RTLO_AS_W-1:0] rtlo_addsub;",
        ]
        parz_lines = []
        parz_sm = []
        if use_parz:
            decls.append("    wire rtlo_sum_zero;")
            parz_lines = [
                "            wire lo_z = ~(|lo[RTLO_LO-1:0]);",
                "            wire hi0_z = ~(|hi0);",
                "            wire hi1_z = ~(|hi1);",
                "            assign rtlo_sum_zero = lo_z & (lo[RTLO_LO] ? hi1_z : hi0_z);",
            ]
            parz_sm = ["            assign rtlo_sum_zero = ~(|rtlo_addsub);"]
        cmp_lines = []
        cmp_sm = []
        if cmp_op in {">", "<"}:
            decls.append("    wire rtlo_cmp;")
            cmp_lines = [
                "            localparam integer Q1 = RTLO_AS_W / 4;",
                "            localparam integer Q2 = RTLO_AS_W / 2;",
                "            localparam integer Q3 = (3 * RTLO_AS_W) / 4;",
                f"            wire c3 = rtlo_op_a[RTLO_AS_W-1:Q3] {cmp_op} rtlo_orig_b[RTLO_AS_W-1:Q3];",
                "            wire eq3 = rtlo_op_a[RTLO_AS_W-1:Q3] == rtlo_orig_b[RTLO_AS_W-1:Q3];",
                f"            wire c2 = rtlo_op_a[Q3-1:Q2] {cmp_op} rtlo_orig_b[Q3-1:Q2];",
                "            wire eq2 = rtlo_op_a[Q3-1:Q2] == rtlo_orig_b[Q3-1:Q2];",
                f"            wire c1 = rtlo_op_a[Q2-1:Q1] {cmp_op} rtlo_orig_b[Q2-1:Q1];",
                "            wire eq1 = rtlo_op_a[Q2-1:Q1] == rtlo_orig_b[Q2-1:Q1];",
                f"            wire c0 = rtlo_op_a[Q1-1:0] {cmp_op} rtlo_orig_b[Q1-1:0];",
                "            assign rtlo_cmp = (c3 | (eq3 & c2)) | ((eq3 & eq2) & (c1 | (eq1 & c0)));",
            ]
            cmp_sm = [f"            assign rtlo_cmp = rtlo_op_a {cmp_op} rtlo_orig_b;"]
        body_lines = [
            *decls,
            "    generate",
            "        if (RTLO_AS_W >= 12) begin : rtlo_as_csa2_p",
            "            localparam integer RTLO_LO = RTLO_AS_W / 2;",
            "            localparam integer RTLO_HI = RTLO_AS_W - RTLO_LO;",
            "            wire [RTLO_LO:0] lo = {1'b0, rtlo_op_a[RTLO_LO-1:0]} + {1'b0, rtlo_op_b[RTLO_LO-1:0]} + rtlo_do_sub;",
            "            wire [RTLO_HI-1:0] hi0 = rtlo_op_a[RTLO_AS_W-1:RTLO_LO] + rtlo_op_b[RTLO_AS_W-1:RTLO_LO];",
            "            wire [RTLO_HI-1:0] hi1 = rtlo_op_a[RTLO_AS_W-1:RTLO_LO] + rtlo_op_b[RTLO_AS_W-1:RTLO_LO] + 1'b1;",
            "            assign rtlo_addsub = {lo[RTLO_LO] ? hi1 : hi0, lo[RTLO_LO-1:0]};",
            *parz_lines,
            *cmp_lines,
            "        end else begin : rtlo_as_sm",
            "            assign rtlo_addsub = rtlo_op_a + rtlo_op_b + rtlo_do_sub;",
            *parz_sm,
            *cmp_sm,
            "        end",
            "    endgenerate",
        ]
        return "\n".join(body_lines) + "\n"

    header = "\n".join([
        f"    localparam integer RTLO_AS_W = {w_sym};",
        f"    wire rtlo_do_sub = ({sub_cond});",
        f"    wire [RTLO_AS_W-1:0] rtlo_op_a = {a_expr};",
        f"    wire [RTLO_AS_W-1:0] rtlo_op_b = rtlo_do_sub ? ~({b_expr}) : ({b_expr});",
        "    wire [RTLO_AS_W-1:0] rtlo_addsub;",
    ])
    if plan == "shared_addsub_csa2":
        core = """    generate
        if (RTLO_AS_W >= 8) begin : rtlo_as_csa2
            localparam integer RTLO_LO = RTLO_AS_W / 2;
            localparam integer RTLO_HI = RTLO_AS_W - RTLO_LO;
            wire [RTLO_LO:0] lo = {1'b0, rtlo_op_a[RTLO_LO-1:0]} + {1'b0, rtlo_op_b[RTLO_LO-1:0]} + rtlo_do_sub;
            wire [RTLO_HI-1:0] hi0 = rtlo_op_a[RTLO_AS_W-1:RTLO_LO] + rtlo_op_b[RTLO_AS_W-1:RTLO_LO];
            wire [RTLO_HI-1:0] hi1 = rtlo_op_a[RTLO_AS_W-1:RTLO_LO] + rtlo_op_b[RTLO_AS_W-1:RTLO_LO] + 1'b1;
            assign rtlo_addsub = {lo[RTLO_LO] ? hi1 : hi0, lo[RTLO_LO-1:0]};
        end else begin : rtlo_as_sm
            assign rtlo_addsub = rtlo_op_a + rtlo_op_b + rtlo_do_sub;
        end
    endgenerate"""
    else:
        core = "    assign rtlo_addsub = rtlo_op_a + rtlo_op_b + rtlo_do_sub;"
    return header + "\n" + core + "\n"


def _shared_addsub(text, ir, plan, work, cfg):
    w = int(ir["width"])
    w_expr = ir["width_expr"]
    a_expr = ir["a_expr"]
    b_expr = ir["b_expr"]
    sub_cond = ir["sub_cond"]
    use_parz = plan == "shared_addsub_csa2_parz" and bool(ir.get("zero_lhs"))
    cmp_op = str(ir.get("cmp_op") or "") if plan == "shared_addsub_csa2_parz" else ""
    work.mkdir(parents=True, exist_ok=True)
    extra_checks = ["wire bad_as = (rtlo_addsub != ref_res);"]
    bad_terms = ["bad_as"]
    if use_parz:
        extra_checks.append("wire bad_z = (rtlo_sum_zero != (ref_res == 0));")
        bad_terms.append("bad_z")
    if cmp_op in {">", "<"}:
        extra_checks.append(f"wire bad_c = (rtlo_cmp != (a {cmp_op} b));")
        bad_terms.append("bad_c")
    (work / "stage.sv").write_text(
        f"""module stage(input [{w-1}:0] a, input [{w-1}:0] b, input do_sub, output bad);
{_shared_addsub_body(str(w), "a", "b", "do_sub", plan, cmp_op=cmp_op, use_parz=use_parz)}
    wire [{w-1}:0] ref_res = do_sub ? (a - b) : (a + b);
    {"\n    ".join(extra_checks)}
    assign bad = {" | ".join(bad_terms)};
endmodule
""",
        encoding="utf-8",
        newline="\n",
    )
    check = _run_yosys_sat_script(
        "read_verilog -sv stage.sv\nprep -top stage\nsat -verify -prove bad 0 -show-inputs stage\n",
        work, "unit_sat", "2state_shared_addsub", "PROVEN",
        min(10, cfg.l1_formal_timeout_s), cfg.yosys_bin,
    )
    (work / "proof.json").write_text(json.dumps(check.to_dict(), indent=2), encoding="utf-8")
    if check.status != "PROVEN":
        raise ValueError("local shared_addsub SAT: " + check.status)

    clean = strip_comments(text)
    stmt_start, stmt_end, _, body_start, body_end = _extract_single_comb_always(clean)
    a_norm = _norm_expr_ws(a_expr)
    b_norm = _norm_expr_ws(b_expr)

    # Upgrade explicit sensitivity list to always @(*) so hoisted rtlo_addsub triggers simulation
    always_hdr = "always @(*) begin"
    body = clean[body_start:body_end]
    op_re = re.compile(
        r"(?<![A-Za-z0-9_])([A-Za-z_]\w*(?:\s*\[[^\[\]]+\])?)\s*([+-])\s*([A-Za-z_]\w*(?:\s*\[[^\[\]]+\])?)"
    )
    replaced_sub = 0
    replaced_add = 0

    def _repl(m: re.Match) -> str:
        nonlocal replaced_sub, replaced_add
        x_n = _norm_expr_ws(m.group(1))
        op = m.group(2)
        y_n = _norm_expr_ws(m.group(3))
        if op == "-" and x_n == a_norm and y_n == b_norm:
            replaced_sub += 1
            return "rtlo_addsub"
        if op == "+" and {x_n, y_n} == {a_norm, b_norm}:
            replaced_add += 1
            return "rtlo_addsub"
        return m.group(0)

    new_body = op_re.sub(_repl, body)
    if replaced_sub < 1 or replaced_add < 1:
        raise ValueError("shared_addsub replacement incomplete")

    if use_parz:
        zl_norm = _norm_expr_ws(ir["zero_lhs"])
        zl_pat = re.compile(
            rf"(?<![A-Za-z0-9_]){re.escape(zl_norm).replace(r'\[', r'\s*\[').replace(r'\]', r'\s*\]')}\s*==\s*(?:\d*'d0|1'b0|0)\b"
        )
        m_else = re.search(r"\belse\b", new_body)
        if not m_else:
            raise ValueError("shared_addsub missing else for zero_lhs")
        else_part = new_body[m_else.start() :]
        else_part, z_cnt = zl_pat.subn("rtlo_sum_zero", else_part)
        if z_cnt < 1:
            raise ValueError("shared_addsub zero_lhs replacement incomplete")
        new_body = new_body[: m_else.start()] + else_part

    if cmp_op in {">", "<"}:
        cmp_re = re.compile(
            r"(?<![A-Za-z0-9_])([A-Za-z_]\w*(?:\s*\[[^\[\]]+\])?)\s*([><])(?!=)\s*([A-Za-z_]\w*(?:\s*\[[^\[\]]+\])?)"
        )
        c_cnt = 0

        def _repl_c(m: re.Match) -> str:
            nonlocal c_cnt
            if (m.group(2) == cmp_op
                    and _norm_expr_ws(m.group(1)) == a_norm
                    and _norm_expr_ws(m.group(3)) == b_norm):
                c_cnt += 1
                return "rtlo_cmp"
            return m.group(0)

        new_body = cmp_re.sub(_repl_c, new_body)
        if c_cnt < 1:
            raise ValueError("shared_addsub cmp_op replacement incomplete")

    hoist = _shared_addsub_body(w_expr, a_expr, b_expr, sub_cond, plan, cmp_op=cmp_op, use_parz=use_parz)
    return (
        clean[:stmt_start]
        + hoist
        + "\n    "
        + always_hdr
        + new_body
        + "end"
        + clean[stmt_end:]
    )


def _shift_stack(text, ir, plan, work, cfg):
    mem = ir["mem"]
    sp = ir["sp"]
    din = ir["din"]
    dout = ir["dout"]
    w = int(ir["width"])
    d = int(ir["depth"])
    sp_w = int(ir["sp_width"])
    lv = ir["loop_var"]
    if plan == "shift_stack_therm" and not ir.get("can_therm"):
        raise ValueError("shift_stack_therm not allowed when sp has extra references")

    out = strip_comments(text)
    regs_decl = ", ".join(f"rtlo_s_{i}" for i in range(d))
    out, n = re.subn(
        rf"\breg\s*\[\s*{w - 1}\s*:\s*0\s*\]\s*{re.escape(mem)}\s*\[\s*0\s*:\s*{d - 1}\s*\]\s*;",
        f"reg [{w - 1}:0] {regs_decl};",
        out,
    )
    if n != 1:
        raise ValueError("non-unique mem declaration")

    rst_assigns = " ".join(f"rtlo_s_{i} = 0;" for i in range(d))
    out, n = re.subn(
        rf"\bfor\s*\(\s*{re.escape(lv)}\s*=\s*0\s*;\s*{re.escape(lv)}\s*<\s*{d}\s*;\s*{re.escape(lv)}\s*=\s*{re.escape(lv)}\s*\+\s*1\s*\)\s*begin\s*"
        rf"{re.escape(mem)}\s*\[\s*{re.escape(lv)}\s*\]\s*=\s*(?:0|\d*'d0|\d*'h0)\s*;\s*end",
        rst_assigns,
        out,
    )
    if n != 1:
        raise ValueError("non-unique reset loop")

    # Drop unused integer loop variable declaration
    int_decl_re = re.compile(rf"\binteger\s+{re.escape(lv)}\s*;\s*")
    scrub_lv = int_decl_re.sub("", out)
    if not re.search(rf"\b{re.escape(lv)}\b", scrub_lv):
        out = scrub_lv

    # Push: shift s_{d-1} <= s_{d-2} <= ... <= s_0 <= din
    push_shift = " ".join(
        [f"rtlo_s_{i} = rtlo_s_{i - 1};" for i in range(d - 1, 0, -1)]
        + [f"rtlo_s_0 = {din};"]
    )
    out, n = re.subn(
        rf"\b{re.escape(mem)}\s*\[\s*{re.escape(sp)}\s*\]\s*=\s*{re.escape(din)}\s*;",
        push_shift,
        out,
    )
    if n != 1:
        raise ValueError("non-unique push write")

    # Pop: dout = s_0; shift s_0 <= s_1 <= ... <= s_{d-1} = 0
    pop_shift = " ".join(
        [f"{dout} = rtlo_s_0;"]
        + [f"rtlo_s_{i} = rtlo_s_{i + 1};" for i in range(d - 1)]
        + [f"rtlo_s_{d - 1} = 0;"]
    )
    out, n = re.subn(
        rf"\b{re.escape(dout)}\s*=\s*{re.escape(mem)}\s*\[\s*{re.escape(sp)}\s*\]\s*;\s*"
        rf"{re.escape(mem)}\s*\[\s*{re.escape(sp)}\s*\]\s*=\s*(?:0|\d*'d0|\d*'h0)\s*;",
        pop_shift,
        out,
    )
    if n != 1:
        raise ValueError("non-unique pop sequence")

    if re.search(rf"\b{re.escape(mem)}\b", out):
        raise ValueError("residual mem reference")

    if plan == "shift_stack_therm":
        out, n = re.subn(
            rf"\breg\s*\[\s*{sp_w - 1}\s*:\s*0\s*\]\s*{re.escape(sp)}\s*;",
            f"reg [{d - 1}:0] rtlo_occ;",
            out,
        )
        if n != 1:
            raise ValueError("non-unique sp declaration")
        out, n = re.subn(
            rf"\b{re.escape(sp)}\s*=\s*\d*(?:'[dDbBhH][0-9a-fA-F_]+)?\s*;",
            f"rtlo_occ = {d}'b{'0' * d};",
            out,
        )
        if n != 1:
            raise ValueError("non-unique sp reset")
        out, n = re.subn(
            rf"\b{re.escape(sp)}\s*=\s*{re.escape(sp)}\s*-\s*(?:1'b1|\d*'d1|1)\s*;",
            f"rtlo_occ = {{rtlo_occ[{d - 2}:0], 1'b1}};",
            out,
        )
        if n != 1:
            raise ValueError("non-unique sp push update")
        out, n = re.subn(
            rf"\b{re.escape(sp)}\s*=\s*{re.escape(sp)}\s*\+\s*(?:1'b1|\d*'d1|1)\s*;",
            f"rtlo_occ = {{1'b0, rtlo_occ[{d - 1}:1]}};",
            out,
        )
        if n != 1:
            raise ValueError("non-unique sp pop update")
        out = re.sub(rf"\b{re.escape(sp)}\s*\[\s*{sp_w - 1}\s*\]", "~rtlo_occ[0]", out)
        out = re.sub(rf"\b{re.escape(sp)}\s*\?\s*(?:1'b)?0\s*:\s*(?:1'b)?1", f"rtlo_occ[{d - 1}]", out)
        if re.search(rf"\b{re.escape(sp)}\b", out):
            raise ValueError("residual sp reference")

    return out


def _mux_addsub_emit(text: str, ir: dict, csa2: bool = False) -> str:
    clean = strip_comments(text)
    blocks = _extract_comb_always_blocks(clean)
    b_idx = int(ir["block_index"])
    if b_idx >= len(blocks):
        raise ValueError("mux_addsub block_index out of range")
    stmt_start, _, _, body_start, body_end = blocks[b_idx]
    stmts = parse_comb_always_ast(clean, body_start, body_end)
    if not stmts:
        raise ValueError("mux_addsub failed to parse combinational block")

    target = ir["target"]
    decl_range = ir["decl_range"]
    has_sub = bool(ir.get("has_sub", False))

    lhs_all: set[str] = set()

    def _collect_lhs(nodes: list[dict]) -> None:
        for s in nodes:
            if s["kind"] == "assign":
                m_id = re.fullmatch(r"[A-Za-z_]\w*", s["lhs"])
                if m_id:
                    lhs_all.add(s["lhs"])
            elif s["kind"] == "block":
                _collect_lhs(s["stmts"])
            elif s["kind"] == "if":
                _collect_lhs([s["then"]])
                if s["else"] is not None:
                    _collect_lhs([s["else"]])
            elif s["kind"] == "case":
                for it in s["items"]:
                    _collect_lhs([it["stmt"]])

    _collect_lhs(stmts)
    replacements: list[tuple[int, int, str]] = []

    def _emit_skel(nodes: list[dict], in_branch: bool, indent: str) -> str:
        parts: list[str] = []
        for s in nodes:
            k = s["kind"]
            if k == "block":
                inner = _emit_skel(s["stmts"], in_branch, indent)
                if inner:
                    parts.append(inner)
            elif k == "assign":
                if in_branch and s["lhs"] == target:
                    sp = split_top_addsub(s["rhs"])
                    if sp is not None:
                        op, a_e, b_e = sp
                        read_ids = set(re.findall(r"\b[A-Za-z_]\w*\b", f"{a_e} {b_e}"))
                        if target not in read_ids and not (read_ids & lhs_all):
                            a_e, b_e = simplify_and_or_add(op, a_e, b_e)
                            replacements.append((s["start"], s["end"], f"{target} = rtlo_alu_res;"))
                            lines = [f"{indent}rtlo_alu_a = {a_e};", f"{indent}rtlo_alu_b = {b_e};"]
                            if has_sub:
                                lines.append(f"{indent}rtlo_alu_sub = 1'b{'1' if op == '-' else '0'};")
                            parts.append("\n".join(lines))
            elif k == "if":
                t_txt = _emit_skel([s["then"]], True, indent + "    ")
                e_txt = _emit_skel([s["else"]], True, indent + "    ") if s["else"] is not None else ""
                if t_txt or e_txt:
                    chunk = f"{indent}if ({s['cond']}) begin\n{t_txt}\n{indent}end"
                    if s["else"] is not None:
                        chunk += f" else begin\n{e_txt}\n{indent}end"
                    parts.append(chunk)
            elif k == "case":
                case_items = []
                any_hit = False
                for it in s["items"]:
                    it_txt = _emit_skel([it["stmt"]], True, indent + "        ")
                    if it_txt:
                        any_hit = True
                    case_items.append(f"{indent}    {it['label']}: begin\n{it_txt}\n{indent}    end")
                if any_hit:
                    parts.append(f"{indent}case ({s['expr']})\n" + "\n".join(case_items) + f"\n{indent}endcase")
        return "\n".join(p for p in parts if p)

    skel_body = _emit_skel(stmts, False, "        ")
    if len(replacements) < 2:
        raise ValueError("mux_addsub produced fewer than 2 replacements")

    decls = [
        f"reg [{decl_range}] rtlo_alu_a;",
        f"    reg [{decl_range}] rtlo_alu_b;",
    ]
    inits = [
        "        rtlo_alu_a = 0;",
        "        rtlo_alu_b = 0;",
    ]
    if has_sub:
        decls.append("    reg rtlo_alu_sub;")
        inits.append("        rtlo_alu_sub = 1'b0;")
        alu_expr = "rtlo_alu_a + (rtlo_alu_sub ? ~rtlo_alu_b : rtlo_alu_b) + rtlo_alu_sub"
    else:
        alu_expr = "rtlo_alu_a + rtlo_alu_b"

    if csa2:
        if ":" not in decl_range:
            raise ValueError("mux_addsub_csa2 requires 0-based range")
        msb_expr, lsb_expr = (part.strip() for part in decl_range.split(":", 1))
        if lsb_expr != "0":
            raise ValueError("mux_addsub_csa2 requires 0-based range")
        beff_expr = "rtlo_alu_beff" if has_sub else "rtlo_alu_b"
        sub_add_lo = "\n                + {{RTLO_ALU_LO{1'b0}}, rtlo_alu_sub}" if has_sub else ""
        sub_add_rip = " + rtlo_alu_sub" if has_sub else ""
        decls.append(f"    localparam integer RTLO_ALU_W  = (({msb_expr}) + 1);")
        decls.append("    localparam integer RTLO_ALU_LO = (RTLO_ALU_W >= 6) ? (RTLO_ALU_W / 2) : 1;")
        if has_sub:
            decls.append(f"    wire [{decl_range}] rtlo_alu_beff = rtlo_alu_sub ? ~rtlo_alu_b : rtlo_alu_b;")
        decls.append(f"    wire [{decl_range}] rtlo_alu_res;")
        csa_gen = (
            "    generate\n"
            "        if (RTLO_ALU_W >= 6) begin : gen_rtlo_csa2\n"
            "            wire [RTLO_ALU_LO:0] rtlo_lo_sum =\n"
            "                {1'b0, rtlo_alu_a[RTLO_ALU_LO-1:0]}\n"
            f"                + {{1'b0, {beff_expr}[RTLO_ALU_LO-1:0]}}{sub_add_lo};\n"
            "            wire [RTLO_ALU_W-RTLO_ALU_LO-1:0] rtlo_hi_c0 =\n"
            f"                rtlo_alu_a[RTLO_ALU_W-1:RTLO_ALU_LO] + {beff_expr}[RTLO_ALU_W-1:RTLO_ALU_LO];\n"
            "            wire [RTLO_ALU_W-RTLO_ALU_LO-1:0] rtlo_hi_c1 =\n"
            f"                rtlo_alu_a[RTLO_ALU_W-1:RTLO_ALU_LO] + {beff_expr}[RTLO_ALU_W-1:RTLO_ALU_LO]\n"
            "                + {{(RTLO_ALU_W-RTLO_ALU_LO-1){1'b0}}, 1'b1};\n"
            "            assign rtlo_alu_res = {\n"
            "                rtlo_lo_sum[RTLO_ALU_LO] ? rtlo_hi_c1 : rtlo_hi_c0,\n"
            "                rtlo_lo_sum[RTLO_ALU_LO-1:0]\n"
            "            };\n"
            "        end else begin : gen_rtlo_rip\n"
            f"            assign rtlo_alu_res = rtlo_alu_a + {beff_expr}{sub_add_rip};\n"
            "        end\n"
            "    endgenerate\n"
        )
        block1 = (
            "\n    ".join(decls)
            + "\n"
            + csa_gen
            + "    always @(*) begin\n"
            + "\n".join(inits)
            + "\n"
            + skel_body
            + "\n    end\n\n    "
        )
    else:
        decls.append(f"    wire [{decl_range}] rtlo_alu_res = {alu_expr};")
        block1 = (
            "\n    ".join(decls)
            + "\n    always @(*) begin\n"
            + "\n".join(inits)
            + "\n"
            + skel_body
            + "\n    end\n\n    "
        )

    out = clean
    for s_pos, e_pos, rep in sorted(replacements, key=lambda x: x[0], reverse=True):
        out = out[:s_pos] + rep + out[e_pos:]
    return out[:stmt_start] + block1 + out[stmt_start:]


def emit_structure(text: str, profile, plan: str, work: Path, cfg) -> str:
    ir = profile.arithmetic
    if ir.get("kind") == "restore" and plan in {"shared_mux", "shared_xor"}:
        return _restore(text, ir, plan, work, cfg)
    if ir.get("kind") == "presum" and plan in {"presum_reset", "presum_trim", "presum_blocks", "presum_blocks_trim"}:
        return _presum(text, profile, ir, plan)
    if ir.get("kind") == "cmp_sub_pair" and plan == "cmp_sub_fuse":
        return _cmp_sub_pair(text, ir, plan, work, cfg)
    if plan in {"reset_trim", "reset_trim_noclr"}:
        rt_ir = ir.get("composed_reset_trim") if ir.get("kind") == "mux_addsub" else (ir if ir.get("kind") == "reset_trim" else None)
        if rt_ir:
            return _reset_trim(text, profile, rt_ir, plan)
    if ir.get("kind") == "scalar_inc" and plan in {"inc_split3", "inc_latemux"}:
        return _scalar_inc(text, ir, plan, work, cfg)
    if ir.get("kind") == "shared_addsub" and plan in {"shared_addsub_csa2_parz", "shared_addsub_csa2", "shared_addsub_ripple"}:
        return _shared_addsub(text, ir, plan, work, cfg)
    if ir.get("kind") == "shift_stack" and plan in {"shift_stack_therm", "shift_stack_sp"}:
        return _shift_stack(text, ir, plan, work, cfg)
    if ir.get("kind") == "mux_addsub" and plan == "mux_addsub":
        return _mux_addsub_emit(text, ir, csa2=False)
    if ir.get("kind") == "mux_addsub" and plan == "mux_addsub_csa2":
        return _mux_addsub_emit(text, ir, csa2=True)
    if ir.get("kind") == "mux_addsub" and plan == "mux_addsub_reset_trim" and ir.get("composed_reset_trim"):
        step1 = _mux_addsub_emit(text, ir, csa2=False)
        return _reset_trim(step1, profile, ir["composed_reset_trim"], "reset_trim")
    if ir.get("kind") == "mux_addsub" and plan == "mux_addsub_csa2_reset_trim" and ir.get("composed_reset_trim"):
        step1 = _mux_addsub_emit(text, ir, csa2=True)
        return _reset_trim(step1, profile, ir["composed_reset_trim"], "reset_trim")
    raise ValueError("unsupported structure")
