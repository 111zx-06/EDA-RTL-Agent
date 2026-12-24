from pathlib import Path
import pytest

from src.utils.config import AppConfig
from src.utils.rtl_analyzer import analyze_rtl
from src.synthesis.evaluator import run_synthesis
from src.verifier.l1_formal import _run_sby_seq_prove
from src.verifier.pipeline import verify_candidate
from src.workflow.final_verifier import prepare_parameter_checks

ROOT = Path("tests/fixtures/hidden_blind_v23")
NAMES = ["pipeline_arithmetic","protocol_arbiter","bypass_queue","opcode_mac"]


@pytest.mark.parametrize("name", NAMES)
def test_blind_shapes_and_selfcheck(tmp_path, name):
    assert sorted(p.stem for p in ROOT.iterdir()) == sorted(NAMES)
    gold = ROOT/(name+".v")
    source = gold.read_text()
    cfg = AppConfig(use_cache=False)
    profile, _ = analyze_rtl(gold, config=cfg)
    assert 150 <= len(source.splitlines()) <= 240
    assert 12 <= len(profile.ports) <= 21 and profile.is_sequential
    m, _ = run_synthesis(gold,profile.top,tmp_path/"synth",label="gold",config=cfg)
    assert m.status == "PASS" and m.area_um2 > 0 and m.delay_ps > 0
    proof = _run_sby_seq_prove(gold,gold,profile,tmp_path/"sby",None,
                                "abc pdr","prove",0,35,cfg.sby_bin)
    assert proof.status == "PROVEN", proof
    vr = verify_candidate(gold,gold,profile,tmp_path/"self",force_l2=True,config=cfg)
    assert vr.status in {"PROVEN","BOUNDED_PASS"} and vr.subchecks["l2_sim"]["status"]=="SIM_PASS"
    if profile.params:
        assert any(x["status"]=="valid" for x in prepare_parameter_checks(gold,profile,tmp_path/"params",cfg))
    mutant = tmp_path/"mutant.v"
    left, rhs = source.split("assign observed = ",1)
    expr, rest = rhs.split(";",1)
    mutant.write_text(left+"assign observed = ~("+expr+");"+rest)
    assert verify_candidate(gold,mutant,profile,tmp_path/"mutant",config=cfg).status == "FAIL"
    print(name, len(source.splitlines()), len(profile.ports), m.area_um2, m.delay_ps, proof.proof_scope, vr.status)
