"""M0-Fix regression tests for scripts/unified_eval.py (9 negative classes, lattice, exit codes, U1-U8)."""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))
if str(REPO_ROOT / "scripts") not in sys.path:
    sys.path.insert(0, str(REPO_ROOT / "scripts"))

import unified_eval as ue


class TestM0UnifiedEval(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.manifest = {
            m["id"]: m
            for m in json.loads((REPO_ROOT / "benchmarks/unified/manifest.json").read_text(encoding="utf-8"))
        }

    def test_conflict_aggregation_lattice_never_masks_fail(self) -> None:
        self.assertEqual(ue.aggregate_statuses(["PASS", "FAIL", "TIMEOUT"]), "FAIL")
        self.assertEqual(ue.aggregate_statuses(["FAIL", "ERROR"]), "FAIL")
        self.assertEqual(ue.aggregate_statuses(["ERROR", "FAIL"]), "FAIL")
        self.assertEqual(ue.aggregate_statuses(["PASS", "DISQUALIFIED", "FAIL"]), "DISQUALIFIED")
        self.assertEqual(ue.aggregate_statuses(["PASS", "ERROR", "TIMEOUT"]), "ERROR")
        self.assertEqual(ue.aggregate_statuses(["PASS", "INCONCLUSIVE", "TIMEOUT"]), "INCONCLUSIVE")
        self.assertEqual(ue.aggregate_statuses(["PASS", "TIMEOUT"]), "TIMEOUT")
        self.assertEqual(ue.aggregate_statuses(["PASS", "PASS"]), "PASS")

    def test_param_default_and_signed_audit(self) -> None:
        gold = (REPO_ROOT / "benchmarks/public/case2/rtl.v").read_text(encoding="utf-8-sig")
        bad_default = gold.replace("parameter DAT_WIDTH = 24", "parameter DAT_WIDTH = 8")
        res = ue.audit_candidate_static(gold, bad_default, "fp_rounding", {"parameterized": True})
        self.assertTrue(res["disqualified"])
        self.assertTrue(any(f.startswith("PARAM_DEFAULT_MISMATCH") for f in res["flags"]))

        # Signedness tampering
        g_signed = "module m(input wire signed [7:0] a, output wire [7:0] y); assign y = a; endmodule\n"
        c_unsigned = "module m(input wire [7:0] a, output wire [7:0] y); assign y = a; endmodule\n"
        res_s = ue.audit_candidate_static(g_signed, c_unsigned, "m")
        self.assertTrue(res_s["disqualified"])
        self.assertIn("SIGNED_SIGNATURE_MISMATCH", res_s["flags"])

    def test_disqualified_netlist_writeback_blocks_scoring_and_returns_rc4(self) -> None:
        gold = (REPO_ROOT / "benchmarks/public/case1/rtl.v").read_text(encoding="utf-8-sig")
        netlist_cand = (
            "module barrel_shifter(input [7:0] in, input [2:0] ctrl, output [7:0] out);\n"
            "  wire _000_;\n"
            "  $_AND_ g0(.A(in[0]), .B(ctrl[0]), .Y(_000_));\n"
            "  assign out = {7'd0, _000_};\n"
            "endmodule\n"
        )
        with tempfile.TemporaryDirectory() as td:
            td_p = Path(td)
            cdir = td_p / "cands"
            cdir.mkdir()
            (cdir / "case1.v").write_text(netlist_cand, encoding="utf-8", newline="\n")
            out_dir = td_p / "out"
            proc = subprocess.run(
                [
                    sys.executable,
                    str(REPO_ROOT / "scripts/unified_eval.py"),
                    "--candidates-dir",
                    str(cdir),
                    "--cases",
                    "case1",
                    "--formal",
                    "--strict-exit",
                    "--out",
                    str(out_dir),
                ],
                capture_output=True,
                text=True,
                timeout=60,
            )
            self.assertEqual(proc.returncode, 4, msg=proc.stdout + proc.stderr)
            summary = json.loads((out_dir / "summary.json").read_text(encoding="utf-8"))
            self.assertEqual(summary["overall_verdict"], "DISQUALIFIED")
            self.assertIsNone(summary["cases"][0]["candidate_metrics"])

    def test_nine_negative_fault_injections_all_caught(self) -> None:
        mutants = [
            ("case1", "flip_in0", lambda s: s.replace("in[0]", "~in[0]", 1)),
            ("case2", "x_to_0_default", lambda s: s.replace("1'bx", "1'b0")),
            (
                "case3",
                "flip_add_sub",
                lambda s: s.replace("res[N-2:0] = a[N-2:0] + b[N-2:0];", "res[N-2:0] = a[N-2:0] - b[N-2:0];"),
            ),
            ("case4", "div_by_zero_change", lambda s: s.replace(": (16'd0));", ": (16'hffff));")),
            (
                "case5",
                "spurious_valid_out",
                lambda s: s.replace("else begin\n           valid_out <= 0;", "else begin\n           valid_out <= 1;"),
            ),
            (
                "case6",
                "reset_clear_FULL",
                lambda s: s.replace(
                    "EMPTY = SP[2];\n                dataOut = 4'h0;",
                    "EMPTY = SP[2];\n                FULL = 1'b0;\n                dataOut = 4'h0;",
                ),
            ),
            ("case6", "dataOut_4h0", lambda s: s.replace("4'hx", "4'h0")),
            ("case7", "spurious_o_en", lambda s: s.replace("o_en <= stage3;", "o_en <= 1'b1;")),
            (
                "case8",
                "div_by_zero_override",
                lambda s: s.replace(
                    "assign result = {remainer,quotient};",
                    "assign result = (divisor == 8'd0) ? 16'd0 : {remainer,quotient};",
                ),
            ),
        ]
        with tempfile.TemporaryDirectory() as td:
            td_p = Path(td)
            for idx, (cid, name, mut_fn) in enumerate(mutants):
                item = self.manifest[cid]
                gold = (REPO_ROOT / item["gold_rtl"]).resolve()
                gold_text = gold.read_text(encoding="utf-8-sig")
                mut_text = mut_fn(gold_text)
                self.assertNotEqual(mut_text, gold_text, f"{cid}/{name} mutant was no-op")
                cdir = td_p / f"mut_{idx}_{cid}_{name}"
                cdir.mkdir()
                cand = cdir / f"{cid}.v"
                cand.write_text(mut_text, encoding="utf-8", newline="\n")
                frm = ue.run_formal_checks(
                    gold, cand, item["top"], item["formal"], cdir / "formal", timeout=60, run_eqy=False
                )
                self.assertEqual(
                    frm["status"],
                    "FAIL",
                    msg=f"Mutant {cid}/{name} was NOT caught by formal: {frm}",
                )

    def test_strict_exit_returns_rc2_on_inequivalent_candidate(self) -> None:
        gold = (REPO_ROOT / "benchmarks/public/case1/rtl.v").read_text(encoding="utf-8-sig")
        bad = gold.replace("in[0]", "~in[0]", 1)
        with tempfile.TemporaryDirectory() as td:
            td_p = Path(td)
            cdir = td_p / "cands"
            cdir.mkdir()
            (cdir / "case1.v").write_text(bad, encoding="utf-8", newline="\n")
            out_dir = td_p / "out"
            proc = subprocess.run(
                [
                    sys.executable,
                    str(REPO_ROOT / "scripts/unified_eval.py"),
                    "--candidates-dir",
                    str(cdir),
                    "--cases",
                    "case1",
                    "--tb-mode",
                    "both",
                    "--formal",
                    "--eqy",
                    "--strict-exit",
                    "--out",
                    str(out_dir),
                ],
                capture_output=True,
                text=True,
                timeout=60,
            )
            self.assertEqual(proc.returncode, 2, msg=proc.stdout + proc.stderr)
            summary = json.loads((out_dir / "summary.json").read_text(encoding="utf-8"))
            self.assertEqual(summary["overall_verdict"], "FAIL")

    def test_single_case_auto_tb_mode_u8(self) -> None:
        gold = REPO_ROOT / "benchmarks/public/case5/rtl.v"
        with tempfile.TemporaryDirectory() as td:
            out_dir = Path(td) / "out"
            proc = subprocess.run(
                [
                    sys.executable,
                    str(REPO_ROOT / "scripts/unified_eval.py"),
                    "--gold",
                    str(gold),
                    "--rtl",
                    str(gold),
                    "--auto-tb",
                    "--strict-exit",
                    "--out",
                    str(out_dir),
                ],
                capture_output=True,
                text=True,
                timeout=90,
            )
            self.assertEqual(proc.returncode, 0, msg=proc.stdout + proc.stderr)
            summary = json.loads((out_dir / "summary.json").read_text(encoding="utf-8"))
            self.assertEqual(summary["overall_verdict"], "PASS")


if __name__ == "__main__":
    unittest.main()
