"""Recheck V23 non-Gold RTL offline. Public default settings use unified_eval separately."""
import hashlib
import json
from pathlib import Path
import sys
import tempfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))
from scripts.v22_matrix import inventory
from src.synthesis.evaluator import run_synthesis
from src.utils.config import AppConfig
from src.utils.rtl_analyzer import analyze_rtl
from src.verifier.l1_formal import _run_seq_bounded_4state
from src.verifier.l2_sim import run_l2_simulation
from src.workflow.final_verifier import (
    _verify_unknown_circuit_strict, prepare_parameter_checks, check_candidate_parameters,
)

cfg = AppConfig(use_cache=False)
live = ROOT / "output/v23_live_paired"
cases = inventory()
rows = json.loads((live / "results.json").read_text())["rows"]
checks = []


def metrics(rtl, profile, work):
    m, _ = run_synthesis(rtl, profile.top, work, config=cfg)
    assert m.status == "PASS"
    return {k: getattr(m, k) for k in ("area_um2", "delay_ps", "depth_ltp")}


def replay(row, work):
    cid, suite, rep = row["case"], row["suite"], row["repeat"]
    wd = live / suite / str(rep) / "V23" / cid
    cand = wd / "optimized.v"
    gold = (ROOT / "tests/fixtures/hidden_blind_v23" / (cid + ".v")
            if suite == "blind" else cases[cid][1])
    record = json.loads((wd / "summary.json").read_text())
    prof, _ = analyze_rtl(gold, config=cfg)
    result = dict(case=cid, repeat=rep, suite=suite, lines=prof.line_count, ports=len(prof.ports),
                  sha256=hashlib.sha256(cand.read_bytes()).hexdigest())
    if row["gold"]:
        assert gold.read_text() == cand.read_text()
        result["status"] = "Gold"
        return result
    if suite != "public":
        a, b = metrics(cand, prof, work / "cand"), metrics(gold, prof, work / "base")
        result.update(base=b, candidate=a)
        for obj, key in ((a, "final_verdict"), (b, "baseline_metrics")):
            assert all(record[key][k] == v for k, v in obj.items()), (cid, obj)
        if cid == "sim_h3":
            result["bounds"] = {}
            for k in (6, 8, 10):
                res = _run_seq_bounded_4state(gold, cand, prof, work / f"k{k}", None, k,
                                               False, 20, cfg.yosys_bin)
                result["bounds"][k] = [res.status, res.elapsed_s]
                if res.status == "TIMEOUT":
                    break
                assert res.status == "BOUNDED_PASS", res
            result["extra_sim"] = {}
            for seed in (0x20261224, 0x76543210):
                sim = run_l2_simulation(gold, cand, prof, work / str(seed), tb_path=None,
                                        seed=seed, random_cycles=10000, config=cfg)
                result["extra_sim"][hex(seed)] = sim.status
                assert sim.status == "SIM_PASS", sim
            result["status"] = "supplemental"
        else:
            ok, st, scope, detail = _verify_unknown_circuit_strict(gold, cand, prof, work / "check", cfg)
            result.update(status=st, scope=scope,
                          subchecks={k: v["status"] for k, v in detail["subchecks"].items()})
            assert ok and st == "PROVEN", result
            assert all(result["subchecks"][f"l2_sim_s{i}"] == "SIM_PASS" for i in range(3))
    else:
        result["status"] = "see unified_eval"
    if prof.params:
        rows = prepare_parameter_checks(gold, prof, work / "probe", cfg)
        alt = check_candidate_parameters(gold, cand, prof, work / "alt", cfg, rows)
        result["alt"] = alt
        expected = next(x["parameter_results"] for x in record["final_verdict"]["attempts"] if x["passed"])
        assert alt and [x["params"] for x in alt] == [x["params"] for x in expected]
        assert all(x["status"] == "PROVEN" for x in alt), result
    return result


if __name__ == "__main__":
    for row in sorted(rows, key=lambda r: r["case"] != "sim_h3"):
        if row["variant"] != "V23":
            continue
        with tempfile.TemporaryDirectory() as tmp:
            r = replay(row, Path(tmp))
        checks.append(r)
        print(r["case"], r["repeat"], r["status"], r.get("bounds", ""), len(r.get("alt", [])), flush=True)
        (HERE / "replay.json").write_text(json.dumps(checks, indent=2) + "\n")
