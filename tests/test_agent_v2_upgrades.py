"""0-Token unit tests covering Agent v2.1 upgrades (T1-T5)."""

from __future__ import annotations

import json
import os
import re
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock as py_mock

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from src.optimizer.llm_client import LLMResponse, MockLLMClient
from src.optimizer.patcher import extract_plan_block, extract_verilog_block
from src.optimizer.playbook import PLAYBOOK_CARDS, select_playbook_cards
from src.optimizer.prompts import SYSTEM_PROMPT, build_generation_messages
from src.optimizer.strategy import select_parent_and_strategy, select_round1_beam_strategies
from src.synthesis.bottleneck import diagnose_bottleneck
from src.synthesis.evaluator import compute_score_j, run_synthesis
from src.synthesis.param_sweep import (
    detect_opt_localparams,
    generate_sweep_values,
    run_localparam_sweep,
    substitute_opt_localparam,
)
from src.utils.config import AppConfig, load_config
from src.utils.rtl_analyzer import analyze_rtl
from src.utils.schemas import EliteCandidate, VerificationStatus
from src.workflow.elite_pool import ElitePool
from src.workflow.graph import run_optimization_case


class TestAgentV21Upgrades(unittest.TestCase):
    # --- Hard Redline: Zero Benchmark Hardcoding in src/ ---
    def test_zero_hardcoding_in_src(self) -> None:
        forbidden = re.compile(
            r"\b(?:case[1-8]|sim_h[1-4]|barrel_shifter|fp_rounding|fixed_point_subtractor|"
            r"div_16bit|verified_accu|LIFObuffer|verified_adder_64bit|verified_radix2_div)\b"
        )
        src_root = REPO_ROOT / "src"
        for pyf in src_root.rglob("*.py"):
            txt = pyf.read_text(encoding="utf-8")
            m = forbidden.search(txt)
            self.assertIsNone(m, f"Forbidden benchmark hardcoding {m.group(0) if m else ''!r} found in {pyf}")

    # --- T1: Layered Model/Reasoning Budget & Controlled PLAN: Header ---
    def test_t1_config_layering_and_plan_extraction(self) -> None:
        with py_mock.patch.dict(
            os.environ,
            {
                "DEEPSEEK_MODEL": "deepseek-fast",
                "DEEPSEEK_EXPLORE_MODEL": "deepseek-strong",
                "DEEPSEEK_EXPLORE_REASONING_EFFORT": "medium",
            },
            clear=False,
        ):
            cfg = load_config()
            self.assertEqual(cfg.deepseek_model, "deepseek-fast")
            self.assertEqual(cfg.deepseek_explore_model, "deepseek-strong")
            self.assertEqual(cfg.deepseek_explore_reasoning_effort, "medium")
            self.assertEqual(cfg.deepseek_patch_reasoning_effort, "none")
            self.assertLessEqual(cfg.deepseek_patch_max_tokens, 2048)

        # Fallback to deepseek_model when DEEPSEEK_EXPLORE_MODEL is unset
        with py_mock.patch.dict(
            os.environ,
            {"DEEPSEEK_MODEL": "deepseek-flash", "DEEPSEEK_EXPLORE_MODEL": ""},
            clear=False,
        ):
            cfg2 = load_config()
            self.assertEqual(cfg2.deepseek_explore_model, "deepseek-flash")

        # Prompt format contains PLAN: schema and architectural freedom tone
        self.assertIn("STRONGLY ENCOURAGED", SYSTEM_PROMPT)
        msgs = build_generation_messages(
            parent_rtl="module foo(input a, output y); assign y = a; endmodule",
            guardrails={"preserve_interface": "top=foo"},
            baseline_metrics={"area_um2": 100.0, "delay_ps": 500.0, "depth_ltp": 8},
            parent_metrics={"area_um2": 100.0, "delay_ps": 500.0, "depth_ltp": 8},
            parent_bottleneck={"rtlil_patterns": ["late_control_into_wide_inc_chain"], "seq_ratio": 0.0},
            strategy_name="control_data_decouple",
            sliding_history=[
                {
                    "round": 1,
                    "strategy": "resource_sharing_cse",
                    "status": "PROVEN(POOL)",
                    "area": 85.0,
                    "delay": 620.0,
                    "d_area_pct": -15.0,
                    "d_delay_pct": 24.0,
                    "drag_dim": "delay",
                    "crit_summary": "a->y(12g,ltp=10)",
                    "score_j": 0.797,
                }
            ],
            round_idx=2,
        )
        user_msg = msgs[1]["content"]
        self.assertIn("PLAN:", user_msg)
        self.assertIn("Invariant:", user_msg)
        self.assertIn("FF_Change:", user_msg)
        self.assertIn("CritPath_Cut:", user_msg)
        self.assertIn("Est_Delta_Area_Delay_J:", user_msg)
        self.assertIn("drag=delay", user_msg)
        self.assertIn("crit=a->y(12g,ltp=10)", user_msg)

        # PLAN: + ```verilog ... ``` extraction succeeds cleanly without PARSE_ERROR
        sample_resp = (
            "PLAN:\n"
            "- Invariant: exact combinational equivalence for all 4-state inputs\n"
            "- FF_Change: none\n"
            "- CritPath_Cut: flatten mux tree\n"
            "- Est_Delta_Area_Delay_J: Area -5%, Delay -10%, J -0.055\n"
            "```verilog\n"
            "module foo(input a, output y);\n"
            "  assign y = a;\n"
            "endmodule\n"
            "```\n"
        )
        plan = extract_plan_block(sample_resp)
        code = extract_verilog_block(sample_resp)
        self.assertIn("Invariant:", plan)
        self.assertIsNotNone(code)
        self.assertIn("module foo", code)
        self.assertNotIn("PLAN:", code)

    def test_t1_explore_vs_patch_call_routing(self) -> None:
        gold = REPO_ROOT / "benchmarks/public/case1/rtl.v"
        gold_src = gold.read_text(encoding="utf-8-sig")
        bad_c1 = gold_src.replace(
            "mux2X1  ins_07 (.in0(y[7]),.in1(1'b0),.sel(ctrl[0]),.out(out[7]));",
            "mux2X1  ins_07 (.in0(y[7]),.in1(1'b1),.sel(ctrl[0]),.out(out[7]));",
        )
        patch_resp = (
            "Fix wrong constant on ins_07.\n"
            "<<<<<<< SEARCH\n"
            "  mux2X1  ins_07 (.in0(y[7]),.in1(1'b1),.sel(ctrl[0]),.out(out[7]));\n"
            "=======\n"
            "  mux2X1  ins_07 (.in0(y[7]),.in1(1'b0),.sel(ctrl[0]),.out(out[7]));\n"
            ">>>>>>> REPLACE\n"
        )
        cfg = AppConfig(
            deepseek_model="fast-model",
            deepseek_explore_model="explore-model",
            deepseek_explore_reasoning_effort="low",
            deepseek_patch_reasoning_effort="none",
            deepseek_patch_max_tokens=1536,
            init_beam_k=1,
            enable_param_sweep=False,
        )
        mock = MockLLMClient(
            responses=[
                f"PLAN:\n- Invariant: shift\n- FF_Change: none\n- CritPath_Cut: test\n- Est_Delta_Area_Delay_J: -1%\n```verilog\n{bad_c1}\n```",
                patch_resp,
            ]
        )
        with tempfile.TemporaryDirectory() as td:
            run_optimization_case(
                gold_path=gold,
                work_dir=Path(td) / "t1_route",
                case_id="case1",
                is_public_case=True,
                max_rounds=1,
                init_beam_k=1,
                llm_client=mock,
                config=cfg,
            )
            self.assertGreaterEqual(len(mock.call_meta), 2)
            # Call 0: CandidateGenerator uses explore model & effort
            self.assertEqual(mock.call_meta[0]["model"], "explore-model")
            self.assertEqual(mock.call_meta[0]["reasoning_effort"], "low")
            # Call 1: PatchRepair forces base model, reasoning_effort="none", max_tokens <= 2048
            self.assertEqual(mock.call_meta[1]["model"], "fast-model")
            self.assertEqual(mock.call_meta[1]["reasoning_effort"], "none")
            self.assertLessEqual(mock.call_meta[1]["max_tokens"], 2048)

    # --- T2 & T4: BottleneckReport New Fields, Probes, Token Cap & Playbook Matching ---
    def test_t2_t4_bottleneck_probes_and_playbook_dynamic_injection(self) -> None:
        targets = [
            ("benchmarks/public/case3/rtl.v", "wide_addsub_zero_detect", "Unified Add/Sub"),
            ("benchmarks/public/case4/rtl.v", "cmp_sub_restore_chain", "Fused Cmp-Sub"),
            ("benchmarks/public/case6/rtl.v", "small_storage_array", "Shift-Register Small Buffer"),
            ("benchmarks/public/case7/rtl.v", "wide_pipe_input_regs", "Wide-Pipeline FF"),
        ]
        with tempfile.TemporaryDirectory() as td:
            td_p = Path(td)
            for idx, (rel_rtl, expected_pat, expected_card_substr) in enumerate(targets):
                rtl = REPO_ROOT / rel_rtl
                prof, _ = analyze_rtl(rtl)
                syn, arts = run_synthesis(rtl, prof.top, td_p / f"s{idx}", label="gold", export_diag_json=True)
                self.assertEqual(syn.status, "PASS", rel_rtl)
                bn = diagnose_bottleneck(prof, syn, arts)
                bn_dict = bn.to_dict()
                bn_json = json.dumps(bn_dict, ensure_ascii=False, separators=(",", ":"))

                # Strict token cap: <= 450 tokens
                self.assertLessEqual(len(bn_json) // 3, 450, f"{rel_rtl} bottleneck too long: {len(bn_json)} chars")
                # J marginal sensitivity present
                self.assertIn("Area -10%=>dJ-0.050", bn.j_sensitivity)
                # Async-reset sequential cases with DFFR report reset_ff_overhead
                if prof.is_sequential and any(r.is_async for r in prof.resets):
                    self.assertIn("DFFR", bn.reset_ff_overhead, rel_rtl)
                # Probe triggered
                self.assertTrue(
                    any(expected_pat in p for p in bn.rtlil_patterns),
                    f"{rel_rtl}: expected '{expected_pat}' in {bn.rtlil_patterns}",
                )
                # Playbook injects <= 2 cards and includes matching card
                cards = select_playbook_cards(bn_dict, max_cards=2)
                self.assertGreaterEqual(len(cards), 1)
                self.assertLessEqual(len(cards), 2)
                self.assertTrue(
                    any(expected_card_substr in c for c in cards),
                    f"{rel_rtl}: expected '{expected_card_substr}' in {cards}",
                )

        # Verify all Playbook cards stay compact (<= 65 tokens / ~280 chars)
        for cid, card in PLAYBOOK_CARDS.items():
            self.assertLessEqual(len(card.body) // 4, 70, f"Playbook card {cid} too verbose")

    # --- T3: Pareto-Repair Routing, Round-1 Orthogonal Beam, and Anti-Duplicate Rewrite ---
    def test_t3_pareto_repair_routing_and_beam_strategies(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            pool = ElitePool(Path(td) / "pool.json", base_area=500.0, base_delay=1000.0)
            pool.init_gold("hg", "/tmp/g.v", 500.0, 1000.0, 20, {})

            # Area-saving candidate with Delay regression -> J = 0.5*0.80 + 0.3*1.40 = 0.82 >= 0.80
            c_area = EliteCandidate(
                cand_id="cand_low_area",
                cand_hash="ha",
                rtl_path="/tmp/a.v",
                parent_id="gold",
                strategy="resource_sharing_cse",
                round_idx=1,
                verify_status=VerificationStatus.PROVEN.value,
                proof_scope="comb",
                trust_tier=1,
                area_um2=400.0,
                delay_ps=1400.0,
                depth_ltp=28,
                score_j=0.82,
            )
            pool.add_candidate(c_area)
            targets = pool.get_pareto_repair_targets()
            self.assertEqual(targets["repair_delay_anchor"], "cand_low_area")
            self.assertIsNone(targets["repair_area_anchor"])

            parent_id, strat = select_parent_and_strategy(
                round_idx=2,
                no_improve_streak=1,
                pool_anchors=pool.get_anchors(),
                parent_bottlenecks={"gold": {}, "cand_low_area": {}},
                strategy_history=["resource_sharing_cse"],
                is_sequential=False,
                pareto_repair_targets=targets,
                repaired_anchors=set(),
            )
            self.assertEqual(parent_id, "cand_low_area")
            self.assertEqual(strat, "pareto_repair_delay")

            # Add Delay-saving candidate with Area regression -> J = 0.5*1.12 + 0.3*0.80 = 0.80
            c_delay = EliteCandidate(
                cand_id="cand_low_delay",
                cand_hash="hd",
                rtl_path="/tmp/d.v",
                parent_id="gold",
                strategy="carry_chain_prefix_tree",
                round_idx=1,
                verify_status=VerificationStatus.PROVEN.value,
                proof_scope="comb",
                trust_tier=1,
                area_um2=560.0,
                delay_ps=800.0,
                depth_ltp=14,
                score_j=0.80,
            )
            pool.add_candidate(c_delay)
            targets2 = pool.get_pareto_repair_targets()
            self.assertEqual(targets2["repair_area_anchor"], "cand_low_delay")
            # Once cand_low_area is already repaired, next call picks cand_low_delay with pareto_repair_area
            p2, s2 = select_parent_and_strategy(
                round_idx=3,
                no_improve_streak=1,
                pool_anchors=pool.get_anchors(),
                parent_bottlenecks={"gold": {}, "cand_low_area": {}, "cand_low_delay": {}},
                strategy_history=["resource_sharing_cse", "pareto_repair_delay"],
                is_sequential=False,
                pareto_repair_targets=targets2,
                repaired_anchors={("cand_low_area", "pareto_repair_delay")},
            )
            self.assertEqual(p2, "cand_low_delay")
            self.assertEqual(s2, "pareto_repair_area")

        # Orthogonal Round-1 beam strategies pick 2 distinct strategies (area vs timing)
        beam = select_round1_beam_strategies(
            {"recommended_strategies": ["state_reg_pruning", "fsm_encoding_opt", "carry_select_precompute"]},
            is_sequential=True,
            beam_k=2,
        )
        self.assertEqual(len(beam), 2)
        self.assertEqual(beam[0], "state_reg_pruning")
        self.assertEqual(beam[1], "carry_select_precompute")

    def test_t3_anti_duplicate_free_rewrite_preserves_streak(self) -> None:
        gold = REPO_ROOT / "benchmarks/public/case1/rtl.v"
        gold_src = gold.read_text(encoding="utf-8-sig")
        opt_c1 = (
            "module barrel_shifter(input [7:0] in, input [2:0] ctrl, output [7:0] out);\n"
            "  wire [7:0] s2 = ctrl[1] ? {2'b00, in[7:2]} : in;\n"
            "  wire [7:0] s1 = ctrl[0] ? {1'b0, s2[7:1]} : s2;\n"
            "  assign out = ctrl[2] ? {4'b0000, s1[7:4]} : s1;\n"
            "endmodule\n"
        )
        # First response duplicates Gold RTL hash -> triggers 1 free anti-dup rewrite with directive -> succeeds!
        mock = MockLLMClient(
            responses=[
                f"```verilog\n{gold_src}\n```",
                f"PLAN:\n- Invariant: exact\n- FF_Change: none\n- CritPath_Cut: stage reorder\n- Est_Delta_Area_Delay_J: -2%\n```verilog\n{opt_c1}\n```",
            ]
        )
        with tempfile.TemporaryDirectory() as td:
            res = run_optimization_case(
                gold_path=gold,
                work_dir=Path(td) / "antidup_run",
                case_id="case1",
                is_public_case=True,
                max_rounds=1,
                init_beam_k=1,
                llm_client=mock,
            )
            self.assertEqual(len(mock.calls), 2, "Expected 1 free anti-dup rewrite call")
            self.assertIn("CRITICAL ANTI-DUPLICATE DIRECTIVE", mock.calls[1][1]["content"])
            self.assertEqual(res["no_improve_streak"], 0)
            self.assertFalse(res["final_verdict"]["delivered_is_gold"])
            self.assertLess(res["final_verdict"]["score_j"], 0.80)

    # --- T5: 0-Token OPT_BLK / OPT_SPLIT localparam Auto-Sweep ---
    def test_t5_localparam_sweep_0_token(self) -> None:
        gold = REPO_ROOT / "benchmarks/public/case2/rtl.v"
        prof, _ = analyze_rtl(gold)
        # Parameterized carry-select incrementer exposing OPT_BLK (default 4, sweep tries 6, 8, 12)
        cand_rtl = """module fp_rounding #(parameter DAT_WIDTH = 24) (
    input  [DAT_WIDTH-1:0] abs_value_i,
    input  [2:0]           rounding_mode_i,
    input                  sign_i,
    input                  round_bit_i,
    input                  sticky_bit_i,
    output [DAT_WIDTH-1:0] abs_rounded_o
);
    localparam integer OPT_BLK = 4;

    wire g_bit = abs_value_i[0];
    wire r_bit = round_bit_i;
    wire s_bit = sticky_bit_i;
    wire any_rs = r_bit | s_bit;

    reg round_up;
    reg mode_invalid;
    always @(*) begin
        mode_invalid = 1'b0;
        case (rounding_mode_i)
            3'b000: round_up = r_bit & (s_bit | g_bit);
            3'b001: round_up = 1'b0;
            3'b010: round_up = (~sign_i) & any_rs;
            3'b011: round_up = sign_i & any_rs;
            3'b100: round_up = r_bit;
            default: begin
                round_up = 1'b0;
                mode_invalid = 1'b1;
            end
        endcase
    end

    localparam integer NBLK = (DAT_WIDTH + OPT_BLK - 1) / OPT_BLK;
    wire [DAT_WIDTH-1:0] inc_result;
    wire [NBLK:0] blk_cin;
    assign blk_cin[0] = round_up;

    genvar gi;
    generate
        for (gi = 0; gi < NBLK; gi = gi + 1) begin : g_blk
            localparam integer LO = gi * OPT_BLK;
            localparam integer HI = ((gi + 1) * OPT_BLK > DAT_WIDTH) ? (DAT_WIDTH - 1) : ((gi + 1) * OPT_BLK - 1);
            localparam integer W  = HI - LO + 1;
            wire [W-1:0] seg = abs_value_i[HI:LO];
            wire [W-1:0] seg_p1 = seg + {{(W-1){1'b0}}, 1'b1};
            wire seg_prop = &seg;
            assign inc_result[HI:LO] = blk_cin[gi] ? seg_p1 : seg;
            assign blk_cin[gi+1] = blk_cin[gi] & seg_prop;
        end
    endgenerate

    assign abs_rounded_o = mode_invalid ? {DAT_WIDTH{1'bx}} : inc_result;
endmodule
"""
        knobs = detect_opt_localparams(cand_rtl)
        self.assertEqual(knobs, [("OPT_BLK", 4)])
        vals = generate_sweep_values("OPT_BLK", 4, 24, max_trials=3)
        self.assertEqual(vals, [6, 8, 12])
        subbed = substitute_opt_localparam(cand_rtl, "OPT_BLK", 12)
        self.assertIn("localparam integer OPT_BLK = 12;", subbed)

        with tempfile.TemporaryDirectory() as td:
            td_p = Path(td)
            base_m, _ = run_synthesis(gold, prof.top, td_p / "base", label="gold", export_diag_json=False)
            cand_p = td_p / "cand.v"
            cand_p.write_text(cand_rtl, encoding="utf-8", newline="\n")
            orig_m, _ = run_synthesis(cand_p, prof.top, td_p / "orig", label="orig", export_diag_json=False)
            orig_j = compute_score_j(orig_m.area_um2, orig_m.delay_ps, base_m.area_um2, base_m.delay_ps)

            sw = run_localparam_sweep(
                gold_path=gold,
                cand_path=cand_p,
                profile=prof,
                base_area=base_m.area_um2,
                base_delay=base_m.delay_ps,
                orig_metrics=orig_m,
                orig_score_j=orig_j,
                work_dir=td_p / "sweep",
                max_trials=3,
            )
            self.assertIn("OPT_BLK", sw["note"])
            if sw["improved"]:
                self.assertLess(sw["score_j"], orig_j)


if __name__ == "__main__":
    unittest.main()
