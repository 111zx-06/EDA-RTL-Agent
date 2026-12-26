"""M3 MockLLM 0-Token workflow regression tests (T9 API rollback, T10 budget gate, T11 FinalVerifier rollback, patch loop)."""

from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from src.optimizer.llm_client import LLMResponse, MockLLMClient
from src.utils.config import AppConfig
from src.utils.schemas import EliteCandidate, VerificationStatus
from src.workflow.elite_pool import ElitePool
from src.workflow.final_verifier import run_final_verification
from src.workflow.graph import run_optimization_case
from src.utils.rtl_analyzer import analyze_rtl


class TestM3WorkflowMock(unittest.TestCase):
    def test_patch_repair_loop_and_elite_pool_upgrade(self) -> None:
        """Round 1 emits buggy case2 (1'bx -> 1'b0) -> L1 catches -> SEARCH/REPLACE fixes -> PROVEN + delivered."""
        gold = REPO_ROOT / "benchmarks/public/case2/rtl.v"
        buggy_opt = gold.read_text().replace(
            "assign abs_rounded_o = abs_value_i + round_up;",
            """function automatic [DAT_WIDTH-1:0] select_rounded;
        input [DAT_WIDTH-1:0] value;
        input increment;
        begin
            case (increment)
                1'b0: select_rounded = value + 1'b0;
                1'b1: select_rounded = value + 1'b1;
                default: select_rounded = 0;
            endcase
        end
    endfunction
    assign abs_rounded_o = select_rounded(abs_value_i, round_up);""")
        patch_resp = (
            "Fix 4-state propagation for invalid rounding modes:\n"
            "<<<<<<< SEARCH\n"
            "                default: select_rounded = 0;\n"
            "=======\n"
            "                default: select_rounded = {DAT_WIDTH{1'bx}};\n"
            ">>>>>>> REPLACE\n"
        )
        mock = MockLLMClient(
            responses=[
                f"```verilog\n{buggy_opt}\n```",
                patch_resp,
            ]
        )
        with tempfile.TemporaryDirectory() as td:
            out_dir = Path(td) / "run_c2"
            res = run_optimization_case(
                gold_path=gold,
                work_dir=out_dir,
                case_id="case2",
                is_public_case=True,
                max_rounds=1,
                llm_client=mock,
                config=AppConfig(agent_variant="B"),
            )
            verdict = res["final_verdict"]
            self.assertEqual(verdict["overall_status"], "PASS", msg=verdict)
            self.assertFalse(verdict["delivered_is_gold"])
            self.assertLess(verdict["score_j"], 0.70)
            self.assertTrue((out_dir / "optimized.v").is_file())
            self.assertTrue((out_dir / "report.md").is_file())
            self.assertEqual(len(mock.calls), 2)

    def test_t9_api_error_graceful_rollback_to_gold(self) -> None:
        gold = REPO_ROOT / "benchmarks/public/case1/rtl.v"
        mock = MockLLMClient(
            responses=[
                LLMResponse(
                    content="",
                    prompt_tokens=0,
                    completion_tokens=0,
                    elapsed_s=0.1,
                    model="mock",
                    ok=False,
                    error="429 Too Many Requests",
                )
            ]
        )
        with tempfile.TemporaryDirectory() as td:
            out_dir = Path(td) / "api_err"
            res = run_optimization_case(
                gold_path=gold,
                work_dir=out_dir,
                case_id="case1",
                is_public_case=True,
                max_rounds=2,
                llm_client=mock,
            )
            self.assertIn("api_error", res["stop_reason"])
            verdict = res["final_verdict"]
            self.assertTrue(verdict["delivered_is_gold"])
            self.assertTrue((out_dir / "optimized.v").is_file())

    def test_t10_pre_call_token_budget_gate_blocks_before_llm_call(self) -> None:
        gold = REPO_ROOT / "benchmarks/public/case1/rtl.v"
        mock = MockLLMClient(responses=["```verilog\n// should never be called\n```"])
        with tempfile.TemporaryDirectory() as td:
            out_dir = Path(td) / "tiny_budget"
            res = run_optimization_case(
                gold_path=gold,
                work_dir=out_dir,
                case_id="case1",
                is_public_case=False,
                max_rounds=3,
                token_budget_in=100,
                token_budget_out=50,
                llm_client=mock,
            )
            self.assertEqual(len(mock.calls), 0, "Pre-call gate MUST block BEFORE calling LLM")
            self.assertEqual(res["llm_calls_used"], 0)
            self.assertIn("pre_call_gate", res["stop_reason"])
            self.assertTrue(res["final_verdict"]["delivered_is_gold"])

    def test_t11_final_verifier_rollback_rank1_to_rank2_and_to_gold(self) -> None:
        gold = REPO_ROOT / "benchmarks/public/case2/rtl.v"
        prof, _ = analyze_rtl(gold)
        with tempfile.TemporaryDirectory() as td:
            td_p = Path(td)
            pool_path = td_p / "pool_state.json"
            pool = ElitePool(pool_path, base_area=100.0, base_delay=500.0)
            pool.init_gold("h_gold", str(gold), 100.0, 500.0, 10, {})

            c1 = EliteCandidate(
                cand_id="rank1_fake_best",
                cand_hash="h1",
                rtl_path=str(gold),
                parent_id="gold",
                strategy="s1",
                round_idx=1,
                verify_status=VerificationStatus.PROVEN.value,
                proof_scope="proven",
                trust_tier=1,
                area_um2=80.0,
                delay_ps=350.0,
                depth_ltp=7,
                score_j=0.61,
            )
            c2 = EliteCandidate(
                cand_id="rank2_valid",
                cand_hash="h2",
                rtl_path=str(gold),
                parent_id="gold",
                strategy="s2",
                round_idx=2,
                verify_status=VerificationStatus.PROVEN.value,
                proof_scope="proven",
                trust_tier=1,
                area_um2=90.0,
                delay_ps=400.0,
                depth_ltp=8,
                score_j=0.69,
            )
            pool.add_candidate(c1)
            pool.add_candidate(c2)

            # Case A: Rank1 fails FinalVerifier -> quarantined -> Rank2 passes & delivered!
            def judge_fail_rank1(cand: EliteCandidate, _wdir: Path):
                if cand.cand_id == "rank1_fake_best":
                    return False, VerificationStatus.FAIL.value, "injected_fail", {}
                return True, VerificationStatus.PROVEN.value, "verified_ok", {}

            v_a = run_final_verification(
                pool, gold, prof, td_p / "fv_a", custom_judge=judge_fail_rank1
            )
            self.assertEqual(v_a.delivered_cand_id, "rank2_valid")
            self.assertEqual(v_a.overall_status, "PASS")
            self.assertEqual(len(v_a.attempts), 2)
            self.assertTrue(pool.candidates["rank1_fake_best"].quarantined)

            # Case B: Reload pool from disk; now fail Rank2 as well -> must safely fallback to Gold!
            reloaded = ElitePool.load(pool_path)
            self.assertTrue(reloaded.candidates["rank1_fake_best"].quarantined)

            def judge_fail_all(_cand: EliteCandidate, _wdir: Path):
                return False, VerificationStatus.FAIL.value, "all_fail", {}

            v_b = run_final_verification(
                reloaded, gold, prof, td_p / "fv_b", custom_judge=judge_fail_all
            )
            self.assertTrue(v_b.delivered_is_gold)
            self.assertEqual(v_b.overall_status, "FALLBACK_GOLD")

    def test_trust_tier_isolation_tier3_cannot_overwrite_tier1(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            pool = ElitePool(Path(td) / "pool.json", base_area=100.0, base_delay=500.0)
            pool.init_gold("hg", "/tmp/g.v", 100.0, 500.0, 10, {})
            t1 = EliteCandidate(
                cand_id="t1_cand",
                cand_hash="ht1",
                rtl_path="/tmp/t1.v",
                parent_id="gold",
                strategy="s1",
                round_idx=1,
                verify_status=VerificationStatus.PROVEN.value,
                proof_scope="proven",
                trust_tier=1,
                area_um2=92.0,
                delay_ps=450.0,
                depth_ltp=9,
                score_j=0.73,
            )
            t3 = EliteCandidate(
                cand_id="t3_sim_only",
                cand_hash="ht3",
                rtl_path="/tmp/t3.v",
                parent_id="gold",
                strategy="s2",
                round_idx=2,
                verify_status=VerificationStatus.SIM_PASS.value,
                proof_scope="sim_only",
                trust_tier=3,
                area_um2=70.0,
                delay_ps=300.0,
                depth_ltp=6,
                score_j=0.53,
            )
            pool.add_candidate(t1)
            _, refreshed, _ = pool.add_candidate(t3)
            self.assertFalse(refreshed, "Tier 3 SIM_PASS must NEVER overwrite Tier 1 Best-Score")
            self.assertEqual(pool.best_score_candidate().cand_id, "t1_cand")
            self.assertEqual(pool.ranked_delivery_queue()[0].cand_id, "t1_cand")
            self.assertEqual([c.cand_id for c in pool.get_pending()], ["t3_sim_only"])


if __name__ == "__main__":
    unittest.main()
