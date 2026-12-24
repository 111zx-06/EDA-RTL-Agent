from dataclasses import replace
from pathlib import Path
from src.utils.config import AppConfig
from src.utils.rtl_analyzer import analyze_rtl
from src.utils.schemas import SubcheckResult
from src.workflow import final_verifier as final
from src.workflow.elite_pool import ElitePool


def test_no_alt_coverage_rolls_back(tmp_path,monkeypatch):
    path = Path("benchmarks/public/case2/rtl.v")
    profile = analyze_rtl(path)[0]
    pool = ElitePool(tmp_path/"pool.json",100,100)
    base = pool.init_gold("g",str(path),100,100,10,{})
    pool.add_candidate(replace(base,cand_id="other",cand_hash="a",area_um2=90,score_j=.75,is_gold=False))
    monkeypatch.setattr(final,"_verify_unknown_circuit_strict",lambda *a:(True,"PROVEN","main",{}))
    verdict = final.run_final_verification(pool,path,profile,tmp_path,parameter_checks=[])
    assert verdict.delivered_is_gold and not verdict.attempts[0]["passed"]
    assert "NO_COVERAGE" in verdict.attempts[0]["proof_scope"]


def test_hidden_seed_timeout(tmp_path,monkeypatch):
    path = Path("tests/fixtures/hidden_sim/sim_h2.v")
    p = analyze_rtl(path)[0]
    statuses = iter(["SIM_PASS","TIMEOUT","SIM_PASS"])
    monkeypatch.setattr(final,"run_l2_simulation",lambda *a,**k:SubcheckResult("l2_sim",next(statuses)))
    ok, status, *_ = final._verify_unknown_circuit_strict(path,path,p,tmp_path,AppConfig())
    assert not ok and status == "TIMEOUT"
