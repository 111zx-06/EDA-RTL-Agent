import json
from pathlib import Path

import pytest

from src.utils.config import AppConfig, TIER_BUDGETS
from src.optimizer.llm_client import MockLLMClient
from src.workflow.budget import evaluate_stop_conditions
from src.workflow.graph import run_optimization_case


@pytest.mark.parametrize("name,patience", [("S",2),("M",2),("L",3)])
def test_patience_boundary(name, patience):
    t = TIER_BUDGETS[name]
    def stopped(n):
        return evaluate_stop_conditions(n+1,t.max_rounds,n,0,0,0,1000,1000,1,50,t,2)[0]
    assert not stopped(patience-1) and stopped(patience)


def test_beam_and_retry():
    from src.workflow.budget import settle_round
    s = dict(round_idx=2, init_beam_k=2, tier_name="M", round_kind="beam", no_improve_streak=1)
    s.update(settle_round(s, improved=False, gain=0))
    assert s["no_improve_streak"] == 1
    assert not settle_round(s, improved=False, gain=0)
    s.update(round_idx=3,round_kind="search")
    assert settle_round(s, improved=False, gain=0)["no_improve_streak"] == 2
    assert settle_round(s, improved=True, gain=.02)["no_improve_streak"] == 0


@pytest.mark.parametrize("case,n", [("case4",2),("case7",4)])
def test_structural_chain_and_polish(tmp_path,case,n):
    mock = MockLLMClient(["no legal rewrite"])
    r = run_optimization_case(Path(f"benchmarks/public/{case}/rtl.v"), tmp_path, case,
                              is_public_case=True, llm_client=mock, config=AppConfig(use_cache=False))
    assert len(mock.calls) == 0
    assert len(r["proven_plans"]) == n
    assert r["round_idx"] == n and r["stop_reason"] == "structural_converged_no_polish_needed"
    assert r["final_verdict"]["verify_status"] == "PROVEN"
    assert r["final_verdict"]["score_j"] <= (.699 if n == 2 else .640)


def test_history_replay():
    from src.workflow.budget import settle_round
    for cid, first in [("case3",3), ("case6",4), ("case8",4)]:
        rows = json.loads(Path(f"output/v22_live_full_ad_r1/public/1/D/{cid}/summary.json").read_text())
        s = dict(init_beam_k=2, tier_name="M", no_improve_streak=0)
        ends = {}
        for e in rows["events"]:
            if e["kind"] == "attempt":
                ends[e["round"]] = e
        assert min(k for k,e in ends.items() if (e["score_j"] or 1)<.8) == first
        for k,e in ends.items():
            s.update(round_idx=k,round_kind="beam" if k<=2 else "search")
            s.update(settle_round(s, improved=(e["score_j"] or 1)<.8, gain=0))
            if s["no_improve_streak"] >= 2:
                break
        assert k == (4 if first == 3 else 3)
