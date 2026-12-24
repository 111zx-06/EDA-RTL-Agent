"""Compact <=15-line counterexample extraction and 8-class failure classifier."""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

from src.utils.schemas import (
    CounterexampleSummary,
    FailureClass,
    RTLProfile,
    SubcheckResult,
    VerificationStatus,
)
from src.verifier.l2_sim import parse_vcd_scope, val_at


def _stage_notes(ir, inputs, gold, gate):
    """Locate a differing observable bit, without assuming candidate internal names."""
    if not ir:
        return []
    width = ir["width"]
    if ir["kind"] == "presum":
        notes = [f"pipeline latency={ir['latency']} samples; check valid={ir['valid']} and invalid hold"]
        port = ir["data"]
        if gold.get(port) and gate.get(port):
            for bit, (a, b) in enumerate(zip(gold[port][::-1], gate[port][::-1])):
                if a != b:
                    lane = min(bit // width, ir["latency"] - 1)
                    source = ir["stages"][lane-1]["carry"] if lane else "0"
                    notes.append(f"first differing low bit={bit}, lane={lane}, carry_in={source}, "
                                 f"enable={ir['stages'][lane]['enable']}")
                    break
        return notes

    def word(bits):
        return sum(int(inputs[name][-1-index]) << i for i, (name, index) in enumerate(bits))

    try:
        rem = 0
        for i, stage in enumerate(ir["stages"]):
            x = word(stage["x_inputs"]) if i == 0 else (rem << 1) | word(stage["x_inputs"][:1])
            b = word(stage["b_inputs"])
            take = int(x > b if ir["strict"] else x >= b)
            rem = (x - take*b) & ((1 << width) - 1)
            if not stage["quotient"]:
                continue
            port, bit = stage["quotient"]
            g, c = gold[port][-1-bit], gate[port][-1-bit]
            if g != c:
                return [f"first observable quotient mismatch stage={i}, {port}[{bit}]={g}/{c}; "
                        f"Gold step x={x}, divisor={b}, take={take}, remainder={rem}"]
        return [f"Gold final step remainder={rem}; inspect output gating and per-stage truncation"]
    except (TypeError, KeyError, ValueError, IndexError):
        return []


def _parse_yosys_sat_witness(log_text: str, ir=None) -> tuple[int | None, list[str], list[str]]:
    """Extract compact counterexample with IN[...] and OUT(gold/cand)[...] from Yosys SAT output."""
    lines = log_text.splitlines()
    # Map step -> {"in": {port: val}, "gold": {port: val}, "gate": {port: val}, "trigger": val}
    steps: dict[int, dict[str, dict[str, str]]] = {}
    in_table = False
    is_seq = False
    for ln in lines:
        if "Signal Name" in ln and "Dec" in ln:
            in_table = True
            is_seq = "Time" in ln
            steps = {}
            continue
        if in_table:
            s = ln.strip()
            if not s or s.startswith("Solving") or s.startswith("Proof") or s.startswith("ERROR:"):
                if steps:
                    break
                continue
            if s.startswith("---"):
                continue
            parts = s.split()
            if is_seq and len(parts) >= 5 and parts[0].isdigit():
                step = int(parts[0])
                sig = parts[1].lstrip("\\")
                bin_val = parts[-1]
            elif (not is_seq) and len(parts) >= 4:
                step = 0
                sig = parts[0].lstrip("\\")
                bin_val = parts[-1]
            else:
                continue
            bucket = steps.setdefault(step, {"in": {}, "gold": {}, "gate": {}, "misc": {}})
            if sig.startswith("in_"):
                bucket["in"][sig[3:]] = bin_val
            elif sig.startswith("gold_"):
                bucket["gold"][sig[5:]] = bin_val
            elif sig.startswith("gate_"):
                bucket["gate"][sig[5:]] = bin_val
            elif sig == "trigger":
                bucket["misc"]["trigger"] = bin_val

    if not steps:
        return None, [], []

    # Locate earliest step where trigger == '1' (or gold != gate), fallback to last step
    fail_step = None
    for st in sorted(steps.keys()):
        b = steps[st]
        if b["misc"].get("trigger") == "1" or any(
            b["gold"].get(p) != b["gate"].get(p) for p in b["gold"]
        ):
            fail_step = st
            break
    if fail_step is None:
        fail_step = max(steps.keys())

    # Format compact <=10-line summary (pre-fail step + fail step for seq, single step for comb)
    back = (ir or {}).get("latency", 0) + 1
    chosen_steps = [st for st in sorted(steps.keys()) if fail_step - back <= st <= fail_step]
    diff_ports = sorted(
        p for p in steps[fail_step]["gold"] if steps[fail_step]["gold"].get(p) != steps[fail_step]["gate"].get(p)
    )
    rows: list[str] = []
    for st in chosen_steps:
        b = steps[st]
        in_items = [f"{k}={v}" for k, v in sorted(b["in"].items())[:8]]
        out_keys = diff_ports if diff_ports else sorted(b["gold"].keys())[:4]
        out_items = [
            f"{k}:{b['gold'].get(k, '?')}/{b['gate'].get(k, '?')}"
            + ("*" if b["gold"].get(k) != b["gate"].get(k) else "")
            for k in out_keys[:6]
        ]
        tag = " <-- FIRST_DIFF" if st == fail_step else ""
        prefix = f"step={st}: " if is_seq else ""
        rows.append(f"{prefix}IN[{', '.join(in_items)}]{tag}")
        if out_items:
            rows.append(f"{prefix}OUT(gold/cand)[{', '.join(out_items)}]{tag}")
    failed = steps[fail_step]
    notes = _stage_notes(ir, failed["in"], failed["gold"], failed["gate"])
    return fail_step, diff_ports, notes + rows[-(13-len(notes)):]


def _parse_sby_trace_vcd(trace_vcd_path: Path, profile: RTLProfile) -> tuple[int | None, list[str], list[str]]:
    """Compress SBY engine_0/trace.vcd into compact pre-fail and fail cycle snapshots."""
    try:
        events, end_t = parse_vcd_scope(trace_vcd_path, instance="miter")
    except (OSError, ValueError):
        return None, [], []
    if not events or end_t <= 0:
        return None, [], []

    in_names = [p.name for p in profile.input_ports]
    out_names = [p.name for p in profile.output_ports]

    # Collect all timestamps where any gold_<out> != gate_<out>
    all_ts = sorted({t for ev in events.values() for t, _ in ev})
    fail_t: int | None = None
    diff_ports: list[str] = []
    for t in all_ts:
        if val_at(events.get("reset_finish", []), t) == "0":
            continue
        dps = []
        for op in out_names:
            gv = val_at(events.get(f"gold_{op}", []), t)
            cv = val_at(events.get(f"gate_{op}", []), t)
            if gv is not None and cv is not None and gv != cv:
                dps.append(op)
        if dps:
            fail_t = t
            diff_ports = dps
            break

    if fail_t is None:
        return None, [], []

    ir = profile.arithmetic
    clk = profile.clocks[0] if profile.clocks else None
    edges = [t for t, v in events.get(clk.name, []) if v == str(int(clk.posedge)) and t < fail_t] if clk else []
    prior = edges or [t for t in all_ts if t < fail_t]
    sample_ts = prior[-(ir.get("latency", 1) + 1):] + [fail_t]
    rows: list[str] = []
    for ts in sample_ts:
        ins = [f"{n}={val_at(events.get(n, []), ts)}" for n in in_names[:8]]
        outs = [
            f"{op}:{val_at(events.get(f'gold_{op}', []), ts)}/{val_at(events.get(f'gate_{op}', []), ts)}"
            for op in diff_ports[:4]
        ]
        tag = " <-- ASSERT_FAIL" if ts == fail_t else ""
        rows.append(f"step_t={ts}: IN[{', '.join(ins)}] | OUT(gold/cand)[{', '.join(outs)}]{tag}")
    def outputs(prefix):
        return {p: val_at(events.get(f"{prefix}_{p}", []), fail_t) for p in out_names}
    notes = _stage_notes(ir, {}, outputs("gold"), outputs("gate"))
    return fail_t, diff_ports, notes + rows[-(13-len(notes)):]


def control_update(state: dict, profile: RTLProfile, digest: str,
                   cex: CounterexampleSummary | None) -> dict:
    """Count different failing RTL versions, not repeated reports of one failure."""
    ports = sorted(set(profile.control_output_candidates).intersection(cex.diff_ports)
                   if cex and cex.failure_class == "SEQ_NEQ" else ())
    if not ports:
        return dict(control_streak=0, control_hash="")
    if digest and digest == state.get("control_hash"):
        return {}
    streak = state.get("control_streak", 0) + 1
    return dict(control_hash=digest, control_streak=streak, control_ports=ports,
                local_pending=streak >= 2 or state.get("local_pending", False))


def extract_counterexample(
    subchecks: dict[str, SubcheckResult],
    profile: RTLProfile,
    l0_failure_class: str = FailureClass.NONE.value,
) -> tuple[str, CounterexampleSummary | None]:
    """Classify failure into one of the 8 FailureClasses and build a <=15-line CounterexampleSummary."""
    # 1. L0 failure
    l0 = subchecks.get("l0_lint")
    if l0 and l0.status == VerificationStatus.FAIL.value:
        fcls = l0_failure_class if l0_failure_class != FailureClass.NONE.value else FailureClass.SYNTAX_ERROR.value
        extra_lines = []
        for key in ("compiler_output", "yosys_output"):
            if l0.extra.get(key):
                extra_lines.extend(str(l0.extra[key]).splitlines()[:8])
        if l0.extra.get("flags"):
            extra_lines.append(f"Flags: {', '.join(l0.extra['flags'])}")
        if l0.extra.get("port_diffs"):
            extra_lines.extend(l0.extra["port_diffs"][:6])
        return (
            fcls,
            CounterexampleSummary(
                failure_class=fcls,
                source="l0",
                headline=l0.detail[:220],
                lines=extra_lines[:10],
            ),
        )

    # 2. L1 formal counterexample
    for name, sc in subchecks.items():
        if name in {"l0_lint", "l2_sim", "sync_reset_xz_guard"}:
            continue
        if sc.status == VerificationStatus.FAIL.value:
            is_x = "4state" in name or "keepdc" in sc.proof_scope
            if is_x and profile.has_4state_literals:
                fcls = FailureClass.X_STATE_MISMATCH.value
            else:
                fcls = FailureClass.SEQ_NEQ.value if profile.is_sequential else FailureClass.COMB_NEQ.value

            trace_vcd = sc.extra.get("trace_vcd")
            if trace_vcd and Path(trace_vcd).is_file():
                ft, dps, rows = _parse_sby_trace_vcd(Path(trace_vcd), profile)
                if rows:
                    return (
                        fcls,
                        CounterexampleSummary(
                            failure_class=fcls,
                            source="l1_sby",
                            headline=sc.detail,
                            first_diff_time=ft,
                            diff_ports=dps,
                            lines=rows[:13],
                        ),
                    )

            log_tail = sc.extra.get("log_tail", "")
            fstep, sat_diff_ports, witness_lines = _parse_yosys_sat_witness(log_tail, profile.arithmetic)
            if not witness_lines and log_tail:
                witness_lines = [ln.strip() for ln in log_tail.splitlines()[-8:] if ln.strip()]
            return (
                fcls,
                CounterexampleSummary(
                    failure_class=fcls,
                    source="l1_sat",
                    headline=sc.detail,
                    first_diff_time=fstep,
                    diff_ports=sat_diff_ports,
                    lines=witness_lines[:13],
                ),
            )

    # 3. L2 simulation counterexample
    l2 = subchecks.get("l2_sim")
    guard = subchecks.get("sync_reset_xz_guard")
    if guard and guard.status == VerificationStatus.FAIL.value:
        l2 = guard
    if l2 and l2.status == VerificationStatus.FAIL.value:
        has_xz = bool(l2.extra.get("has_xz_diff", False))
        if has_xz:
            fcls = FailureClass.X_STATE_MISMATCH.value
        else:
            fcls = FailureClass.SEQ_NEQ.value if profile.is_sequential else FailureClass.COMB_NEQ.value
        return (
            fcls,
            CounterexampleSummary(
                failure_class=fcls,
                source=l2.name,
                headline=l2.detail,
                first_diff_time=l2.extra.get("first_diff_time"),
                diff_ports=l2.extra.get("diff_ports", []),
                lines=l2.extra.get("window_lines", [])[-13:],
            ),
        )

    # 4. Non-counterexample failures (ERROR / TIMEOUT / INCONCLUSIVE)
    statuses = [sc.status for sc in subchecks.values()]
    if VerificationStatus.ERROR.value in statuses:
        err_sc = next(sc for sc in subchecks.values() if sc.status == VerificationStatus.ERROR.value)
        return (
            FailureClass.TOOL_ERROR.value,
            CounterexampleSummary(
                failure_class=FailureClass.TOOL_ERROR.value,
                source=err_sc.name,
                headline=err_sc.detail[:220],
            ),
        )
    if VerificationStatus.TIMEOUT.value in statuses:
        to_sc = next(sc for sc in subchecks.values() if sc.status == VerificationStatus.TIMEOUT.value)
        return (
            FailureClass.VERIFY_TIMEOUT.value,
            CounterexampleSummary(
                failure_class=FailureClass.VERIFY_TIMEOUT.value,
                source=to_sc.name,
                headline=to_sc.detail[:220],
            ),
        )
    if VerificationStatus.INCONCLUSIVE.value in statuses:
        inc_sc = next(sc for sc in subchecks.values() if sc.status == VerificationStatus.INCONCLUSIVE.value)
        return (
            FailureClass.TOOL_ERROR.value,
            CounterexampleSummary(
                failure_class=FailureClass.TOOL_ERROR.value,
                source=inc_sc.name,
                headline=inc_sc.detail[:220],
            ),
        )
    return FailureClass.NONE.value, None
