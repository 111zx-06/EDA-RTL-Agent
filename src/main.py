"""CLI entry point for the LLM-assisted Verilog RTL optimization Agent."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from src.optimizer.llm_client import DeepSeekClient, MockLLMClient
from src.utils.config import DEFAULT_MANIFEST, REPO_ROOT, load_config
from src.workflow.graph import run_optimization_case


def _load_public_manifest() -> dict[str, dict]:
    items = json.loads(DEFAULT_MANIFEST.read_text(encoding="utf-8"))
    return {item["id"]: item for item in items}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Full closed-loop RTL Optimization Agent (LangGraph + DeepSeek)")
    parser.add_argument("--rtl", type=Path, default=None, help="Optimize an arbitrary standalone RTL file")
    parser.add_argument("--top", default=None, help="Optional top module name override")
    parser.add_argument("--case", default=None, help="Public benchmark case ID from manifest")
    parser.add_argument("--suite", choices=("public", "hidden_sim"), default=None, help="Run full benchmark suite")
    parser.add_argument("--max-rounds", type=int, default=None)
    parser.add_argument("--init-k", type=int, default=None, help="Round-1 orthogonal exploration beam width (default: 2)")
    parser.add_argument("--max-cost-cny", type=float, default=10.0)
    parser.add_argument("--mock", action="store_true", help="Run with 0-Token MockLLMClient (no API calls)")
    parser.add_argument("--variant", choices=("B", "C", "D"), default="D")
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--structures-only", action="store_true", help="Never use the network or a model")
    modes.add_argument("--model-plans", action="store_true", help="Let the model choose between legal rewrite plans")
    parser.add_argument("--out", type=Path, required=True, help="Output directory")
    args = parser.parse_args(argv)

    cfg = load_config()
    cfg.agent_variant = args.variant
    cfg.structures_only = args.structures_only
    cfg.model_plans = args.model_plans
    cfg.max_cost_cny = args.max_cost_cny
    if args.init_k is not None:
        cfg.init_beam_k = max(1, args.init_k)
    out_root = args.out.resolve()
    out_root.mkdir(parents=True, exist_ok=True)

    tasks: list[tuple[str, Path, str | None, bool]] = []
    manifest = _load_public_manifest()

    if args.rtl is not None:
        tasks.append((args.rtl.stem, args.rtl.resolve(), args.top, False))
    elif args.case is not None:
        if args.case not in manifest:
            parser.error(f"Unknown public case '{args.case}'. Available: {sorted(manifest.keys())}")
        item = manifest[args.case]
        tasks.append((args.case, (REPO_ROOT / item["gold_rtl"]).resolve(), item["top"], True))
    elif args.suite == "public":
        for cid, item in manifest.items():
            tasks.append((cid, (REPO_ROOT / item["gold_rtl"]).resolve(), item["top"], True))
    elif args.suite == "hidden_sim":
        hdir = REPO_ROOT / "tests" / "fixtures" / "hidden_sim"
        for f in sorted(hdir.glob("sim_h*.v")):
            if "_bug" not in f.name:
                tasks.append((f.stem, f.resolve(), None, False))
    else:
        parser.error("Specify one of --rtl, --case, or --suite")

    total_p_tok = 0
    total_c_tok = 0
    batch_summary = []

    for cid, gold_path, top, is_pub in tasks:
        if cfg.estimate_cost_cny(total_p_tok, total_c_tok) >= cfg.max_cost_cny:
            print(f"[BUDGET STOP] Global cost cap {cfg.max_cost_cny} CNY reached before {cid}")
            break
        client = (
            MockLLMClient(responses=[f"```verilog\n{gold_path.read_text(encoding='utf-8-sig')}\n```"])
            if args.mock or args.structures_only
            else DeepSeekClient(cfg)
        )
        res = run_optimization_case(
            gold_path=gold_path,
            work_dir=out_root / cid,
            case_id=cid,
            top=top,
            is_public_case=is_pub,
            max_rounds=args.max_rounds,
            init_beam_k=args.init_k,
            llm_client=client,
            config=cfg,
        )
        total_p_tok += int(res.get("prompt_tokens_used", 0))
        total_c_tok += int(res.get("completion_tokens_used", 0))
        verdict = res.get("final_verdict", {})
        batch_summary.append(
            {
                "case_id": cid,
                "overall_status": verdict.get("overall_status"),
                "verify_status": verdict.get("verify_status"),
                "delivered_is_gold": verdict.get("delivered_is_gold"),
                "area_um2": verdict.get("area_um2"),
                "delay_ps": verdict.get("delay_ps"),
                "score_j": verdict.get("score_j"),
                "prompt_tokens": res.get("prompt_tokens_used", 0),
                "completion_tokens": res.get("completion_tokens_used", 0),
                "elapsed_seconds": res.get("elapsed_seconds", 0.0),
            }
        )
        print(
            f"[{cid}] status={verdict.get('overall_status')} ({verdict.get('verify_status')}) "
            f"area={verdict.get('area_um2')} delay={verdict.get('delay_ps')} J={verdict.get('score_j')} "
            f"report={res.get('report_path')}"
        )

    (out_root / "batch_summary.json").write_text(
        json.dumps(
            {
                "cases": batch_summary,
                "total_prompt_tokens": total_p_tok,
                "total_completion_tokens": total_c_tok,
                "est_cost_cny": round(cfg.estimate_cost_cny(total_p_tok, total_c_tok), 5),
            },
            indent=2,
            ensure_ascii=False,
        )
        + "\n",
        encoding="utf-8",
        newline="\n",
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
