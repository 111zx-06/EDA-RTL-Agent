"""Single-clock differential X/Z tests for scalar inputs and guarded sync resets."""

from __future__ import annotations

import re
import subprocess
import time
from dataclasses import replace
from pathlib import Path
from typing import Any

from src.utils.config import AppConfig, load_config
from src.utils.schemas import RTLProfile, SubcheckResult, VerificationStatus
from src.utils.verilog_utils import strip_comments
from src.verifier.l2_sim import _safe_tb_ident, run_l2_simulation


def _supported(profile: RTLProfile) -> bool:
    return (profile.is_sequential and len(profile.clocks) == 1 and bool(profile.output_ports)
            and not any(p.direction == "inout" for p in profile.ports))


def _control_names(profile: RTLProfile) -> list[str]:
    """Probe scalar inputs even when the selector is indirect or unusually named."""
    if not _supported(profile):
        return []
    excluded = {profile.clocks[0].name, *(r.name for r in profile.resets)}
    return [p.name for p in profile.input_ports if p.width == 1 and p.name not in excluded]


def has_explicit_reset_else_guard(gold_text: str, profile: RTLProfile) -> list[str]:
    """Return sync reset names guarded by an explicit `else if (...<rst>...)` branch."""
    if not _supported(profile):
        return []
    clean = strip_comments(gold_text)
    matched: list[str] = []
    for r in profile.resets:
        if r.is_async:
            continue
        if re.search(rf"\belse\s+if\s*\([^)]*\b{re.escape(r.name)}\b", clean):
            matched.append(r.name)
    return matched


def needs_xz_guard(gold_text: str, profile: RTLProfile) -> bool:
    return bool(_control_names(profile) or has_explicit_reset_else_guard(gold_text, profile))


def _build_sync_reset_xz_tb(
    profile: RTLProfile,
    guarded_resets: list[str],
    params: dict[str, Any] | None = None,
) -> tuple[str, str]:
    clk = profile.clocks[0]
    clk_idle = int(not clk.posedge)
    clk_act = 1 - clk_idle
    rst_map = {r.name: r for r in profile.resets}
    inputs = [p for p in profile.input_ports if p.name != clk.name]
    data_inputs = [p for p in inputs if p.name not in rst_map]
    reserved = {profile.top, *(p.name for p in profile.ports)}
    tb_mod = _safe_tb_ident("sync_rst_xz_tb", reserved)
    dut_inst = _safe_tb_ident("dut", reserved)
    tick_task = _safe_tb_ident("tick", reserved)
    rng_sig = _safe_tb_ident("rng", reserved)
    rng_fn = _safe_tb_ident("next_rng", reserved)
    rng_val = _safe_tb_ident("val", reserved)
    rng_x = _safe_tb_ident("x", reserved)
    rand_task = _safe_tb_ident("rand_drive", reserved)
    loop_i = _safe_tb_ident("i", reserved)

    wires = [
        f"  {'reg' if p.direction == 'input' else 'wire'} [{p.width - 1}:0] {p.name};"
        for p in profile.ports
    ]
    conn = ", ".join(f".{p.name}({p.name})" for p in profile.ports)
    overrides = (
        "#(" + ", ".join(f".{k}({v})" for k, v in params.items()) + ")"
        if params
        else ""
    )

    gate_names = {r.gated_by for r in rst_map.values() if r.gated_by}
    controls = _control_names(profile)

    def _rand_expr(width: int) -> str:
        if width <= 32:
            return f"{rng_sig}[{width - 1}:0]"
        chunks = []
        rem = width
        while rem > 0:
            take = min(32, rem)
            chunks.append(f"{rng_sig}[{take - 1}:0]")
            rem -= take
        return "{" + ", ".join(chunks) + "}"

    # Build biased random drive task for stateful warm-up & recovery (never drives async resets)
    rand_drive_lines = [
        f"  task {rand_task};",
        "    begin",
    ]
    for p in data_inputs:
        rand_drive_lines.append(f"      {rng_sig} = {rng_fn}({rng_sig});")
        if p.name in gate_names:
            rspec = next(r for r in rst_map.values() if r.gated_by == p.name)
            g_act = int(rspec.gate_active_high)
            g_inact = 1 - g_act
            rand_drive_lines.append(
                f"      {p.name} = ({rng_sig}[2:0] == 3'b000) ? 1'b{g_inact} : 1'b{g_act};"
            )
        elif p.width == 1:
            # ~62.5% active (5/8) so enables/valids drive state without locking everything at 0 or 1
            rand_drive_lines.append(f"      {p.name} = ({rng_sig}[2:0] >= 3'd3) ? 1'b1 : 1'b0;")
        else:
            # Bias non-zero values to build rich non-zero internal state
            zero_lit = f"{p.width}'d0"
            one_lit = f"{p.width}'d1"
            rand_drive_lines.append(
                f"      {p.name} = ({_rand_expr(p.width)} == {zero_lit}) ? {one_lit} : {_rand_expr(p.width)};"
            )
    rand_drive_lines.extend(["    end", "  endtask"])

    lines = [
        "`timescale 1ns/1ps",
        f"module {tb_mod};",
        *wires,
        f"  {profile.top} {overrides} {dut_inst}({conn});",
        f"  reg [31:0] {rng_sig};",
        f"  integer {loop_i};",
        f"  function [31:0] {rng_fn}(input [31:0] {rng_val});",
        f"    reg [31:0] {rng_x};",
        "    begin",
        f"      {rng_x} = {rng_val} ^ ({rng_val} << 13);",
        f"      {rng_x} = {rng_x} ^ ({rng_x} >> 17);",
        f"      {rng_fn} = {rng_x} ^ ({rng_x} << 5);",
        "    end",
        "  endfunction",
        f"  task {tick_task};",
        "    begin",
        f"      #2 {clk.name} = 1'b{clk_act}; #4 {clk.name} = 1'b{clk_idle}; #4;",
        "    end",
        "  endtask",
        *rand_drive_lines,
        "  initial begin",
        '    $dumpfile("__VCD__");',
        f"    $dumpvars(0, {dut_inst});",
        f"    {rng_sig} = 32'hC0FFEE42;",
        f"    {clk.name} = 1'b{clk_idle};",
    ]

    def _assign_port(name: str, width: int, value_expr: str) -> None:
        lines.append(f"    {name} = {value_expr};")

    def _set_all_resets(asserted: bool, override_name: str | None = None, override_bit: str = "") -> None:
        for rname, rspec in rst_map.items():
            if rname == override_name:
                _assign_port(rname, 1, f"1'b{override_bit}")
            else:
                bit = int(rspec.active_high) if asserted else int(not rspec.active_high)
                _assign_port(rname, 1, f"1'b{bit}")
            if asserted and rspec.gated_by and any(p.name == rspec.gated_by for p in data_inputs):
                _assign_port(rspec.gated_by, 1, f"1'b{int(rspec.gate_active_high)}")

    def _pattern_expr(width: int, seed: int) -> str:
        if width == 1:
            return f"1'b{seed & 1}"
        mask = (1 << width) - 1
        val = (seed & mask) if seed >= 0 else 0
        return f"{width}'h{val:x}"

    def _drive_data(mode: int, gate_names_s: set[str]) -> None:
        for j, p in enumerate(data_inputs):
            if p.name in gate_names_s:
                rspec = next(r for r in rst_map.values() if r.gated_by == p.name)
                g_bit = int(rspec.gate_active_high) if mode != 0 else int(not rspec.gate_active_high)
                _assign_port(p.name, 1, f"1'b{g_bit}")
            elif p.width == 1:
                bit = ((mode + j) & 1) if mode >= 0 else 0
                _assign_port(p.name, 1, f"1'b{bit}")
            else:
                base = 0xA if mode == 1 else (0x5 if mode == 2 else (0x3 if mode == 3 else 0x0))
                val = ((base + j * 3) * 0x1111) & ((1 << p.width) - 1)
                _assign_port(p.name, p.width, _pattern_expr(p.width, val))

    for rname in guarded_resets:
        rspec = rst_map[rname]
        # Initial deterministic reset + active traffic (ensures liveness & known baseline)
        _drive_data(1, gate_names)
        _set_all_resets(asserted=True)
        lines.append(f"    repeat (2) {tick_task};")
        _set_all_resets(asserted=False)
        _drive_data(1, gate_names)
        lines.append(f"    {tick_task};")
        _drive_data(2, gate_names)
        lines.append(f"    {tick_task};")

        for xval in ("x", "z"):
            # Scenario A: Post-reset X/Z injection with enable active and non-zero data
            _drive_data(1, gate_names)
            if rspec.gated_by and any(p.name == rspec.gated_by for p in data_inputs):
                _assign_port(rspec.gated_by, 1, f"1'b{int(rspec.gate_active_high)}")
            _set_all_resets(asserted=True)
            lines.append(f"    {tick_task};")
            _drive_data(1, gate_names)
            for p in data_inputs:
                if p.width == 1 and p.name not in gate_names:
                    _assign_port(p.name, 1, "1'b0")
            if rspec.gated_by and any(p.name == rspec.gated_by for p in data_inputs):
                _assign_port(rspec.gated_by, 1, f"1'b{int(rspec.gate_active_high)}")
            _set_all_resets(asserted=False, override_name=rname, override_bit=xval)
            lines.append(f"    {tick_task};")
            # Release reset and toggle scalar controls for 3 cycles to observe stored state
            _set_all_resets(asserted=False)
            for step_mode in (1, 2, 3):
                _drive_data(step_mode, gate_names)
                for p in data_inputs:
                    if p.width == 1 and p.name not in gate_names:
                        _assign_port(p.name, 1, f"1'b{step_mode & 1}")
                if rspec.gated_by and any(p.name == rspec.gated_by for p in data_inputs):
                    _assign_port(rspec.gated_by, 1, f"1'b{int(rspec.gate_active_high)}")
                lines.append(f"    {tick_task};")

            # Scenario B: Reset -> active writes -> X/Z reset -> release & observe
            _drive_data(2, gate_names)
            _set_all_resets(asserted=True)
            lines.append(f"    {tick_task};")
            _set_all_resets(asserted=False)
            _drive_data(1, gate_names)
            lines.append(f"    {tick_task};")
            _drive_data(2, gate_names)
            lines.append(f"    {tick_task};")
            _set_all_resets(asserted=False, override_name=rname, override_bit=xval)
            lines.append(f"    {tick_task};")
            _set_all_resets(asserted=False)
            for step_mode in (2, 1, 0):
                _drive_data(step_mode, gate_names)
                lines.append(f"    {tick_task};")

    if controls:
        # Exercise each scalar alone. Hold other enables active and try both
        # control polarities. Flush stored state through subsequent known cycles.
        def drive_controls(bit: int, mode: int) -> None:
            _drive_data(mode, gate_names)
            for name in controls:
                if name not in gate_names:
                    _assign_port(name, 1, f"1'b{bit}")

        _drive_data(0, gate_names)
        _set_all_resets(True)
        lines.append(f"    repeat (2) {tick_task};")
        _set_all_resets(False)
        for mode in (0, 1, 2, 3):
            _drive_data(mode, gate_names)
            lines.append(f"    {tick_task};")
        # Mixed-polarity handshakes can stall forever under uniform inputs.
        if len(controls) > 1:
            for name in controls:
                for bit in (0, 1):
                    drive_controls(bit, 1 + bit)
                    _assign_port(name, 1, f"1'b{1 - bit}")
                    lines.append(f"    repeat (3) {tick_task};")
        flush = max(4, min(16, int(profile.arithmetic.get("latency", 1)) + 1))
        for name in controls:
            others = [c for c in controls if c != name and c not in gate_names]
            for unknown in ("x", "z"):
                for bit in (0, 1):
                    drive_controls(1, 1)
                    _set_all_resets(True)
                    lines.append(f"    {tick_task};")
                    _set_all_resets(False)
                    if bit:
                        drive_controls(0, 2)
                        lines.append(f"    {tick_task};")
                    drive_controls(bit, 1)
                    _assign_port(name, 1, f"1'b{unknown}")
                    lines.append(f"    {tick_task};")
                    for step in range(flush):
                        drive_controls((bit + step + 1) % 2, 1 + step % 3)
                        lines.append(f"    {tick_task};")
                    for shift in range(max(0, len(others) - 1).bit_length()):
                        drive_controls(bit, 1 + bit)
                        _set_all_resets(True)
                        lines.append(f"    {tick_task};")
                        _set_all_resets(False)
                        for i, control in enumerate(others):
                            _assign_port(control, 1, f"1'b{bit ^ ((i >> shift) & 1)}")
                        _assign_port(name, 1, f"1'b{unknown}")
                        lines.append(f"    {tick_task};")
                        _assign_port(name, 1, f"1'b{bit}")
                        lines.append(f"    repeat ({flush}) {tick_task};")

        # Scenario S1: Stateful held-random warm-up WITHOUT resetting before injecting control X/Z.
        # Holding each random control vector for 1..16 cycles lets counters, dividers, and
        # accumulators advance past internal thresholds (catching leaks like transfer_15 decay_en=x/z
        # and probe72_12 restart=x/z). Never drives async resets mid-run.
        # Scenario S2: Write non-zero state -> assert reset -> release -> IMMEDIATELY inject X/Z
        # with fresh random non-target controls -> recover & read (catching reset_trim stale-data
        # leaks like bypass_queue clr_i=x/z).
        for name in controls:
            for unknown in ("x", "z"):
                for trial in range(6):
                    if trial == 0:
                        _set_all_resets(True)
                        lines.append(f"    repeat (2) {tick_task};")
                        _set_all_resets(False)
                    lines.append(f"    {rand_task};")
                    _assign_port(name, 1, "1'b0")
                    lines.append(f"    {rng_sig} = {rng_fn}({rng_sig});")
                    lines.append(f"    repeat (1 + {rng_sig}[3:0]) {tick_task};")
                    _assign_port(name, 1, f"1'b{unknown}")
                    lines.append(f"    {tick_task};")
                    _assign_port(name, 1, "1'b0")
                    lines.append(f"    repeat (4) {tick_task};")
                    lines.append(f"    for ({loop_i} = 0; {loop_i} < 4; {loop_i} = {loop_i} + 1) begin")
                    lines.append(f"      {rand_task};")
                    lines.append(f"      {tick_task};")
                    lines.append("    end")
                for _trial in range(6):
                    _set_all_resets(True)
                    lines.append(f"    repeat (2) {tick_task};")
                    _set_all_resets(False)
                    lines.append(f"    for ({loop_i} = 0; {loop_i} < 4; {loop_i} = {loop_i} + 1) begin")
                    lines.append(f"      {rand_task};")
                    lines.append(f"      {tick_task};")
                    lines.append("    end")
                    _set_all_resets(True)
                    lines.append(f"    repeat (2) {tick_task};")
                    _set_all_resets(False)
                    lines.append(f"    {rand_task};")
                    _assign_port(name, 1, f"1'b{unknown}")
                    lines.append(f"    {tick_task};")
                    _assign_port(name, 1, "1'b0")
                    lines.append(f"    repeat (2) {tick_task};")
                    lines.append(f"    for ({loop_i} = 0; {loop_i} < 6; {loop_i} = {loop_i} + 1) begin")
                    lines.append(f"      {rand_task};")
                    lines.append(f"      {tick_task};")
                    lines.append("    end")

    lines.extend(["    $finish;", "  end", "endmodule"])
    return "\n".join(lines) + "\n", dut_inst


def run_sync_reset_xz_guard(
    gold_path: Path,
    cand_path: Path,
    profile: RTLProfile,
    work_dir: Path,
    config: AppConfig | None = None,
    params: dict[str, Any] | None = None,
) -> SubcheckResult | None:
    """Keep the historical check name for archived reports and counterexamples."""
    if not _supported(profile):
        return None
    t0 = time.monotonic()
    cfg = config or load_config()
    try:
        gold_text = gold_path.read_text(encoding="utf-8-sig")
    except OSError as exc:
        return SubcheckResult("sync_reset_xz_guard", "ERROR", "control_xz",
                              detail=str(exc), extra={"required": True})
    guarded_resets = has_explicit_reset_else_guard(gold_text, profile)
    if not params and not (guarded_resets or _control_names(profile)):
        return None

    timeout_s = min(10.0, float(cfg.l2_sim_timeout_s))
    if params:
        from src.verifier.l1_formal import _extract_param_port_widths

        try:
            widths = _extract_param_port_widths(
                gold_path, profile.top, params, cfg.yosys_bin, timeout_s
            )
        except (OSError, ValueError, subprocess.TimeoutExpired) as exc:
            return SubcheckResult(
                name="sync_reset_xz_guard",
                status=VerificationStatus.INCONCLUSIVE.value,
                proof_scope="sync_reset_xz",
                detail=str(exc),
                elapsed_s=round(time.monotonic() - t0, 3),
                extra={"guarded_resets": guarded_resets, "required": True},
            )
        if any(p.name not in widths for p in profile.ports):
            return SubcheckResult(
                name="sync_reset_xz_guard",
                status=VerificationStatus.INCONCLUSIVE.value,
                proof_scope="sync_reset_xz",
                detail="missing parameter widths",
                elapsed_s=round(time.monotonic() - t0, 3),
                extra={"guarded_resets": guarded_resets, "required": True},
            )
        profile = replace(
            profile, ports=[replace(p, width=widths[p.name]) for p in profile.ports]
        )

    controls = _control_names(profile)
    if not (controls or guarded_resets):
        return None
    work_dir.mkdir(parents=True, exist_ok=True)
    tb_path = work_dir / "sync_rst_xz_tb.v"
    tb_src, dut_inst = _build_sync_reset_xz_tb(profile, guarded_resets, params=params)
    tb_path.write_text(tb_src, encoding="utf-8", newline="\n")
    cfg_to = replace(cfg, l2_sim_timeout_s=timeout_s)
    res = run_l2_simulation(
        gold_path,
        cand_path,
        profile,
        work_dir,
        tb_path=tb_path,
        config=cfg_to,
        min_edges=2,
        min_active_cycles=2,
        deadline=t0 + timeout_s,
        dut_instance=dut_inst,
    )
    scope = "+".join(filter(None, (
        "sync_reset_xz" if guarded_resets else "",
        f"control_xz({','.join(controls)})" if controls else "",
    )))
    # The control can be X/Z even when both divergent outputs are known bits.
    if res.status == VerificationStatus.FAIL.value and res.extra.get("has_xz_input"):
        res.extra["has_xz_diff"] = True
    return SubcheckResult(
        name="sync_reset_xz_guard",
        status=res.status,
        proof_scope=scope,
        detail=res.detail,
        elapsed_s=round(time.monotonic() - t0, 3),
        extra={**res.extra, "guarded_resets": guarded_resets, "controls": controls, "required": True},
    )
