"""Recheck the selected sequential deliveries and reference variants offline."""
import json
import sys
from pathlib import Path

here = Path(__file__).resolve().parent
root = here.parents[1]
sys.path.insert(0, str(root))
from src.utils.config import AppConfig
from src.utils.rtl_analyzer import analyze_rtl
from src.workflow.final_verifier import (
    _verify_unknown_circuit_strict, prepare_parameter_checks, check_candidate_parameters,
)
from src.synthesis.evaluator import compute_score_j, run_synthesis

cfg = AppConfig(use_cache=False)
out = here / (sys.argv[1] if len(sys.argv) > 1 else "crosscheck")
out.mkdir(exist_ok=False)
results = {}
for cid in ["sim_h2", "sim_h4"]:
    work = out / cid
    gold = root / f"tests/fixtures/hidden_sim/{cid}.v"
    cand = root / f"output/v22_live_full_ad_r1/hidden_sim/1/D/{cid}/optimized.v"
    profile, _ = analyze_rtl(gold, config=cfg)
    ok, status, scope, detail = _verify_unknown_circuit_strict(gold, cand, profile, work / "verify", cfg)
    base, _ = run_synthesis(gold, profile.top, work / "base", label="gold", config=cfg)
    opt, _ = run_synthesis(cand, profile.top, work / "cand", config=cfg)
    score = compute_score_j(opt.area_um2, opt.delay_ps, base.area_um2, base.delay_ps)
    results[cid] = dict(status=status, scope=scope, checks=detail, base=base.to_dict(), opt=opt.to_dict(), J=score)
    print(cid, status, score, flush=True)

gold = root / "benchmarks/public/case7/rtl.v"
profile, _ = analyze_rtl(gold, config=cfg)
probes = prepare_parameter_checks(gold, profile, out / "params", cfg)
for name, path in [
    ("preserved", "output/diagnosis_c4_c7/preserved_slices.v"),
    ("plans", "output/v22_live_c4_c7_model_plans/public/1/D/case7/optimized.v"),
]:
    alt = check_candidate_parameters(gold, root / path, profile, out / name, cfg, probes)
    results[name] = dict(alt=alt, path=path)
    print(name, [r["status"] for r in alt], flush=True)
(out / "results.json").write_text(json.dumps(results, indent=2, ensure_ascii=False)+"\n")

