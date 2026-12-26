from pathlib import Path
from src.utils.rtl_analyzer import analyze_rtl
from src.utils.schemas import CounterexampleSummary
from src.optimizer.llm_client import LLMResponse, MockLLMClient
from src.utils.config import AppConfig
from src.workflow.graph import run_optimization_case

GOLD = Path("tests/fixtures/hidden_sim/sim_h1.v")


def test_control_streak():
    from src.verifier.counterexample import control_update
    p = analyze_rtl(GOLD)[0]
    def event(key, ports):
        return control_update(s, p, key, CounterexampleSummary("SEQ_NEQ","l1","fail",diff_ports=ports))
    s = {}
    s.update(event("one", ["out_ovf"]))
    s.update(event("one", ["out_ovf"]))
    assert s["control_streak"] == 1
    s.update(event("another", ["out_sum"]))
    assert s["control_streak"] == 0
    s.update(event("two", ["out_ovf","out_sum"]))
    s.update(event("three", ["out_vld"]))
    assert s["local_pending"]


def test_local_patch_scope():
    from src.optimizer.patcher import valid_local_change
    before = GOLD.read_text()
    after = Path("output/v22_review/trial/sim_h1/share_add.v").read_text()
    assert valid_local_change(before,after)
    assert not valid_local_change(before, after.replace("!arst_n","arst_n"))
    assert not valid_local_change(before, after.replace("1'b0, a_s1","1'b1, a_s1"))
    assert not valid_local_change(before, after.replace("alu_wide[W]","alu_wide[0]"))


def test_beam_under_control_lock(tmp_path):
    logs = Path("output/v22_live_full_ad_r1/hidden_sim/1/D/sim_h1/llm_logs")
    responses = [(logs/f"r1_{k}.txt").read_text().split("\n---\n",1)[1] for k in ("gen","patch1")]
    before = GOLD.read_text().splitlines()
    after = Path("output/v22_review/trial/sim_h1/share_add.v").read_text().splitlines()
    old,new = next((x,y) for x,y in zip(before,after) if x!=y)
    responses.append(f"<<<<<<< SEARCH\n{old}\n=======\n{new}\n>>>>>>> REPLACE")
    llm = MockLLMClient([LLMResponse(t,0,0,0,"mock") for t in responses])
    # Variant B exercises the Round-2/3 control-lock LLM fallback directly on sim_h1.v.
    r = run_optimization_case(GOLD, tmp_path, max_rounds=3, llm_client=llm,config=AppConfig(use_cache=False, agent_variant="B", max_repairs_per_round=1))
    assert "LOCKED-CONTROL DATAPATH" in llm.calls[2][0]["content"]
    assert not r["final_verdict"]["delivered_is_gold"]
    assert r["final_verdict"]["score_j"] < .76


def test_feature_cards_after_rename(tmp_path):
    from src.optimizer.playbook import select_playbook_cards
    for field in ("out_ovf","out_vld"):
        src = tmp_path/"new.v"
        src.write_text(GOLD.read_text().replace(field, "q982"))
        assert "q982" in analyze_rtl(src)[0].control_output_candidates
    cards = select_playbook_cards({"rtlil_patterns":["small_storage_array"]})
    assert "simultaneous" in cards[0] and "bypass" in cards[0]
