"""Replay one control-bit perturbation during a push on the archived LIFO RTL."""
import json
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))
from src.utils.config import AppConfig
from src.workflow.final_verifier import _verify_public_via_unified_eval

RTL = {"Gold": ROOT / "benchmarks/public/case6/rtl.v"}
for rep in (1, 2):
    for variant in ("V23", "V23P"):
        RTL[f"{variant}_r{rep}"] = (
            ROOT / f"output/v23p_live_paired/public/{rep}/{variant}/case6/optimized.v"
        )

TB = """
module tb;
    reg clk, en, rst, rw;
    wire empty, full;
    wire [3:0] dout;
    LIFObuffer dut(.clk(clk), .EN(en), .Rst(rst), .RW(rw), .dataIn(4'ha),
                   .EMPTY(empty), .FULL(full), .dataOut(dout));
    task tick;
        begin
            #5 clk = 1; #1;
            $display("%b %b %b", empty, full, dout);
            #4 clk = 0;
        end
    endtask
    initial begin
        clk = 0; en = 1; rst = 1; rw = 0;
        tick;
        rst = 0; PROBE;
        tick;
        en = 1; rst = 0; rw = 1;
        tick;
    end
endmodule
"""


def run():
    traces = {}
    diffs = {}
    with tempfile.TemporaryDirectory() as tmp:
        # Change only the enable predicate in an isolated diagnostic copy.
        trial = Path(tmp) / "trial.v"
        before = "if (EN) begin"
        after = "if (EN == 0) begin\n        end else begin"
        original = RTL["V23P_r1"].read_text()
        assert original.count(before) == 1
        trial.write_text(original.replace(before, after))
        ok, status, scope, row = _verify_public_via_unified_eval(
            "case6", trial, Path(tmp) / "eval", AppConfig(use_cache=False)
        )
        assert ok, (status, scope)
        metrics, base = row["candidate_metrics"], row["baseline_metrics"]
        j = 0.5 * metrics["area_um2"] / base["area_um2"] + 0.3 * metrics["delay_ps"] / base["delay_ps"]
        diagnosis = dict(source="V23P_r1", before=before, after=after, status=status, scope=scope,
                         area_um2=metrics["area_um2"], delay_ps=metrics["delay_ps"], score_j=j)
        print(diagnosis)
        for port, signal in (("EN", "en"), ("Rst", "rst"), ("RW", "rw")):
            for level in "01xz":
                test = f"{port}={level}"
                tb = TB.replace("PROBE", f"{signal} = 1'b{level}")
                (Path(tmp) / "tb.v").write_text(tb)
                rows = traces[test] = {}
                for tag, path in {**RTL, "trial": trial}.items():
                    subprocess.run(["iverilog", "-g2012", "-s", "tb", "-o", "test.vvp",
                                    "tb.v", str(path)], cwd=tmp, check=True)
                    rows[tag] = subprocess.check_output(
                        ["vvp", "test.vvp"], cwd=tmp, text=True
                    ).splitlines()
                    assert len(rows[tag]) == 3 and rows[tag][0] == "1 x 0000"
                diffs[test] = [k for k, v in rows.items() if v != rows["Gold"]]
                assert rows["trial"] == rows["Gold"]
                print(test, diffs[test])
    data = dict(columns=["EMPTY", "FULL", "dataOut"],
                cycles=["reset", "push 0xA with one changed control", "pop"],
                trial=diagnosis, mismatches=diffs, traces=traces)
    (HERE / "control_probe.json").write_text(json.dumps(data, indent=2) + "\n")


if __name__ == "__main__":
    run()
