"""Offline guards for arithmetic discovery, emission, parameter probes and scheduling."""
from pathlib import Path
from types import SimpleNamespace

import pytest

from src.optimizer.llm_client import LLMResponse, MockLLMClient
from src.optimizer.patcher import (
    apply_search_replace,
    extract_verilog_block,
    parse_search_replace_blocks,
    parse_search_replace_strict,
)
from src.optimizer.structures import available_plans, emit_structure, read_plan
from src.utils.config import AppConfig, REPO_ROOT
from src.utils.rtl_analyzer import analyze_rtl
from src.utils.schemas import FailureClass, SubcheckResult
from src.verifier import l1_formal
from src.verifier.counterexample import _parse_yosys_sat_witness, _stage_notes
from src.verifier.l0_lint import probe_parameter_set, run_l0_lint
from src.verifier.l2_sim import run_l2_simulation
from src.verifier.pipeline import aggregate_verification_status
from src.workflow.budget import can_rescue, repair_threshold
from src.workflow.final_verifier import check_candidate_parameters, prepare_parameter_checks
from src.workflow.graph import run_optimization_case

CFG = AppConfig(use_cache=False)
PATCH = "<<<<<<< SEARCH\nfoo\n=======\n>>>>>>> REPLACE\n<<<<<<< SEARCH\nbar\n=======\nbaz\n>>>>>>> REPLACE"


def test_patch_grammar():
    blocks = parse_search_replace_blocks(PATCH.replace("\n", "\r\n"))
    assert blocks == [("foo", ""), ("bar", "baz")]
    ok, text, _ = apply_search_replace("foo\nbar", blocks)
    assert ok and text.strip() == "baz"
    for src in ["foo\nfoo", "foo\nbar\nbar", "foo\nbar\n>>>>>>> REPLACE", "foo\nmiss"]:
        assert apply_search_replace(src, blocks)[:2] == (False, src)
    for malformed in (PATCH[:-2], PATCH + "\n=======", "<<<<<<< SEARCH\n" + PATCH,
                      PATCH.replace("foo", ""), PATCH.replace("foo", ">>>>>>> REPLACE")):
        assert parse_search_replace_blocks(malformed) == []
        assert extract_verilog_block(malformed + "\nmodule bad; endmodule") is None
    assert not apply_search_replace("aaa", [("aa", "b")])[0]


def test_archived_delete():
    root = REPO_ROOT / "output/live_public_run3/case7"
    if not root.exists():
        pytest.skip("archived response absent")
    reply = (root / "llm_logs/r1_patch2.txt").read_text().split("\n---\n", 1)[1]
    source = (root / "candidates/r1_b2dd023b_p1.v").read_text()
    blocks = parse_search_replace_blocks(reply)
    assert len(blocks) == 2 and not blocks[0][1]
    ok, patched, _ = apply_search_replace(source, blocks)
    assert ok and ">>>>>>>" not in patched


def prove(gold, cand, profile, work):
    result, _ = run_l0_lint(gold, cand, profile, work / "lint", CFG)
    assert result.status == "PROVEN", result.detail
    checks = l1_formal.run_l1_formal(gold, cand, profile, work / "formal", config=CFG)
    return aggregate_verification_status(checks)[0]


@pytest.mark.parametrize("w,op", [(3, ">"), (5, ">="), (9, ">")])
def test_other_width_restore(tmp_path, w, op):
    gold = tmp_path / "ref.v"
    text = f"""module trial(input [{w}:0] head,input [{w-1}:0] dn,input tail,
output [{w-1}:0] y,output take);
wire flag;
wire [{w-1}:0] r;
wire [{w}:0] step;
assign flag = head {op} dn;
assign r = flag ? head - dn : head[{w-1}:0];
assign step = {{r,tail}};
assign take = step {op} dn;
assign y = take ? step-dn : step[{w-1}:0];
endmodule
"""
    gold.write_text(text)
    profile, _ = analyze_rtl(gold, config=CFG)
    ir = profile.arithmetic
    assert ir["strict"] == (op == ">") and len(ir["stages"]) == 2
    for plan in ("shared_mux", "shared_xor"):
        cand = tmp_path / (plan + ".v")
        cand.write_text(emit_structure(text, profile, plan, tmp_path / plan, CFG))
        assert prove(gold, cand, profile, tmp_path / plan) == "PROVEN"
    gold.write_text(text.replace("input [", "input signed ["))
    assert not analyze_rtl(gold, config=CFG)[0].arithmetic


def pipeline(n, w):
    lines = [f"""module lanes(input clock, input clear, input start,
input [{w*n-1}:0] left,right, output [{w*n}:0] total, output reg done);"""]
    resets, updates, terms = ["done"], [], []
    for i in range(n):
        gate = "start" if not i else f"v{i-1}"
        valid = f"v{i}" if i < n-1 else "done"
        if valid != "done":
            lines.append(f"reg {valid};")
            resets.append(valid)
        updates.append(f"{valid} <= {gate};")
        operands = []
        for source in ("left", "right"):
            name = f"{source}{i}"
            lines.append(f"wire [{w-1}:0] {name}; assign {name} = {source}[{(i+1)*w-1}:{i*w}];")
            for j in range(i):
                reg = f"{name}_d{j}"
                lines.append(f"reg [{w-1}:0] {reg};")
                resets.append(reg)
                updates.append(f"{reg} <= {name};")
                name = reg
            operands.append(name)
        if i:
            operands.append(f"z{i-1}")
        part = f"s{i}"
        lines.append(f"reg z{i}; reg [{w-1}:0] {part};")
        resets += [f"z{i}", part]
        updates.append(f"if ({gate}) {{z{i},{part}}} <= {' + '.join(operands)};")
        for j in range(n-1-i):
            reg = f"{part}_d{j}"
            lines.append(f"reg [{w-1}:0] {reg};")
            resets.append(reg)
            updates.append(f"{reg} <= {part};")
            part = reg
        terms.insert(0, part)
    lines += ["always @(posedge clock or posedge clear) begin if(clear) begin",
              *(f"{s} <= 0;" for s in resets), "end else begin", *updates, "end end",
              f"assign total = {{z{n-1}, {', '.join(terms)}}};", "endmodule"]
    return "\n".join(lines)


@pytest.mark.parametrize("n,w", [(2, 7), (3, 10), (5, 6)])
def test_variable_pipeline(tmp_path, n, w):
    ref = tmp_path / "ref.v"
    ref.write_text(pipeline(n, w))
    p, _ = analyze_rtl(ref, config=CFG)
    assert p.arithmetic["latency"] == n and p.arithmetic["active_high"]
    assert [s["output_delay"] for s in p.arithmetic["stages"]] == list(reversed(range(n)))
    cand = tmp_path / "trial.v"
    for plan in ["presum_reset", "presum_blocks_trim"]:
        code = emit_structure(ref.read_text(), p, plan, tmp_path, CFG)
        cand.write_text(code)
        assert prove(ref, cand, p, tmp_path / plan) == "PROVEN"
    cand.write_text(code.replace(f"if (rtlo_valid[{n-2}])", "if (start)"))
    assert prove(ref, cand, p, tmp_path / "bubble") == "FAIL"
    ref.write_text(ref.read_text().replace("if (v0)", "if (start)"))
    assert not analyze_rtl(ref, config=CFG)[0].arithmetic


def test_alt_width_hazard_and_mutant(tmp_path):
    ref = REPO_ROOT / "benchmarks/public/case7/rtl.v"
    p, _ = analyze_rtl(ref, config=CFG)
    rows = prepare_parameter_checks(ref, p, tmp_path / "params", CFG)
    by_size = {(r["params"]["DATA_WIDTH"], r["params"]["STG_WIDTH"]): r for r in rows}
    assert by_size[32, 8]["status"] == by_size[56, 16]["status"] == "invalid"
    growth = by_size[80, 20]
    assert growth["status"] == "valid" and growth["ports"]["result"][1] == 81
    cand = tmp_path / "opt.v"
    text = emit_structure(ref.read_text(), p, "presum_blocks_trim", tmp_path, CFG)
    cand.write_text(text)
    check = check_candidate_parameters(ref, cand, p, tmp_path / "good", CFG, [growth])
    assert check[0]["status"] == "PROVEN", check
    cand.write_text(text.replace(":16]", ":STG_WIDTH]"))
    check = check_candidate_parameters(ref, cand, p, tmp_path / "bad", CFG, [growth])
    assert check[0]["status"] == "FAIL", check


def test_trace_localization():
    profile, _ = analyze_rtl(REPO_ROOT / "benchmarks/public/case4/rtl.v", config=CFG)
    witness = r"""Signal Name Dec Hex Bin
\gate_result 145 91 0000000010010001
\gold_result 5 5 0000000000000101
\in_A 1212 4bc 0000010010111100
\in_B 242 f2 11110010
\trigger 1 1 1"""
    _, _, rows = _parse_yosys_sat_witness(witness, profile.arithmetic)
    assert "stage=1" in rows[0] and "divisor=242" in rows[0]
    ir = dict(kind="presum", width=4, data="y", valid="v", latency=2,
              stages=[dict(carry="k"), dict(enable="e")])
    assert "carry_in=k" in _stage_notes(ir, {}, {"y": "00000"}, {"y": "10000"})[-1]


def test_induction_fallback_and_veto(tmp_path, monkeypatch):
    gold = REPO_ROOT / "benchmarks/public/case7/rtl.v"
    p, _ = analyze_rtl(gold, config=CFG)
    monkeypatch.setattr(l1_formal, "_run_seq_bounded_4state", lambda *a, **k: SubcheckResult("guard", "BOUNDED_PASS"))
    calls = []

    def solver(*args, **kwargs):
        calls.append(kwargs["engine"])
        return SubcheckResult(calls[-1], "TIMEOUT" if len(calls) == 1 else "FAIL")

    monkeypatch.setattr(l1_formal, "_run_sby_seq_prove", solver)
    checks = l1_formal.run_l1_formal(gold, gold, p, tmp_path, config=CFG)
    assert calls == ["smtbmc bitwuzla", "abc pdr"]
    assert aggregate_verification_status(checks)[0] == "FAIL"


def test_safe_planning_and_rescue():
    ir = dict(kind="presum", width=12, internal_masked=True)
    assert available_plans(ir, set(), set()) == ["presum_reset"]
    assert not available_plans(ir, set(), {"presum_reset"})
    opts = available_plans(ir, {"presum_reset"}, {"presum_reset"})
    assert read_plan('{"region":"presum","transform":"presum_trim"}', ir, opts) == "presum_trim"
    assert read_plan('{"region":"presum","transform":"presum_blocks_trim"}', ir, opts) is None
    assert read_plan('{"region":"presum","transform":"presum_trim","rtl":"x"}', ir, opts) is None
    parent = SimpleNamespace(round_idx=4, area_um2=674.576)
    pool = SimpleNamespace(base_area=840.56, base_delay=2775.26, candidates={"win": parent},
                           get_pareto_repair_targets=lambda: {"repair_delay_anchor": "win"},
                           best_active_score_j=lambda: 0.8)
    assert "3688." in repair_threshold("pareto_repair_delay", parent, pool)
    state = dict(round_idx=4, max_rounds=5)
    assert can_rescue(state, pool, "patience_exhausted")
    assert not can_rescue(state, pool, "runtime_budget_exhausted")
    assert not can_rescue(dict(state, rescue_used=True), pool, "patience_exhausted")
    assert not can_rescue(dict(state, max_rounds=4), pool, "patience_exhausted")
    # Prior-round unrepaired anchor can be rescued once
    old_parent = SimpleNamespace(round_idx=2, area_um2=674.576)
    old_pool = SimpleNamespace(base_area=840.56, base_delay=2775.26, candidates={"win": old_parent},
                               get_pareto_repair_targets=lambda: {"repair_delay_anchor": "win"},
                               best_active_score_j=lambda: 0.8)
    assert can_rescue(state, old_pool, "patience_exhausted")
    # Non-positive target limit returns empty string
    huge_parent = SimpleNamespace(round_idx=4, area_um2=2000.0, delay_ps=9000.0)
    assert repair_threshold("pareto_repair_delay", huge_parent, pool) == ""
    assert repair_threshold("pareto_repair_area", huge_parent, pool) == ""


def test_patch_error_classes_and_graph_routing(tmp_path):
    assert parse_search_replace_strict("no markers here")[2] == "NO_BLOCKS"
    ok, blocks, err = parse_search_replace_strict(PATCH)
    assert ok and len(blocks) == 2 and err == "NONE"
    ok_bad, blocks_bad, err_bad = parse_search_replace_strict(PATCH[:-2])
    assert not ok_bad and blocks_bad == [] and err_bad == FailureClass.PATCH_PARSE_ERROR.value

    gold = REPO_ROOT / "benchmarks/public/case1/rtl.v"
    bad_c1 = gold.read_text(encoding="utf-8-sig").replace(
        "mux2X1  ins_07 (.in0(y[7]),.in1(1'b0),.sel(ctrl[0]),.out(out[7]));",
        "mux2X1  ins_07 (.in0(y[7]),.in1(1'b1),.sel(ctrl[0]),.out(out[7]));",
    )
    # 1. Malformed markers must produce PATCH_PARSE_ERROR (never fall back to extract_verilog_block)
    malformed_reply = "<<<<<<< SEARCH\nfoo\n=======\nbar\n```verilog\n" + gold.read_text(encoding="utf-8-sig") + "\n```"
    mock_parse = MockLLMClient(responses=[f"```verilog\n{bad_c1}\n```", malformed_reply])
    cfg = AppConfig(use_cache=False, init_beam_k=1, enable_param_sweep=False)
    res_p = run_optimization_case(gold, tmp_path / "parse_err", "case1", is_public_case=True,
                                  max_rounds=1, llm_client=mock_parse, config=cfg)
    assert any(h.get("status") == FailureClass.PATCH_PARSE_ERROR.value for h in res_p["sliding_history"])

    # 2. Valid syntax patch with missing SEARCH snippet must produce PATCH_APPLY_FAIL
    miss_reply = "<<<<<<< SEARCH\nnonexistent_signal_xyz = 1'b1;\n=======\nnonexistent_signal_xyz = 1'b0;\n>>>>>>> REPLACE"
    mock_apply = MockLLMClient(responses=[f"```verilog\n{bad_c1}\n```", miss_reply])
    res_a = run_optimization_case(gold, tmp_path / "apply_fail", "case1", is_public_case=True,
                                  max_rounds=1, llm_client=mock_apply, config=cfg)
    assert any(h.get("status") == FailureClass.PATCH_APPLY_FAIL.value for h in res_a["sliding_history"])


def test_sync_reset_variable_pipeline(tmp_path):
    n, w = 3, 8
    src = pipeline(n, w).replace("always @(posedge clock or posedge clear)", "always @(posedge clock)")
    ref = tmp_path / "sync_ref.v"
    ref.write_text(src)
    prof, _ = analyze_rtl(ref, config=CFG)
    assert prof.arithmetic.get("kind") == "presum"
    assert prof.arithmetic["is_async"] is False
    assert prof.arithmetic["reset"] == "sync_zero"
    for plan in ("presum_reset", "presum_trim", "presum_blocks", "presum_blocks_trim"):
        code = emit_structure(src, prof, plan, tmp_path, CFG)
        assert "always @(posedge clock or" not in code
        cand = tmp_path / f"{plan}.v"
        cand.write_text(code)
        assert prove(ref, cand, prof, tmp_path / plan) == "PROVEN"
    # Negative controls: wrong bubble gate, dropped MSB carry, truncated width
    bad_bubble = code.replace(f"if (rtlo_valid[{n-2}])", "if (start)")
    (tmp_path / "bad_bubble.v").write_text(bad_bubble)
    assert prove(ref, tmp_path / "bad_bubble.v", prof, tmp_path / "neg_bubble") == "FAIL"
    bad_carry = code.replace("rtlo_low_0[1*rtlo_W]", "1'b0")
    (tmp_path / "bad_carry.v").write_text(bad_carry)
    assert prove(ref, tmp_path / "bad_carry.v", prof, tmp_path / "neg_carry") == "FAIL"
    bad_trunc = code.replace("reg [rtlo_W:0] rtlo_p_0_1;", "reg [rtlo_W-1:0] rtlo_p_0_1;")
    (tmp_path / "bad_trunc.v").write_text(bad_trunc)
    assert prove(ref, tmp_path / "bad_trunc.v", prof, tmp_path / "neg_trunc") == "FAIL"


def test_param_pipeline_small_width_guard_and_l2_sim(tmp_path):
    # Clean parameterized 3-stage pipeline that supports arbitrary STG_WIDTH down to 4
    src = """module p_lanes #(parameter DATA_WIDTH = 36, parameter STG_WIDTH = 12) (
    input clk, input rst_n, input i_en,
    input [DATA_WIDTH-1:0] adda, addb,
    output [DATA_WIDTH:0] result, output reg o_en
);
    reg stage1, stage2;
    wire [STG_WIDTH-1:0] a1 = adda[STG_WIDTH-1:0];
    wire [STG_WIDTH-1:0] b1 = addb[STG_WIDTH-1:0];
    wire [STG_WIDTH-1:0] a2 = adda[STG_WIDTH*2-1:STG_WIDTH];
    wire [STG_WIDTH-1:0] b2 = addb[STG_WIDTH*2-1:STG_WIDTH];
    wire [STG_WIDTH-1:0] a3 = adda[STG_WIDTH*3-1:STG_WIDTH*2];
    wire [STG_WIDTH-1:0] b3 = addb[STG_WIDTH*3-1:STG_WIDTH*2];
    reg [STG_WIDTH-1:0] a2_d1, b2_d1, a3_d1, b3_d1, a3_d2, b3_d2;
    reg c1, c2, c3;
    reg [STG_WIDTH-1:0] s1, s2, s3, s1_d1, s1_d2, s2_d1;
    always @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin
            stage1 <= 0; stage2 <= 0; o_en <= 0;
            a2_d1 <= 0; b2_d1 <= 0; a3_d1 <= 0; b3_d1 <= 0; a3_d2 <= 0; b3_d2 <= 0;
            c1 <= 0; c2 <= 0; c3 <= 0;
            s1 <= 0; s2 <= 0; s3 <= 0; s1_d1 <= 0; s1_d2 <= 0; s2_d1 <= 0;
        end else begin
            stage1 <= i_en; stage2 <= stage1; o_en <= stage2;
            a2_d1 <= a2; b2_d1 <= b2;
            a3_d1 <= a3; b3_d1 <= b3; a3_d2 <= a3_d1; b3_d2 <= b3_d1;
            s1_d1 <= s1; s1_d2 <= s1_d1; s2_d1 <= s2;
            if (i_en) {c1, s1} <= a1 + b1;
            if (stage1) {c2, s2} <= a2_d1 + b2_d1 + c1;
            if (stage2) {c3, s3} <= a3_d2 + b3_d2 + c2;
        end
    end
    assign result = {c3, s3, s2_d1, s1_d2};
endmodule
"""
    ref = tmp_path / "p_lanes.v"
    ref.write_text(src)
    prof, _ = analyze_rtl(ref, config=CFG)
    assert prof.arithmetic.get("kind") == "presum"
    opt = tmp_path / "p_lanes_blocks.v"
    opt.write_text(emit_structure(src, prof, "presum_blocks_trim", tmp_path, CFG))
    # Default width: formal + 4-state L2 sim (continuous, bubbles, async reset pulse)
    assert prove(ref, opt, prof, tmp_path / "def") == "PROVEN"
    sim_res = run_l2_simulation(ref, opt, prof, tmp_path / "l2", random_cycles=200, config=CFG)
    assert sim_res.status == "SIM_PASS", sim_res.detail
    # Small shrunk parameter STG_WIDTH=4 must NOT fail with negative part selects
    for w_stg in (4, 6, 16):
        pset = {"DATA_WIDTH": w_stg * 3, "STG_WIDTH": w_stg}
        pr = probe_parameter_set(opt, "p_lanes", pset, tmp_path / f"probe_{w_stg}", CFG)
        assert pr["status"] == "elaborated", f"STG_WIDTH={w_stg}: {pr}"
        checks = l1_formal.run_l1_formal(ref, opt, prof, tmp_path / f"alt_{w_stg}", params=pset, config=CFG)
        assert aggregate_verification_status(checks)[0] == "PROVEN"


def test_upgrade_bounded_proof_promote_and_veto(tmp_path, monkeypatch):
    gold = REPO_ROOT / "benchmarks/public/case7/rtl.v"
    prof, _ = analyze_rtl(gold, config=CFG)

    # Case 1: bitwuzla TIMEOUT -> boolector PROVEN
    seen = []

    def mock_promote(*args, **kwargs):
        seen.append((kwargs["engine"], kwargs["mode"]))
        st = "TIMEOUT" if kwargs["engine"] == "smtbmc bitwuzla" else "PROVEN"
        return SubcheckResult(f"sby_{len(seen)}", st, "2state_post_reset_unbounded")

    monkeypatch.setattr(l1_formal, "_run_sby_seq_prove", mock_promote)
    up_ok = l1_formal.upgrade_bounded_proof(gold, gold, prof, tmp_path / "up_ok", config=CFG)
    assert seen == [("smtbmc bitwuzla", "prove"), ("smtbmc boolector", "prove")]
    assert aggregate_verification_status(up_ok)[0] == "PROVEN"

    # Case 2: FAIL veto overrides any earlier BOUNDED_PASS
    def mock_fail(*args, **kwargs):
        return SubcheckResult("sby_fail", "FAIL", "2state_post_reset_unbounded")

    monkeypatch.setattr(l1_formal, "_run_sby_seq_prove", mock_fail)
    up_fail = l1_formal.upgrade_bounded_proof(gold, gold, prof, tmp_path / "up_fail", config=CFG)
    merged = {"l1a_clk2ff_bmc": SubcheckResult("l1a_clk2ff_bmc", "BOUNDED_PASS"), **up_fail}
    assert aggregate_verification_status(merged)[0] == "FAIL"
