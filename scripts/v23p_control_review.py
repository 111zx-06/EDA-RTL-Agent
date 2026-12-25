"""Compare frozen deliveries under identical four-state stimuli, without model calls."""
import argparse
import json
import tempfile
from pathlib import Path

from scripts.v22_matrix import ROOT, inventory
from src.utils.config import AppConfig
from src.utils.rtl_analyzer import analyze_rtl
from src.verifier.sync_reset_guard import run_sync_reset_xz_guard


def review(run: Path, out: Path) -> None:
    tasks = json.loads((run / "results.json").read_text())["rows"]
    cases = inventory()
    checks = []
    for task in tasks:
        case, suite, version = task["case"], task["suite"], task["variant"]
        gold = (ROOT / "tests/fixtures/hidden_blind_v23" / f"{case}.v"
                if suite == "blind" else cases[case][1])
        wd = run / suite / str(task["repeat"]) / version / case
        profile, _ = analyze_rtl(gold)
        if not profile.is_sequential:
            continue
        summary = json.loads((wd / "summary.json").read_text())
        params = [None] + [r["params"] for r in summary.get("parameter_checks", []) if r["status"] == "valid"]
        for setting in params:
            with tempfile.TemporaryDirectory() as tmp:
                result = run_sync_reset_xz_guard(gold, wd / "optimized.v", profile,
                                                Path(tmp), AppConfig(use_cache=False), setting)
            row = dict(suite=suite, case=case, repeat=task["repeat"], variant=version,
                       gold=task["gold"], params=setting, status=result.status if result else "N/A",
                       scope=result.proof_scope if result else "", detail=result.detail if result else "",
                       window=result.extra.get("window_lines", []) if result else [])
            checks.append(row)
            if row["status"] != "SIM_PASS":
                print(version, case, task["repeat"], setting, row["status"], row["detail"], flush=True)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(checks, indent=2) + "\n", encoding="utf-8", newline="\n")
    print(f"{len(checks)} checks, {sum(r['status'] == 'SIM_PASS' for r in checks)} passed")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    review(args.run, args.out)
