"""0-Token internal `localparam` (`OPT_BLK*` / `OPT_SPLIT*`) auto-sweep for PROVEN candidates."""

from __future__ import annotations

import re
import time
from pathlib import Path
from typing import Any

from src.synthesis.evaluator import compute_score_j, run_synthesis
from src.utils.cache import ResultCache
from src.utils.config import AppConfig, load_config
from src.utils.schemas import RTLProfile, SynthMetrics, VerificationStatus
from src.utils.verilog_utils import rtl_sha256
from src.verifier.l0_lint import run_l0_lint
from src.verifier.l1_formal import run_l1_formal
from src.verifier.pipeline import aggregate_verification_status

OPT_LOCALPARAM_RE = re.compile(
    r"\blocalparam\s+(?:integer\s+|int\s+)?(OPT_(?:BLK|SPLIT)[A-Za-z0-9_]*)\s*=\s*(\d+)\s*;"
)


def detect_opt_localparams(rtl_text: str) -> list[tuple[str, int]]:
    """Find internal `localparam [integer] OPT_BLK* / OPT_SPLIT* = <int>;` tuning knobs."""
    found: list[tuple[str, int]] = []
    seen: set[str] = set()
    for m in OPT_LOCALPARAM_RE.finditer(rtl_text):
        name = m.group(1)
        val = int(m.group(2))
        if name not in seen:
            seen.add(name)
            found.append((name, val))
    return found


def generate_sweep_values(
    param_name: str,
    current_val: int,
    max_port_width: int,
    max_trials: int = 3,
) -> list[int]:
    """Generate 2-3 legal candidate values for an OPT_BLK / OPT_SPLIT tuning knob."""
    upper = max(4, max_port_width - 1) if max_port_width >= 4 else 16
    if param_name.startswith("OPT_SPLIT"):
        raw_pool = [
            max(2, max_port_width // 3),
            max(2, max_port_width // 2),
            max(2, (2 * max_port_width) // 3),
            4,
            6,
            8,
            12,
        ]
    else:
        raw_pool = [4, 6, 8, 12, max(2, max_port_width // 3), max(2, max_port_width // 2)]

    out: list[int] = []
    for v in raw_pool:
        if v == current_val or v < 2 or v > upper or v in out:
            continue
        out.append(v)
        if len(out) >= max_trials:
            break
    return out


def substitute_opt_localparam(rtl_text: str, param_name: str, new_val: int) -> str:
    """Replace the integer literal of a specific `localparam OPT_*` declaration."""
    pat = re.compile(
        rf"(\blocalparam\s+(?:integer\s+|int\s+)?{re.escape(param_name)}\s*=\s*)\d+(\s*;)"
    )
    return pat.sub(rf"\g<1>{new_val}\g<2>", rtl_text, count=1)


def run_localparam_sweep(
    gold_path: Path,
    cand_path: Path,
    profile: RTLProfile,
    base_area: float,
    base_delay: float,
    orig_metrics: SynthMetrics,
    orig_score_j: float,
    work_dir: Path,
    config: AppConfig | None = None,
    cache: ResultCache | None = None,
    max_trials: int = 3,
    deadline: float | None = None,
) -> dict[str, Any]:
    """Sweep up to `max_trials` values of the first detected `OPT_BLK`/`OPT_SPLIT` localparam.

    Returns dict with keys: improved (bool), rtl_path, rtl_hash, metrics, artifacts, score_j, note.
    """
    cfg = config or load_config()
    rtl_text = cand_path.read_text(encoding="utf-8-sig")
    knobs = detect_opt_localparams(rtl_text)
    if not knobs:
        return {"improved": False, "note": ""}

    knob_name, orig_val = knobs[0]
    max_w = profile.arithmetic.get("width") or max((p.width for p in profile.ports), default=16)
    trial_vals = generate_sweep_values(knob_name, orig_val, max_w, max_trials=max_trials)
    if not trial_vals:
        return {"improved": False, "note": ""}

    work_dir.mkdir(parents=True, exist_ok=True)
    best_j = orig_score_j
    best_path = cand_path
    best_hash = rtl_sha256(rtl_text)
    best_metrics = orig_metrics
    best_arts: dict[str, Any] | None = None
    best_val = orig_val
    tried: list[str] = []

    for val in trial_vals:
        if deadline is not None and time.monotonic() + 10 > deadline:
            break
        sw_text = substitute_opt_localparam(rtl_text, knob_name, val)
        if sw_text == rtl_text:
            continue
        sw_path = work_dir / f"{cand_path.stem}_{knob_name}_{val}.v"
        sw_path.write_text(sw_text, encoding="utf-8", newline="\n")

        l0_res, _ = run_l0_lint(gold_path, sw_path, profile, work_dir / f"v_{val}_l0", config=cfg)
        if l0_res.status != VerificationStatus.PROVEN.value:
            tried.append(f"{val}:L0_FAIL")
            continue
        l1_res = run_l1_formal(gold_path, sw_path, profile, work_dir / f"v_{val}_l1", config=cfg, timeout_scale=0.6)
        st, _, _ = aggregate_verification_status({"l0_lint": l0_res, **l1_res})
        if st != VerificationStatus.PROVEN.value:
            tried.append(f"{val}:{st}")
            continue

        if deadline is not None and time.monotonic() >= deadline:
            break
        syn, _ = run_synthesis(
            sw_path,
            profile.top,
            work_dir / f"synth_{val}",
            label=f"sw_{val}",
            config=cfg,
            cache=cache,
            export_diag_json=False,
        )
        if syn.status != "PASS" or not syn.area_um2 or not syn.delay_ps:
            tried.append(f"{val}:SYNTH_ERR")
            continue
        sj = compute_score_j(syn.area_um2, syn.delay_ps, base_area, base_delay)
        tried.append(f"{val}:J={sj:.4f}")
        if sj < best_j - 1e-6:
            best_j = sj
            best_path = sw_path
            best_hash = rtl_sha256(sw_text)
            best_metrics = syn
            best_val = val

    if best_val != orig_val:
        # Re-synthesize winning variant with diag JSON so BottleneckReport is complete
        win_m, win_arts = run_synthesis(
            best_path,
            profile.top,
            work_dir / f"synth_win_{best_val}",
            label=f"sw_win_{best_val}",
            config=cfg,
            cache=cache,
            export_diag_json=True,
        )
        if win_m.status == "PASS" and win_m.area_um2 and win_m.delay_ps:
            best_metrics = win_m
            best_arts = win_arts
            best_j = compute_score_j(win_m.area_um2, win_m.delay_ps, base_area, base_delay)
        return {
            "improved": True,
            "rtl_path": str(best_path),
            "rtl_hash": best_hash,
            "metrics": best_metrics,
            "artifacts": best_arts or {},
            "score_j": round(best_j, 5),
            "note": f"param_sweep({knob_name}: {orig_val}->{best_val}, tried=[{','.join(tried)}])",
        }

    return {
        "improved": False,
        "note": f"param_sweep({knob_name}={orig_val} kept, tried=[{','.join(tried)}])",
    }
