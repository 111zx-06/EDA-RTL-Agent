"""M4 Hidden-Case generalization test suite (T12: 4 unknown sequential circuits, zero preset TB)."""

from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from src.optimizer.llm_client import MockLLMClient
from src.utils.rtl_analyzer import analyze_rtl
from src.utils.schemas import VerificationStatus
from src.verifier.pipeline import verify_candidate
from src.workflow.graph import run_optimization_case

HIDDEN_DIR = REPO_ROOT / "tests" / "fixtures" / "hidden_sim"


class TestM4HiddenGeneralization(unittest.TestCase):
    def test_t12_signal_detection_and_gold_selfcheck_4_of_4(self) -> None:
        expectations = {
            "sim_h1.v": ("pipe_mac_alu", [("clk_i", True)], [("arst_n", False, True, None)], False),
            "sim_h2.v": ("packet_fsm_ctrl", [("pclk", True)], [("s_rst", True, False, None)], False),
            "sim_h3.v": ("gated_ring_buf", [("clk_rb", True)], [("clr", True, False, "ce")], True),
            "sim_h4.v": ("iter_gcd_unit", [("clk", True)], [("rst", True, False, None)], False),
        }
        with tempfile.TemporaryDirectory() as td:
            td_p = Path(td)
            for fname, (exp_top, exp_clks, exp_rsts, exp_4st) in expectations.items():
                rtl = HIDDEN_DIR / fname
                prof, _ = analyze_rtl(rtl)
                self.assertEqual(prof.top, exp_top, fname)
                self.assertTrue(prof.is_sequential, fname)
                self.assertEqual([(c.name, c.posedge) for c in prof.clocks], exp_clks, fname)
                self.assertEqual(
                    [(r.name, r.active_high, r.is_async, r.gated_by) for r in prof.resets],
                    exp_rsts,
                    fname,
                )
                self.assertEqual(prof.has_4state_literals, exp_4st, fname)
                if fname == "sim_h3.v":
                    self.assertIn("full_o", prof.unreset_registers)

                res = verify_candidate(rtl, rtl, prof, td_p / fname.replace(".v", ""), tb_path=None, force_l2=True)
                self.assertTrue(res.is_acceptable_for_synth, msg=f"{fname}: {res.status} {res.detail}")

    def test_t12_eight_injected_hidden_mutants_all_caught(self) -> None:
        mutants = [
            # H1: async reset changed to sync reset; spurious out_vld
            (
                "sim_h1.v",
                "h1_async_to_sync",
                lambda s: s.replace("always @(posedge clk_i or negedge arst_n)", "always @(posedge clk_i)"),
            ),
            (
                "sim_h1.v",
                "h1_spurious_vld",
                lambda s: s.replace("out_vld <= vld_s2;", "out_vld <= 1'b1;"),
            ),
            # H2: wrong checksum XOR vs OR; spurious pkt_done
            (
                "sim_h2.v",
                "h2_bad_xor",
                lambda s: s.replace("wire [7:0] next_xor = acc_xor ^ data_i;", "wire [7:0] next_xor = acc_xor | data_i;"),
            ),
            (
                "sim_h2.v",
                "h2_spurious_done",
                lambda s: s.replace("pkt_done <= 1'b0;", "pkt_done <= 1'b1;"),
            ),
            # H3: illegal reset of unreset full_o; 4'hx replaced by 4'h0
            (
                "sim_h3.v",
                "h3_reset_full_o",
                lambda s: s.replace("empty_o <= 1'b1;", "empty_o <= 1'b1;\n                full_o <= 1'b0;"),
            ),
            (
                "sim_h3.v",
                "h3_x_to_0",
                lambda s: s.replace("dout <= 4'hx;", "dout <= 4'h0;"),
            ),
            # H4: corrupt b==0 edge case; spurious resp_valid
            (
                "sim_h4.v",
                "h4_bad_zero_edge",
                lambda s: s.replace("wire [7:0] raw_res = a_zero ? reg_b : reg_a;", "wire [7:0] raw_res = reg_a;"),
            ),
            (
                "sim_h4.v",
                "h4_spurious_resp_valid",
                lambda s: s.replace("resp_valid <= 1'b0;\n            end else if (busy)", "resp_valid <= 1'b1;\n            end else if (busy)"),
            ),
        ]
        with tempfile.TemporaryDirectory() as td:
            td_p = Path(td)
            for fname, tag, mut_fn in mutants:
                gold = HIDDEN_DIR / fname
                gold_text = gold.read_text(encoding="utf-8-sig")
                mut_text = mut_fn(gold_text)
                self.assertNotEqual(mut_text, gold_text, f"{tag} mutation was no-op")
                prof, _ = analyze_rtl(gold)
                cand = td_p / f"{tag}.v"
                cand.write_text(mut_text, encoding="utf-8", newline="\n")
                res = verify_candidate(gold, cand, prof, td_p / f"ver_{tag}", tb_path=None, force_l2=True)
                self.assertEqual(res.status, VerificationStatus.FAIL.value, msg=f"{tag} NOT caught: {res}")

    def test_t12_end_to_end_mock_workflow_on_unknown_seq_circuit(self) -> None:
        gold = HIDDEN_DIR / "sim_h4.v"
        # Clean equivalent cmp_sub_fusion + redundant diff_ba elimination:
        # Fuse (reg_a >= reg_b) and (reg_a - reg_b) into one 9-bit sub; derive diff_ba = ~diff_ab + 1!
        gold_text = gold.read_text(encoding="utf-8-sig")
        opt_h4 = gold_text.replace(
            "    wire a_ge_b = (reg_a >= reg_b);\n"
            "    wire b_zero = (reg_b == 8'd0);\n"
            "    wire a_zero = (reg_a == 8'd0);\n"
            "    wire done_now = busy & (b_zero | a_zero | (step_cnt == 4'd12));\n"
            "\n"
            "    wire [7:0] diff_ab = reg_a - reg_b;\n"
            "    wire [7:0] diff_ba = reg_b - reg_a;",
            "    wire [8:0] sub9   = {1'b0, reg_a} - {1'b0, reg_b};\n"
            "    wire a_ge_b = ~sub9[8];\n"
            "    wire b_zero = ~(|reg_b);\n"
            "    wire a_zero = ~(|reg_a);\n"
            "    wire done_now = busy & (b_zero | a_zero | (step_cnt == 4'd12));\n"
            "\n"
            "    wire [7:0] diff_ab = sub9[7:0];\n"
            "    wire [7:0] diff_ba = (~sub9[7:0]) + 8'd1;",
        )
        self.assertNotEqual(opt_h4, gold_text)
        mock = MockLLMClient(responses=[f"```verilog\n{opt_h4}\n```"])
        with tempfile.TemporaryDirectory() as td:
            out_dir = Path(td) / "run_h4"
            res = run_optimization_case(
                gold_path=gold,
                work_dir=out_dir,
                case_id="sim_h4",
                is_public_case=False,
                max_rounds=1,
                llm_client=mock,
            )
            verdict = res["final_verdict"]
            self.assertEqual(verdict["overall_status"], "PASS", msg=verdict)
            self.assertFalse(verdict["delivered_is_gold"], msg=f"Expected cmp_sub_fusion H4 to beat Gold: {verdict}")
            self.assertLess(verdict["score_j"], 0.80)


if __name__ == "__main__":
    unittest.main()
