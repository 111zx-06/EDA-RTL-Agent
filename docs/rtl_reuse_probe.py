"""Read-only checks for rtl_reuse_audit.md. Run from the EDA root with PYTHONPATH=."""

import hashlib
import json
import re
from collections import Counter
from pathlib import Path
from statistics import fmean, pvariance

from src.optimizer.patcher import valid_local_change
from src.synthesis.bottleneck import _ABC_ROW_RE, _parse_abc_critical_path


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def probe_controls():
    source = "wire [7:0] a, b, y;\nassign y = a + b;\n"
    positive = valid_local_change(source, source.replace("a + b", "(a + b)"))
    negative = valid_local_change(source, source.replace("a + b", "a + 1"))
    if not positive or negative:
        raise AssertionError((positive, negative))
    print("patch controls", positive, negative)


def probe_xz():
    # A synthetic arithmetic identity, with both outputs sized identically.
    import subprocess
    from tempfile import TemporaryDirectory

    example = """
module check;
  reg [3:0] x;
  wire [3:0] product = x * 4;
  wire [3:0] shifted = x << 2;
  integer k;
  initial begin
    for (k = 0; k < 16; k = k + 1) begin
      x = k; #1;
      if (product !== shifted) $fatal(1);
    end
    x = 4'b000x; #1;
    $display("X %b %b", product, shifted);
    x = 4'b000z; #1;
    $display("Z %b %b", product, shifted);
  end
endmodule
"""
    with TemporaryDirectory() as tmp:
        (Path(tmp) / "check.sv").write_text(example, encoding="ascii")
        subprocess.run(["iverilog", "-g2012", "-o", "check", "check.sv"], cwd=tmp, check=True)
        result = subprocess.run(["vvp", "check"], cwd=tmp, check=True,
                                capture_output=True, text=True)
        print(result.stdout.strip())



def probe_regions():
    files = sorted(Path("output/v24/m1-replay").glob("*/*/regions.json"))
    counts = Counter(designs=len(files))
    for file in files:
        writable = [r for r in read(file) if r["writable"]]
        if not writable:
            continue
        counts["with_regions"] += 1
        source = Path(read(file.with_name("trace.json"))["source"]).resolve()
        if not any(source.is_relative_to(Path(d).resolve()) for d in ("output", "tests/fixtures")):
            raise ValueError(source)
        data = source.read_bytes()
        for region in writable:
            if hashlib.sha256(data).hexdigest() != region["parent_hash"]:
                raise ValueError(f"Wrong source for {file}")
            lo, hi = region["begin"], region["end"]
            rhs = data[lo:hi]
            # Add only parentheses. This tests the patch filter, not equivalence.
            trial = data[:lo] + b"(" + rhs + b")" + data[hi:]
            ok = valid_local_change(data.decode(), trial.decode())
            counts["regions"] += 1
            counts["accepted"] += int(ok)
            print(file.parent.name, region["line"], rhs.decode(), ok)
    print("M1", dict(counts))


def abc_rows(log):
    # Single-block cross-check only. Never concatenate reports from several paths.
    if log.count("ABC: Start-point") != 1:
        return []
    path = _parse_abc_critical_path(log)
    rows = []
    for line in log.splitlines():
        m = _ABC_ROW_RE.search(line)
        if not m or m[1] == "0":
            continue
        cap = re.search(r"\bCout\s*=\s*([\d.]+)\s*ff", line)
        if not cap:
            return []
        rows.append((m[3], int(m[2]), float(cap[1]), float(m[5])))
    return rows if [r[0] for r in rows] == path["all_gates"] else []


def probe_runs():
    counts = Counter()
    gates = Counter()
    modes = Counter()
    for file in sorted(Path("output/v23p_live_xz").glob("*/*/V23P/*/pool_state.json")):
        pool = read(file)
        counts["runs"] += 1
        counts["first_repeat_designs"] += int(file.parents[2].name == "1")
        attempts = [e for e in read(file.with_name("summary.json"))["events"]
                    if e["kind"] == "attempt"]
        modes.update(e["mode"] for e in attempts)
        ordinary = [e for e in attempts if e["mode"] == "search" and not e["local"]
                    and not e["strategy"].startswith("pareto_repair_")]
        counts["ordinary_search"] += len(ordinary)
        counts["runs_with_search"] += bool(ordinary)
        live = [c for c in pool["candidates"].values()
                if not c["quarantined"] and not c["is_gold"]]
        if live:
            tier = min(c["trust_tier"] for c in live)
            best = [c for c in live if c["trust_tier"] == tier]
            counts["two_non_gold_best_tier"] += len(best) >= 2
            counts["two_distinct_J"] += len({c["score_j"] for c in best}) >= 2
        log = file.parent / "baseline_synth/gold.log"
        if not log.exists():
            continue
        rows = abc_rows(log.read_text(encoding="utf-8", errors="replace"))
        if rows:
            counts["full_abc"] += 1
            if file.parents[2].name == "1":
                counts["first_repeat_full_abc"] += 1
                gates.update(gate.split("_X")[0] for gate, *_ in rows)
    print("V23P", dict(counts), "modes", dict(modes))
    print("first repeat gates", gates.total(), dict(gates))
    print("five types", sum(gates[x] for x in ("AND2", "OR2", "INV", "XOR2", "MUX2")))
    sample = Path("output/v23p_live_xz/public/1/V23P/case6/baseline_synth/gold.log")
    if sample.exists():
        rows = abc_rows(sample.read_text(encoding="utf-8", errors="replace"))
        for name, values in zip(("fanout", "Cout_fF", "slew_ps"), list(zip(*rows))[1:]):
            print(name, sum(values), fmean(values), pvariance(values))


if __name__ == "__main__":
    probe_controls()
    probe_xz()
    probe_regions()
    probe_runs()
