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
    if not ir or ir.get("kind") not in {"presum", "restore"}:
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
    events: dict[str, list[tuple[int, str]]] = {}
    end_t = 0
    for inst in ("__rtlo_miter", "miter"):
        try:
            events, end_t = parse_vcd_scope(trace_vcd_path, instance=inst)
            if events and end_t > 0:
                break
        except (OSError, ValueError):
            continue
    if not events or end_t <= 0:
        return None, [], []

    in_names = [p.name for p in profile.input_ports]
    out_names = [p.name for p in profile.output_ports]
    rf_key = "__rtlo_reset_finish" if "__rtlo_reset_finish" in events else "reset_finish"

    def _sig_key(prefix: str, op: str) -> str:
        k_new = f"__rtlo_{prefix}_{op}"
        return k_new if k_new in events else f"{prefix}_{op}"

    # Collect all timestamps where any gold_<out> != gate_<out>
    all_ts = sorted({t for ev in events.values() for t, _ in ev})
    fail_t: int | None = None
    diff_ports: list[str] = []
    for t in all_ts:
        if val_at(events.get(rf_key, []), t) == "0":
            continue
        dps = []
        for op in out_names:
            gv = val_at(events.get(_sig_key("gold", op), []), t)
            cv = val_at(events.get(_sig_key("gate", op), []), t)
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
            f"{op}:{val_at(events.get(_sig_key('gold', op), []), ts)}/{val_at(events.get(_sig_key('gate', op), []), ts)}"
            for op in diff_ports[:4]
        ]
        tag = " <-- ASSERT_FAIL" if ts == fail_t else ""
        rows.append(f"step_t={ts}: IN[{', '.join(ins)}] | OUT(gold/cand)[{', '.join(outs)}]{tag}")

    def outputs(prefix):
        return {p: val_at(events.get(_sig_key(prefix, p), []), fail_t) for p in out_names}

    notes = _stage_notes(ir, {}, outputs("gold"), outputs("gate"))
    return fail_t, diff_ports, notes + rows[-(13 - len(notes)):]


def control_update(state: dict, profile: RTLProfile, digest: str,
                   cex: CounterexampleSummary | None) -> dict:
    """Count different failing RTL versions, not repeated reports of one failure."""
    ports = sorted(set(profile.control_output_candidates).intersection(cex.diff_ports)
                   if cex and cex.failure_class in {"SEQ_NEQ", "X_STATE_MISMATCH"} else ())
    if not ports:
        return dict(control_streak=0, control_hash="")
    if digest and digest == state.get("control_hash"):
        return {}
    streak = state.get("control_streak", 0) + 1
    return dict(control_hash=digest, control_streak=streak, control_ports=ports,
                local_pending=streak >= 2 or state.get("local_pending", False))


def _combine_dx_bits(d_bits: str | None, x_bits: str | None) -> str:
    """Combine Yosys xprop dual-rail (_d data, _x mask) binary strings into 3-state (0/1/x)."""
    if d_bits is None and x_bits is None:
        return ""
    if d_bits is None:
        return "".join("x" if ch == "1" else "0" for ch in (x_bits or ""))
    if x_bits is None:
        return d_bits.lower()
    w = max(len(d_bits), len(x_bits))
    d = d_bits.lower().zfill(w)
    x = x_bits.lower().zfill(w)
    return "".join("x" if xb == "1" else db for db, xb in zip(d, x))


def _parse_xprop_sat_witness(log_text: str) -> tuple[int | None, list[str], list[str], list[str]]:
    """Decode Yosys xprop dual-rail SAT witness into compact 3-state summary lines."""
    lines = log_text.splitlines()
    raw_steps: dict[int, dict[str, dict[str, str]]] = {}
    in_table = False
    is_seq = False
    for ln in lines:
        if "Signal Name" in ln and "Dec" in ln:
            in_table = True
            is_seq = "Time" in ln
            raw_steps = {}
            continue
        if in_table:
            s = ln.strip()
            if not s or s.startswith("Solving") or s.startswith("Proof") or s.startswith("ERROR:"):
                if raw_steps:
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
            bucket = raw_steps.setdefault(
                step,
                {"in_d": {}, "in_x": {}, "gold_d": {}, "gold_x": {}, "gate_d": {}, "gate_x": {}, "misc": {}},
            )
            if sig == "trigger":
                bucket["misc"]["trigger"] = bin_val
            elif sig.startswith("in_") and sig.endswith("_d"):
                bucket["in_d"][sig[3:-2]] = bin_val
            elif sig.startswith("in_") and sig.endswith("_x"):
                bucket["in_x"][sig[3:-2]] = bin_val
            elif sig.startswith("gold_") and sig.endswith("_d"):
                bucket["gold_d"][sig[5:-2]] = bin_val
            elif sig.startswith("gold_") and sig.endswith("_x"):
                bucket["gold_x"][sig[5:-2]] = bin_val
            elif sig.startswith("gate_") and sig.endswith("_d"):
                bucket["gate_d"][sig[5:-2]] = bin_val
            elif sig.startswith("gate_") and sig.endswith("_x"):
                bucket["gate_x"][sig[5:-2]] = bin_val

    if not raw_steps:
        return None, [], [], []

    steps: dict[int, dict[str, Any]] = {}
    for st, b in raw_steps.items():
        in_ports = sorted(set(b["in_d"]) | set(b["in_x"]))
        gold_ports = sorted(set(b["gold_d"]) | set(b["gold_x"]))
        gate_ports = sorted(set(b["gate_d"]) | set(b["gate_x"]))
        steps[st] = {
            "in": {p: _combine_dx_bits(b["in_d"].get(p), b["in_x"].get(p)) for p in in_ports},
            "gold": {p: _combine_dx_bits(b["gold_d"].get(p), b["gold_x"].get(p)) for p in gold_ports},
            "gate": {p: _combine_dx_bits(b["gate_d"].get(p), b["gate_x"].get(p)) for p in gate_ports},
            "trigger": b["misc"].get("trigger"),
        }

    fail_step = None
    for st in sorted(steps.keys()):
        b = steps[st]
        if b["trigger"] == "1" or any(
            b["gold"].get(p) != b["gate"].get(p) for p in b["gold"]
        ):
            fail_step = st
            break
    if fail_step is None:
        fail_step = max(steps.keys())

    diff_ports = sorted(
        p for p in steps[fail_step]["gold"]
        if steps[fail_step]["gold"].get(p) != steps[fail_step]["gate"].get(p)
    )
    x_inputs = sorted(
        {
            p
            for st in sorted(steps.keys())
            if st <= fail_step
            for p, val in steps[st]["in"].items()
            if "x" in val
        }
    )
    x_label = ", ".join(x_inputs[:4]) if x_inputs else "unknown"
    d_label = ", ".join(diff_ports[:4]) if diff_ports else "outputs"
    step_note = f" at step={fail_step}" if is_seq else ""
    notes = [
        f"XZ_TRIGGER: xprop formal counterexample on inputs ({x_label}) -> diff on {diff_ports[:4]}{step_note}",
        (
            f"XZ_FIX_HINT: Preserve Gold's exact 3-state X-propagation from ({x_label}) to ({d_label}); "
            "avoid mux/carry-select bypasses that output known bits when Gold's arithmetic propagates X."
        ),
    ]

    chosen_steps = [st for st in sorted(steps.keys()) if fail_step - 2 <= st <= fail_step]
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

    return fail_step, diff_ports, x_inputs, (notes + rows[-(13 - len(notes)):])[:13]


def _fmt_sig_list(items: list[str], fallback: str) -> str:
    seen: list[str] = []
    for it in items:
        s = str(it).strip()
        if s and s not in seen:
            seen.append(s)
        if len(seen) >= 3:
            break
    return ", ".join(seen) if seen else fallback


def derive_xz_negative_constraint(
    failure_class: str,
    cex: CounterexampleSummary | None,
    subchecks: dict[str, SubcheckResult],
    profile: RTLProfile,
) -> str | None:
    """Distill a compact (<=160 chars) in-task 4-state prohibition from a verified X/Z counterexample."""
    if failure_class != FailureClass.X_STATE_MISMATCH.value or cex is None:
        return None

    rule: str
    if cex.source == "sync_reset_xz_guard":
        sc = subchecks.get("sync_reset_xz_guard")
        sc_extra = sc.extra if sc is not None else {}
        xz_in = list(sc_extra.get("xz_inputs") or [])
        dps = list(cex.diff_ports or sc_extra.get("diff_ports") or [])
        detail_and_lines = ((cex.headline or "") + "\n" + "\n".join(cex.lines)).lower()
        is_z_loss = any(
            tok in detail_and_lines for tok in ("gold=z", ":z/x", ":z/0", ":z/1")
        )
        reset_names = {r.name for r in profile.resets}
        if is_z_loss:
            rule = (
                f"DO NOT gate or shift-OR ({_fmt_sig_list(xz_in, 'control')}) -> "
                f"({_fmt_sig_list(dps, 'output')}); use direct wire/concatenation so Z propagates unchanged."
            )
        elif any(sig in reset_names for sig in xz_in):
            rule = (
                f"DO NOT invert or collapse reset check on ({_fmt_sig_list(xz_in, 'reset')}) "
                f"into unconditional else (diverges on {_fmt_sig_list(dps, 'output')} for X/Z)."
            )
        else:
            rule = (
                f"DO NOT invert if/else or rewrite ({_fmt_sig_list(xz_in, 'control')}) into "
                f"?: / {{W{{ctrl}}}} bit-mask or arithmetic (X poisons {_fmt_sig_list(dps, 'output')}); keep Gold's if/else branch."
            )
    elif cex.source == "l1_xprop":
        x_in: list[str] = []
        for sname, sc in subchecks.items():
            if sc.status == VerificationStatus.FAIL.value and (sc.extra.get("xprop") or "xprop" in sname):
                x_in = list(sc.extra.get("x_inputs") or [])
                break
        if not x_in:
            for ln in cex.lines:
                m = re.search(r"inputs \(([^)]+)\)", ln)
                if m and m.group(1) != "unknown":
                    x_in = [tok.strip() for tok in m.group(1).split(",") if tok.strip()]
                    break
        rule = (
            f"DO NOT break 3-state X-propagation from ({_fmt_sig_list(x_in, 'inputs')}) "
            f"to ({_fmt_sig_list(cex.diff_ports, 'outputs')}); avoid mux/select bypasses that mask X bits."
        )
    else:
        if not profile.is_sequential and cex.first_diff_time == 0:
            rule = (
                "DO NOT omit derived signals from combinational always @(...) sensitivity lists "
                f"(t=0 X diff on {_fmt_sig_list(cex.diff_ports, 'output')}); use always @* or assign."
            )
        else:
            rule = (
                "DO NOT replace Gold's 4-state 'x/'z outputs or unreset register behavior "
                f"on ({_fmt_sig_list(cex.diff_ports, 'output')}) with deterministic 0/1 values."
            )

    if len(rule) > 160:
        return rule[:157].rstrip() + "..."
    return rule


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
        if l0.extra.get("nonsynth_ops"):
            extra_lines.extend(l0.extra["nonsynth_ops"][:5])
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
            is_xprop = bool(sc.extra.get("xprop")) or "xprop" in name
            if is_xprop:
                fcls = FailureClass.X_STATE_MISMATCH.value
                log_tail = sc.extra.get("log_tail", "")
                fstep, diff_ports, x_inputs, rows = _parse_xprop_sat_witness(log_tail)
                sc.extra["x_inputs"] = x_inputs
                if not rows and log_tail:
                    rows = [ln.strip() for ln in log_tail.splitlines()[-8:] if ln.strip()]
                return (
                    fcls,
                    CounterexampleSummary(
                        failure_class=fcls,
                        source="l1_xprop",
                        headline=sc.detail,
                        first_diff_time=fstep,
                        diff_ports=diff_ports,
                        lines=rows[:13],
                    ),
                )

            is_x = "4state" in name or "keepdc" in sc.proof_scope
            base_fcls = FailureClass.SEQ_NEQ.value if profile.is_sequential else FailureClass.COMB_NEQ.value

            def _has_real_xz_bits(lines: list[str]) -> bool:
                return bool(re.search(r"[:=/][01xz]*[xz]", "\n".join(lines).lower()))

            trace_vcd = sc.extra.get("trace_vcd")
            if trace_vcd and Path(trace_vcd).is_file():
                ft, dps, rows = _parse_sby_trace_vcd(Path(trace_vcd), profile)
                if rows:
                    fcls = (
                        FailureClass.X_STATE_MISMATCH.value
                        if (is_x and profile.has_4state_literals and _has_real_xz_bits(rows))
                        else base_fcls
                    )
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
            fcls = (
                FailureClass.X_STATE_MISMATCH.value
                if (is_x and profile.has_4state_literals and _has_real_xz_bits(witness_lines))
                else base_fcls
            )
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
        if l2.name == "sync_reset_xz_guard":
            xz_inputs = l2.extra.get("xz_inputs", [])
            xz_events = l2.extra.get("xz_input_events", [])
            notes: list[str] = []
            if xz_events:
                notes.append(
                    f"XZ_TRIGGER: {', '.join(xz_events[:4])} -> diff on "
                    f"{l2.extra.get('diff_ports', [])} at t={l2.extra.get('first_diff_time')}"
                )
            ctrl_label = ", ".join(xz_inputs[:4]) if xz_inputs else "control/reset input"
            notes.append(
                f"XZ_FIX_HINT: Keep Gold's exact if/else polarity on ({ctrl_label}) — DO NOT rewrite into "
                "ternary ?:, ^ {W{ctrl}}, or + ctrl directly (in Verilog 4-state, if(x) takes else while ?:/arith spreads x); "
                "use bit concatenation {...} instead of shift-OR for valid/enable pipelines; never use ===/!==/$isunknown."
            )
            lines = (notes + list(l2.extra.get("window_lines", []))[-(13 - len(notes)):])[:13]
        else:
            lines = l2.extra.get("window_lines", [])[-13:]
        return (
            fcls,
            CounterexampleSummary(
                failure_class=fcls,
                source=l2.name,
                headline=l2.detail,
                first_diff_time=l2.extra.get("first_diff_time"),
                diff_ports=l2.extra.get("diff_ports", []),
                lines=lines,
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
