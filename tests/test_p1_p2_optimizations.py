"""Tests for P1 v2 deterministic arithmetic/stack rewriters (scalar_inc, shared_addsub, shift_stack) and P2 diagnostics/prompts."""

from __future__ import annotations

import json
from pathlib import Path

from src.optimizer.llm_client import MockLLMClient
from src.optimizer.playbook import PLAYBOOK_CARDS, select_playbook_cards
from src.optimizer.prompts import build_generation_messages, build_patch_repair_messages
from src.optimizer.structures import STRUCTURAL_PLAN_NAMES, available_plans, emit_structure
from src.synthesis.bottleneck import diagnose_bottleneck
from src.synthesis.evaluator import compute_score_j, run_synthesis
from src.utils.config import AppConfig
from src.utils.rtl_analyzer import analyze_rtl
from src.utils.schemas import EliteCandidate, VerificationStatus
from src.utils.verilog_utils import rtl_sha256
from src.verifier.pipeline import verify_candidate
from src.verifier.sync_reset_guard import run_sync_reset_xz_guard
from src.workflow.elite_pool import ElitePool
from src.workflow.final_verifier import run_final_verification
from src.workflow.graph import run_optimization_case

REPO_ROOT = Path(__file__).resolve().parent.parent
CFG = AppConfig(use_cache=False, agent_variant="D")


def test_scalar_inc_case2_default_and_params(tmp_path: Path) -> None:
    gold = REPO_ROOT / "benchmarks/public/case2/rtl.v"
    prof, _ = analyze_rtl(gold, config=CFG)
    ir = prof.arithmetic
    assert ir.get("kind") == "scalar_inc"
    assert ir["lhs"] == "abs_rounded_o"
    assert ir["vec"] == "abs_value_i"
    assert ir["cin"] == "round_up"
    assert ir["width"] == 24
    assert ir["width_expr"] == "DAT_WIDTH"
    assert ir["needs_xprop"] is True
    assert available_plans(ir, set(), set()) == ["inc_latemux", "inc_split3"]

    g_m, _ = run_synthesis(gold, prof.top, tmp_path / "gold_s", "gold", config=CFG, export_diag_json=False)
    assert g_m.status == "PASS"

    for plan, limit_j in (("inc_latemux", 0.64), ("inc_split3", 0.70)):
        code = emit_structure(gold.read_text(encoding="utf-8"), prof, plan, tmp_path / f"emit_{plan}", CFG)
        assert "wire rtlo_p =" in code and "rtlo_p ^ rtlo_p" in code
        cand = tmp_path / f"{plan}.v"
        cand.write_text(code, encoding="utf-8", newline="\n")
        c_m, _ = run_synthesis(cand, prof.top, tmp_path / f"s_{plan}", plan, config=CFG, export_diag_json=False)
        assert c_m.status == "PASS"
        j = compute_score_j(c_m.area_um2, c_m.delay_ps, g_m.area_um2, g_m.delay_ps)
        assert j < limit_j, f"{plan} expected J < {limit_j} on case2, got {j:.5f}"

        ver_def = verify_candidate(gold, cand, prof, tmp_path / f"v_{plan}_def", config=CFG)
        assert ver_def.status == VerificationStatus.PROVEN.value, (plan, ver_def.subchecks)
        assert ver_def.subchecks.get("l1_comb_xprop", {}).get("status") == VerificationStatus.PROVEN.value

        for w in (12, 30):
            ver_p = verify_candidate(
                gold, cand, prof, tmp_path / f"v_{plan}_{w}", params={"DAT_WIDTH": w}, config=CFG
            )
            assert ver_p.status == VerificationStatus.PROVEN.value, (plan, w, ver_p.subchecks)


def test_scalar_inc_synthetic_and_negatives(tmp_path: Path) -> None:
    pos_rtl = tmp_path / "pos_inc.v"
    pos_rtl.write_text(
        """module syn_inc #(parameter W = 16) (
    input wire [W-1:0] din,
    input wire         cin,
    output wire [W-1:0] dout
);
    assign dout = cin + din;
endmodule
""",
        encoding="utf-8",
        newline="\n",
    )
    prof, _ = analyze_rtl(pos_rtl, config=CFG)
    assert prof.arithmetic.get("kind") == "scalar_inc"
    assert prof.arithmetic["width_expr"] == "W"
    assert prof.arithmetic["needs_xprop"] is False
    code = emit_structure(pos_rtl.read_text(encoding="utf-8"), prof, "inc_latemux", tmp_path / "emit_pos", CFG)
    cand = tmp_path / "pos_inc_opt.v"
    cand.write_text(code, encoding="utf-8", newline="\n")
    ver = verify_candidate(pos_rtl, cand, prof, tmp_path / "ver_pos", config=CFG)
    assert ver.status == VerificationStatus.PROVEN.value

    narrow = tmp_path / "narrow.v"
    narrow.write_text(
        """module n_inc(input wire [5:0] din, input wire cin, output wire [5:0] dout);
    assign dout = din + cin;
endmodule
""",
        encoding="utf-8",
        newline="\n",
    )
    assert analyze_rtl(narrow, config=CFG)[0].arithmetic == {}

    signed_rtl = tmp_path / "signed_inc.v"
    signed_rtl.write_text(
        """module s_inc(input signed [15:0] din, input wire cin, output signed [15:0] dout);
    assign dout = din + cin;
endmodule
""",
        encoding="utf-8",
        newline="\n",
    )
    assert analyze_rtl(signed_rtl, config=CFG)[0].arithmetic == {}

    seq_rtl = tmp_path / "seq_inc.v"
    seq_rtl.write_text(
        """module q_inc(input clk, input [15:0] din, input cin, output reg [15:0] dout);
    always @(posedge clk) dout <= din + cin;
endmodule
""",
        encoding="utf-8",
        newline="\n",
    )
    assert analyze_rtl(seq_rtl, config=CFG)[0].arithmetic.get("kind") != "scalar_inc"


def test_shared_addsub_case3_default_and_params(tmp_path: Path) -> None:
    gold = REPO_ROOT / "benchmarks/public/case3/rtl.v"
    prof, _ = analyze_rtl(gold, config=CFG)
    ir = prof.arithmetic
    assert ir.get("kind") == "shared_addsub"
    assert ir["width"] == 31
    assert ir["width_expr"] == "N - 1"
    assert ir["add_count"] == 4
    assert ir["sub_count"] == 1
    assert ir["cmp_op"] == ">"
    assert ir["zero_lhs"] == "res[N-2:0]"
    assert available_plans(ir, set(), set()) == [
        "shared_addsub_csa2_parz",
        "shared_addsub_csa2",
        "shared_addsub_ripple",
    ]

    g_m, _ = run_synthesis(gold, prof.top, tmp_path / "gold_s", "gold", config=CFG, export_diag_json=False)
    assert g_m.status == "PASS"

    code = emit_structure(
        gold.read_text(encoding="utf-8"), prof, "shared_addsub_csa2_parz", tmp_path / "emit_parz", CFG
    )
    assert "always @(*)" in code
    assert "rtlo_sum_zero" in code and "rtlo_cmp" in code
    cand = tmp_path / "case3_parz.v"
    cand.write_text(code, encoding="utf-8", newline="\n")
    c_m, _ = run_synthesis(cand, prof.top, tmp_path / "s_parz", "parz", config=CFG, export_diag_json=False)
    assert c_m.status == "PASS"
    j = compute_score_j(c_m.area_um2, c_m.delay_ps, g_m.area_um2, g_m.delay_ps)
    assert j < 0.705, f"shared_addsub_csa2_parz expected J < 0.705 on case3, got {j:.5f}"

    ver_def = verify_candidate(gold, cand, prof, tmp_path / "v_parz_def", config=CFG)
    assert ver_def.status == VerificationStatus.PROVEN.value, ver_def.subchecks
    ver_p = verify_candidate(gold, cand, prof, tmp_path / "v_parz_16", params={"N": 16, "Q": 7}, config=CFG)
    assert ver_p.status == VerificationStatus.PROVEN.value, ver_p.subchecks


def test_shared_addsub_synthetic_and_negatives(tmp_path: Path) -> None:
    pos = tmp_path / "syn_as.v"
    pos.write_text(
        """module syn_as(input sel, input [11:0] x, input [11:0] y, output reg [11:0] z);
    always @(x, y, sel) begin
        if (sel) begin
            z = x - y;
        end else begin
            z = y + x;
        end
    end
endmodule
""",
        encoding="utf-8",
        newline="\n",
    )
    prof, _ = analyze_rtl(pos, config=CFG)
    assert prof.arithmetic.get("kind") == "shared_addsub"
    assert prof.arithmetic["cmp_op"] == "" and prof.arithmetic["zero_lhs"] == ""
    assert available_plans(prof.arithmetic, set(), set()) == ["shared_addsub_csa2", "shared_addsub_ripple"]
    code = emit_structure(pos.read_text(encoding="utf-8"), prof, "shared_addsub_csa2", tmp_path / "emit_as", CFG)
    cand = tmp_path / "syn_as_opt.v"
    cand.write_text(code, encoding="utf-8", newline="\n")
    ver = verify_candidate(pos, cand, prof, tmp_path / "ver_as", config=CFG)
    assert ver.status == VerificationStatus.PROVEN.value

    f4 = tmp_path / "as_4st.v"
    f4.write_text(
        """module as_4st(input sel, input [11:0] x, input [11:0] y, output reg [11:0] z);
    always @(*) begin
        if (sel == 1'b1) begin
            z = x - y;
        end else if (sel == 1'b0) begin
            z = x + y;
        end else begin
            z = 12'hx;
        end
    end
endmodule
""",
        encoding="utf-8",
        newline="\n",
    )
    assert analyze_rtl(f4, config=CFG)[0].arithmetic == {}

    unrel = tmp_path / "as_unrel.v"
    unrel.write_text(
        """module as_unrel(input sel, input [11:0] x, input [11:0] y, input [11:0] w, output reg [11:0] z);
    always @(*) begin
        if (sel) begin
            z = x - y;
        end else begin
            z = x + w;
        end
    end
endmodule
""",
        encoding="utf-8",
        newline="\n",
    )
    assert analyze_rtl(unrel, config=CFG)[0].arithmetic == {}


def test_shift_stack_case6_synthetic_and_negatives(tmp_path: Path) -> None:
    gold = REPO_ROOT / "benchmarks/public/case6/rtl.v"
    prof, _ = analyze_rtl(gold, config=CFG)
    ir = prof.arithmetic
    assert ir.get("kind") == "shift_stack"
    assert ir["depth"] == 4 and ir["width"] == 4 and ir["can_therm"] is True
    assert available_plans(ir, set(), set()) == ["shift_stack_therm", "shift_stack_sp"]

    g_m, _ = run_synthesis(gold, prof.top, tmp_path / "g6", "gold", config=CFG, export_diag_json=False)
    code = emit_structure(gold.read_text(encoding="utf-8"), prof, "shift_stack_therm", tmp_path / "emit6", CFG)
    cand = tmp_path / "case6_therm.v"
    cand.write_text(code, encoding="utf-8", newline="\n")
    c_m, _ = run_synthesis(cand, prof.top, tmp_path / "s6", "therm", config=CFG, export_diag_json=False)
    j = compute_score_j(c_m.area_um2, c_m.delay_ps, g_m.area_um2, g_m.delay_ps)
    assert j < 0.69, f"shift_stack_therm expected J < 0.69 on case6, got {j:.5f}"

    ver = verify_candidate(gold, cand, prof, tmp_path / "v6", config=CFG)
    assert ver.status in {VerificationStatus.PROVEN.value, VerificationStatus.BOUNDED_PASS.value}
    gz = run_sync_reset_xz_guard(gold, cand, prof, tmp_path / "gz6", config=CFG)
    assert gz.status == "SIM_PASS", gz.detail

    pool = ElitePool(tmp_path / "pool6.json", base_area=g_m.area_um2, base_delay=g_m.delay_ps)
    pool.init_gold(rtl_sha256(gold.read_text()), str(gold), g_m.area_um2, g_m.delay_ps, g_m.depth_ltp, {})
    pool.add_candidate(EliteCandidate(
        cand_id="shift_stack_therm", cand_hash=rtl_sha256(code), rtl_path=str(cand),
        parent_id="gold", strategy="shift_stack_therm", round_idx=1,
        verify_status=ver.status, proof_scope=ver.proof_scope,
        trust_tier=1 if ver.status == "PROVEN" else 2,
        area_um2=c_m.area_um2, delay_ps=c_m.delay_ps, depth_ltp=c_m.depth_ltp, score_j=j,
    ))
    fv = run_final_verification(
        pool=pool, gold_path=gold, profile=prof, work_dir=tmp_path / "fv6",
        case_id="case6", is_public_manifest_case=True, parameter_checks=[], config=CFG,
    )
    assert fv.overall_status == "PASS"
    assert fv.verify_status == VerificationStatus.PROVEN.value
    assert not fv.delivered_is_gold
    assert fv.score_j < 0.69

    # Synthetic 2-entry generic LIFO with totally different signal names
    syn = tmp_path / "gen_lifo2.v"
    syn.write_text(
        """module gen_lifo2(
    input [7:0] din_w,
    input rw_i,
    input en_i,
    input rst_i,
    input clk_i,
    output reg emp_o,
    output reg ful_o,
    output reg [7:0] dout_w
);
    reg [7:0] my_mem [0:1];
    reg [1:0] ptr;
    integer idx;
    always @(posedge clk_i) begin
        if (en_i == 1'b1) begin
            if (rst_i == 1'b1) begin
                ptr = 2'd2;
                emp_o = ptr[1];
                dout_w = 8'h00;
                for (idx = 0; idx < 2; idx = idx + 1) begin
                    my_mem[idx] = 0;
                end
            end else if (rst_i == 1'b0) begin
                ful_o = ptr ? 0 : 1;
                emp_o = ptr[1];
                dout_w = 8'hxx;
                if (ful_o == 1'b0 && rw_i == 1'b0) begin
                    ptr = ptr - 1'b1;
                    ful_o = ptr ? 0 : 1;
                    emp_o = ptr[1];
                    my_mem[ptr] = din_w;
                end else if (emp_o == 1'b0 && rw_i == 1'b1) begin
                    dout_w = my_mem[ptr];
                    my_mem[ptr] = 0;
                    ptr = ptr + 1;
                    ful_o = ptr ? 0 : 1;
                    emp_o = ptr[1];
                end
            end
        end
    end
endmodule
""",
        encoding="utf-8",
        newline="\n",
    )
    sp, _ = analyze_rtl(syn, config=CFG)
    assert sp.arithmetic.get("kind") == "shift_stack" and sp.arithmetic["depth"] == 2
    assert sp.arithmetic["can_therm"] is True
    scode = emit_structure(syn.read_text(encoding="utf-8"), sp, "shift_stack_therm", tmp_path / "emit_syn6", CFG)
    scand = tmp_path / "gen_lifo2_opt.v"
    scand.write_text(scode, encoding="utf-8", newline="\n")
    sver = verify_candidate(syn, scand, sp, tmp_path / "v_syn6", config=CFG)
    assert sver.status in {VerificationStatus.PROVEN.value, VerificationStatus.BOUNDED_PASS.value}

    # Negative 1: non-power-of-2 depth [0:2]
    np2 = tmp_path / "np2.v"
    np2.write_text(syn.read_text().replace("[0:1]", "[0:2]").replace("idx < 2", "idx < 3"), encoding="utf-8")
    assert analyze_rtl(np2, config=CFG)[0].arithmetic.get("kind") != "shift_stack"

    # Negative 2: extra external read of my_mem[0]
    ext_r = tmp_path / "ext_r.v"
    ext_r.write_text(
        syn.read_text().replace(
            "endmodule", "    wire [7:0] peek_w = my_mem[0];\nendmodule"
        ),
        encoding="utf-8",
    )
    assert analyze_rtl(ext_r, config=CFG)[0].arithmetic.get("kind") != "shift_stack"


def test_p2_diagnostics_playbook_prompts_and_token_cap(tmp_path: Path) -> None:
    for idx in range(1, 9):
        rtl = REPO_ROOT / f"benchmarks/public/case{idx}/rtl.v"
        prof, _ = analyze_rtl(rtl, config=CFG)
        syn, arts = run_synthesis(rtl, prof.top, tmp_path / f"pub_s{idx}", "gold", config=CFG, export_diag_json=True)
        assert syn.status == "PASS"
        bn = diagnose_bottleneck(prof, syn, arts)
        bn_dict = bn.to_dict()
        bn_json = json.dumps(bn_dict, ensure_ascii=False, separators=(",", ":"))
        assert len(bn_json) // 3 <= 450, f"case{idx} BottleneckReport exceeded 450 tokens ({len(bn_json)} chars)"
        if idx == 3:
            assert "4x$add(31b)" in bn.dup_ops_summary
            assert "2x$gt(31b)" in bn.dup_ops_summary
            assert any("wide_addsub_zero_detect" in p for p in bn.rtlil_patterns)
        if idx == 2:
            cards = select_playbook_cards(bn_dict, max_cards=2)
            assert any("3-State X-Prop Safe Arithmetic" in c for c in cards)
        if idx == 6:
            assert any("small_storage_array" in p for p in bn.rtlil_patterns)

    assert "xprop_safe_arith" in PLAYBOOK_CARDS
    assert len(PLAYBOOK_CARDS["xprop_safe_arith"].body) // 4 <= 70

    repair_msgs = build_patch_repair_messages(
        "module m; endmodule", "module m; endmodule", {}, "X_STATE_MISMATCH", "diff", 1
    )
    assert "wire p=^{a,c}; wire xp=p^p;" in repair_msgs[1]["content"]
    assert "AT MOST 3 minimal SEARCH/REPLACE blocks" in repair_msgs[1]["content"]
    assert "identical no-op" in repair_msgs[1]["content"]
    assert "is_invalid ? {W{1'bx}}" not in repair_msgs[1]["content"]

    gen_msgs = build_generation_messages(
        "module m; endmodule", {}, {}, {}, {}, "safe_equiv_cleanup", [], 1, edit_mode="block_patch"
    )
    assert "AT MOST 3 minimal SEARCH/REPLACE blocks" in gen_msgs[1]["content"]
    for name in ("inc_latemux", "shared_addsub_csa2_parz", "shift_stack_therm", "shift_stack_sp"):
        assert name in STRUCTURAL_PLAN_NAMES


def test_mock_workflow_case2_case3_case6_structural_gains(tmp_path: Path) -> None:
    cfg = AppConfig(use_cache=False, agent_variant="D", structures_only=True, max_cost_cny=1.0)

    res2 = run_optimization_case(
        REPO_ROOT / "benchmarks/public/case2/rtl.v",
        tmp_path / "wf_case2", "case2", is_public_case=True, max_rounds=2,
        llm_client=MockLLMClient(responses=[]), config=cfg,
    )
    assert res2["final_verdict"]["verify_status"] == VerificationStatus.PROVEN.value
    assert res2["final_verdict"]["score_j"] < 0.64, f"case2 workflow J={res2['final_verdict']['score_j']}"
    assert "inc_latemux" in res2["proven_plans"]

    res3 = run_optimization_case(
        REPO_ROOT / "benchmarks/public/case3/rtl.v",
        tmp_path / "wf_case3", "case3", is_public_case=True, max_rounds=2,
        llm_client=MockLLMClient(responses=[]), config=cfg,
    )
    assert res3["final_verdict"]["verify_status"] == VerificationStatus.PROVEN.value
    assert res3["final_verdict"]["score_j"] < 0.705, f"case3 workflow J={res3['final_verdict']['score_j']}"
    assert "shared_addsub_csa2_parz" in res3["proven_plans"]

    res6 = run_optimization_case(
        REPO_ROOT / "benchmarks/public/case6/rtl.v",
        tmp_path / "wf_case6", "case6", is_public_case=True, max_rounds=2,
        llm_client=MockLLMClient(responses=[]), config=cfg,
    )
    assert res6["final_verdict"]["verify_status"] == VerificationStatus.PROVEN.value
    assert res6["final_verdict"]["score_j"] < 0.69, f"case6 workflow J={res6['final_verdict']['score_j']}"


def test_tier2_polish_gate_and_case6_early_stop(tmp_path: Path) -> None:
    from src.workflow.budget import qualifies_for_polish, structural_converged
    from src.workflow.elite_pool import ElitePool

    gold = EliteCandidate(
        cand_id="gold", cand_hash="g", rtl_path="/tmp/g.v", parent_id="", strategy="gold",
        round_idx=0, verify_status="PROVEN", proof_scope="gold", trust_tier=1,
        area_um2=100.0, delay_ps=100.0, depth_ltp=1, score_j=0.80, is_gold=True,
    )
    bp_hi = EliteCandidate(
        cand_id="bp_hi", cand_hash="b1", rtl_path="/tmp/b1.v", parent_id="gold", strategy="shift_stack_therm",
        round_idx=1, verify_status="BOUNDED_PASS", proof_scope="bounded_4state_k10", trust_tier=2,
        area_um2=90.0, delay_ps=75.0, depth_ltp=1, score_j=0.675,
    )
    bp_drag = EliteCandidate(
        cand_id="bp_drag", cand_hash="b1d", rtl_path="/tmp/b1d.v", parent_id="gold", strategy="shift_stack_therm",
        round_idx=1, verify_status="BOUNDED_PASS", proof_scope="bounded_4state_k10", trust_tier=2,
        area_um2=60.0, delay_ps=110.0, depth_ltp=1, score_j=0.630,
    )
    bp_lo = EliteCandidate(
        cand_id="bp_lo", cand_hash="b2", rtl_path="/tmp/b2.v", parent_id="gold", strategy="shift_stack_sp",
        round_idx=2, verify_status="BOUNDED_PASS", proof_scope="bounded_4state_k10", trust_tier=2,
        area_um2=95.0, delay_ps=95.0, depth_ltp=1, score_j=0.76,
    )
    sim_hi = EliteCandidate(
        cand_id="sim_hi", cand_hash="s1", rtl_path="/tmp/s1.v", parent_id="gold", strategy="x",
        round_idx=1, verify_status="SIM_PASS", proof_scope="sim", trust_tier=3,
        area_um2=80.0, delay_ps=70.0, depth_ltp=1, score_j=0.61,
    )

    assert structural_converged(bp_hi, gold) is False
    assert structural_converged(bp_hi, gold, allow_bounded_4state=True) is True
    # Dual-improved winner has no single-dimension drag -> skip polish LLM call
    assert qualifies_for_polish(bp_hi, gold, allow_bounded_4state=True) is False
    # Single-dimension delay drag (>3%) -> qualifies for polish
    assert qualifies_for_polish(bp_drag, gold, allow_bounded_4state=True) is True
    assert qualifies_for_polish(bp_drag, gold) is False
    assert qualifies_for_polish(bp_lo, gold, allow_bounded_4state=True) is False
    assert qualifies_for_polish(sim_hi, gold, allow_bounded_4state=True) is False
    assert qualifies_for_polish(gold, gold, allow_bounded_4state=True) is False

    gold_path = REPO_ROOT / "benchmarks/public/case6/rtl.v"
    cfg = AppConfig(use_cache=False, agent_variant="D", max_cost_cny=1.0)
    mock = MockLLMClient(responses=[gold_path.read_text(encoding="utf-8-sig")])
    res = run_optimization_case(
        gold_path=gold_path,
        work_dir=tmp_path / "case6_polish_early_stop",
        case_id="case6",
        is_public_case=True,
        llm_client=mock,
        config=cfg,
    )
    assert res["llm_calls_used"] == 0
    assert res["stop_reason"] == "structural_converged_no_polish_needed", res["stop_reason"]
    assert res["polish_used"] is False
    assert res["structural_best_id"] != ""
    assert res["proven_plans"] == []  # BOUNDED_PASS must never be recorded as PROVEN
    pool = ElitePool.load(Path(res["pool_path"]))
    struct_cand = pool.candidates[res["structural_best_id"]]
    assert struct_cand.verify_status == VerificationStatus.BOUNDED_PASS.value
    assert struct_cand.trust_tier == 2
    assert res["final_verdict"]["score_j"] < 0.70
    assert not res["final_verdict"]["delivered_is_gold"]
