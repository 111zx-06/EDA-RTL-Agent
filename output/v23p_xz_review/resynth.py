"""Resynthesize each delivered file and each distinct Gold once, without model calls."""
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

RUN = ROOT / "output/v23p_live_xz"
CONFIG = AppConfig(use_cache=False)


def measure(path, top):
    with tempfile.TemporaryDirectory() as tmp:
        metrics, _ = run_synthesis(path, top, Path(tmp), config=CONFIG)
    assert metrics.status == "PASS", (path, metrics.status)
    return {k: getattr(metrics, k) for k in ("area_um2", "delay_ps", "depth_ltp")}


def main():
    batch = json.loads((RUN / "results.json").read_text())
    assert batch["complete"] and len(batch["rows"]) == 56
    cases, originals, records, mismatches = inventory(), {}, [], []
    for row in batch["rows"]:
        name, suite, rep, version = (row[k] for k in ("case", "suite", "repeat", "variant"))
        wd = RUN / suite / str(rep) / version / name
        cand = wd / "optimized.v"
        if name not in originals:
            gold = (ROOT / "tests/fixtures/hidden_blind_v23" / f"{name}.v"
                    if suite == "blind" else cases[name][1])
            profile, _ = analyze_rtl(gold, config=CONFIG)
            originals[name] = (profile.top, measure(gold, profile.top))
        top, base = originals[name]
        delivered = measure(cand, top)
        prior = json.loads((wd / "summary.json").read_text())
        matched = all(v == prior[src][k] for src, measured in
                      [("baseline_metrics", base), ("final_verdict", delivered)]
                      for k, v in measured.items())
        if not matched:
            mismatches.append(str(wd.relative_to(RUN)))
        records.append(dict(case=name, suite=suite, repeat=rep, variant=version, matched=matched,
                            base=base, delivered=delivered, sha256=hashlib.sha256(cand.read_bytes()).hexdigest()))
    (HERE / "resynth.json").write_text(json.dumps(records, indent=2) + "\n")
    print(f"{len(originals)} distinct baselines, {len(records)} deliveries, mismatches: {mismatches}")
    assert not mismatches


if __name__ == "__main__":
    main()
