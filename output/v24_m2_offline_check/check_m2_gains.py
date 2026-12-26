"""Offline 0-Token structural benchmark probe across all 16 benchmarks (v2.4 M2)."""

from __future__ import annotations

import json
import statistics
import tempfile
from pathlib import Path

from scripts.v22_matrix import ROOT, inventory
from src.optimizer.llm_client import MockLLMClient
from src.utils.config import AppConfig
from src.workflow.graph import run_optimization_case

BLIND = ROOT / "tests/fixtures/hidden_blind_v23"
OUT = ROOT / "output/v24_m2_offline_check/summary.json"


def main() -> int:
    cfg = AppConfig(use_cache=False, agent_variant="D", structures_only=True, max_cost_cny=1.0)
    rows = []
    with tempfile.TemporaryDirectory() as td:
        base = Path(td)
        inv = inventory()
        all_items = [(inv[cid][0], cid, inv[cid][1], inv[cid][2]) for cid in inv]
        for p in sorted(BLIND.glob("*.v")):
            all_items.append(("blind", p.stem, p, None))

        for suite, cid, path, top in all_items:
            res = run_optimization_case(
                path, base / f"{suite}_{cid}", cid, top,
                is_public_case=(suite == "public"),
                llm_client=MockLLMClient(responses=[]),
                config=cfg,
            )
            fv = res["final_verdict"]
            bm = res["baseline_metrics"]
            row = dict(
                suite=suite,
                case=cid,
                kind=(res["rtl_profile"].get("arithmetic") or {}).get("kind", ""),
                proven_plans=res.get("proven_plans", []),
                strategies=res.get("strategy_history", []),
                delivered_is_gold=fv["delivered_is_gold"],
                score_j=round(fv["score_j"], 5),
                area_base=bm["area_um2"],
                area_deliv=fv["area_um2"],
                delay_base=bm["delay_ps"],
                delay_deliv=fv["delay_ps"],
                verify_status=fv["verify_status"],
                overall_status=fv["overall_status"],
            )
            rows.append(row)
            print(
                f"{suite:10s} {cid:20s} kind={row['kind']:14s} J={row['score_j']:.5f} "
                f"st={row['verify_status']:12s} plans={row['proven_plans']} gold={row['delivered_is_gold']}"
            )

    groups = {}
    for sg in ("public", "hidden_sim", "blind", "total"):
        sub = rows if sg == "total" else [r for r in rows if r["suite"] == sg]
        js = [r["score_j"] for r in sub]
        groups[sg] = dict(
            n=len(sub),
            improved=sum(1 for r in sub if r["score_j"] < 0.8 - 1e-6),
            mean_j=round(statistics.mean(js), 5),
            j_opt_pct=round((0.8 - statistics.mean(js)) / 0.8 * 100.0, 2),
        )
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps({"groups": groups, "rows": rows}, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
    print("GROUPS:", json.dumps(groups, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
