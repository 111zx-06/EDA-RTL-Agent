"""M1 unit tests: generic RTLAnalyzer, unified Yosys+ABC evaluator, BottleneckReport, and cache."""

from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from src.synthesis.bottleneck import diagnose_bottleneck
from src.synthesis.evaluator import run_synthesis
from src.utils.cache import ResultCache
from src.utils.rtl_analyzer import analyze_rtl


class TestM1AnalysisAndSynthesis(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.manifest = json.loads(
            (REPO_ROOT / "benchmarks/unified/manifest.json").read_text(encoding="utf-8")
        )
        cls.baseline = {
            c["id"]: c["baseline_metrics"]
            for c in json.loads(
                (REPO_ROOT / "output/unified_baseline_dual/summary.json").read_text(encoding="utf-8")
            )["cases"]
        }

    def test_public_8_rtl_profile_accuracy(self) -> None:
        expected = {
            "case1": ("barrel_shifter", False, [], [], False, []),
            "case2": ("fp_rounding", False, [], [], True, ["DAT_WIDTH"]),
            "case3": ("fixed_point_subtractor", False, [], [], False, ["Q", "N"]),
            "case4": ("div_16bit", False, [], [], False, []),
            "case5": ("verified_accu", True, [("clk", True)], [("rst_n", False, True, None)], False, []),
            "case6": ("LIFObuffer", True, [("clk", True)], [("Rst", True, False, "EN")], True, []),
            "case7": (
                "verified_adder_64bit",
                True,
                [("clk", True)],
                [("rst_n", False, True, None)],
                False,
                ["DATA_WIDTH", "STG_WIDTH"],
            ),
            "case8": ("verified_radix2_div", True, [("clk", True)], [("rst", True, False, None)], False, []),
        }
        for item in self.manifest:
            cid = item["id"]
            prof, gr = analyze_rtl(REPO_ROOT / item["gold_rtl"])
            exp_top, exp_seq, exp_clks, exp_rsts, exp_4st, exp_params = expected[cid]
            self.assertEqual(prof.top, exp_top, cid)
            self.assertEqual(prof.is_sequential, exp_seq, cid)
            self.assertEqual([(c.name, c.posedge) for c in prof.clocks], exp_clks, cid)
            self.assertEqual(
                [(r.name, r.active_high, r.is_async, r.gated_by) for r in prof.resets],
                exp_rsts,
                cid,
            )
            self.assertEqual(prof.has_4state_literals, exp_4st, cid)
            self.assertEqual([p.name for p in prof.params], exp_params, cid)
            self.assertIn(exp_top, gr.preserve_interface)
            if cid == "case6":
                self.assertIn("FULL", prof.unreset_registers)
            if cid == "case8":
                self.assertIn("NEG_DIVISOR", prof.unreset_registers)

    def test_synthesis_matches_unified_baseline_and_bottleneck_case2(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            td_p = Path(td)
            cache = ResultCache(td_p / "cache", enabled=True)
            for cid in ("case1", "case2", "case5", "case8"):
                item = next(m for m in self.manifest if m["id"] == cid)
                rtl = REPO_ROOT / item["gold_rtl"]
                prof, _ = analyze_rtl(rtl)
                syn, arts = run_synthesis(
                    rtl, prof.top, td_p / cid, label="gold", cache=cache, export_diag_json=True
                )
                b = self.baseline[cid]
                self.assertEqual(syn.status, "PASS")
                self.assertAlmostEqual(syn.area_um2, b["area_um2"], places=3)
                self.assertAlmostEqual(syn.delay_ps, b["delay_ps"], places=2)
                self.assertEqual(syn.depth_ltp, b["depth_ltp"])

                bn = diagnose_bottleneck(prof, syn, arts)
                bn_json = json.dumps(bn.to_dict(), ensure_ascii=False)
                self.assertLess(len(bn_json) // 3, 450, f"{cid} bottleneck card too verbose")
                if cid == "case2":
                    self.assertIn("late_control_into_wide_inc_chain", bn.rtlil_patterns)
                    self.assertIn("control_data_decouple", bn.recommended_strategies)

            # Verify cache hit on second synthesis without diag export
            c2_rtl = REPO_ROOT / "benchmarks/public/case2/rtl.v"
            syn_cached, _ = run_synthesis(
                c2_rtl, "fp_rounding", td_p / "cached_c2", cache=cache, export_diag_json=False
            )
            self.assertAlmostEqual(syn_cached.area_um2, self.baseline["case2"]["area_um2"], places=3)


if __name__ == "__main__":
    unittest.main()
