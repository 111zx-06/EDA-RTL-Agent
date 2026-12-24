import json
from pathlib import Path
import pytest


def test_no_cherry_picking():
    from scripts.v23_report import grouped
    rows = [dict(exp="A",suite="public",case="c",variant=v,repeat=r,j=j,interrupted=False)
            for r,j in [(1,.8),(2,.6)] for v in ("D","V23")]
    assert len(grouped(rows)) == 2
    with pytest.raises(ValueError):
        grouped(rows+rows[:1])
    assert len(grouped(rows[:-1])) == 1
    rows[-1]["interrupted"] = True
    assert len(grouped(rows)) == 1


def test_no_coverage_is_not_pass():
    from scripts.v23_report import covered
    assert not covered([])
    assert not covered([{"status":"TIMEOUT"}])
    assert covered([{"status":"PROVEN"},{"status":"BOUNDED_PASS"}])


def test_missing_pair():
    from scripts.v23_report import collect_incomplete_pairs, grouped, recompute_j
    assert recompute_j(100.0, 50.0, 80.0, 40.0, delivered_is_gold=True) == 0.8
    assert recompute_j(100.0, 50.0, 80.0, 40.0, delivered_is_gold=False) == pytest.approx(0.64)
    rows = [
        dict(exp="A", suite="public", case="c1", variant="D", repeat=1, score=0.75, interrupted=False),
        dict(exp="A", suite="public", case="c1", variant="V23", repeat=1, score=0.70, interrupted=False),
        dict(exp="A", suite="public", case="c2", variant="D", repeat=1, score=0.80, interrupted=False),
    ]
    complete = grouped(rows)
    incomplete = collect_incomplete_pairs(rows)
    assert list(complete.keys()) == [("A", "public", "c1", 1)]
    assert len(incomplete) == 1 and incomplete[0]["case"] == "c2"
    assert "missing_V23" in incomplete[0]["reasons"]


def test_call_reconciliation(tmp_path):
    from scripts.v23_ledger import Ledger
    from scripts.v23_report import generate_report, reconcile_ledger

    run_dir = tmp_path / "run"
    run_dir.mkdir()
    ledger = Ledger(run_dir, 10.0)
    m_d = dict(exp="A", suite="public", case="c1", repeat=1, variant="D")
    m_v = dict(exp="A", suite="public", case="c1", repeat=1, variant="V23")
    assert ledger.reserve("r1", 100, 100, m_d)
    ledger.settle("r1", dict(prompt_tokens=80, completion_tokens=50))
    assert ledger.reserve("r2", 100, 100, m_v)
    ledger.settle("r2", dict(prompt_tokens=60, completion_tokens=40))
    assert ledger.reserve("r3", 200, 200, dict(exp="A", suite="public", case="c2", repeat=1, variant="D"))
    ledger.settle("r3", None)

    rec = reconcile_ledger(run_dir / "calls.jsonl")
    assert rec["exists"] and rec["halted"]
    assert rec["spent_cny"] == pytest.approx(sum(rec["request_costs_micro"]) / 1_000_000.0)
    assert rec["settled_micro"] == (80 * 2 + 50 * 8) + (60 * 2 + 40 * 8)
    assert rec["reserved_micro"] == 200 * 2 + 200 * 8

    def _write_summary(suite, rep, var, cid, area, delay, j, is_gold, ptok, ctok):
        wd = run_dir / suite / str(rep) / var / cid
        wd.mkdir(parents=True, exist_ok=True)
        (wd / "optimized.v").write_text("module m; endmodule\n", encoding="utf-8")
        summary = dict(
            case_id=cid,
            baseline_metrics=dict(area_um2=100.0, delay_ps=50.0),
            final_verdict=dict(
                overall_status="PASS" if not is_gold else "FALLBACK_GOLD",
                verify_status="PROVEN",
                proof_scope="2state_unbounded",
                delivered_is_gold=is_gold,
                area_um2=area,
                delay_ps=delay,
                score_j=j,
                attempts=[dict(cand_id="c", passed=True, parameter_results=[])],
            ),
            rounds_executed=2,
            stop_reason="max_rounds_reached",
            parameter_checks=[],
            events=[dict(kind="attempt", round=1, parent="gold", strategy="s", checks={"l1": ["PROVEN", 0.5]},
                         round_calls=1, cumulative_tokens=[ptok, ctok], elapsed=1.0, stop="")],
            tokens=dict(prompt_tokens=ptok, completion_tokens=ctok, total_tokens=ptok + ctok,
                        est_cost_cny=(ptok * 2 + ctok * 8) / 1_000_000.0),
            elapsed_seconds=1.2,
        )
        (wd / "summary.json").write_text(json.dumps(summary), encoding="utf-8")

    _write_summary("public", 1, "D", "c1", 90.0, 45.0, 0.72, False, 80, 50)
    _write_summary("public", 1, "V23", "c1", 80.0, 40.0, 0.64, False, 60, 40)
    _write_summary("public", 1, "D", "c2", 100.0, 50.0, 0.80, True, 0, 0)

    manifest = dict(mode="live", jobs=1, max_cost_cny=10.0, passed=84)
    rows = [
        dict(exp="A", suite="public", case="c1", repeat=1, variant="D", score=0.72, gold=False,
             tokens=130, elapsed=1.2, interrupted=False, failures={}, scope="2state_unbounded"),
        dict(exp="A", suite="public", case="c1", repeat=1, variant="V23", score=0.64, gold=False,
             tokens=100, elapsed=1.0, interrupted=False, failures={}, scope="2state_unbounded"),
        dict(exp="A", suite="public", case="c2", repeat=1, variant="D", score=0.80, gold=True,
             tokens=0, elapsed=0.5, interrupted=True, reason="unconfirmed usage", failures={}, scope="gold_baseline"),
    ]
    (run_dir / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
    (run_dir / "results.json").write_text(json.dumps(dict(rows=rows, complete=False, wall=2.7)), encoding="utf-8")

    out_md = tmp_path / "report.md"
    generate_report(run_dir, out_md)
    assert out_md.is_file()
    assert (run_dir / "pairs.csv").is_file()
    text = out_md.read_text(encoding="utf-8")
    assert "残缺/中断配对" in text and "c2" in text
    assert "账本与费用核对" in text and "逐题审计明细" in text
