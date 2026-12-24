import pytest
from src.utils.rtl_analyzer import analyze_rtl
from src.verifier.pipeline import verify_candidate
from src.utils.schemas import SubcheckResult


@pytest.mark.parametrize("width,sig", [(5,"red"), (13,"atom"), (37,"i_wide")])
def test_comb_route_parity(tmp_path, width, sig):
    gold, gate = tmp_path/"a.v", tmp_path/"b.v"
    head = f"module arc(input [{width-1}:0] {sig}, input sw, output reg [{width-1}:0] val);"
    gold.write_text(head + f" always @* val = ~{sig}; endmodule")
    profile, _ = analyze_rtl(gold)
    for k, sens in enumerate([sig, "*", f"{sig},d"]):
        gate.write_text(head + f" wire [{width-1}:0] d = ~{sig}; always @({sens}) val=d; endmodule")
        vr = verify_candidate(gold, gate, profile, tmp_path/str(k))
        assert "l2_sim" in vr.subchecks
        assert vr.subchecks["l2_sim"]["extra"]["random_cycles"] == 64
        if k == 0:
            assert vr.failure_class == "X_STATE_MISMATCH" and vr.counterexample.first_diff_time == 0
        else:
            assert vr.status == "PROVEN"


def test_late_derived_signal(tmp_path):
    a,b = tmp_path/"g.v",tmp_path/"v.v"
    a.write_text("module m(input g,h, output reg v); always @* v=g^h; endmodule")
    b.write_text(a.read_text().replace("@*", "@(g)"))
    vr = verify_candidate(a,b,analyze_rtl(a)[0],tmp_path)
    assert vr.status == "FAIL" and vr.counterexample.first_diff_time > 0


def test_required_l2_timeout():
    from src.verifier.pipeline import aggregate_verification_status
    sc = {"l1": SubcheckResult("l1","PROVEN"),
          "l2_sim": SubcheckResult("l2_sim","TIMEOUT",extra={"required":True})}
    assert aggregate_verification_status(sc)[0] == "TIMEOUT"


def test_comb_lexical_risks():
    from src.verifier.comb_guard import comb_risks
    from src.utils.schemas import RTLProfile
    p = RTLProfile("m","","",1,False)
    assert not comb_risks(p,"","always @(*) y=x; // always @(a) 'x")
    assert comb_risks(p,"","assign y='x;")
    assert comb_risks(p,"","wire t; assign t=a; always_comb y=t;")
    p.is_sequential = True
    assert not comb_risks(p,"","always @(clk) y=t;")
