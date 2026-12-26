"""Core structured data models for verification, analysis, synthesis, and workflow."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from enum import Enum
from typing import Any


class VerificationStatus(str, Enum):
    PROVEN = "PROVEN"
    BOUNDED_PASS = "BOUNDED_PASS"
    SIM_PASS = "SIM_PASS"
    FAIL = "FAIL"
    TIMEOUT = "TIMEOUT"
    ERROR = "ERROR"
    INCONCLUSIVE = "INCONCLUSIVE"


class FailureClass(str, Enum):
    NONE = "NONE"
    SYNTAX_ERROR = "SYNTAX_ERROR"
    INTERFACE_ERROR = "INTERFACE_ERROR"
    PATCH_PARSE_ERROR = "PATCH_PARSE_ERROR"
    PATCH_APPLY_FAIL = "PATCH_APPLY_FAIL"
    NETLIST_REDLINE = "NETLIST_REDLINE"
    COMB_NEQ = "COMB_NEQ"
    SEQ_NEQ = "SEQ_NEQ"
    X_STATE_MISMATCH = "X_STATE_MISMATCH"
    VERIFY_TIMEOUT = "VERIFY_TIMEOUT"
    PPA_REGRESSION = "PPA_REGRESSION"
    TOOL_ERROR = "TOOL_ERROR"


class SignalConfidence(str, Enum):
    HIGH = "HIGH"
    MEDIUM = "MEDIUM"
    LOW = "LOW"
    NONE = "NONE"


TRUST_TIER_RANK: dict[str, int] = {
    VerificationStatus.PROVEN.value: 1,
    VerificationStatus.BOUNDED_PASS.value: 2,
    VerificationStatus.SIM_PASS.value: 3,
}


@dataclass
class PortSpec:
    name: str
    direction: str  # input | output | inout
    width: int = 1
    signed: bool = False
    range_expr: str = ""
    dims_expr: str = ""

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class ParamSpec:
    name: str
    default_expr: str = ""
    default_int: int | None = None

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class ResetSpec:
    name: str
    active_high: bool
    is_async: bool
    gated_by: str | None = None
    gate_active_high: bool = True
    confidence: str = SignalConfidence.HIGH.value

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class ClockSpec:
    name: str
    posedge: bool = True
    ff_count: int = 0
    confidence: str = SignalConfidence.HIGH.value

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class RTLProfile:
    top: str
    rtl_path: str
    rtl_hash: str
    line_count: int
    is_sequential: bool
    ports: list[PortSpec] = field(default_factory=list)
    params: list[ParamSpec] = field(default_factory=list)
    clocks: list[ClockSpec] = field(default_factory=list)
    resets: list[ResetSpec] = field(default_factory=list)
    signal_confidence: str = SignalConfidence.HIGH.value
    has_4state_literals: bool = False
    four_state_sites: list[str] = field(default_factory=list)
    has_casex_casez: bool = False
    unreset_registers: list[str] = field(default_factory=list)
    has_latches: bool = False
    has_signed_ops: bool = False
    has_div_mod: bool = False
    control_output_candidates: list[str] = field(default_factory=list)
    ff_bit_count: int = 0
    arithmetic: dict[str, Any] = field(default_factory=dict)

    @property
    def input_ports(self) -> list[PortSpec]:
        return [p for p in self.ports if p.direction == "input"]

    @property
    def output_ports(self) -> list[PortSpec]:
        return [p for p in self.ports if p.direction in {"output", "inout"}]

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class SemanticGuardrails:
    preserve_interface: str
    detected_4state_sites: list[str] = field(default_factory=list)
    unreset_registers: list[str] = field(default_factory=list)
    reset_summary: list[dict[str, Any]] = field(default_factory=list)
    signed_ports: list[str] = field(default_factory=list)
    forbidden_actions: list[str] = field(
        default_factory=lambda: [
            "Do NOT fix original Gold quirks, edge cases, or add missing resets.",
            "Do NOT replace readable RTL with gate-level or bit-blasted netlists.",
            "Do NOT hardcode parameter default widths or alter parameter defaults.",
            "Do NOT change top module name, port order, widths, or signedness.",
        ]
    )

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class SynthMetrics:
    status: str  # PASS | TIMEOUT | ERROR
    area_um2: float | None = None
    comb_area_um2: float | None = None
    seq_area_um2: float | None = None
    seq_ratio: float | None = None
    cell_count: int = 0
    depth_ltp: int | None = None
    delay_ps: float | None = None
    detail: str = ""
    top_cells_by_area: list[tuple[str, int, float]] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class BottleneckReport:
    area_um2: float | None
    comb_area_um2: float | None
    seq_area_um2: float | None
    seq_ratio: float | None
    delay_ps: float | None
    ltp_depth: int | None
    top_cells_by_area: list[list[Any]] = field(default_factory=list)
    critical_path: dict[str, Any] = field(default_factory=dict)
    rtlil_patterns: list[str] = field(default_factory=list)
    recommended_strategies: list[str] = field(default_factory=list)
    high_fanout_nodes: list[str] = field(default_factory=list)
    reset_ff_overhead: str = ""
    j_sensitivity: str = ""
    dead_registers: list[str] = field(default_factory=list)
    dup_ops_summary: str = ""

    def to_dict(self) -> dict[str, Any]:
        d = asdict(self)
        if not d.get("reset_ff_overhead"):
            d.pop("reset_ff_overhead", None)
        if not d.get("j_sensitivity"):
            d.pop("j_sensitivity", None)
        if not d.get("dead_registers"):
            d.pop("dead_registers", None)
        if not d.get("dup_ops_summary"):
            d.pop("dup_ops_summary", None)
        return d


@dataclass
class SubcheckResult:
    name: str
    status: str  # VerificationStatus value
    proof_scope: str = ""
    detail: str = ""
    elapsed_s: float = 0.0
    extra: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class CounterexampleSummary:
    failure_class: str
    source: str  # l0 | l1_sat | l1_sby | l2_sim
    headline: str
    first_diff_time: int | None = None
    diff_ports: list[str] = field(default_factory=list)
    lines: list[str] = field(default_factory=list)

    def to_compact_text(self, max_lines: int = 15) -> str:
        out = [f"[{self.failure_class}] ({self.source}) {self.headline}"]
        if self.diff_ports:
            out.append(f"Diverged ports: {', '.join(self.diff_ports)}")
        for ln in self.lines:
            if len(out) >= max_lines:
                break
            out.append(ln)
        return "\n".join(out[:max_lines])

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class VerificationResult:
    status: str  # VerificationStatus value
    proof_scope: str
    failure_class: str = FailureClass.NONE.value
    subchecks: dict[str, dict[str, Any]] = field(default_factory=dict)
    counterexample: CounterexampleSummary | None = None
    detail: str = ""

    @property
    def trust_tier(self) -> int:
        return TRUST_TIER_RANK.get(self.status, 99)

    @property
    def is_acceptable_for_synth(self) -> bool:
        return self.status in {
            VerificationStatus.PROVEN.value,
            VerificationStatus.BOUNDED_PASS.value,
            VerificationStatus.SIM_PASS.value,
        }

    def to_dict(self) -> dict[str, Any]:
        d = asdict(self)
        return d


@dataclass
class EliteCandidate:
    cand_id: str
    cand_hash: str
    rtl_path: str
    parent_id: str
    strategy: str
    round_idx: int
    verify_status: str
    proof_scope: str
    trust_tier: int
    area_um2: float
    delay_ps: float
    depth_ltp: int | None
    score_j: float
    bottleneck: dict[str, Any] = field(default_factory=dict)
    is_gold: bool = False
    quarantined: bool = False
    quarantine_reason: str = ""

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class FinalVerdict:
    delivered_cand_id: str
    delivered_rtl_path: str
    delivered_is_gold: bool
    overall_status: str  # PASS | FALLBACK_GOLD | ERROR
    verify_status: str
    proof_scope: str
    trust_tier: int
    area_um2: float | None
    delay_ps: float | None
    depth_ltp: int | None
    score_j: float | None
    attempts: list[dict[str, Any]] = field(default_factory=list)
    detail: str = ""

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)
