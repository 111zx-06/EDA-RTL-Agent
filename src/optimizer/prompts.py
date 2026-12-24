"""Prefix-cache-friendly prompt builders with SemanticGuardrails, Playbook, and quantitative history."""

from __future__ import annotations

import json
from typing import Any

from src.optimizer.playbook import select_playbook_cards
from src.optimizer.strategy import STRATEGY_DESCRIPTIONS


SYSTEM_PROMPT = """You are a senior digital IC / RTL micro-architecture optimization engineer targeting Yosys + ABC + Nangate45 standard-cell synthesis.

Optimization Objective (lower is better):
  J = 0.5 * (Area / Base_Area) + 0.3 * (Delay / Base_Delay)
  (Every -10% Area gives dJ = -0.050; every -10% Delay gives dJ = -0.030.)

ARCHITECTURAL FREEDOM (ENCOURAGED):
- As long as ALL externally observable ports are 100% cycle-accurate and 4-state ('0'/'1'/'x'/'z') equivalent to Gold on EVERY cycle, you are STRONGLY ENCOURAGED to boldly refactor internal state encodings, flip-flop counts/widths, storage topologies (e.g. shift-register stacks, pre-summed pipeline registers), arithmetic prefix/carry-select topologies, and internal resets on registers strictly protected by downstream reset/valid logic.
- A rigorous backend formal equivalence verifier (Yosys SAT / SBY / EQY) will verify every candidate and reject any mismatch—so aim for high-impact micro-architectural wins rather than cosmetic rewrites.
- For tunable block/split widths (e.g. carry-select chunk width), you may optionally define an internal `localparam integer OPT_BLK = ...;` or `localparam integer OPT_SPLIT = ...;` (never modify top-level `parameter` ports).

HARD ENGINEERING RULES (violation = immediate rejection):
1. Preserve 100% cycle-accurate and 4-state ('0'/'1'/'x'/'z') external port equivalence to the original Gold RTL.
   - NEVER alter observable Gold quirks, edge-case outputs, or reset values of externally observable outputs.
   - NEVER use non-synthesizable `=== 1'bx` / `!== 1'bx` checks in RTL; instead derive an explicit 2-state boolean `is_invalid` flag from the inputs and write `is_invalid ? {W{1'bx}} : fast_result`.
2. Preserve the EXACT top module name, port list order, directions, widths, signedness, and parameter names + default values.
   - Parameterized designs MUST stay genuinely parameterized (never hardcode default widths).
3. Produce CLEAN, READABLE RTL Verilog/SystemVerilog ONLY.
   - NEVER emit flattened gate-level/AIG netlists, Yosys internal cells ($_AND_, $_MUX_), or auto-generated _123_ wire dumps.
4. Keep external observable latency and handshake timing identical on EVERY cycle.
"""


LOCAL_SYSTEM = """LOCAL ARITHMETIC ONLY. Freeze reset including omissions, stage registers, enable,
control, handshake, priority, output timing, overflow detection and all X/Z behavior.
Only edit existing single-line combinational arithmetic RHSs. Preserve identical operand widths,
signedness, extension, truncation and carry. Share equal expressions across branches.
For equal unsigned operands explicitly zero extended to W+1, (A & B) + (A | B) can reuse A+B.
Do not change the extension. Return exact SEARCH/REPLACE blocks only, one line for one line."""


def build_local_messages(parent: str, ports: list[str], target: str) -> list[dict[str, str]]:
    return [{"role": "system", "content": LOCAL_SYSTEM},
            {"role": "user", "content": (
                f"Previous control failures on {ports}. Objective: {target}. "
                "Use this format:\n<<<<<<< SEARCH\nold line\n=======\nnew line\n>>>>>>> REPLACE\n"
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
2. Immediately follow with one or more exact `SEARCH/REPLACE` blocks modifying ONLY the target datapath/logic blocks (you MAY add local wire/reg/localparam declarations and rewrite multi-line always/assign blocks; leave unchanged ports, resets, and unrelated control blocks verbatim):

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
{directive_section}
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
) -> list[dict[str, str]]:
    """Construct compact Gold-anchored SEARCH/REPLACE repair prompt to prevent blind guessing."""
    guard_json = json.dumps(guardrails, ensure_ascii=False, separators=(",", ":"))
    user_content = f"""## Semantic Guardrails
{guard_json}

## Verification Failure (Repair Attempt #{repair_attempt})
Failure class: `{failure_class}`
```text
{counterexample_text}
```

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
- Fix the bug minimally while KEEPING the candidate's micro-architectural optimization (e.g. for 4-state `'x` mismatches on a mux/carry-select datapath, explicitly gate the invalid condition with `is_invalid ? {{W{{1'bx}}}} : fast_result` instead of reverting to a slow ripple adder).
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
