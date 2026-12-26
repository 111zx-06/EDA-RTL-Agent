"""L2 universal 4-state auto-TB simulator with 5 anti-fake-PASS liveness assertions and global t_min diff."""

from __future__ import annotations

import re
import subprocess
import time
from pathlib import Path
from typing import Any

from src.utils.config import AppConfig, load_config
from src.utils.schemas import RTLProfile, SignalConfidence, SubcheckResult, VerificationStatus


def _safe_tb_ident(base: str, reserved: set[str]) -> str:
    """Return a collision-safe `__rtlo_`-prefixed testbench identifier."""
    cand = f"__rtlo_{base}"
    if cand not in reserved:
        reserved.add(cand)
        return cand
    idx = 1
    while f"{cand}_{idx}" in reserved:
        idx += 1
    chosen = f"{cand}_{idx}"
    reserved.add(chosen)
    return chosen


def parse_vcd_scope(
    vcd_path: Path, instance: str = "dut"
) -> tuple[dict[str, list[tuple[int, str]]], int]:
    """Parse VCD value changes inside the target DUT instance scope."""
    events: dict[str, list[tuple[int, str]]] = {}
    aliases: dict[str, list[tuple[str, int]]] = {}
    scope: list[str] = []
    dut_scope: tuple[str, ...] | None = None
    in_defs = True
    cur_time = 0
    end_time = 0

    with vcd_path.open(encoding="utf-8", errors="replace") as fh:
        for raw in fh:
            line = raw.strip()
            if not line:
                continue
            if in_defs:
                parts = line.split()
                if line.startswith("$scope "):
                    scope.append(parts[2])
                elif line.startswith("$upscope"):
                    if scope:
                        scope.pop()
                elif line.startswith("$enddefinitions"):
                    in_defs = False
                elif line.startswith("$var ") and scope and scope[-1] == instance:
                    if dut_scope is not None and dut_scope != tuple(scope):
                        raise ValueError(f"Ambiguous VCD instance '{instance}'")
                    dut_scope = tuple(scope)
                    width = int(parts[2])
                    code = parts[3]
                    name = re.sub(r"\[.*\]$", "", parts[4])
                    aliases.setdefault(code, []).append((name, width))
                    events.setdefault(name, [])
                continue

            if line.startswith("#"):
                cur_time = int(line[1:])
                end_time = max(end_time, cur_time)
            elif line[0] in "01xXzZ":
                val = line[0].lower()
                code = line[1:].strip()
                for name, _ in aliases.get(code, ()):
                    ev = events[name]
                    if not ev or ev[-1][1] != val:
                        ev.append((cur_time, val))
            elif line[0] in "bB":
                parts = line[1:].split()
                if len(parts) < 2:
                    continue
                raw_bits = parts[0].lower()
                code = parts[1]
                for name, width in aliases.get(code, ()):
                    if len(raw_bits) < width:
                        pad = raw_bits[0] if raw_bits[0] in "xz" else "0"
                        bits = pad * (width - len(raw_bits)) + raw_bits
                    else:
                        bits = raw_bits[-width:]
                    ev = events[name]
                    if not ev or ev[-1][1] != bits:
                        ev.append((cur_time, bits))
    return events, end_time


def val_at(ev_list: list[tuple[int, str]], ts: int) -> str | None:
    val = None
    for t, v in ev_list:
        if t <= ts:
            val = v
        else:
            break
    return val


def check_vcd_liveness(
    events: dict[str, list[tuple[int, str]]],
    end_time: int,
    profile: RTLProfile,
    min_edges: int = 20,
    min_active_cycles: int = 20,
    min_input_toggle_ratio: float = 0.5,
) -> tuple[bool, dict[str, Any], list[str]]:
    """5 mandatory anti-fake-PASS liveness assertions on Gold VCD trace."""
    failures: list[str] = []
    stats: dict[str, Any] = {"end_time": end_time}

    if end_time <= 0:
        return False, stats, ["Empty VCD trace (end_time=0)"]

    clk_names = {c.name for c in profile.clocks}
    rst_names = {r.name for r in profile.resets}

    # 1. Clock active-edge count (sequential only)
    active_edge_times: list[int] = []
    if profile.is_sequential and profile.clocks:
        clk_edge_counts: dict[str, int] = {}
        for clk in profile.clocks:
            ev = events.get(clk.name, [])
            edges: list[int] = []
            prev: str | None = None
            for t, v in ev:
                if clk.posedge and prev == "0" and v == "1":
                    edges.append(t)
                elif (not clk.posedge) and prev == "1" and v == "0":
                    edges.append(t)
                prev = v
            clk_edge_counts[clk.name] = len(edges)
            if not active_edge_times:
                active_edge_times = edges
            if len(edges) < min_edges:
                failures.append(f"Clock '{clk.name}' active edges={len(edges)} < {min_edges}")
        stats["clk_edges"] = clk_edge_counts

    # 2. Reset assertion & release check
    reset_release_time = 0
    if profile.is_sequential and profile.resets:
        rst_stats: dict[str, Any] = {}
        for rst in profile.resets:
            ev = events.get(rst.name, [])
            act_ch = "1" if rst.active_high else "0"
            inact_ch = "0" if rst.active_high else "1"
            saw_active = any(v == act_ch for _, v in ev)
            release_t: int | None = None
            for t, v in ev:
                if v == act_ch:
                    saw_active = True
                elif saw_active and v == inact_ch:
                    release_t = t
                    break
            rst_stats[rst.name] = {"saw_active": saw_active, "release_time": release_t}
            if not saw_active:
                failures.append(f"Reset '{rst.name}' never asserted (expected {act_ch})")
            elif release_t is None:
                failures.append(f"Reset '{rst.name}' never released (stuck at {act_ch})")
            else:
                reset_release_time = max(reset_release_time, release_t)
        stats["resets"] = rst_stats

    # 3. Post-reset active cycles (sequential) or stimulus steps (combinational)
    if profile.is_sequential and active_edge_times:
        post_rst_edges = [t for t in active_edge_times if t > reset_release_time]
        stats["post_reset_cycles"] = len(post_rst_edges)
        if len(post_rst_edges) < min_active_cycles:
            failures.append(
                f"Post-reset active clock cycles={len(post_rst_edges)} < {min_active_cycles}"
            )
    elif not profile.is_sequential:
        all_in_ts: set[int] = set()
        for p in profile.input_ports:
            all_in_ts.update(t for t, _ in events.get(p.name, []))
        stats["stimulus_steps"] = len(all_in_ts)
        if len(all_in_ts) < min_active_cycles:
            failures.append(f"Combinational stimulus steps={len(all_in_ts)} < {min_active_cycles}")

    # 4. Input toggle coverage (non-clk, non-rst inputs)
    data_inputs = [p for p in profile.input_ports if p.name not in clk_names and p.name not in rst_names]
    toggled_ports = 0
    untoggled: list[str] = []
    for p in data_inputs:
        ev = events.get(p.name, [])
        distinct_vals = {v for _, v in ev if any(c in "01" for c in v)}
        if len(distinct_vals) >= 2:
            toggled_ports += 1
        else:
            untoggled.append(p.name)
    ratio = (toggled_ports / len(data_inputs)) if data_inputs else 1.0
    stats["input_toggle_ratio"] = round(ratio, 3)
    stats["untoggled_inputs"] = untoggled
    if data_inputs and ratio < min_input_toggle_ratio:
        failures.append(
            f"Input toggle coverage={ratio:.2f} < {min_input_toggle_ratio:.2f} (untoggled: {untoggled[:5]})"
        )

    # 5. Output known-state & post-reset activity check
    any_output_changed = False
    for p in profile.output_ports:
        ev = events.get(p.name, [])
        known_vals = [v for _, v in ev if any(c in "01" for c in v)]
        if not known_vals:
            failures.append(f"Output '{p.name}' never produced a known 0/1 bit")
            continue
        post_vals = {v for t, v in ev if t >= reset_release_time}
        if len(post_vals) >= 2:
            any_output_changed = True
    stats["any_output_changed"] = any_output_changed
    if profile.output_ports and not any_output_changed:
        failures.append("No output port changed value after reset release (possible dead/stuck circuit)")

    return len(failures) == 0, stats, failures


def compare_vcd_four_state_global(
    gold_events: dict[str, list[tuple[int, str]]],
    gold_end: int,
    cand_events: dict[str, list[tuple[int, str]]],
    cand_end: int,
    out_ports: list[str],
    in_ports: list[str],
    clk_period: int = 10,
    lookback: int = 2,
) -> dict[str, Any]:
    """Compare all outputs in strict 4-state and locate GLOBAL earliest mismatch t_min + window snapshot."""
    if not gold_end or gold_end != cand_end:
        return {
            "match": False,
            "error": True,
            "detail": f"Simulation end time mismatch or empty trace (gold={gold_end}, cand={cand_end})",
            "first_diff_time": None,
            "diff_ports": [],
            "window_lines": [],
        }

    # Find per-port earliest mismatch time across ALL outputs
    port_first_diff: dict[str, tuple[int, str | None, str | None]] = {}
    for port in out_ports:
        g_ev = gold_events.get(port)
        c_ev = cand_events.get(port)
        if not g_ev or not c_ev:
            return {
                "match": False,
                "error": True,
                "detail": f"Port '{port}': missing VCD trace",
                "first_diff_time": None,
                "diff_ports": [port],
                "window_lines": [],
            }
        timestamps = sorted({t for t, _ in g_ev} | {t for t, _ in c_ev})
        gi = ci = 0
        gval: str | None = None
        cval: str | None = None
        for t in timestamps:
            while gi < len(g_ev) and g_ev[gi][0] <= t:
                gval = g_ev[gi][1]
                gi += 1
            while ci < len(c_ev) and c_ev[ci][0] <= t:
                cval = c_ev[ci][1]
                ci += 1
            if gval != cval:
                port_first_diff[port] = (t, gval, cval)
                break

    if not port_first_diff:
        return {
            "match": True,
            "error": False,
            "detail": f"4-state VCD match across outputs: {', '.join(out_ports)}",
            "first_diff_time": None,
            "diff_ports": [],
            "window_lines": [],
        }

    # Global earliest mismatch timestamp t_min
    t_min = min(v[0] for v in port_first_diff.values())
    diff_ports = sorted(p for p, (t, _, _) in port_first_diff.items() if t == t_min)

    # Check if any mismatch involves 4-state x/z
    has_xz_diff = any(
        any(ch in "xz" for ch in (port_first_diff[p][1] or "") + (port_first_diff[p][2] or ""))
        for p in diff_ports
    )

    # Build multi-cycle [t_min - 2T, t_min - T, t_min, t_min + T] full I/O snapshot table
    sample_ts = sorted({max(0, t_min - i * clk_period) for i in range(lookback + 1)}
                       | {min(gold_end, t_min + clk_period)})
    window_lines: list[str] = []
    for ts in sample_ts:
        in_snaps = [f"{ip}={val_at(gold_events.get(ip, []), ts)}" for ip in in_ports]
        out_snaps = []
        for dp in diff_ports:
            gv = val_at(gold_events.get(dp, []), ts)
            cv = val_at(cand_events.get(dp, []), ts)
            marker = "*" if gv != cv else ""
            out_snaps.append(f"{dp}:{gv}/{cv}{marker}")
        tag = " <-- FIRST_DIFF" if ts == t_min else ""
        window_lines.append(f"t={ts}: IN[{', '.join(in_snaps)}] | OUT(gold/cand)[{', '.join(out_snaps)}]{tag}")

    xz_inputs: list[str] = []
    xz_input_events: list[str] = []
    all_xz_events: list[tuple[int, str, str]] = []
    for ip in in_ports:
        for t_ev, v_ev in gold_events.get(ip, []):
            if t_ev > t_min:
                break
            if any(ch in "xz" for ch in v_ev):
                all_xz_events.append((t_ev, ip, v_ev))
    all_xz_events.sort(key=lambda item: item[0], reverse=True)
    for t_ev, ip, v_ev in all_xz_events:
        if ip not in xz_inputs:
            xz_inputs.append(ip)
        if len(xz_input_events) < 6:
            xz_input_events.append(f"{ip}={v_ev}@t={t_ev}")

    first_p = diff_ports[0]
    _, gv0, cv0 = port_first_diff[first_p]
    detail = f"Global earliest mismatch at t={t_min} on {diff_ports}: {first_p} gold={gv0} vs cand={cv0}"
    return {
        "match": False,
        "error": False,
        "has_xz_diff": has_xz_diff,
        "has_xz_input": bool(xz_inputs),
        "xz_inputs": xz_inputs,
        "xz_input_events": xz_input_events[:6],
        "detail": detail,
        "first_diff_time": t_min,
        "diff_ports": diff_ports,
        "window_lines": window_lines,
    }


def generate_auto_tb(
    profile: RTLProfile,
    params: dict[str, Any] | None = None,
    random_cycles: int = 350,
    seed: int = 0xDEADBEEF,
) -> str:
    """Generate a universal, bug-free 4-state Verilog testbench with 4-stage stimulus."""
    clk_names = {c.name for c in profile.clocks}
    rst_names = {r.name for r in profile.resets}
    gate_map = {r.gated_by: r.gate_active_high for r in profile.resets if r.gated_by}
    data_inputs = [p for p in profile.input_ports if p.name not in clk_names and p.name not in rst_names]

    decls: list[str] = []
    conns: list[str] = []
    for p in profile.input_ports:
        rng = f"[{p.width - 1}:0] " if p.width > 1 else ""
        sgn = "signed " if p.signed else ""
        decls.append(f"  reg {sgn}{rng}{p.name};")
        conns.append(f"    .{p.name}({p.name})")
    for p in profile.output_ports:
        rng = f"[{p.width - 1}:0] " if p.width > 1 else ""
        sgn = "signed " if p.signed else ""
        decls.append(f"  wire {sgn}{rng}{p.name};")
        conns.append(f"    .{p.name}({p.name})")

    param_ov = ""
    if params:
        ov_items = ", ".join(f".{k}({v})" for k, v in params.items())
        param_ov = f"#({ov_items}) "

    reserved = {profile.top, *(p.name for p in profile.ports)}
    tb_mod = _safe_tb_ident("auto_tb", reserved)
    dut_inst = _safe_tb_ident("dut", reserved)
    rnd_sig = _safe_tb_ident("rnd", reserved)
    rng_fn = _safe_tb_ident("next_random", reserved)
    rng_val = _safe_tb_ident("val", reserved)
    rng_x = _safe_tb_ident("x", reserved)
    tick_task = _safe_tb_ident("tick", reserved)
    loop_k = _safe_tb_ident("k", reserved)

    def _rand_expr(width: int) -> str:
        if width <= 32:
            return f"{rnd_sig}[{width - 1}:0]"
        chunks = []
        rem = width
        while rem > 0:
            take = min(32, rem)
            chunks.append(f"{rnd_sig}[{take - 1}:0]")
            rem -= take
        return "{" + ", ".join(chunks) + "}"

    def _corner_expr(width: int, idx: int) -> str:
        if width == 1:
            return "1'b0" if (idx % 2 == 0) else "1'b1"
        if idx == 0:
            return f"{width}'d0"
        if idx == 1:
            return f"{{{width}{{1'b1}}}}"
        if idx == 2:
            return f"{{1'b1, {{{width - 1}{{1'b0}}}}}}"
        if idx == 3:
            return f"{{1'b0, {{{width - 1}{{1'b1}}}}}}"
        if idx == 4:
            return f"{width}'d1"
        if idx == 5:
            return f"{width}'d2"
        if idx == 6:
            return f"{{{width}{{1'b0}}}} | ({width}'d1 << ({width} / 2))"
        # Alternating 0x55.. / 0xAA..
        pat = "2'b01" if idx == 7 else "2'b10"
        reps = (width + 1) // 2
        return f"({{{reps}{{{pat}}}}})"

    lines: list[str] = [
        "`timescale 1ps/1ps",
        f"module {tb_mod};",
        *decls,
        f"  {profile.top} {param_ov}{dut_inst} (",
        ",\n".join(conns),
        "  );",
        "",
        f"  reg [31:0] {rnd_sig};",
        f"  function [31:0] {rng_fn}(input [31:0] {rng_val});",
        f"    reg [31:0] {rng_x};",
        "    begin",
        f"      {rng_x} = {rng_val} ^ ({rng_val} << 13);",
        f"      {rng_x} = {rng_x} ^ ({rng_x} >> 17);",
        f"      {rng_fn} = {rng_x} ^ ({rng_x} << 5);",
        "    end",
        "  endfunction",
        "",
    ]

    if not profile.is_sequential:
        # Pure combinational 4-stage stimulus
        lines.append(f"  integer {loop_k};")
        lines.append("  initial begin")
        lines.append('    $dumpfile("__VCD__");')
        lines.append(f"    $dumpvars(1, {dut_inst});")
        lines.append(f"    {rnd_sig} = 32'h{seed & 0xFFFFFFFF:08X};")
        # Directed corners
        for cidx in range(9):
            for p in data_inputs:
                lines.append(f"    {p.name} = {_corner_expr(p.width, cidx)};")
            lines.append("    #10;")
        # Individual 1-bit & narrow port sweep + walking-1
        for p in data_inputs:
            if p.width <= 4:
                for v in range(1 << p.width):
                    lines.append(f"    {p.name} = {p.width}'d{v}; #10;")
            else:
                for b in sorted({0, 1, p.width // 2, p.width - 2, p.width - 1}):
                    lines.append(f"    {p.name} = ({p.width}'d1 << {b}); #10;")
        # Random xorshift32
        lines.append(f"    for ({loop_k} = 0; {loop_k} < {random_cycles}; {loop_k} = {loop_k} + 1) begin")
        for p in data_inputs:
            lines.append(f"      {rnd_sig} = {rng_fn}({rnd_sig});")
            lines.append(f"      {p.name} = {_rand_expr(p.width)};")
        lines.append("      #10;")
        lines.append("    end")
        lines.append("    $finish;")
        lines.append("  end")
        lines.append("endmodule")
        return "\n".join(lines) + "\n"

    # Sequential auto-TB: explicit clock init, coprime multi-clock if >1 clk, 4-stage stimulus
    coprime_half = [5, 7, 11, 13]
    primary_clk = profile.clocks[0]
    for idx, clk in enumerate(profile.clocks):
        if idx > 0:
            hp = coprime_half[idx % len(coprime_half)]
            lines.append(f"  always #{hp} {clk.name} = ~{clk.name};")

    # Deterministic tick task for primary clock (updates inputs on inactive edge)
    act_lvl = "1'b1" if primary_clk.posedge else "1'b0"
    inact_lvl = "1'b0" if primary_clk.posedge else "1'b1"
    lines.extend(
        [
            f"  task {tick_task};",
            "    begin",
            f"      #5; {primary_clk.name} = {act_lvl};",
            f"      #5; {primary_clk.name} = {inact_lvl};",
            "    end",
            "  endtask",
            "",
            f"  integer {loop_k};",
            "  initial begin",
            '    $dumpfile("__VCD__");',
            f"    $dumpvars(1, {dut_inst});",
            f"    {rnd_sig} = 32'h{seed & 0xFFFFFFFF:08X};",
        ]
    )

    # Stage 1: Explicit init of ALL clocks, resets, gated enables, and data inputs
    for clk in profile.clocks:
        init_v = "1'b0" if clk.posedge else "1'b1"
        lines.append(f"    {clk.name} = {init_v};")
    for r in profile.resets:
        r_act = "1'b1" if r.active_high else "1'b0"
        lines.append(f"    {r.name} = {r_act};")
    for p in data_inputs:
        if p.name in gate_map:
            g_act = "1'b1" if gate_map[p.name] else "1'b0"
            lines.append(f"    {p.name} = {g_act};")
        else:
            lines.append(f"    {p.name} = {p.width}'d0;")
    lines.append(f"    repeat (4) {tick_task};")

    # Release reset
    for r in profile.resets:
        r_inact = "1'b0" if r.active_high else "1'b1"
        lines.append(f"    {r.name} = {r_inact};")
    lines.append(f"    repeat (2) {tick_task};")

    # Stage 2: Directed corners (zero, all-1, min/max signed, even/odd, walking-1, control toggles)
    for cidx in range(9):
        for p in data_inputs:
            if p.name in gate_map and cidx != 8:
                g_act = "1'b1" if gate_map[p.name] else "1'b0"
                lines.append(f"    {p.name} = {g_act};")
            else:
                lines.append(f"    {p.name} = {_corner_expr(p.width, cidx)};")
        lines.append(f"    repeat (3) {tick_task};")

    # Toggle each 1-bit data/control input independently (including enable-off hold!)
    for p in data_inputs:
        if p.width == 1:
            lines.append(f"    {p.name} = 1'b1; repeat (2) {tick_task};")
            lines.append(f"    {p.name} = 1'b0; repeat (2) {tick_task};")

    # Stage 3: Mid-run reset retrigger (async short pulse during inactive clk half-cycle vs sync pulse)
    for r in profile.resets:
        r_act = "1'b1" if r.active_high else "1'b0"
        r_inact = "1'b0" if r.active_high else "1'b1"
        if r.is_async:
            # Pulse strictly between active clock edges to catch async-vs-sync reset mistakes!
            lines.append(f"    #1; {r.name} = {r_act}; #2; {r.name} = {r_inact}; #2; {tick_task};")
        else:
            if r.gated_by:
                # Test reset while gate disabled, then while gate enabled
                g_inact = "1'b0" if r.gate_active_high else "1'b1"
                g_act = "1'b1" if r.gate_active_high else "1'b0"
                lines.append(f"    {r.gated_by} = {g_inact}; {r.name} = {r_act}; {tick_task};")
                lines.append(f"    {r.gated_by} = {g_act}; {r.name} = {r_act}; repeat (2) {tick_task};")
                lines.append(f"    {r.name} = {r_inact}; {tick_task};")
            else:
                lines.append(f"    {r.name} = {r_act}; repeat (2) {tick_task}; {r.name} = {r_inact}; {tick_task};")

    # Stage 4: Reproducible xorshift32 random stress (with occasional low-prob reset retrigger)
    lines.append(f"    for ({loop_k} = 0; {loop_k} < {random_cycles}; {loop_k} = {loop_k} + 1) begin")
    for p in data_inputs:
        lines.append(f"      {rnd_sig} = {rng_fn}({rnd_sig});")
        if p.name in gate_map:
            # Keep gate enabled ~85% of cycles while still testing disable holds
            g_act = "1'b1" if gate_map[p.name] else "1'b0"
            g_inact = "1'b0" if gate_map[p.name] else "1'b1"
            lines.append(f"      {p.name} = ({rnd_sig}[2:0] == 3'b000) ? {g_inact} : {g_act};")
        else:
            lines.append(f"      {p.name} = {_rand_expr(p.width)};")
    if profile.resets:
        r0 = profile.resets[0]
        r_act = "1'b1" if r0.active_high else "1'b0"
        r_inact = "1'b0" if r0.active_high else "1'b1"
        lines.append(f"      {rnd_sig} = {rng_fn}({rnd_sig});")
        lines.append(f"      {r0.name} = ({rnd_sig}[6:0] == 7'd0) ? {r_act} : {r_inact};")
    lines.append(f"      {tick_task};")
    lines.append("    end")
    lines.append("    $finish;")
    lines.append("  end")
    lines.append("endmodule")
    return "\n".join(lines) + "\n"


def run_l2_simulation(
    gold_path: Path,
    cand_path: Path,
    profile: RTLProfile,
    work_dir: Path,
    tb_path: Path | None = None,
    params: dict[str, Any] | None = None,
    seed: int = 0xDEADBEEF,
    random_cycles: int = 350,
    min_edges: int = 20,
    min_active_cycles: int = 20,
    config: AppConfig | None = None,
    deadline: float | None = None,
    dut_instance: str | None = None,
) -> SubcheckResult:
    """Run 4-state Icarus Verilog simulation with anti-fake-PASS liveness assertions and global t_min diff."""
    t0 = time.monotonic()
    cfg = config or load_config()
    work_dir.mkdir(parents=True, exist_ok=True)

    # Low-confidence sequential without explicit TB -> INCONCLUSIVE (never guess fake TB!)
    if tb_path is None and profile.is_sequential and (
        not profile.clocks or profile.signal_confidence == SignalConfidence.LOW.value
    ):
        return SubcheckResult(
            name="l2_sim",
            status=VerificationStatus.INCONCLUSIVE.value,
            proof_scope="sim_skipped_low_confidence",
            detail="Cannot generate reliable sequential TB: clock/reset confidence is LOW",
            elapsed_s=round(time.monotonic() - t0, 3),
        )

    if tb_path is not None:
        tb_text = tb_path.resolve().read_text(encoding="utf-8-sig")
    else:
        if params:
            from dataclasses import replace
            from src.verifier.l1_formal import _extract_param_port_widths
            widths = _extract_param_port_widths(gold_path, profile.top, params, cfg.yosys_bin)
            if any(p.name not in widths for p in profile.ports):
                return SubcheckResult("l2_sim", "ERROR", detail="Cannot resolve parameter widths")
            profile = replace(profile, ports=[replace(p, width=widths[p.name]) for p in profile.ports])
        tb_text = generate_auto_tb(profile, params=params, random_cycles=random_cycles, seed=seed)

    tb_mod_m = re.search(r"\bmodule\s+([A-Za-z_]\w*)\s*[;(]", tb_text)
    if not tb_mod_m:
        return SubcheckResult(
            name="l2_sim",
            status=VerificationStatus.ERROR.value,
            detail="No testbench module found",
            elapsed_s=round(time.monotonic() - t0, 3),
        )
    tb_top = tb_mod_m.group(1)
    if dut_instance:
        resolved_inst = dut_instance
    else:
        dv_m = re.search(r"\$dumpvars\s*\(\s*\d+\s*,\s*([A-Za-z_]\w*)\s*\)", tb_text)
        resolved_inst = dv_m.group(1) if dv_m else "dut"

    def remaining():
        return cfg.l2_sim_timeout_s if deadline is None else max(0, deadline - time.monotonic())

    def _sim_one(label: str, rtl: Path) -> tuple[dict[str, list[tuple[int, str]]], int]:
        vcd = work_dir / f"{label}.vcd"
        vcd.unlink(missing_ok=True)
        tb_file = work_dir / f"tb_{label}.v"
        rendered = re.sub(r'"__VCD__"|__VCD__', f'"{vcd.name}"', tb_text)
        rendered = rendered.replace("__SEED__", f"32'h{seed & 0xFFFFFFFF:08X}")
        tb_file.write_text(rendered, encoding="utf-8", newline="\n")
        vvp_out = f"{label}.vvp"
        comp = subprocess.run(
            [cfg.iverilog_bin, "-g2012", "-s", tb_top, "-o", vvp_out, tb_file.name, str(rtl.resolve())],
            cwd=work_dir,
            capture_output=True,
            text=True,
            errors="replace",
            timeout=remaining(),
        )
        if comp.returncode != 0:
            raise RuntimeError(f"{label} compile error: {(comp.stderr or comp.stdout).strip()[:400]}")
        sim = subprocess.run(
            [cfg.vvp_bin, vvp_out],
            cwd=work_dir,
            capture_output=True,
            text=True,
            errors="replace",
            timeout=remaining(),
        )
        if sim.returncode != 0:
            raise RuntimeError(f"{label} vvp error: {(sim.stderr or sim.stdout).strip()[:400]}")
        if not vcd.is_file():
            raise RuntimeError(f"{label} did not produce {vcd.name}")
        return parse_vcd_scope(vcd, instance=resolved_inst)

    try:
        g_ev, g_end = _sim_one("gold", gold_path)
        c_ev, c_end = _sim_one("cand", cand_path)
    except subprocess.TimeoutExpired:
        return SubcheckResult(
            name="l2_sim",
            status=VerificationStatus.TIMEOUT.value,
            proof_scope=f"sim_4state_seed_{seed & 0xFFFFFFFF:08x}",
            detail=f"L2 simulation timed out after {cfg.l2_sim_timeout_s}s",
            elapsed_s=round(time.monotonic() - t0, 3),
        )
    except (OSError, ValueError, RuntimeError) as exc:
        return SubcheckResult(
            name="l2_sim",
            status=VerificationStatus.ERROR.value,
            proof_scope=f"sim_4state_seed_{seed & 0xFFFFFFFF:08x}",
            detail=str(exc),
            elapsed_s=round(time.monotonic() - t0, 3),
        )

    in_ports = [p.name for p in profile.input_ports]
    out_ports = [p.name for p in profile.output_ports]
    # Icarus uses the finest timescale in the design. Sample whole clock
    # cycles even when the VCD unit is ps and the generated bench uses ns.
    period = 10
    if profile.is_sequential and profile.clocks:
        clk = profile.clocks[0]
        edges = (t for t, v in g_ev.get(clk.name, []) if v == ("1" if clk.posedge else "0"))
        start, following = next(edges, None), next(edges, None)
        if start is not None and following is not None and following > start:
            period = following - start
    cmp_res = compare_vcd_four_state_global(g_ev, g_end, c_ev, c_end, out_ports, in_ports,
                                            clk_period=period,
                                            lookback=profile.arithmetic.get("latency", 1) + 1)
    elapsed = round(time.monotonic() - t0, 3)
    scope = f"sim_4state_seed_{seed & 0xFFFFFFFF:08x}"

    # Check explicit mismatch FIRST — a real counterexample is ALWAYS FAIL, never masked by liveness!
    if not cmp_res["match"]:
        if cmp_res.get("error"):
            return SubcheckResult(
                name="l2_sim",
                status=VerificationStatus.ERROR.value,
                proof_scope=scope,
                detail=cmp_res["detail"],
                elapsed_s=elapsed,
                extra=cmp_res,
            )
        return SubcheckResult(
            name="l2_sim",
            status=VerificationStatus.FAIL.value,
            proof_scope=scope,
            detail=cmp_res["detail"],
            elapsed_s=elapsed,
            extra=cmp_res,
        )

    # 5 anti-fake-PASS liveness assertions before awarding SIM_PASS
    live_ok, live_stats, live_fails = check_vcd_liveness(
        g_ev, g_end, profile, min_edges=min_edges, min_active_cycles=min_active_cycles
    )
    if not live_ok:
        return SubcheckResult(
            name="l2_sim",
            status=VerificationStatus.INCONCLUSIVE.value,
            proof_scope=scope,
            detail=f"Anti-fake-PASS liveness failed: {'; '.join(live_fails)}",
            elapsed_s=elapsed,
            extra={"liveness": live_stats, "liveness_failures": live_fails},
        )

    return SubcheckResult(
        name="l2_sim",
        status=VerificationStatus.SIM_PASS.value,
        proof_scope=scope,
        detail=cmp_res["detail"],
        elapsed_s=elapsed,
        extra={"liveness": live_stats},
    )
