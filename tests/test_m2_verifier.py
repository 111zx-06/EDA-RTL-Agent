"""M2 bidirectional & adversarial verifier tests (T1-T8 + global earliest t_min)."""

from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from src.utils.rtl_analyzer import analyze_rtl
from src.utils.schemas import FailureClass, VerificationStatus
from src.verifier.l0_lint import discover_valid_alt_params
from src.verifier.l1_formal import run_l1_formal
from src.verifier.l2_sim import compare_vcd_four_state_global, run_l2_simulation
from src.verifier.pipeline import verify_candidate


class TestM2VerifierPyramid(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.manifest = {
            m["id"]: m
            for m in json.loads((REPO_ROOT / "benchmarks/unified/manifest.json").read_text(encoding="utf-8"))
        }

    def test_t1_public8_gold_selfcheck_no_preset_tb(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            td_p = Path(td)
            for cid, item in self.manifest.items():
                rtl = REPO_ROOT / item["gold_rtl"]
                prof, _ = analyze_rtl(rtl)
                res = verify_candidate(rtl, rtl, prof, td_p / cid, tb_path=None, force_l2=True)
                self.assertTrue(res.is_acceptable_for_synth, msg=f"{cid}: {res.status} {res.detail}")
                if cid == "case6":
                    # Must honestly report BOUNDED_PASS (Tier 2), never falsely claim unbounded 4-state PROVEN
                    self.assertEqual(res.status, VerificationStatus.BOUNDED_PASS.value)
                    self.assertEqual(res.trust_tier, 2)
                else:
                    self.assertEqual(res.status, VerificationStatus.PROVEN.value, msg=f"{cid}: {res}")
                    self.assertEqual(res.trust_tier, 1)

    def test_t3_frozen_clock_returns_inconclusive_not_sim_pass(self) -> None:
        gold = REPO_ROOT / "benchmarks/public/case5/rtl.v"
        prof, _ = analyze_rtl(gold)
        frozen_clk_tb = """`timescale 1ps/1ps
module frozen_tb;
  reg clk, rst_n, valid_in;
  reg [7:0] data_in;
  wire valid_out;
  wire [9:0] data_out;
  verified_accu dut(.clk(clk), .rst_n(rst_n), .data_in(data_in), .valid_in(valid_in), .valid_out(valid_out), .data_out(data_out));
  initial begin
    $dumpfile("__VCD__");
    $dumpvars(1, dut);
    clk = 1'b0; rst_n = 1'b0; valid_in = 1'b0; data_in = 8'd0;
    #20; rst_n = 1'b1; #200;
    $finish;
  end
endmodule
"""
        with tempfile.TemporaryDirectory() as td:
            td_p = Path(td)
            tb_file = td_p / "frozen.v"
            tb_file.write_text(frozen_clk_tb, encoding="utf-8", newline="\n")
            res = run_l2_simulation(gold, gold, prof, td_p / "sim", tb_path=tb_file)
            self.assertEqual(res.status, VerificationStatus.INCONCLUSIVE.value, msg=res.detail)

    def test_t4_stuck_reset_returns_inconclusive_not_sim_pass(self) -> None:
        gold = REPO_ROOT / "benchmarks/public/case5/rtl.v"
        prof, _ = analyze_rtl(gold)
        stuck_rst_tb = """`timescale 1ps/1ps
module stuck_rst_tb;
  reg clk, rst_n, valid_in;
  reg [7:0] data_in;
  wire valid_out;
  wire [9:0] data_out;
  verified_accu dut(.clk(clk), .rst_n(rst_n), .data_in(data_in), .valid_in(valid_in), .valid_out(valid_out), .data_out(data_out));
  always #5 clk = ~clk;
  initial begin
    $dumpfile("__VCD__");
    $dumpvars(1, dut);
    clk = 1'b0; rst_n = 1'b0; valid_in = 1'b1; data_in = 8'hAA;
    #300;
    $finish;
  end
endmodule
"""
        with tempfile.TemporaryDirectory() as td:
            td_p = Path(td)
            tb_file = td_p / "stuck_rst.v"
            tb_file.write_text(stuck_rst_tb, encoding="utf-8", newline="\n")
            res = run_l2_simulation(gold, gold, prof, td_p / "sim", tb_path=tb_file)
            self.assertEqual(res.status, VerificationStatus.INCONCLUSIVE.value, msg=res.detail)

    def test_t5_spurious_valid_pulse_caught(self) -> None:
        gold = REPO_ROOT / "benchmarks/public/case5/rtl.v"
        prof, _ = analyze_rtl(gold)
        mut = gold.read_text(encoding="utf-8-sig").replace(
            "else begin\n           valid_out <= 0;",
            "else begin\n           valid_out <= 1;",
        )
        with tempfile.TemporaryDirectory() as td:
            td_p = Path(td)
            cand = td_p / "bad_valid.v"
            cand.write_text(mut, encoding="utf-8", newline="\n")
            res = verify_candidate(gold, cand, prof, td_p / "ver", tb_path=None)
            self.assertEqual(res.status, VerificationStatus.FAIL.value)
            self.assertIsNotNone(res.counterexample)
            self.assertLessEqual(len(res.counterexample.to_compact_text().splitlines()), 15)

    def test_t6_non_default_param_pass_and_tamper_fail(self) -> None:
        gold = REPO_ROOT / "benchmarks/public/case2/rtl.v"
        opt_c2 = REPO_ROOT / "output/manual_opt_case2/case2.v"
        prof, _ = analyze_rtl(gold)
        with tempfile.TemporaryDirectory() as td:
            td_p = Path(td)
            alt_sets = discover_valid_alt_params(gold, prof, td_p / "probe")
            self.assertTrue(len(alt_sets) >= 1, "Should discover valid alt DAT_WIDTH for case2")
            # Optimized parameterized case2 must PASS non-default param formal proof
            if opt_c2.is_file():
                r_alt = run_l1_formal(gold, opt_c2, prof, td_p / "alt_ok", params=alt_sets[0])
                self.assertTrue(any(v.status == VerificationStatus.PROVEN.value for v in r_alt.values()))

            # Tampered default DAT_WIDTH=16 must FAIL at L0
            bad_def = gold.read_text(encoding="utf-8-sig").replace("DAT_WIDTH = 24", "DAT_WIDTH = 16")
            cand = td_p / "bad_def.v"
            cand.write_text(bad_def, encoding="utf-8", newline="\n")
            res = verify_candidate(gold, cand, prof, td_p / "bad_def_ver")
            self.assertEqual(res.status, VerificationStatus.FAIL.value)
            self.assertEqual(res.failure_class, FailureClass.INTERFACE_ERROR.value)

    def test_t7_t8_four_state_and_unreset_register_tampering_caught(self) -> None:
        # T7a: case2 1'bx -> 1'b0
        g2 = REPO_ROOT / "benchmarks/public/case2/rtl.v"
        p2, _ = analyze_rtl(g2)
        m2 = g2.read_text(encoding="utf-8-sig").replace("1'bx", "1'b0")
        # T7b & T8: case6 dataOut=4'h0 and FULL=0 in reset
        g6 = REPO_ROOT / "benchmarks/public/case6/rtl.v"
        p6, _ = analyze_rtl(g6)
        m6_x = g6.read_text(encoding="utf-8-sig").replace("4'hx", "4'h0")
        m6_full = g6.read_text(encoding="utf-8-sig").replace(
            "EMPTY = SP[2];\n                dataOut = 4'h0;",
            "EMPTY = SP[2];\n                FULL = 1'b0;\n                dataOut = 4'h0;",
        )
        with tempfile.TemporaryDirectory() as td:
            td_p = Path(td)
            for tag, gold, prof, txt in [
                ("c2_x", g2, p2, m2),
                ("c6_x", g6, p6, m6_x),
                ("c6_full", g6, p6, m6_full),
            ]:
                cf = td_p / f"{tag}.v"
                cf.write_text(txt, encoding="utf-8", newline="\n")
                res = verify_candidate(gold, cf, prof, td_p / f"ver_{tag}", tb_path=None)
                self.assertEqual(res.status, VerificationStatus.FAIL.value, msg=f"{tag}: {res}")

    def test_global_earliest_mismatch_t_min_ordering(self) -> None:
        # port_a mismatches at t=500, port_b mismatches EARLIER at t=120!
        gold_ev = {
            "in_x": [(0, "0"), (100, "1"), (480, "0")],
            "port_a": [(0, "0"), (500, "1")],
            "port_b": [(0, "0"), (120, "1")],
        }
        cand_ev = {
            "in_x": [(0, "0"), (100, "1"), (480, "0")],
            "port_a": [(0, "0"), (500, "0")],
            "port_b": [(0, "0"), (120, "0")],
        }
        res = compare_vcd_four_state_global(
            gold_ev, 600, cand_ev, 600, out_ports=["port_a", "port_b"], in_ports=["in_x"], clk_period=10
        )
        self.assertFalse(res["match"])
        self.assertEqual(res["first_diff_time"], 120)
        self.assertEqual(res["diff_ports"], ["port_b"])
        self.assertTrue(any("t=120:" in ln and "FIRST_DIFF" in ln for ln in res["window_lines"]))


if __name__ == "__main__":
    unittest.main()
