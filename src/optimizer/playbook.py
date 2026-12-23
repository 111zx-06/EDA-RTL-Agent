"""Generic feature-matched micro-architecture optimization Playbook (zero benchmark hardcoding)."""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class PlaybookCard:
    card_id: str
    title: str
    body: str  # <= 60 tokens (~220 chars)

    def render(self) -> str:
        return f"- [{self.title}] {self.body}"


PLAYBOOK_CARDS: dict[str, PlaybookCard] = {
    "wide_pipeline_ff_opt": PlaybookCard(
        card_id="wide_pipeline_ff_opt",
        title="Wide-Pipeline FF & Reset Pruning",
        body=(
            "Pre-sum typed slices (2W->W+1). Align carries and sums by transaction. "
            "Preserve output resets and bubble holds. Prune only internal FF resets masked by "
            "reset valid bits. Concurrent enables cannot share an adder."
        ),
    ),
    "late_ctrl_wide_inc": PlaybookCard(
        card_id="late_ctrl_wide_inc",
        title="Late-Control Carry-Select Precompute",
        body=(
            "Decouple late narrow control/mode decode from wide increment/add chains. "
            "Precompute parallel block +0/+1 sums (e.g. 4-12b chunks, optional localparam OPT_BLK) "
            "with group-propagate AND prefix, then select at top with the late 1-bit control."
        ),
    ),
    "wide_addsub_prefix_zero": PlaybookCard(
        card_id="wide_addsub_prefix_zero",
        title="Unified Add/Sub + Prefix + Carry-Free Zero",
        body=(
            "Fold subtract inversion into ab_xor/cin without a separate b_eff mux. "
            "Use 2-bit-grouped prefix tree (Sklansky/Brent-Kung, p=a|b) for wide carries. "
            "Detect zero sum without waiting for carry via (a^b)=={(a|b)<<1,1'b0} (or bit-shifted kill check)."
        ),
    ),
    "cmp_sub_restore_fusion": PlaybookCard(
        card_id="cmp_sub_restore_fusion",
        title="Fused Cmp-Sub Chain & Zero-MUX2 Gating",
        body=(
            "Check sign, extension, bypass and per-step truncation. For unsigned words carry(a+~b) "
            "means >, carry(a+~b+1) means >=. Include high bits. Share carries for difference, "
            "try mux or XOR gating and preserve zero handling."
        ),
    ),
    "small_array_shift_stack": PlaybookCard(
        card_id="small_array_shift_stack",
        title="Shift-Register Small Buffer/Stack",
        body=(
            "Replace indexed small storage arrays (<=8 entries) with a shift-register chain "
            "(push shifts down, pop shifts up) to eliminate address decoders and read muxes. "
            "Invert count encoding so FULL/EMPTY are 1-bit checks; omit resets on unobservable slots."
        ),
    ),
    "small_ctrl_acc_fsm": PlaybookCard(
        card_id="small_ctrl_acc_fsm",
        title="Reachable-State FSM & Pre-Adder Gating",
        body=(
            "Prune dead/duplicate registers and merge redundant FSM/flag bits. "
            "Use reachable counter/FSM invariants to fold first-beat/clear post-adder MUXes "
            "into pre-adder operand/carry gating (e.g. mask acc/carry with enable) before XOR."
        ),
    ),
    "balanced_mux_cond_neg": PlaybookCard(
        card_id="balanced_mux_cond_neg",
        title="Mux-Tree Reorder & Mux-Free Cond-Neg",
        body=(
            "For log-stage shifters/mux trees, tune 2:1 stage ordering (e.g. mid->fine->coarse) "
            "rather than flattening to wider 8:1 muxes that bloat area. Refactor conditional "
            "2's-complement (en ? -x : x) via prefix-OR XOR mask to cut adder+MUX2 area."
        ),
    ),
}


def _extract_reset_ff_count(reset_ff_overhead: str) -> int:
    m = re.search(r"(\d+)\s+DFFR", reset_ff_overhead or "")
    return int(m.group(1)) if m else 0


def select_playbook_cards(
    bottleneck: dict[str, Any] | None,
    max_cards: int = 2,
) -> list[str]:
    """Select up to `max_cards` generic Playbook cards from BottleneckReport features."""
    if not bottleneck or max_cards <= 0:
        return []

    patterns = list(bottleneck.get("rtlil_patterns", []))
    pat_joined = " ".join(patterns)
    seq_ratio = float(bottleneck.get("seq_ratio") or 0.0)
    ltp_depth = int(bottleneck.get("ltp_depth") or 0)
    reset_ff_cnt = _extract_reset_ff_count(str(bottleneck.get("reset_ff_overhead") or ""))

    scored: list[tuple[int, str]] = []

    if "wide_pipe_input_regs" in pat_joined or (seq_ratio >= 0.48 and reset_ff_cnt >= 48):
        scored.append((100, "wide_pipeline_ff_opt"))
    if "late_control_into_wide_inc_chain" in pat_joined:
        scored.append((98, "late_ctrl_wide_inc"))
    if "small_storage_array" in pat_joined:
        scored.append((96, "small_array_shift_stack"))
    if "cmp_sub_restore_chain" in pat_joined:
        scored.append((95, "cmp_sub_restore_fusion"))
    elif "cmp_sub_chain" in pat_joined:
        scored.append((86, "cmp_sub_restore_fusion"))
    if "wide_addsub_zero_detect" in pat_joined:
        scored.append((94, "wide_addsub_prefix_zero"))
    elif "wide_arith_or_carry_chain" in pat_joined and "multi_arith_mux_sharing" in pat_joined:
        scored.append((82, "wide_addsub_prefix_zero"))

    if seq_ratio >= 0.28 and "wide_pipe_input_regs" not in pat_joined and "small_storage_array" not in pat_joined:
        prio = 90 if ltp_depth <= 14 else 72
        scored.append((prio, "small_ctrl_acc_fsm"))

    if "mux_cascade" in pat_joined or "multi_arith_mux_sharing" in pat_joined:
        scored.append((76, "balanced_mux_cond_neg"))
    elif "wide_arith_or_carry_chain" in pat_joined:
        scored.append((70, "late_ctrl_wide_inc"))

    # Sort descending by relevance priority and deduplicate
    scored.sort(key=lambda x: x[0], reverse=True)
    chosen: list[str] = []
    seen: set[str] = set()
    for _, cid in scored:
        if cid in seen or cid not in PLAYBOOK_CARDS:
            continue
        seen.add(cid)
        chosen.append(PLAYBOOK_CARDS[cid].render())
        if len(chosen) >= max_cards:
            break
    return chosen
