"""Structured Markdown/JSON report and optimized.v writer (UTF-8 without BOM, LF)."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from src.utils.config import AppConfig, load_config


def _pct(base: float | int | None, cur: float | int | None) -> str:
    if base is None or cur is None or base == 0:
        return "N/A"
    return f"{(cur - base) / base * 100.0:+.2f}%"


def write_case_report(
    state: dict[str, Any],
    work_dir: Path,
    config: AppConfig | None = None,
) -> Path:
    cfg = config or load_config()
    work_dir.mkdir(parents=True, exist_ok=True)
    verdict = state.get("final_verdict") or {}
    base = state.get("baseline_metrics") or {}
    prof = state.get("rtl_profile") or {}

    # Copy delivered RTL to work_dir/optimized.v (UTF-8 LF)
    delivered_src = verdict.get("delivered_rtl_path") or state.get("gold_path")
    out_rtl = work_dir / "optimized.v"
    if delivered_src and Path(delivered_src).is_file():
        rtl_text = Path(delivered_src).read_text(encoding="utf-8-sig")
        out_rtl.write_text(rtl_text.replace("\r\n", "\n"), encoding="utf-8", newline="\n")

    p_tok = int(state.get("prompt_tokens_used", 0))
    c_tok = int(state.get("completion_tokens_used", 0))
    est_cost = round(cfg.estimate_cost_cny(p_tok, c_tok), 5)

    summary_payload = {
        "case_id": state.get("case_id"),
        "top": prof.get("top"),
        "is_sequential": prof.get("is_sequential"),
        "error_message": state.get("error_message"),
        "stop_reason": state.get("stop_reason"),
        "rounds_executed": state.get("round_idx", 0),
        "baseline_metrics": base,
        "final_verdict": verdict,
        "agent_variant": cfg.agent_variant,
        "final_checks_completed": sum(a["passed"] for a in verdict.get("attempts", [])),
        "gold_reason": ("quarantined" if verdict.get("attempts") else "no_improvement")
                       if verdict.get("delivered_is_gold") else None,
        "arithmetic": prof.get("arithmetic", {}),
        "proven_plans": state.get("proven_plans", []),
        "parameter_checks": state.get("parameter_checks", []),
        "events": state.get("events", []),
        "tokens": {
            "prompt_tokens": p_tok,
            "completion_tokens": c_tok,
            "total_tokens": p_tok + c_tok,
            "est_cost_cny": est_cost,
        },
        "elapsed_seconds": state.get("elapsed_seconds", 0.0),
        "llm_calls_used": state.get("llm_calls_used", 0),
        "xz_negative_constraints": state.get("xz_negative_constraints", []),
        "verification_telemetry": {
            "subcheck_error_count": int(state.get("subcheck_error_count", 0)),
            "subcheck_timeout_count": int(state.get("subcheck_timeout_count", 0)),
            "tool_error_rounds": int(state.get("tool_error_rounds", 0)),
        },
        "sliding_history": state.get("sliding_history", []),
        "delivered_rtl": str(out_rtl),
    }
    (work_dir / "summary.json").write_text(
        json.dumps(summary_payload, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
        newline="\n",
    )

    lines = [
        f"# RTL 自动优化评测报告 — `{state.get('case_id')}` (`{prof.get('top', 'unknown')}`)",
        "",
        f"- 最终交付状态：**`{verdict.get('overall_status', 'ERROR')}`** (`{verdict.get('verify_status', 'N/A')}`, Trust Tier `{verdict.get('trust_tier', 'N/A')}`)",
        f"- 证明范围 (`ProofScope`)：`{verdict.get('proof_scope', 'N/A')}`",
        f"- 交付候选：`{verdict.get('delivered_cand_id', 'N/A')}`（是否回退 Gold：`{verdict.get('delivered_is_gold', True)}`）",
        f"- 终止原因：`{state.get('stop_reason', 'N/A')}`",
        f"- Token 账本：Prompt `{p_tok}` / Completion `{c_tok}` / Total `{p_tok + c_tok}`（估算 `¥{est_cost:.5f}`），耗时 `{state.get('elapsed_seconds', 0.0):.2f}s`",
        f"- 工具异常遥测：ERROR `{int(state.get('subcheck_error_count', 0))}` / TIMEOUT `{int(state.get('subcheck_timeout_count', 0))}` / 异常轮次 `{int(state.get('tool_error_rounds', 0))}`",
        "",
        "## 性能对比（Nangate45, `BUF_X1` / `load 10`）",
        "",
        "| 指标 | Baseline (Gold) | Delivered (`optimized.v`) | 变化 |",
        "| :--- | :---: | :---: | :---: |",
        f"| Area (µm²) | {base.get('area_um2')} | {verdict.get('area_um2')} | {_pct(base.get('area_um2'), verdict.get('area_um2'))} |",
        f"| Delay (ps) | {base.get('delay_ps')} | {verdict.get('delay_ps')} | {_pct(base.get('delay_ps'), verdict.get('delay_ps'))} |",
        f"| LTP Depth | {base.get('depth_ltp')} | {verdict.get('depth_ltp')} | {_pct(base.get('depth_ltp'), verdict.get('depth_ltp'))} |",
        f"| Proxy Score `J` | 0.8000 | {verdict.get('score_j')} | {_pct(0.8, verdict.get('score_j'))} |",
        "",
        "## 迭代轨迹摘要",
        "",
    ]
    for h in state.get("sliding_history", []):
        lines.append(
            f"- Round {h.get('round')}: strategy=`{h.get('strategy')}`, status=`{h.get('status')}`, "
            f"area={h.get('area')}, delay={h.get('delay')}, J={h.get('score_j')} — {h.get('note', '')}"
        )
    if prof.get("params"):
        rows = state.get("parameter_checks", [])
        lines.extend(["", "## 非默认参数覆盖", ""])
        if not any(r["status"] == "valid" for r in rows):
            lines.append("未覆盖任何通过原版自比的非默认配置。")
        for row in rows:
            reason = " ".join(row.get("reason", "").split())[:180]
            lines.append(f"- `{row['params']}` · {row['status']} · {reason}")
    if verdict.get("attempts"):
        lines.extend(["", "## FinalVerifier 终审与回滚记录", ""])
        for att in verdict["attempts"]:
            lines.append(
                f"- `{att['cand_id']}` (J={att['score_j']}): passed=`{att['passed']}`, "
                f"status=`{att['verify_status']}`, scope=`{att['proof_scope']}`"
            )
            for alt in att.get("parameter_results", []):
                lines.append(f"  - `{alt['params']}` · {alt['status']} · {alt['scope']}")
    lines.append("")
    report_path = work_dir / "report.md"
    report_path.write_text("\n".join(lines), encoding="utf-8", newline="\n")
    return report_path
