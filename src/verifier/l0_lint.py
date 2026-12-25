"""L0 millisecond-scale syntax, interface, parameter, signedness, and redline checks."""

from __future__ import annotations

import json
import os
import re
import subprocess
import time
from pathlib import Path
from typing import Any

from src.utils.config import AppConfig, load_config
from src.utils.schemas import FailureClass, RTLProfile, SubcheckResult, VerificationStatus
from src.utils.verilog_utils import audit_candidate_static, find_nonsynth_4state_ops

ALT_PARAM_HAZARD_RE = re.compile(
    r"(?:out of order|out of bounds|Setting\s+.+?\s+to undef|Range\s+.+?\s+select out of bounds|"
    r"Resizing cell port|Selection\s+.+?\s+out of range|truncated|exceeds range)",
    re.I,
)


def run_l0_lint(
    gold_path: Path,
    cand_path: Path,
    profile: RTLProfile,
    work_dir: Path,
    config: AppConfig | None = None,
) -> tuple[SubcheckResult, str]:
    """Run L0 static redline audit, iverilog syntax check, Yosys check -assert, and optional verilator lint.

    Returns (SubcheckResult, FailureClass.value).
    """
    t0 = time.monotonic()
    cfg = config or load_config()
    work_dir.mkdir(parents=True, exist_ok=True)

    gold_text = gold_path.resolve().read_text(encoding="utf-8-sig")
    cand_text = cand_path.resolve().read_text(encoding="utf-8-sig")

    # 1. Static interface, parameter-default, signedness, and netlist-writeback audit
    audit = audit_candidate_static(
        gold_text,
        cand_text,
        profile.top,
        parameterized=bool(profile.params),
    )
    if audit["disqualified"]:
        flags = audit["flags"]
        is_netlist = audit["is_netlist_like"] or audit["non_default_param_hazard"]
        fclass = FailureClass.NETLIST_REDLINE.value if is_netlist else FailureClass.INTERFACE_ERROR.value
        return (
            SubcheckResult(
                name="l0_lint",
                status=VerificationStatus.FAIL.value,
                proof_scope="l0_static_audit",
                detail=f"Static redline/interface violation: {', '.join(flags)}",
                elapsed_s=round(time.monotonic() - t0, 3),
                extra={"audit": audit, "flags": flags},
            ),
            fclass,
        )

    # 1b. Reject non-synthesizable 4-state equality / $isunknown operators introduced in candidate
    gold_nonsynth = find_nonsynth_4state_ops(gold_text)
    cand_nonsynth = find_nonsynth_4state_ops(cand_text)
    if cand_nonsynth and not gold_nonsynth:
        return (
            SubcheckResult(
                name="l0_lint",
                status=VerificationStatus.FAIL.value,
                proof_scope="l0_nonsynth_4state",
                detail=(
                    "Non-synthesizable 4-state operator (=== / !== / $isunknown) introduced in candidate RTL; "
                    "preserve X/Z via synthesizable 2-state input/mode predicates instead"
                ),
                elapsed_s=round(time.monotonic() - t0, 3),
                extra={"audit": audit, "nonsynth_ops": cand_nonsynth[:5]},
            ),
            FailureClass.SYNTAX_ERROR.value,
        )

    # 2. iverilog -g2012 -t null syntax probe
    try:
        iv = subprocess.run(
            [cfg.iverilog_bin, "-g2012", "-s", profile.top, "-t", "null", str(cand_path.resolve())],
            cwd=work_dir,
            capture_output=True,
            text=True,
            errors="replace",
            timeout=20,
        )
    except subprocess.TimeoutExpired:
        return (
            SubcheckResult(
                name="l0_lint",
                status=VerificationStatus.TIMEOUT.value,
                detail="iverilog syntax check timed out",
                elapsed_s=round(time.monotonic() - t0, 3),
            ),
            FailureClass.VERIFY_TIMEOUT.value,
        )
    except OSError as exc:
        return (
            SubcheckResult(
                name="l0_lint",
                status=VerificationStatus.ERROR.value,
                detail=f"iverilog unavailable: {exc}",
                elapsed_s=round(time.monotonic() - t0, 3),
            ),
            FailureClass.TOOL_ERROR.value,
        )

    if iv.returncode != 0:
        err = (iv.stderr or iv.stdout).strip()[:600]
        return (
            SubcheckResult(
                name="l0_lint",
                status=VerificationStatus.FAIL.value,
                proof_scope="l0_syntax",
                detail=f"iverilog syntax error: {err}",
                elapsed_s=round(time.monotonic() - t0, 3),
                extra={"audit": audit, "compiler_output": err},
            ),
            FailureClass.SYNTAX_ERROR.value,
        )

    # 3. Yosys hierarchy + proc + check -assert + JSON port width/direction double-check
    json_out = work_dir / "l0_cand.json"
    ys_file = work_dir / "l0_check.ys"
    ys_file.write_text(
        "\n".join(
            [
                f"read_verilog -sv {cand_path.resolve().as_posix()}",
                f"hierarchy -check -top {profile.top}",
                "proc",
                "check -assert",
                f"write_json {json_out.resolve().as_posix()}",
                "",
            ]
        ),
        encoding="utf-8",
        newline="\n",
    )
    try:
        yp = subprocess.run(
            [cfg.yosys_bin, "-q", "-s", ys_file.name],
            cwd=work_dir,
            capture_output=True,
            text=True,
            errors="replace",
            timeout=25,
        )
    except subprocess.TimeoutExpired:
        return (
            SubcheckResult(
                name="l0_lint",
                status=VerificationStatus.TIMEOUT.value,
                detail="yosys L0 check timed out",
                elapsed_s=round(time.monotonic() - t0, 3),
            ),
            FailureClass.VERIFY_TIMEOUT.value,
        )
    except OSError as exc:
        return (
            SubcheckResult(
                name="l0_lint",
                status=VerificationStatus.ERROR.value,
                detail=f"yosys unavailable: {exc}",
                elapsed_s=round(time.monotonic() - t0, 3),
            ),
            FailureClass.TOOL_ERROR.value,
        )

    if yp.returncode != 0:
        err = (yp.stderr or yp.stdout).strip()[:600]
        return (
            SubcheckResult(
                name="l0_lint",
                status=VerificationStatus.FAIL.value,
                proof_scope="l0_yosys_check",
                detail=f"Yosys elaboration/check failed: {err}",
                elapsed_s=round(time.monotonic() - t0, 3),
                extra={"audit": audit, "yosys_output": err},
            ),
            FailureClass.SYNTAX_ERROR.value,
        )

    # Cross-check expanded Yosys JSON port widths & directions against Gold RTLProfile
    if json_out.is_file():
        try:
            jdata = json.loads(json_out.read_text(encoding="utf-8"))
            cmod = jdata.get("modules", {}).get(profile.top, {})
            cports = cmod.get("ports", {})
            diffs: list[str] = []
            for gp in profile.ports:
                cp = cports.get(gp.name)
                if not cp:
                    diffs.append(f"missing port {gp.name}")
                    continue
                cw = len(cp.get("bits", []))
                cd = cp.get("direction", "")
                if cw != gp.width or cd != gp.direction:
                    diffs.append(f"{gp.name}: gold=({gp.direction},{gp.width}) vs cand=({cd},{cw})")
            if len(cports) != len(profile.ports):
                extra_ports = sorted(set(cports.keys()) - {p.name for p in profile.ports})
                if extra_ports:
                    diffs.append(f"extra ports: {extra_ports}")
            if diffs:
                return (
                    SubcheckResult(
                        name="l0_lint",
                        status=VerificationStatus.FAIL.value,
                        proof_scope="l0_json_interface",
                        detail=f"Expanded interface mismatch: {'; '.join(diffs)}",
                        elapsed_s=round(time.monotonic() - t0, 3),
                        extra={"audit": audit, "port_diffs": diffs},
                    ),
                    FailureClass.INTERFACE_ERROR.value,
                )
        except (OSError, json.JSONDecodeError):
            pass

    # 4. Non-fatal Verilator lint advisory (captures high-risk LATCH / UNDRIVEN warnings without false fails)
    verilator_warnings: list[str] = []
    try:
        # Verilator's own Perl wrapper reads $ENV{VERILATOR_BIN} to locate its C++ binary;
        # stripping VERILATOR_BIN prevents recursive self-invocation when .env sets VERILATOR_BIN=verilator.
        vl_env = {k: v for k, v in os.environ.items() if k != "VERILATOR_BIN"}
        vl = subprocess.run(
            [
                cfg.verilator_bin,
                "--lint-only",
                "-Wno-fatal",
                "-Wno-DECLFILENAME",
                "-Wno-SIMILARNAME",
                "-Wno-UNUSED",
                str(cand_path.resolve()),
            ],
            cwd=work_dir,
            env=vl_env,
            capture_output=True,
            text=True,
            errors="replace",
            timeout=15,
        )
        for line in (vl.stderr or "").splitlines():
            if any(tag in line for tag in ("%Warning-LATCH", "%Warning-UNDRIVEN", "%Warning-COMBDLY", "%Error")):
                verilator_warnings.append(line.strip())
    except (OSError, subprocess.TimeoutExpired):
        pass

    return (
        SubcheckResult(
            name="l0_lint",
            status=VerificationStatus.PROVEN.value,
            proof_scope="l0_clean",
            detail="L0 syntax, interface, parameter-default, signedness, and redline checks passed",
            elapsed_s=round(time.monotonic() - t0, 3),
            extra={"audit": audit, "verilator_warnings": verilator_warnings[:5]},
        ),
        FailureClass.NONE.value,
    )


def parameter_proposals(profile: RTLProfile) -> list[dict[str, int]]:
    """Try joint perturbations first, then bounded single-parameter probes."""
    base = {p.name: p.default_int for p in profile.params if p.default_int and p.default_int > 1}
    if not base:
        return []
    proposals = [
        {k: max(2, v // 2) for k, v in base.items()},
        {k: v + max(1, v // 4) for k, v in base.items()},
    ]
    for key in sorted(base, key=base.get, reverse=True)[:3]:
        step = max(1, base[key] // 8)
        for delta in (-step, step):
            proposals.append({**base, key: max(2, base[key] + delta)})
    return [p for i, p in enumerate(proposals) if p != base and p not in proposals[:i]]


def probe_parameter_set(path: Path, top: str, params: dict[str, int], work: Path, cfg: AppConfig) -> dict:
    """Distinguish source hazards from an unavailable tool or timeout."""
    work.mkdir(parents=True, exist_ok=True)
    result = {"params": params, "status": "unverified"}
    flags = [f"-P{top}.{k}={v}" for k, v in params.items()]
    chp = " ".join(f"-set {k} {v}" for k, v in params.items())
    script = (
        f'read_verilog -sv "{path.resolve().as_posix()}"\nchparam {chp} {top}\n'
        f"hierarchy -check -top {top}\nproc; opt_clean; check -assert\nwrite_json ports.json\n"
    )
    (work / "probe.ys").write_text(script, encoding="utf-8", newline="\n")
    try:
        for cmd in ([cfg.iverilog_bin, "-g2012", "-Wall", "-tnull", "-s", top, *flags, str(path.resolve())],
                    [cfg.yosys_bin, "-q", "-s", "probe.ys"]):
            proc = subprocess.run(cmd, cwd=work, capture_output=True, text=True, errors="replace", timeout=15)
            log = proc.stderr + proc.stdout
            (work / (Path(cmd[0]).name + ".log")).write_text(log, encoding="utf-8", newline="\n")
            hazard = ALT_PARAM_HAZARD_RE.search(log)
            if proc.returncode or hazard:
                reason = next((line for line in log.splitlines() if ALT_PARAM_HAZARD_RE.search(line)), log[-300:])
                return dict(result, status="invalid" if hazard or proc.returncode > 0 else "unverified",
                            reason=reason[:300])
        data = json.loads((work / "ports.json").read_text(encoding="utf-8"))
        ports = data["modules"][top]["ports"]
        signature = {name: [p["direction"], len(p["bits"]), p.get("signed", 0),
                            p.get("offset", 0), p.get("upto", 0)] for name, p in ports.items()}
        if not signature or any(not s[1] for s in signature.values()):
            return dict(result, reason="Missing elaborated ports")
        return dict(result, status="elaborated", ports=signature)
    except (OSError, KeyError, ValueError, subprocess.TimeoutExpired) as exc:
        return dict(result, reason=str(exc)[:300])


def discover_valid_alt_params(
    gold_path: Path,
    profile: RTLProfile,
    work_dir: Path,
    config: AppConfig | None = None,
) -> list[dict[str, int]]:
    """Compatibility API for clean elaboration. Final verification also requires Gold self-proof."""
    cfg = config or load_config()
    return [params for i, params in enumerate(parameter_proposals(profile))
            if probe_parameter_set(gold_path, profile.top, params, work_dir / f"probe_{i}", cfg)["status"]
            == "elaborated"]
