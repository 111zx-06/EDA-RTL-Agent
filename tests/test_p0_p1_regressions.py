"""Regression tests covering all P0 & P1 fixes from live_public_run1 audit (0-Token)."""

from __future__ import annotations

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from src.optimizer.llm_client import LLMResponse, MockLLMClient
from src.optimizer.prompts import build_generation_messages, build_patch_repair_messages
from src.utils.config import load_config
from src.utils.rtl_analyzer import analyze_rtl
from src.utils.schemas import EliteCandidate, VerificationStatus
from src.verifier.counterexample import extract_counterexample
from src.verifier.l0_lint import discover_valid_alt_params
from src.verifier.l1_formal import _generate_generic_seq_miter, run_l1_formal
from src.workflow.elite_pool import ElitePool
from src.workflow.final_verifier import run_final_verification
from src.workflow.graph import run_optimization_case


class TestP0P1Regressions(unittest.TestCase):
    # 1. PatchRepair prompt must include Gold RTL, SAT CEX must expose OUT(gold/cand),
    #    and truncated patch responses must be recorded in sliding_history.
    def test_p0_1_patch_prompt_includes_gold_and_truncation_recorded(self) -> None:
        cfg = load_config()
        self.assertLessEqual(cfg.deepseek_patch_max_tokens, 2048)

        gold_rtl = "module foo(input a, output y); assign y = ~a; endmodule\n"
        cand_rtl = "module foo(input a, output y); assign y = a; endmodule\n"
        msgs = build_patch_repair_messages(
            gold_rtl=gold_rtl,
            cand_rtl=cand_rtl,
            guardrails=["Preserve port interface."],
            failure_class="COMB_NEQ",
            counterexample_text="IN[a=1'b0] -> OUT(gold/cand)[y=1'b1/1'b0]",
            repair_attempt=1,
        )
        user_msg = msgs[1]["content"]
        self.assertIn("Gold RTL", user_msg)
        self.assertIn(gold_rtl.strip(), user_msg)
        self.assertIn(cand_rtl.strip(), user_msg)
        self.assertIn("<<<<<<< SEARCH", user_msg)

        # Verify SAT counterexample on real case1 mutant extracts OUT(gold/cand)
        gold_c1 = REPO_ROOT / "benchmarks/public/case1/rtl.v"
        prof_c1, _ = analyze_rtl(gold_c1)
        c1_src = gold_c1.read_text(encoding="utf-8-sig")
        bad_c1 = c1_src.replace(
            "mux2X1  ins_07 (.in0(y[7]),.in1(1'b0),.sel(ctrl[0]),.out(out[7]));",
            "mux2X1  ins_07 (.in0(y[7]),.in1(1'b1),.sel(ctrl[0]),.out(out[7]));",
        )
        self.assertNotEqual(c1_src, bad_c1)
        with tempfile.TemporaryDirectory() as td:
            td_p = Path(td)
            bad_path = td_p / "bad_c1.v"
            bad_path.write_text(bad_c1, encoding="utf-8", newline="\n")
            l1_res = run_l1_formal(gold_c1, bad_path, prof_c1, td_p / "l1")
            _, cex = extract_counterexample(l1_res, prof_c1)
            self.assertIsNotNone(cex)
            joined = "\n".join(cex.lines)
            self.assertIn("OUT(gold/cand)", joined, msg=f"Expected OUT(gold/cand) in CEX:\n{joined}")
            self.assertLessEqual(len(cex.lines), 15)

        # Verify truncated patch response appends PATCH_TRUNCATED to sliding_history
        mock = MockLLMClient(
            responses=[
                f"```verilog\n{bad_c1}\n```",
                LLMResponse(
                    content="<<<<<<< SEARCH\n    assign out[7] = ctrl[2] ? y[6] : y[3];\n=======\n",
                    prompt_tokens=200,
                    completion_tokens=2048,
                    elapsed_s=0.1,
                    model="mock",
                    ok=True,
                    finish_reason="length",
                ),
            ]
        )
        with tempfile.TemporaryDirectory() as td:
            res = run_optimization_case(
                gold_path=gold_c1,
                work_dir=Path(td) / "trunc_run",
                case_id="case1",
                is_public_case=True,
                max_rounds=1,
                llm_client=mock,
            )
            statuses = [h.get("status") for h in res.get("sliding_history", [])]
            self.assertIn("PATCH_TRUNCATED", statuses, msg=f"sliding_history={res.get('sliding_history')}")

    # 2. CandidateGenerator prompt strictly demands single verilog block & records PARSE_ERROR with retry
    def test_p0_2_gen_prompt_strict_code_only_and_parse_error_logged(self) -> None:
        msgs = build_generation_messages(
            parent_rtl="module foo(input a, output y); assign y = a; endmodule",
            guardrails=[],
            baseline_metrics={"area_um2": 10.0, "delay_ps": 100.0, "depth_ltp": 2},
            parent_metrics={"area_um2": 10.0, "delay_ps": 100.0, "depth_ltp": 2},
            parent_bottleneck={"summary_lines": ["Area=10"]},
            strategy_name="bool_mux_simplify",
            sliding_history=[],
            round_idx=1,
        )
        self.assertIn("ONLY", msgs[0]["content"])
        self.assertIn("Do NOT write any prose", msgs[1]["content"])

        gold_c1 = REPO_ROOT / "benchmarks/public/case1/rtl.v"
        mock = MockLLMClient(
            responses=[
                LLMResponse(
                    content="Here are 2 optimization bullets without any code.",
                    prompt_tokens=150,
                    completion_tokens=30,
                    elapsed_s=0.05,
                    model="mock",
                    ok=True,
                    finish_reason="stop",
                ),
                LLMResponse(
                    content="Still no verilog fence.",
                    prompt_tokens=180,
                    completion_tokens=20,
                    elapsed_s=0.05,
                    model="mock",
                    ok=True,
                    finish_reason="stop",
                ),
            ]
        )
        with tempfile.TemporaryDirectory() as td:
            res = run_optimization_case(
                gold_path=gold_c1,
                work_dir=Path(td) / "parse_err_run",
                case_id="case1",
                is_public_case=True,
                max_rounds=1,
                llm_client=mock,
            )
            self.assertEqual(len(mock.calls), 2, "Should trigger 1 lightweight format-correction retry")
            hist = res.get("sliding_history", [])
            self.assertTrue(any(h.get("status") == "PARSE_ERROR" and "finish=stop" in h.get("note", "") for h in hist))

    # 3. discover_valid_alt_params filters out case7's invalid (32,8) & FinalVerifier passes r1_bf148769.v
    def test_p0_3_case7_alt_param_filter_and_final_verifier_pass(self) -> None:
        gold_c7 = REPO_ROOT / "benchmarks/public/case7/rtl.v"
        cand_c7 = REPO_ROOT / "output/live_public_run1/case7/candidates/r1_bf148769.v"
        if not cand_c7.is_file():
            self.skipTest("live_public_run1 case7 candidate artifact not present")

        prof_c7, _ = analyze_rtl(gold_c7)
        with tempfile.TemporaryDirectory() as td:
            td_p = Path(td)
            alt_params = discover_valid_alt_params(gold_c7, prof_c7, td_p / "alt_probe")
            # case7 Gold hardcodes :16/:32/:48 slices, so (32, 8) and (56, 16) cause out-of-bounds/undef
            for pset in alt_params:
                self.assertNotEqual(pset, {"DATA_WIDTH": 32, "STG_WIDTH": 8})

            # Generic seq miter with non-default params must use elaborated port widths (test on case3/case2-like or synthetic)
            # Test directly with FinalVerifier on r1_bf148769.v -> must PASS (PROVEN), never false-reject!
            pool = ElitePool(td_p / "pool.json", base_area=2498.804, base_delay=581.70)
            pool.init_gold("h_gold", str(gold_c7), 2498.804, 581.70, 18, {})
            pool.add_candidate(
                EliteCandidate(
                    cand_id="r1_bf148769",
                    cand_hash="bf148769",
                    rtl_path=str(cand_c7),
                    parent_id="gold",
                    strategy="carry_select_precompute",
                    round_idx=1,
                    verify_status=VerificationStatus.PROVEN.value,
                    proof_scope="sby_prove",
                    trust_tier=1,
                    area_um2=2535.914,
                    delay_ps=528.80,
                    depth_ltp=15,
                    score_j=0.7801,
                )
            )
            verdict = run_final_verification(
                pool=pool,
                gold_path=gold_c7,
                profile=prof_c7,
                work_dir=td_p / "fv_c7",
                case_id="case7",
                is_public_manifest_case=True,
            )
            self.assertEqual(verdict.overall_status, "PASS", msg=verdict.to_dict())
            self.assertFalse(verdict.delivered_is_gold)
            self.assertEqual(verdict.delivered_cand_id, "r1_bf148769")
            self.assertEqual(verdict.verify_status, VerificationStatus.PROVEN.value)

    # 4. ElitePool.ranked_delivery_queue strictly rejects score_j >= gold.score_j
    def test_p1_4_delivery_queue_rejects_worse_score_j_single_dim_candidate(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            pool = ElitePool(Path(td) / "pool.json", base_area=518.966, base_delay=995.16)
            pool.init_gold("hg", "/tmp/g.v", 518.966, 995.16, 32, {})
            # Mimics case3 r1_f0f7a260: lower area (484.386) but much worse delay (1388.78 -> J=0.8854 > 0.8000)
            worse_j = EliteCandidate(
                cand_id="c3_area_only",
                cand_hash="h_c3",
                rtl_path="/tmp/c3.v",
                parent_id="gold",
                strategy="resource_sharing",
                round_idx=1,
                verify_status=VerificationStatus.PROVEN.value,
                proof_scope="comb_4state",
                trust_tier=1,
                area_um2=484.386,
                delay_ps=1388.78,
                depth_ltp=48,
                score_j=0.8854,
            )
            accepted, refreshed, _ = pool.add_candidate(worse_j)
            self.assertTrue(accepted)
            self.assertFalse(refreshed)
            # Retained as intermediate search anchor (best_area)...
            self.assertEqual(pool.get_anchors()["best_area"], "c3_area_only")
            # ...but NEVER allowed into ranked_delivery_queue!
            self.assertEqual(pool.ranked_delivery_queue(), [])

    # 5. case3/check.eqy bidirectional regression: r1_f0f7a260.v PASS, sign-bit mutant FAIL
    def test_p1_5_case3_eqy_bidirectional(self) -> None:
        gold_c3 = REPO_ROOT / "benchmarks/public/case3/rtl.v"
        cand_c3 = REPO_ROOT / "output/live_public_run1/case3/candidates/r1_f0f7a260.v"
        eqy_tpl = REPO_ROOT / "benchmarks/unified/formal/case3/check.eqy"
        if not cand_c3.is_file():
            self.skipTest("live_public_run1 case3 candidate artifact not present")

        cfg = load_config()
        tpl_text = eqy_tpl.read_text(encoding="utf-8")

        def run_eqy(gate_path: Path, wdir: Path) -> int:
            wdir.mkdir(parents=True, exist_ok=True)
            rendered = (
                tpl_text.replace("${gold}", gold_c3.resolve().as_posix())
                .replace("${gate}", gate_path.resolve().as_posix())
                .replace("${top}", "fixed_point_subtractor")
            )
            eqy_file = wdir / "check.eqy"
            eqy_file.write_text(rendered, encoding="utf-8", newline="\n")
            proc = subprocess.run(
                [cfg.eqy_bin, "-f", eqy_file.name],
                cwd=wdir,
                capture_output=True,
                text=True,
                timeout=60,
            )
            return proc.returncode

        with tempfile.TemporaryDirectory() as td:
            td_p = Path(td)
            # Valid restructured candidate must PASS
            rc_good = run_eqy(cand_c3, td_p / "eqy_good")
            self.assertEqual(rc_good, 0, "Equivalently restructured case3 candidate must PASS check.eqy")

            # Sign-bit mutant must FAIL
            bad_src = gold_c3.read_text(encoding="utf-8-sig").replace("a[N-1] == b[N-1]", "a[N-1] != b[N-1]")
            bad_path = td_p / "bad_c3.v"
            bad_path.write_text(bad_src, encoding="utf-8", newline="\n")
            rc_bad = run_eqy(bad_path, td_p / "eqy_bad")
            self.assertNotEqual(rc_bad, 0, "Sign-bit mutant of case3 must FAIL check.eqy")

    # 6. BOUNDED_PASS strictly improving active best_j resets no_improve_streak without breaking Tier isolation
    def test_p1_6_bounded_pass_resets_no_improve_streak(self) -> None:
        # Verify via run_optimization_case on case6 (LIFObuffer) where L1 returns BOUNDED_PASS!
        gold_c6 = REPO_ROOT / "benchmarks/public/case6/rtl.v"
        # Use a functionally equivalent minor optimization or identity-like variant with better synth?
        # Even simpler: verify directly via ElitePool + graph behavior on case6 with a real valid candidate
        # from live_public_run1 if available, otherwise test on a clean renamed-wire variant + assert streak=0.
        cand_c6 = REPO_ROOT / "output/live_public_run1/case6/candidates/r3_6097c441.v"
        if not cand_c6.is_file():
            self.skipTest("live_public_run1 case6 candidate artifact not present")

        opt_src = cand_c6.read_text(encoding="utf-8-sig")
        mock = MockLLMClient(
            responses=[
                "no code to bump streak to 1",
                "still no code on retry",
                f"```verilog\n{opt_src}\n```",
            ]
        )
        with tempfile.TemporaryDirectory() as td:
            res = run_optimization_case(
                gold_path=gold_c6,
                work_dir=Path(td) / "c6_streak",
                case_id="case6",
                is_public_case=True,
                max_rounds=2,
                llm_client=mock,
            )
            # Round 1 bumped no_improve_streak to 1 (PARSE_ERROR);
            # Round 2 produced BOUNDED_PASS (or PROVEN) with J < 0.8000 -> MUST reset no_improve_streak to 0!
            self.assertEqual(res["no_improve_streak"], 0, msg=f"history={res.get('sliding_history')}")
            self.assertIn(
                res["verify_status"],
                {VerificationStatus.BOUNDED_PASS.value, VerificationStatus.PROVEN.value},
            )


if __name__ == "__main__":
    unittest.main()
