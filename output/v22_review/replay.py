"""Standalone offline review. Run from repo root with the WSL EDA environment."""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))
from src.utils.config import AppConfig
from src.utils.rtl_analyzer import analyze_rtl
from src.workflow.final_verifier import (
    _verify_public_via_unified_eval, _verify_unknown_circuit_strict,
    prepare_parameter_checks, check_candidate_parameters,
)
from src.verifier.l2_sim import run_l2_simulation
from src.synthesis.evaluator import compute_score_j, run_synthesis

cfg = AppConfig(use_cache=False)
out = HERE / (sys.argv[1] if len(sys.argv) > 1 else "trial")
out.mkdir(exist_ok=False)
base = ROOT / "output/v22_live_full_ad_r1/public/1"
spec = ROOT / "output/v22_live_c4_c7/public"
results = {}

def record(key, result):
    results[key] = result
    (out / "checks.json").write_text(json.dumps(results, indent=2, ensure_ascii=False)+"\n")
    print(key, result.get("status", ""), [e["status"] for e in result.get("alt", [])],
          result.get("J", ""), flush=True)

def variant(original, old, new, dest):
    data = original.read_text()
    assert data.count(old) == 1
    dest.write_text(data.replace(old, new))
    return dest

for cid in ["case3", "sim_h1", "case7", "case2"]:
    work = out / cid
    gold = (ROOT / f"benchmarks/public/{cid}/rtl.v" if cid.startswith("case")
            else ROOT / f"tests/fixtures/hidden_sim/{cid}.v")
    prof, _ = analyze_rtl(gold, config=cfg)
    probes = prepare_parameter_checks(gold, prof, work / "params", cfg)
    def alt(cand, name):
        return check_candidate_parameters(gold, cand, prof, work / name, cfg, probes)
    if cid == "case3":
        raw = base / "D/case3/candidates/r3_ebcb8aee_p1.v"
        fixed = variant(raw, "always @(a, b)", "always @(*)", work / "sensitivity.v")
        for key, cand in [("before", raw), ("after", fixed)]:
            sim = run_l2_simulation(gold, cand, prof, work / key / "fast", random_cycles=64, config=cfg)
            ok, st, scope, detail = _verify_public_via_unified_eval(cid, cand, work / key / "eval", cfg)
            a, b = detail["candidate_metrics"], detail["baseline_metrics"]
            score = compute_score_j(a["area_um2"], a["delay_ps"], b["area_um2"], b["delay_ps"])
            record(cid+"_"+key, dict(status=st, scope=scope, fast=sim.to_dict(), metrics=a, J=score,
                   alt=alt(cand, "alt_"+key) if ok else []))
    if cid == "sim_h1":
        cand = variant(gold, "{1'b0, (a_s1 & b_s1)} + {1'b0, (a_s1 | b_s1)}",
                       "{1'b0, a_s1} + {1'b0, b_s1}", work / "share_add.v")
        ok, st, scope, detail = _verify_unknown_circuit_strict(gold, cand, prof, work / "check", cfg)
        b, _ = run_synthesis(gold, prof.top, work / "base", label="gold", config=cfg)
        a, _ = run_synthesis(cand, prof.top, work / "cand", config=cfg)
        score = compute_score_j(a.area_um2, a.delay_ps, b.area_um2, b.delay_ps)
        record(cid, dict(status=st, scope=scope, check=detail, base=b.to_dict(), metrics=a.to_dict(),
                        J=score, alt=alt(cand, "alt") if ok else []))
        continue
    cases = {"A": base / "A" / cid / "optimized.v", "manual": ROOT / f"output/manual_opt_public/candidates/{cid}.v"}
    if cid != "case3":
        cases["D"] = base / "D" / cid / "optimized.v"
    if cid == "case7":
        for i in range(1,4):
            cases[f"A_focus_{i}"] = spec / str(i) / "A/case7/optimized.v"
    for name, cand in cases.items():
        record(cid+"_"+name, dict(alt=alt(cand, "compare_"+name)))

