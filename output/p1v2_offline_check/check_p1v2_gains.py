"""Offline 0-Token P1 v2 structural gain & BottleneckReport token-cap check across all 16 benchmarks."""

from __future__ import annotations

import json
import sys
import tempfile
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(REPO_ROOT))

from src.optimizer.structures import available_plans, emit_structure
from src.synthesis.bottleneck import diagnose_bottleneck
from src.synthesis.evaluator import compute_score_j, run_synthesis
from src.utils.config import AppConfig
from src.utils.rtl_analyzer import analyze_rtl
from src.verifier.pipeline import verify_candidate
from src.verifier.sync_reset_guard import run_sync_reset_xz_guard


def main() -> None:
    cfg = AppConfig(use_cache=False, agent_variant="D")
    cases = []
    for i in range(1, 9):
        cases.append(("public", f"case{i}", REPO_ROOT / f"benchmarks/public/case{i}/rtl.v"))
    for p in sorted((REPO_ROOT / "tests/fixtures/hidden_sim").glob("sim_h*.v")):
        cases.append(("hidden_sim", p.stem, p))
    for p in sorted((REPO_ROOT / "tests/fixtures/hidden_blind_v23").glob("*.v")):
        cases.append(("blind", p.stem, p))

    rows = []
    with tempfile.TemporaryDirectory() as td:
        td_p = Path(td)
        for suite, name, rtl_path in cases:
            prof, _ = analyze_rtl(rtl_path, config=cfg)
            g_m, arts = run_synthesis(
                rtl_path, prof.top, td_p / f"{suite}_{name}_gold", "gold", config=cfg, export_diag_json=True
            )
            bn = diagnose_bottleneck(prof, g_m, arts)
            bn_json = json.dumps(bn.to_dict(), ensure_ascii=False, separators=(",", ":"))
            entry = {
                "suite": suite,
                "case": name,
                "kind": prof.arithmetic.get("kind", ""),
                "gold_area": g_m.area_um2,
                "gold_delay": g_m.delay_ps,
                "bn_chars": len(bn_json),
                "bn_est_tokens": len(bn_json) // 3,
                "dup_ops_summary": bn.dup_ops_summary,
                "plans": [],
            }
            if suite in {"public", "hidden_sim"} and prof.arithmetic:
                passed: set[str] = set()
                tried: set[str] = set()
                while True:
                    opts = available_plans(prof.arithmetic, passed, tried)
                    if not opts:
                        break
                    plan = opts[0]
                    tried.add(plan)
                    try:
                        code = emit_structure(
                            rtl_path.read_text(encoding="utf-8"),
                            prof,
                            plan,
                            td_p / f"{suite}_{name}_{plan}_emit",
                            cfg,
                        )
                        cand_p = td_p / f"{suite}_{name}_{plan}.v"
                        cand_p.write_text(code, encoding="utf-8", newline="\n")
                        c_m, _ = run_synthesis(
                            cand_p, prof.top, td_p / f"{suite}_{name}_{plan}_s", plan, config=cfg, export_diag_json=False
                        )
                        j = (
                            compute_score_j(c_m.area_um2, c_m.delay_ps, g_m.area_um2, g_m.delay_ps)
                            if c_m.status == "PASS" and c_m.area_um2 and c_m.delay_ps
                            else None
                        )
                        ver = verify_candidate(rtl_path, cand_p, prof, td_p / f"{suite}_{name}_{plan}_v", config=cfg)
                        gz_status = ""
                        if prof.is_sequential and prof.has_4state_literals:
                            gz = run_sync_reset_xz_guard(
                                rtl_path, cand_p, prof, td_p / f"{suite}_{name}_{plan}_gz", config=cfg
                            )
                            gz_status = gz.status
                        if ver.status == "PROVEN" or (ver.status == "BOUNDED_PASS" and gz_status == "SIM_PASS"):
                            passed.add(plan)
                        entry["plans"].append({
                            "plan": plan,
                            "status": ver.status,
                            "xz_guard": gz_status,
                            "area": c_m.area_um2,
                            "delay": c_m.delay_ps,
                            "score_j": round(j, 5) if j is not None else None,
                        })
                    except Exception as exc:
                        entry["plans"].append({"plan": plan, "status": f"ERROR:{exc}"})
            rows.append(entry)

    out_path = Path(__file__).resolve().parent / "summary.json"
    out_path.write_text(json.dumps(rows, indent=2), encoding="utf-8", newline="\n")

    max_tok = max(r["bn_est_tokens"] for r in rows)
    print(f"CHECKED={len(rows)} MAX_BN_EST_TOKENS={max_tok}")
    pub_best = []
    for r in rows:
        best = min(
            (p for p in r["plans"] if p.get("score_j") is not None and (p.get("status") == "PROVEN" or (p.get("status") == "BOUNDED_PASS" and p.get("xz_guard") == "SIM_PASS"))),
            key=lambda p: p["score_j"],
            default=None,
        )
        best_s = f"{best['plan']} J={best['score_j']:.5f} ({best['status']})" if best else "-"
        if r["suite"] == "public":
            pub_best.append(best["score_j"] if best else 0.8)
        print(f"  {r['suite']:10s} {r['case']:20s} kind={r['kind'] or '-':14s} tok={r['bn_est_tokens']:3d} best={best_s}")
    print(f"PUBLIC_0TOKEN_ONLY_MEAN_J={sum(pub_best)/len(pub_best):.5f}")


if __name__ == "__main__":
    main()
