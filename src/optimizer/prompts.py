"""Prefix-cache-friendly prompt builders with SemanticGuardrails, Playbook, and quantitative history."""

from __future__ import annotations

import json
from typing import Any

from src.optimizer.playbook import select_playbook_cards
from src.optimizer.strategy import STRATEGY_DESCRIPTIONS


SYSTEM_PROMPT = """Optimize synthesizable RTL for Yosys + ABC, Nangate45.
Minimize J = 0.5*Area/Base_Area + 0.3*Delay/Base_Delay. Each 1% area cost needs >1.67% delay reduction. Prefer sharing and short control paths. Avoid speculative duplication with small delay gains.
Structural changes are STRONGLY ENCOURAGED. Consider precomputation, factoring logic, arithmetic partitioning, and fewer registers. Use internal localparam integer OPT_BLK or OPT_SPLIT if useful.
Emit ONLY readable Verilog/SystemVerilog in the requested format. Keep the exact module name, ordered port signatures, parameterized widths and defaults. No mapped netlists or internal Yosys cells.
Match Gold outputs every cycle including latency, holds, priorities, omitted resets and X/Z behavior. Keep the exact reset, enable and direction predicates. A false if-test also includes X/Z, so inverting a condition and swapping branches can change behavior. Use direct wiring for delayed controls to preserve Z. Never detect X/Z using non-synthesizable RTL.
"""


LOCAL_SYSTEM = """LOCKED-CONTROL DATAPATH EDIT ONLY. Freeze the module header, all `always @(...)` headers,
all `if`/`else`/`case`/`default`/`endcase` conditions, all reset branches (including omitted resets),
and all control-output/clock/reset assignments verbatim.
You may: (1) add local `wire`/`reg`/`localparam` helper declarations; (2) rewrite combinational
`assign`/`wire`/`always @(*)` datapath expressions; (3) rewrite non-blocking datapath RHS expressions
keeping the exact `lhs <=` prefix. Preserve operand widths, signedness, carry, overflow, and 4-state
X/Z behavior. Share equal arithmetic expressions across mutually exclusive branches.
For equal unsigned operands zero-extended to W+1, (A & B) + (A | B) equals A + B.
Return exact SEARCH/REPLACE blocks only."""


def _format_negative_constraints(constraints: list[str] | None) -> str:
    if not constraints:
        return ""
    items: list[str] = []
    for raw in constraints:
        s = str(raw).strip()
        if s and s not in items:
            items.append(s)
        if len(items) >= 4:
            break
    if not items:
        return ""
    return "\n## Learned In-Task 4-State Prohibitions (Strictly Obey)\n" + "\n".join(
        f"- {c}" for c in items
    ) + "\n"


def build_local_messages(
    parent: str,
    ports: list[str],
    target: str,
    negative_constraints: list[str] | None = None,
) -> list[dict[str, str]]:
    neg_section = _format_negative_constraints(negative_constraints)
    return [{"role": "system", "content": LOCAL_SYSTEM},
            {"role": "user", "content": (
                f"Previous control failures on {ports}. Objective: {target}."
                + (f"\n{neg_section.strip()}" if neg_section else "")
                + "\nUse this format:\n<<<<<<< SEARCH\nold line\n=======\nnew line\n>>>>>>> REPLACE\n"
                + parent)}]


def build_generation_messages(
    parent_rtl: str,
    guardrails: dict[str, Any],
    baseline_metrics: dict[str, Any],
    parent_metrics: dict[str, Any],
    parent_bottleneck: dict[str, Any],
    strategy_name: str,
    sliding_history: list[dict[str, Any]],
    round_idx: int,
    playbook_cards: list[str] | None = None,
    extra_directive: str = "",
    edit_mode: str = "full",
    negative_constraints: list[str] | None = None,
) -> list[dict[str, str]]:
    """Construct cache-friendly [system, user] messages with bottleneck ledger, playbook & history."""
    strat_desc = STRATEGY_DESCRIPTIONS.get(strategy_name, strategy_name)
    history_lines = []
    for item in sliding_history[-4:]:
        parts = [
            f"- Round {item.get('round')}: strat={item.get('strategy')}",
            f"status={item.get('status')}",
        ]
        if item.get("area") is not None and item.get("delay") is not None:
            da = item.get("d_area_pct")
            dd = item.get("d_delay_pct")
            da_s = f"({da:+.1f}%)" if isinstance(da, (int, float)) else ""
            dd_s = f"({dd:+.1f}%)" if isinstance(dd, (int, float)) else ""
            parts.append(f"area={item.get('area')}{da_s} delay={item.get('delay')}{dd_s} J={item.get('score_j')}")
        if item.get("drag_dim"):
            parts.append(f"drag={item.get('drag_dim')}")
        if item.get("crit_summary"):
            parts.append(f"crit={item.get('crit_summary')}")
        elif item.get("note"):
            parts.append(f"note={str(item.get('note', ''))[:90]}")
        history_lines.append(" ".join(parts))
    history_block = "\n".join(history_lines) if history_lines else "(none yet)"

    cards = playbook_cards if playbook_cards is not None else select_playbook_cards(parent_bottleneck, max_cards=2)
    playbook_section = ""
    if cards:
        playbook_section = "\n## Feature-Matched Micro-Architecture Playbook\n" + "\n".join(cards) + "\n"

    directive_section = ""
    if extra_directive:
        directive_section = f"\n## Mandatory Round Directive\n{extra_directive.strip()}\n"

    neg_section = _format_negative_constraints(negative_constraints)

    guard_json = json.dumps(guardrails, ensure_ascii=False, separators=(",", ":"))
    bn_json = json.dumps(parent_bottleneck, ensure_ascii=False, separators=(",", ":"))

    if edit_mode == "block_patch":
        format_block = """OUTPUT FORMAT (STRICT — BLOCK SEARCH/REPLACE MODE):
1. First emit a compact 4-to-6-line `PLAN:` block:
PLAN:
- Invariant: <observable port/cycle/4-state equivalence guarantee>
- FF_Change: <internal register count/width/reset restructuring, or none>
- CritPath_Cut: <exact logic/carry/mux restructuring targeting critical path or dominant cells>
- Est_Delta_Area_Delay_J: <estimated % change in Area, Delay, and J>
2. Immediately follow with one or more exact `SEARCH/REPLACE` blocks modifying ONLY the target datapath/logic blocks (you MAY add local wire/reg/localparam declarations and rewrite multi-line always/assign blocks; leave unchanged ports, resets, and unrelated control blocks verbatim). Emit AT MOST 3 minimal SEARCH/REPLACE blocks covering ONLY lines that ACTUALLY CHANGE (never emit identical no-op blocks):

<<<<<<< SEARCH
exact lines from Current Parent RTL
=======
replacement lines
>>>>>>> REPLACE
"""
    else:
        format_block = """OUTPUT FORMAT (STRICT):
1. First emit a compact 4-to-6-line `PLAN:` block:
PLAN:
- Invariant: <observable port/cycle/4-state equivalence guarantee>
- FF_Change: <internal register count/width/reset restructuring, or none>
- CritPath_Cut: <exact logic/carry/mux restructuring targeting critical path or dominant cells>
- Est_Delta_Area_Delay_J: <estimated % change in Area, Delay, and J>
2. Immediately follow with a single complete ```verilog ... ``` code block containing the entire optimized module.
Do NOT write any prose, explanations, or extra text outside the `PLAN:` block and the single ```verilog ... ``` code block.
"""

    user_content = f"""## Immutable Semantic Guardrails
{guard_json}

## Baseline vs Current Parent Metrics
- Baseline: area={baseline_metrics.get('area_um2')} um2, delay={baseline_metrics.get('delay_ps')} ps, ltp={baseline_metrics.get('depth_ltp')}
- Parent:   area={parent_metrics.get('area_um2')} um2, delay={parent_metrics.get('delay_ps')} ps, ltp={parent_metrics.get('depth_ltp')}

## Compact Post-Map Bottleneck Summary
{bn_json}
{playbook_section}
## Recent Attempts (Quantitative Feedback Window)
{history_block}

## Round {round_idx} Target Strategy: `{strategy_name}`
{strat_desc}
{directive_section}{neg_section}
## Current Parent RTL
```verilog
{parent_rtl.strip()}
```

{format_block}"""
    return [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": user_content},
    ]


def build_patch_repair_messages(
    gold_rtl: str,
    cand_rtl: str,
    guardrails: dict[str, Any],
    failure_class: str,
    counterexample_text: str,
    repair_attempt: int,
    negative_constraints: list[str] | None = None,
) -> list[dict[str, str]]:
    """Construct compact Gold-anchored SEARCH/REPLACE repair prompt to prevent blind guessing."""
    guard_json = json.dumps(guardrails, ensure_ascii=False, separators=(",", ":"))
    neg_section = _format_negative_constraints(negative_constraints)
    user_content = f"""## Semantic Guardrails
{guard_json}

## Verification Failure (Repair Attempt #{repair_attempt})
Failure class: `{failure_class}`
```text
{counterexample_text}
```
{neg_section}
## Immutable Gold RTL (Ground-Truth Specification — Behavior Must Match 100%)
```verilog
{gold_rtl.strip()}
```

## Failing Candidate RTL
```verilog
{cand_rtl.strip()}
```

INSTRUCTIONS (STRICT):
- Compare the Failing Candidate RTL directly against the Immutable Gold RTL using the counterexample above.
- Fix the bug minimally while KEEPING the candidate's micro-architectural optimization (e.g. for 4-state 'x mismatches on a mux/carry-select arithmetic datapath, preserve exact operand X-propagation via `wire p=^{{a,c}}; wire xp=p^p; assign out = fast_result ^ {{W{{xp}}}};` instead of reverting to a slow ripple adder; NEVER use ===, !==, or $isunknown).
- Emit AT MOST 3 minimal SEARCH/REPLACE blocks covering ONLY lines that ACTUALLY CHANGE (NEVER emit identical no-op SEARCH==REPLACE blocks).
- Do NOT write lengthy analysis, guesses, or trial derivations.
- Output AT MOST 1 short sentence naming the exact root cause, followed immediately by one or more exact SEARCH/REPLACE blocks (do NOT rewrite unchanged code):

<<<<<<< SEARCH
exact lines from Failing Candidate RTL
=======
replacement lines
>>>>>>> REPLACE
"""
    return [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": user_content},
    ]
