from pathlib import Path
from src.optimizer.llm_client import MockLLMClient, LLMResponse
from src.workflow.graph import run_optimization_case
from src.utils.config import AppConfig


def test_archived_first_diff_and_repair(tmp_path):
    base = Path("output/v22_live_full_ad_r1/public/1/D/case3")
    replies = [(base/"llm_logs"/f"r3_{kind}.txt").read_text().split("\n---\n",1)[1]
               for kind in ("gen","patch1")]
    mock = MockLLMClient([LLMResponse(t,0,0,0,"mock") for t in replies])
    r = run_optimization_case(Path("benchmarks/public/case3/rtl.v"), tmp_path, "case3",
                              is_public_case=True, max_rounds=1, llm_client=mock,
                              config=AppConfig(use_cache=False, agent_variant="B"))
    diff = [e for e in r["events"] if e.get("failure") == "X_STATE_MISMATCH"]
    assert diff and diff[0]["cex"]["first_diff_time"] == 0
    assert diff[0]["action"] == "comb_sensitivity_fix"
    v = r["final_verdict"]
    assert v["overall_status"] == "PASS" and not v["delivered_is_gold"]
    assert len(v["attempts"]) == 1 and v["score_j"] < .73
    assert [a["status"] for a in v["attempts"][0]["parameter_results"]] == ["PROVEN"]*2
    assert len(mock.calls) == 2 and r["prompt_tokens_used"] == 0
