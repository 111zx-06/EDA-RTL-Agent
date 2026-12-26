"""L1 universal formal equivalence verifier (zero per-case hardcoded miters)."""

from __future__ import annotations

import json
import subprocess
import tempfile
import time
from pathlib import Path
from typing import Any

from src.utils.config import AppConfig, load_config
from src.utils.schemas import RTLProfile, SignalConfidence, SubcheckResult, VerificationStatus


def _extract_param_port_widths(
    rtl_path: Path,
    top: str,
    params: dict[str, Any],
    yosys_bin: str = "yosys",
    timeout_s: float = 20,
) -> dict[str, int]:
    """Query Yosys after chparam to obtain exact elaborated port widths for non-default parameters."""
    chp = "\n".join(_chparam_lines(top, params))
    with tempfile.TemporaryDirectory() as td:
        td_p = Path(td)
        jout = td_p / "ports.json"
        ys = td_p / "ports.ys"
        ys.write_text(
            f"read_verilog -sv {rtl_path.resolve().as_posix()}\n"
            f"{chp}\n"
            f"hierarchy -check -top {top}\n"
            f"proc; opt_clean\n"
            f"write_json {jout.resolve().as_posix()}\n",
            encoding="utf-8",
            newline="\n",
        )
        proc = subprocess.run(
            [yosys_bin, "-q", "-s", ys.name],
            cwd=td_p,
            capture_output=True,
            text=True,
            timeout=timeout_s,
        )
        if proc.returncode != 0 or not jout.is_file():
            return {}
        data = json.loads(jout.read_text(encoding="utf-8"))
        mod = data.get("modules", {}).get(top, {})
        return {pname: max(1, len(pinfo.get("bits", []))) for pname, pinfo in mod.get("ports", {}).items()}


def _chparam_lines(top: str, params: dict[str, Any] | None) -> list[str]:
    if not params:
        return []
    settings = " ".join(f"-set {k} {v}" for k, v in params.items())
    return [f"chparam {settings} {top}"]


def _run_yosys_sat_script(
    script_text: str,
    work_dir: Path,
    name: str,
    proof_scope: str,
    pass_status: str,
    timeout: int,
    yosys_bin: str = "yosys",
) -> SubcheckResult:
    t0 = time.monotonic()
    work_dir.mkdir(parents=True, exist_ok=True)
    ys_file = work_dir / f"{name}.ys"
    log_file = work_dir / f"{name}.log"
    ys_file.write_text(script_text, encoding="utf-8", newline="\n")
    try:
        proc = subprocess.run(
            [yosys_bin, "-q", "-s", ys_file.name, "-l", log_file.name],
            cwd=work_dir,
            capture_output=True,
            text=True,
            errors="replace",
            timeout=timeout,
        )
    except subprocess.TimeoutExpired:
        return SubcheckResult(
            name=name,
            status=VerificationStatus.TIMEOUT.value,
            proof_scope=proof_scope,
            detail=f"yosys {name} timed out after {timeout}s",
            elapsed_s=round(time.monotonic() - t0, 3),
            extra={"log_path": str(log_file)},
        )
    except OSError as exc:
        return SubcheckResult(
            name=name,
            status=VerificationStatus.ERROR.value,
            proof_scope=proof_scope,
            detail=str(exc),
            elapsed_s=round(time.monotonic() - t0, 3),
        )

    log_text = (
        log_file.read_text(encoding="utf-8", errors="replace")
        if log_file.is_file()
        else (proc.stdout + proc.stderr)
    )
    elapsed = round(time.monotonic() - t0, 3)

    log_cleaned = log_text.replace("ERROR: Called with -verify and proof did fail!", "")
    if proc.returncode == 0 and "SUCCESS!" in log_text:
        return SubcheckResult(
            name=name,
            status=pass_status,
            proof_scope=proof_scope,
            detail="PASS",
            elapsed_s=elapsed,
            extra={"log_path": str(log_file)},
        )
    if (
        "Called with -verify and proof did fail!" in log_text
        or ("FAIL!" in log_text and "ERROR:" not in log_cleaned)
    ):
        return SubcheckResult(
            name=name,
            status=VerificationStatus.FAIL.value,
            proof_scope=proof_scope,
            detail=f"Formal counterexample found in {name}",
            elapsed_s=elapsed,
            extra={"log_path": str(log_file), "log_tail": log_text[-24000:]},
        )
    return SubcheckResult(
        name=name,
        status=VerificationStatus.ERROR.value,
        proof_scope=proof_scope,
        detail=f"yosys {name} error (rc={proc.returncode}): {log_text.strip()[-400:]}",
        elapsed_s=elapsed,
        extra={"log_path": str(log_file), "log_tail": log_text[-1200:]},
    )


def _run_comb_4state_sat(
    gold_path: Path,
    cand_path: Path,
    profile: RTLProfile,
    work_dir: Path,
    params: dict[str, Any] | None,
    timeout: int,
    yosys_bin: str,
) -> SubcheckResult:
    """Strict 4-state combinational equivalence proof via Yosys -keepdc (no -ignore_gold_x)."""
    chp = "\n".join(_chparam_lines(profile.top, params))
    script = f"""read_verilog -sv {gold_path.resolve().as_posix()}
{chp}
hierarchy -check -top {profile.top}
proc
flatten
opt_expr -keepdc
opt_clean
rename {profile.top} gold
design -stash gold_design

read_verilog -sv {cand_path.resolve().as_posix()}
{chp}
hierarchy -check -top {profile.top}
proc
flatten
opt_expr -keepdc
opt_clean
rename {profile.top} gate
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
    scope = "full_4state_unbounded" if not params else f"full_4state_unbounded_param({params})"
    return _run_yosys_sat_script(
        script,
        work_dir,
        "l1_comb_4state",
        scope,
        VerificationStatus.PROVEN.value,
        timeout,
        yosys_bin,
    )


def _run_comb_fraig_sat(
    gold_path: Path,
    cand_path: Path,
    profile: RTLProfile,
    work_dir: Path,
    params: dict[str, Any] | None,
    timeout: int,
    yosys_bin: str,
) -> SubcheckResult:
    """Fast 2-state combinational equivalence proof via ABC &fraig -y + Yosys SAT."""
    chp = "\n".join(_chparam_lines(profile.top, params))
    script = f"""read_verilog -sv {gold_path.resolve().as_posix()}
{chp}
hierarchy -check -top {profile.top}
proc
flatten
opt_clean
rename {profile.top} gold
design -stash gold_design

read_verilog -sv {cand_path.resolve().as_posix()}
{chp}
hierarchy -check -top {profile.top}
proc
flatten
opt_clean
rename {profile.top} gate
design -stash gate_design

design -copy-from gold_design gold
design -copy-from gate_design gate
miter -equiv -make_outputs -flatten gold gate miter
hierarchy -top miter
techmap
opt -fast
abc -script "+&get -n; &fraig -y; &put"
opt_expr
opt_merge
opt_clean
sat -verify -set-def-inputs -prove trigger 0 -show-ports miter
"""
    scope = "2state_unbounded_xfree" if not params else f"2state_unbounded_xfree_param({params})"
    return _run_yosys_sat_script(
        script,
        work_dir,
        "l1_comb_fraig",
        scope,
        VerificationStatus.PROVEN.value,
        timeout,
        yosys_bin,
    )


def _run_seq_bounded_4state(
    gold_path: Path,
    cand_path: Path,
    profile: RTLProfile,
    work_dir: Path,
    params: dict[str, Any] | None,
    steps: int,
    use_clk2fflogic: bool,
    timeout: int,
    yosys_bin: str,
) -> SubcheckResult:
    """Bounded sequential 4-state check with -keepdc and -set-init-undef."""
    chp = "\n".join(_chparam_lines(profile.top, params))
    clk2ff = "clk2fflogic\n" if use_clk2fflogic else ""
    set_clauses = ["-set-def-inputs", "-set-init-undef"]
    # If not using clk2fflogic and a single reset is known, assert reset at step 1 and prove from step 2
    # Wait: for designs like LIFO (gated sync reset), do NOT constrain inputs so ALL sequences (including reset & non-reset) are checked from undef!
    if not use_clk2fflogic and profile.resets and not any(r.gated_by for r in profile.resets):
        r0 = profile.resets[0]
        rval = "1" if r0.active_high else "0"
        set_clauses.append(f"-set-at 1 in_{r0.name} {rval}")
        set_clauses.append("-prove-skip 1")

    script = f"""read_verilog -sv {gold_path.resolve().as_posix()}
{chp}
hierarchy -check -top {profile.top}
proc
flatten
memory_map
opt_dff -keepdc
opt_expr -keepdc
opt_clean
rename {profile.top} gold
design -stash gold_design

read_verilog -sv {cand_path.resolve().as_posix()}
{chp}
hierarchy -check -top {profile.top}
proc
flatten
memory_map
opt_dff -keepdc
opt_expr -keepdc
opt_clean
rename {profile.top} gate
design -stash gate_design

design -copy-from gold_design gold
design -copy-from gate_design gate
miter -equiv -make_outputs -flatten gold gate miter
hierarchy -top miter
{clk2ff}opt_expr -keepdc
opt_merge
opt_clean
sat -verify -seq {steps} {' '.join(set_clauses)} -prove trigger 0 -show-ports miter
"""
    name = "l1a_clk2ff_bmc" if use_clk2fflogic else "l1_seq_4state_bmc"
    scope = f"bounded_4state_k{steps}"
    return _run_yosys_sat_script(
        script,
        work_dir,
        name,
        scope,
        VerificationStatus.BOUNDED_PASS.value,
        timeout,
        yosys_bin,
    )


def _safe_miter_ident(base: str, reserved: set[str]) -> str:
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


def _generate_generic_seq_miter(
    profile: RTLProfile,
    width_overrides: dict[str, int] | None = None,
) -> tuple[str, str]:
    """Auto-generate a clean, collision-safe SystemVerilog miter using exact widths."""
    clk_name = profile.clocks[0].name
    clk_edge = "posedge" if profile.clocks[0].posedge else "negedge"
    wmap = width_overrides or {}
    reserved = {profile.top, *(p.name for p in profile.ports)}
    miter_mod = _safe_miter_ident("miter", reserved)
    gold_inst = _safe_miter_ident("u_gold", reserved)
    gate_inst = _safe_miter_ident("u_gate", reserved)
    reset_finish = _safe_miter_ident("reset_finish", reserved)
    gold_mod_name = "__rtlo_gold_mod"
    gate_mod_name = "__rtlo_gate_mod"

    port_decls: list[str] = []
    for p in profile.input_ports:
        w = wmap.get(p.name, p.width)
        rng = f"[{w - 1}:0] " if w > 1 else ""
        port_decls.append(f"    input logic {rng}{p.name}")

    wires: list[str] = []
    gold_conns: list[str] = []
    gate_conns: list[str] = []
    gold_outs: dict[str, str] = {}
    gate_outs: dict[str, str] = {}
    for p in profile.input_ports:
        gold_conns.append(f"        .{p.name}({p.name})")
        gate_conns.append(f"        .{p.name}({p.name})")
    for p in profile.output_ports:
        w = wmap.get(p.name, p.width)
        rng = f"[{w - 1}:0] " if w > 1 else ""
        g_sig = _safe_miter_ident(f"gold_{p.name}", reserved)
        c_sig = _safe_miter_ident(f"gate_{p.name}", reserved)
        gold_outs[p.name] = g_sig
        gate_outs[p.name] = c_sig
        wires.append(f"    logic {rng}{g_sig};")
        wires.append(f"    logic {rng}{c_sig};")
        gold_conns.append(f"        .{p.name}({g_sig})")
        gate_conns.append(f"        .{p.name}({c_sig})")

    init_assumes: list[str] = []
    for r in profile.resets:
        rval = "1'b1" if r.active_high else "1'b0"
        init_assumes.append(f"        assume ({r.name} == {rval});")
        if r.gated_by:
            gval = "1'b1" if r.gate_active_high else "1'b0"
            init_assumes.append(f"        assume ({r.gated_by} == {gval});")

    asserts = [
        f"            assert ({gold_outs[p.name]} == {gate_outs[p.name]});"
        for p in profile.output_ports
    ]

    init_block = ""
    if init_assumes:
        init_block = "    initial begin\n" + "\n".join(init_assumes) + "\n    end\n"

    src = (
        f"module {miter_mod} (\n"
        + ",\n".join(port_decls)
        + "\n);\n"
        + "\n".join(wires)
        + f"\n\n    {gold_mod_name} {gold_inst} (\n"
        + ",\n".join(gold_conns)
        + f"\n    );\n\n    {gate_mod_name} {gate_inst} (\n"
        + ",\n".join(gate_conns)
        + "\n    );\n\n"
        + init_block
        + f"\n    logic {reset_finish} = 1'b0;\n"
        + f"    always_ff @({clk_edge} {clk_name}) begin\n"
        + f"        {reset_finish} <= 1'b1;\n"
        + "    end\n\n"
        + "    // Unconditional output assertions (controls & data outside any valid gating)\n"
        + "    always_comb begin\n"
        + f"        if ({reset_finish}) begin\n"
        + "\n".join(asserts)
        + "\n        end\n"
        + "    end\n"
        + "endmodule\n"
    )
    return src, miter_mod


def _run_sby_seq_prove(
    gold_path: Path,
    cand_path: Path,
    profile: RTLProfile,
    work_dir: Path,
    params: dict[str, Any] | None,
    engine: str,
    mode: str,
    depth: int,
    timeout: int,
    sby_bin: str,
    yosys_bin: str = "yosys",
) -> SubcheckResult:
    """Run SBY with auto-generated miter.sv using installed engines (abc pdr / smtbmc bitwuzla / boolector)."""
    t0 = time.monotonic()
    work_dir.mkdir(parents=True, exist_ok=True)
    width_overrides = None
    if params:
        try:
            width_overrides = _extract_param_port_widths(gold_path, profile.top, params, yosys_bin)
            cand_widths = _extract_param_port_widths(cand_path, profile.top, params, yosys_bin)
        except (OSError, ValueError, subprocess.TimeoutExpired) as exc:
            return SubcheckResult(name="l1_param_ports", status=VerificationStatus.ERROR.value, detail=str(exc))
        if set(width_overrides) != {p.name for p in profile.ports} or not cand_widths:
            return SubcheckResult(name="l1_param_ports", status=VerificationStatus.ERROR.value,
                                  detail="Missing elaborated parameter widths")
        if width_overrides != cand_widths:
            return SubcheckResult(name="l1_param_ports", status=VerificationStatus.FAIL.value,
                                  detail="Parameter-dependent interface mismatch")
    miter_file = work_dir / "miter.sv"
    miter_src, miter_mod = _generate_generic_seq_miter(profile, width_overrides=width_overrides)
    miter_file.write_text(miter_src, encoding="utf-8", newline="\n")

    chp = "\n".join(_chparam_lines(profile.top, params))
    depth_line = f"depth {depth}\n" if depth > 0 else ""
    sby_text = f"""[options]
mode {mode}
{depth_line}
[engines]
{engine}

[script]
read_verilog -sv gold.v
{chp}
hierarchy -check -top {profile.top}
proc
flatten
opt_clean
rename {profile.top} __rtlo_gold_mod
design -stash gold_design

read_verilog -sv gate.v
{chp}
hierarchy -check -top {profile.top}
proc
flatten
opt_clean
rename {profile.top} __rtlo_gate_mod
design -stash gate_design

design -copy-from gold_design __rtlo_gold_mod
design -copy-from gate_design __rtlo_gate_mod
read_verilog -sv -formal miter.sv
prep -top {miter_mod}

[files]
gold.v {gold_path.resolve().as_posix()}
gate.v {cand_path.resolve().as_posix()}
miter.sv {miter_file.resolve().as_posix()}
"""
    sby_file = work_dir / "check.sby"
    sby_log = work_dir / "sby.log"
    sby_out = work_dir / "sby_work"
    sby_file.write_text(sby_text, encoding="utf-8", newline="\n")

    check_name = f"l1b_sby_{mode}_{engine.replace(' ', '_')}"
    scope = "2state_post_reset_unbounded" if mode == "prove" else f"bounded_2state_k{depth}"
    pass_st = VerificationStatus.PROVEN.value if mode == "prove" else VerificationStatus.BOUNDED_PASS.value

    try:
        proc = subprocess.run(
            [sby_bin, "-f", "-d", sby_out.name, sby_file.name],
            cwd=work_dir,
            capture_output=True,
            text=True,
            errors="replace",
            timeout=timeout,
        )
    except subprocess.TimeoutExpired:
        return SubcheckResult(
            name=check_name,
            status=VerificationStatus.TIMEOUT.value,
            proof_scope=scope,
            detail=f"sby ({engine}) timed out after {timeout}s",
            elapsed_s=round(time.monotonic() - t0, 3),
        )
    except OSError as exc:
        return SubcheckResult(
            name=check_name,
            status=VerificationStatus.ERROR.value,
            proof_scope=scope,
            detail=str(exc),
            elapsed_s=round(time.monotonic() - t0, 3),
        )

    combined = (proc.stdout or "") + (proc.stderr or "")
    sby_log.write_text(combined, encoding="utf-8", newline="\n")
    elapsed = round(time.monotonic() - t0, 3)
    meta = {"log_path": str(sby_log), "engine": engine, "mode": mode, "depth": depth}

    if proc.returncode == 0 and "DONE (PASS" in combined:
        return SubcheckResult(
            name=check_name,
            status=pass_st,
            proof_scope=scope,
            detail=f"PASS ({engine})",
            elapsed_s=elapsed,
            extra=meta,
        )

    trace_vcd = sby_out / "engine_0" / "trace.vcd"
    if "DONE (FAIL" in combined:
        return SubcheckResult(
            name=check_name,
            status=VerificationStatus.FAIL.value,
            proof_scope=scope,
            detail=f"SBY counterexample found ({engine})",
            elapsed_s=elapsed,
            extra={
                **meta,
                "trace_vcd": str(trace_vcd) if trace_vcd.is_file() else None,
                "log_tail": combined[-1800:],
            },
        )

    if "DONE (UNKNOWN" in combined:
        return SubcheckResult(
            name=check_name,
            status=VerificationStatus.INCONCLUSIVE.value,
            proof_scope=scope,
            detail=f"SBY returned UNKNOWN ({engine})",
            elapsed_s=elapsed,
            extra=meta,
        )

    return SubcheckResult(
        name=check_name,
        status=VerificationStatus.ERROR.value,
        proof_scope=scope,
        detail=f"sby error rc={proc.returncode}: {combined.strip()[-400:]}",
        elapsed_s=elapsed,
        extra=meta,
    )


EQY_PARTITION_COLLISION_MARKERS = (
    "conflicting matches for gold bit",
    "Failed to partition design",
)


def run_eqy_check(
    gold_path: Path,
    cand_path: Path,
    profile: RTLProfile,
    work_dir: Path,
    params: dict[str, Any] | None = None,
    timeout: int = 30,
    config: AppConfig | None = None,
    flatten: bool = False,
) -> SubcheckResult:
    """Optional EQY partitioned equivalence check (accelerator / FinalVerifier cross-check)."""
    t0 = time.monotonic()
    cfg = config or load_config()
    work_dir.mkdir(parents=True, exist_ok=True)
    chp = "\n".join(_chparam_lines(profile.top, params))
    prep_block = f"prep -top {profile.top} -flatten\nrename -hide" if flatten else f"prep -top {profile.top}"
    proof_scope = "eqy_flattened" if flatten else "eqy_partitioned"
    eqy_text = f"""[options]
splitnets off

[collect *]
group *

[gold]
read -sv {gold_path.resolve().as_posix()}
{chp}
{prep_block}

[gate]
read -sv {cand_path.resolve().as_posix()}
{chp}
{prep_block}

[strategy sat]
use sat
depth 1
"""
    ef = work_dir / "check.eqy"
    ef.write_text(eqy_text, encoding="utf-8", newline="\n")
    try:
        proc = subprocess.run(
            [cfg.eqy_bin, "-f", "-d", "eqy_work", ef.name],
            cwd=work_dir,
            capture_output=True,
            text=True,
            errors="replace",
            timeout=timeout,
        )
    except subprocess.TimeoutExpired:
        return SubcheckResult(
            name="l1_eqy",
            status=VerificationStatus.TIMEOUT.value,
            proof_scope=proof_scope,
            detail=f"eqy timed out after {timeout}s",
            elapsed_s=round(time.monotonic() - t0, 3),
        )
    except OSError as exc:
        return SubcheckResult(
            name="l1_eqy",
            status=VerificationStatus.ERROR.value,
            proof_scope=proof_scope,
            detail=str(exc),
            elapsed_s=round(time.monotonic() - t0, 3),
        )

    combined = (proc.stdout or "") + (proc.stderr or "")
    elapsed = round(time.monotonic() - t0, 3)
    if proc.returncode == 0 and "DONE (PASS" in combined:
        return SubcheckResult(
            name="l1_eqy",
            status=VerificationStatus.PROVEN.value,
            proof_scope=proof_scope,
            detail="PASS",
            elapsed_s=elapsed,
        )
    if "DONE (FAIL" in combined:
        return SubcheckResult(
            name="l1_eqy",
            status=VerificationStatus.FAIL.value,
            proof_scope=proof_scope,
            detail=f"EQY FAIL: {combined.strip()[-400:]}",
            elapsed_s=elapsed,
        )
    if (
        not flatten
        and proc.returncode != 0
        and any(marker in combined for marker in EQY_PARTITION_COLLISION_MARKERS)
    ):
        return run_eqy_check(
            gold_path,
            cand_path,
            profile,
            work_dir / "flattened",
            params=params,
            timeout=timeout,
            config=cfg,
            flatten=True,
        )
    return SubcheckResult(
        name="l1_eqy",
        status=VerificationStatus.ERROR.value,
        proof_scope=proof_scope,
        detail=f"eqy error rc={proc.returncode}: {combined.strip()[-400:]}",
        elapsed_s=elapsed,
    )


def run_comb_xprop_check(
    gold_path: Path,
    cand_path: Path,
    profile: RTLProfile,
    work_dir: Path,
    params: dict[str, Any] | None = None,
    timeout: int = 6,
    yosys_bin: str = "yosys",
) -> SubcheckResult:
    """3-state combinational equivalence check via Yosys xprop (-split-ports + -set-def-inputs)."""
    chp = "\n".join(_chparam_lines(profile.top, params))
    param_suffix = f"_param({params})" if params else ""

    def _build_script(constrain_wide: bool, width_map: dict[str, int]) -> tuple[str, list[str]]:
        set_clauses = ["-set-def-inputs"]
        allowed: list[str] = []
        for p in profile.input_ports:
            pw = width_map.get(p.name, p.width)
            if constrain_wide and pw > 4:
                set_clauses.append(f"-set in_{p.name}_x 0")
            else:
                allowed.append(p.name)
        script = f"""read_verilog -sv {gold_path.resolve().as_posix()}
{chp}
hierarchy -check -top {profile.top}
proc
flatten
opt_expr -keepdc
opt_clean
xprop -formal -required -split-ports -assume-encoding
rename {profile.top} gold
design -stash gold_design

read_verilog -sv {cand_path.resolve().as_posix()}
{chp}
hierarchy -check -top {profile.top}
proc
flatten
opt_expr -keepdc
opt_clean
xprop -formal -required -split-ports -assume-encoding
rename {profile.top} gate
design -stash gate_design

design -copy-from gold_design gold
design -copy-from gate_design gate
miter -equiv -make_outputs -flatten gold gate miter
hierarchy -top miter
opt_clean
techmap
opt -fast
abc -script "+&get -n; &fraig -y; &put"
opt_expr
opt_merge
opt_clean
sat -verify {' '.join(set_clauses)} -prove trigger 0 -show-ports miter
"""
        return script, allowed

    wmap: dict[str, int] = {p.name: p.width for p in profile.ports}
    script, allowed = _build_script(constrain_wide=False, width_map=wmap)
    res = _run_yosys_sat_script(
        script,
        work_dir,
        "l1_comb_xprop",
        f"comb_xprop_3state{param_suffix}",
        VerificationStatus.PROVEN.value,
        timeout,
        yosys_bin,
    )
    res.extra["xprop"] = True
    res.extra["x_allowed_ports"] = allowed

    if res.status == VerificationStatus.TIMEOUT.value:
        if params:
            try:
                ext = _extract_param_port_widths(gold_path, profile.top, params, yosys_bin)
                if ext:
                    wmap = ext
            except (OSError, ValueError, subprocess.TimeoutExpired):
                pass
        has_wide = any(wmap.get(p.name, p.width) > 4 for p in profile.input_ports)
        has_narrow = any(wmap.get(p.name, p.width) <= 4 for p in profile.input_ports)
        if has_wide and has_narrow:
            fb_script, fb_allowed = _build_script(constrain_wide=True, width_map=wmap)
            fb_res = _run_yosys_sat_script(
                fb_script,
                work_dir / "ctrl_only",
                "l1_comb_xprop",
                f"comb_xprop_ctrl_3state{param_suffix}",
                VerificationStatus.PROVEN.value,
                max(3, timeout // 2),
                yosys_bin,
            )
            fb_res.extra["xprop"] = True
            fb_res.extra["x_allowed_ports"] = fb_allowed
            if fb_res.status in {VerificationStatus.TIMEOUT.value, VerificationStatus.ERROR.value}:
                fb_res.extra["advisory"] = True
            return fb_res

    if res.status in {VerificationStatus.TIMEOUT.value, VerificationStatus.ERROR.value}:
        res.extra["advisory"] = True
    return res


def run_seq_xprop_check(
    gold_path: Path,
    cand_path: Path,
    profile: RTLProfile,
    work_dir: Path,
    params: dict[str, Any] | None = None,
    steps: int = 4,
    timeout: int = 8,
    yosys_bin: str = "yosys",
) -> SubcheckResult | None:
    """Bounded 3-state sequential check via clk2fflogic + Yosys xprop on narrow non-clock inputs."""
    if (
        not profile.is_sequential
        or len(profile.clocks) != 1
        or profile.ff_bit_count > 64
        or profile.has_div_mod
        or any(p.direction == "inout" for p in profile.ports)
    ):
        return None

    wmap: dict[str, int] = {p.name: p.width for p in profile.ports}
    if params:
        try:
            ext = _extract_param_port_widths(gold_path, profile.top, params, yosys_bin)
        except (OSError, ValueError, subprocess.TimeoutExpired):
            return None
        if not ext or any(p.name not in ext for p in profile.input_ports):
            return None
        wmap = ext

    clk_names = {c.name for c in profile.clocks}
    narrow_ports = [
        p.name
        for p in profile.input_ports
        if p.name not in clk_names and wmap.get(p.name, p.width) <= 4
    ]
    if not narrow_ports:
        return None

    narrow_set = set(narrow_ports)
    set_clauses = ["-set-def-inputs", "-set-init-undef"]
    for p in profile.input_ports:
        if p.name not in narrow_set:
            set_clauses.append(f"-set in_{p.name}_x 0")

    chp = "\n".join(_chparam_lines(profile.top, params))
    script = f"""read_verilog -sv {gold_path.resolve().as_posix()}
{chp}
hierarchy -check -top {profile.top}
proc
flatten
memory_map
opt_dff -keepdc
opt_expr -keepdc
opt_clean
clk2fflogic
xprop -formal -required -split-ports -assume-encoding
rename {profile.top} gold
design -stash gold_design

read_verilog -sv {cand_path.resolve().as_posix()}
{chp}
hierarchy -check -top {profile.top}
proc
flatten
memory_map
opt_dff -keepdc
opt_expr -keepdc
opt_clean
clk2fflogic
xprop -formal -required -split-ports -assume-encoding
rename {profile.top} gate
design -stash gate_design

design -copy-from gold_design gold
design -copy-from gate_design gate
miter -equiv -make_outputs -flatten gold gate miter
hierarchy -top miter
opt_clean
sat -verify -seq {steps} {' '.join(set_clauses)} -prove trigger 0 -show-ports miter
"""
    res = _run_yosys_sat_script(
        script,
        work_dir,
        "l1_seq_xprop",
        f"seq_xprop_k{steps}",
        VerificationStatus.BOUNDED_PASS.value,
        timeout,
        yosys_bin,
    )
    res.extra["xprop"] = True
    res.extra["x_allowed_ports"] = narrow_ports
    if res.status in {VerificationStatus.TIMEOUT.value, VerificationStatus.ERROR.value}:
        res.extra["advisory"] = True
    return res


def run_l1_formal(
    gold_path: Path,
    cand_path: Path,
    profile: RTLProfile,
    work_dir: Path,
    params: dict[str, Any] | None = None,
    config: AppConfig | None = None,
    timeout_scale: float = 1.0,
) -> dict[str, SubcheckResult]:
    """Run universal L1 formal verification checks appropriate for the RTLProfile."""
    cfg = config or load_config()
    work_dir.mkdir(parents=True, exist_ok=True)
    bmc_to = max(5, int(cfg.l1_bmc_timeout_s * timeout_scale))
    frm_to = max(10, int(cfg.l1_formal_timeout_s * timeout_scale))

    results: dict[str, SubcheckResult] = {}

    def _maybe_add_comb_xprop() -> None:
        rx = run_comb_xprop_check(
            gold_path,
            cand_path,
            profile,
            work_dir / "comb_xprop",
            params=params,
            timeout=max(3, min(8, frm_to // 3)),
            yosys_bin=cfg.yosys_bin,
        )
        results[rx.name] = rx

    def _maybe_add_seq_xprop() -> None:
        rx = run_seq_xprop_check(
            gold_path,
            cand_path,
            profile,
            work_dir / "seq_xprop",
            params=params,
            steps=4,
            timeout=max(4, min(8, frm_to // 3)),
            yosys_bin=cfg.yosys_bin,
        )
        if rx is not None:
            results[rx.name] = rx

    # ---------------- COMBINATIONAL ----------------
    if not profile.is_sequential:
        if profile.has_4state_literals:
            r4 = _run_comb_4state_sat(
                gold_path, cand_path, profile, work_dir / "comb_4state", params, frm_to, cfg.yosys_bin
            )
            results[r4.name] = r4
            if r4.status == VerificationStatus.PROVEN.value:
                _maybe_add_comb_xprop()
            return results

        rf = _run_comb_fraig_sat(
            gold_path, cand_path, profile, work_dir / "comb_fraig", params, frm_to, cfg.yosys_bin
        )
        results[rf.name] = rf
        if rf.status in {VerificationStatus.PROVEN.value, VerificationStatus.FAIL.value}:
            return results

        # Fallback to native SAT without fraig if fraig timed out or errored
        r4 = _run_comb_4state_sat(
            gold_path, cand_path, profile, work_dir / "comb_sat_fb", params, frm_to, cfg.yosys_bin
        )
        results[r4.name] = r4
        return results

    # ---------------- SEQUENTIAL ----------------
    out_names = {p.name for p in profile.output_ports}
    has_unreset_output = any(u in out_names for u in profile.unreset_registers)
    needs_4state_seq = profile.has_4state_literals or has_unreset_output

    # Multi-clock or low-confidence or 4-state/unreset-output sequential:
    # Always run Yosys native 4-state -keepdc -set-init-undef bounded SAT!
    if needs_4state_seq or len(profile.clocks) != 1 or profile.signal_confidence == SignalConfidence.LOW.value:
        seq_steps = 12 if timeout_scale >= 1.5 else 10
        use_c2ff = len(profile.clocks) != 1 or profile.signal_confidence == SignalConfidence.LOW.value
        r_seq4 = _run_seq_bounded_4state(
            gold_path,
            cand_path,
            profile,
            work_dir / "seq_4state",
            params,
            steps=4 if use_c2ff else seq_steps,
            use_clk2fflogic=use_c2ff,
            timeout=frm_to,
            yosys_bin=cfg.yosys_bin,
        )
        if not use_c2ff and seq_steps > 10 and r_seq4.status == VerificationStatus.TIMEOUT.value:
            r_fb = _run_seq_bounded_4state(
                gold_path,
                cand_path,
                profile,
                work_dir / "seq_4state_k10",
                params,
                steps=10,
                use_clk2fflogic=False,
                timeout=min(frm_to, 30),
                yosys_bin=cfg.yosys_bin,
            )
            if r_fb.status in {VerificationStatus.BOUNDED_PASS.value, VerificationStatus.FAIL.value}:
                r_fb.extra.update(
                    target_depth=seq_steps,
                    completed_depth=10,
                    target_timeout_s=frm_to,
                )
                if r_fb.status == VerificationStatus.BOUNDED_PASS.value:
                    r_fb.proof_scope = f"bounded_4state_k10(target_k{seq_steps}_timeout)"
                r_seq4 = r_fb
        results[r_seq4.name] = r_seq4
        if needs_4state_seq and r_seq4.status in {VerificationStatus.PROVEN.value, VerificationStatus.BOUNDED_PASS.value}:
            _maybe_add_seq_xprop()
        return results

    # Standard single-clock 2-state sequential design:
    # L1a: quick 4-step clk2fflogic check (catches async/sync reset mismatch & polarity bugs immediately!)
    if any(r.is_async for r in profile.resets):
        r_l1a = _run_seq_bounded_4state(
            gold_path,
            cand_path,
            profile,
            work_dir / "l1a_clk2ff",
            params,
            steps=4,
            use_clk2fflogic=True,
            timeout=bmc_to,
            yosys_bin=cfg.yosys_bin,
        )
        results[r_l1a.name] = r_l1a
        if r_l1a.status == VerificationStatus.FAIL.value:
            return results

    # Induction is often cheaper than state exploration for fixed-latency presum arithmetic.
    if profile.resets:
        is_arith_pipe = profile.arithmetic.get("kind") == "presum"
        induction = None
        if cfg.agent_variant == "D" and is_arith_pipe:
            induction = _run_sby_seq_prove(
                gold_path, cand_path, profile, work_dir / "l1b_induction", params,
                engine="smtbmc bitwuzla", mode="prove",
                depth=max(12, int(profile.arithmetic.get("latency", 4)) + 3),
                timeout=min(frm_to, 15), sby_bin=cfg.sby_bin, yosys_bin=cfg.yosys_bin,
            )
            results[induction.name] = induction
            if induction.status in {VerificationStatus.PROVEN.value, VerificationStatus.FAIL.value}:
                return results
            # Mark non-terminal fallback engine as advisory so it never masks a later proof.
            if induction.status == VerificationStatus.ERROR.value:
                results.pop(induction.name)
            elif induction.status == VerificationStatus.INCONCLUSIVE.value:
                induction.extra["advisory"] = True
        r_pdr = _run_sby_seq_prove(
            gold_path,
            cand_path,
            profile,
            work_dir / "l1b_pdr",
            params,
            engine="abc pdr",
            mode="prove",
            depth=0,
            timeout=frm_to,
            sby_bin=cfg.sby_bin, yosys_bin=cfg.yosys_bin,
        )
        if induction is not None and induction.status == VerificationStatus.ERROR.value:
            r_pdr.extra["induction_error"] = induction.to_dict()
        results[r_pdr.name] = r_pdr
        if r_pdr.status in {VerificationStatus.PROVEN.value, VerificationStatus.FAIL.value}:
            return results
        if r_pdr.status == VerificationStatus.INCONCLUSIVE.value:
            r_pdr.extra["advisory"] = True

        if cfg.agent_variant == "D":
            alt_eng = "smtbmc boolector" if is_arith_pipe else "smtbmc bitwuzla"
            r_alt = _run_sby_seq_prove(
                gold_path, cand_path, profile, work_dir / "l1b_prove_alt", params,
                engine=alt_eng, mode="prove", depth=12,
                timeout=min(frm_to, 12), sby_bin=cfg.sby_bin, yosys_bin=cfg.yosys_bin,
            )
            results[r_alt.name] = r_alt
            if r_alt.status in {VerificationStatus.PROVEN.value, VerificationStatus.FAIL.value}:
                return results
            if r_alt.status == VerificationStatus.INCONCLUSIVE.value:
                r_alt.extra["advisory"] = True

        # Fallback: smtbmc bitwuzla bmc
        r_smt = _run_sby_seq_prove(
            gold_path,
            cand_path,
            profile,
            work_dir / "l1b_smtbmc",
            params,
            engine="smtbmc bitwuzla",
            mode="bmc",
            depth=16 if timeout_scale >= 1.5 else 12,
            timeout=frm_to,
            sby_bin=cfg.sby_bin, yosys_bin=cfg.yosys_bin,
        )
        results[r_smt.name] = r_smt
        return results

    # No detected reset: bounded 4-state -set-init-undef check
    r_nr = _run_seq_bounded_4state(
        gold_path,
        cand_path,
        profile,
        work_dir / "l1_noreset_bmc",
        params,
        steps=8,
        use_clk2fflogic=False,
        timeout=frm_to,
        yosys_bin=cfg.yosys_bin,
    )
    results[r_nr.name] = r_nr
    return results


def upgrade_bounded_proof(
    gold_path: Path,
    cand_path: Path,
    profile: RTLProfile,
    work_dir: Path,
    params: dict[str, Any] | None = None,
    config: AppConfig | None = None,
) -> dict[str, SubcheckResult]:
    """Attempt upgrading a BOUNDED_PASS sequential candidate to PROVEN via SMT induction."""
    cfg = config or load_config()
    if not profile.is_sequential or not profile.resets or len(profile.clocks) != 1:
        return {}
    out_names = {p.name for p in profile.output_ports}
    if profile.has_4state_literals or any(u in out_names for u in profile.unreset_registers):
        return {}
    work_dir.mkdir(parents=True, exist_ok=True)
    to = max(15, int(cfg.l1_formal_timeout_s * 1.5))
    depth = max(12, int(profile.arithmetic.get("latency", 4)) + 3)
    results: dict[str, SubcheckResult] = {}
    for eng in ("smtbmc bitwuzla", "smtbmc boolector"):
        sub = work_dir / f"upgrade_{eng.replace(' ', '_')}"
        r = _run_sby_seq_prove(
            gold_path, cand_path, profile, sub, params,
            engine=eng, mode="prove", depth=depth,
            timeout=to, sby_bin=cfg.sby_bin, yosys_bin=cfg.yosys_bin,
        )
        results[f"upgrade_{r.name}"] = r
        if r.status in {VerificationStatus.PROVEN.value, VerificationStatus.FAIL.value}:
            return results
    return results
