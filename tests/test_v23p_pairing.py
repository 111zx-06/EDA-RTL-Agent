"""Regression checks for repeat experiments with an independent candidate tree."""
import json
from pathlib import Path
import subprocess
import sys

from scripts.v23_freeze import freeze
from src.optimizer.llm_client import MockLLMClient
from src.utils.config import AppConfig
from src.workflow.graph import run_optimization_case


def test_alternate_tree_used_in_worker_and_report(tmp_path):
    from scripts.v23p_report import generate_report

    tree, run = tmp_path / "candidate", tmp_path / "mock"
    run.mkdir()  # The coordinator creates the shared ledger directory before spawning workers.
    snap = freeze(Path.cwd(), tree, "review")
    task = dict(exp="A", suite="public", case="case1", repeat=1, variant="V23P")
    subprocess.run([sys.executable, "-B", "-m", "scripts.v23p_matrix", "--mode", "mock",
                    "--out", str(run), "--candidate-tree", str(tree), "--worker", json.dumps(task)],
                   check=True)
    wd = run / "public/1/V23P/case1"
    assert json.loads((wd / "worker.json").read_text())["source"] == str(tree)
    manifest = dict(mode="mock", trees={"V23P": str(tree)},
                    sources={"V23P": snap["legacy_src_digest"]})
    (run / "manifest.json").write_text(json.dumps(manifest))
    (run / "results.json").write_text('{"rows": []}')
    report = generate_report(run, tmp_path / "review.md").read_text()
    assert str(tree) in report and snap["legacy_src_digest"][:16] in report


def test_no_duplicate_rewrite_loop_across_rounds(tmp_path):
    gold = Path("benchmarks/public/case1/rtl.v")
    reply = "```verilog\n" + gold.read_text() + "\n```"
    mock = MockLLMClient([reply] * 8)
    result = run_optimization_case(gold, tmp_path, "case1", is_public_case=True, max_rounds=2,
                                   init_beam_k=2, llm_client=mock, config=AppConfig(use_cache=False))
    assert result["final_verdict"]["delivered_is_gold"]
    # Two distinct exploratory rounds and only one extra retry of a duplicate.
    assert result["round_idx"] == 2 and result["llm_calls_used"] == 3
    assert len(mock.calls[0][0]["content"].encode()) <= 1200
