"""Supplemental Icarus simulation, outside the defined-input SAT domain."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))
from src.utils.config import AppConfig
from src.workflow.final_verifier import _verify_public_via_unified_eval

TB = """
module tb;
    reg [3:0] din;
    reg rw, en, rst, clk;
    wire empty, full;
    wire [3:0] dout;
    LIFObuffer u(.dataIn(din), .RW(rw), .EN(en), .Rst(rst), .clk(clk),
                 .EMPTY(empty), .FULL(full), .dataOut(dout));
    task tick;
        begin
            #5 clk = 1; #1;
            $display("%b %b %b", empty, full, dout);
            #4 clk = 0;
        end
    endtask
    initial begin
        clk = 0;
        #1 din = 4'ha; en = 1; rst = 1; rw = 0;
        tick;
        rst = 1'bPROBE;
        tick;
        rst = 0; rw = 1;
        tick;
        $finish;
    end
endmodule
"""
files = {"gold": ROOT / "benchmarks/public/case6/rtl.v"}
for repeat in (1, 2):
    for variant in ("D", "V23"):
        files[f"{variant}_r{repeat}"] = ROOT / f"output/v23_live_paired/public/{repeat}/{variant}/case6/optimized.v"
results = {}
with tempfile.TemporaryDirectory() as tmp:
    path = Path(tmp)
    source = files["V23_r1"].read_text()
    old, new = "end else begin", "end else if (Rst == 0) begin"
    assert source.count(old) == 1
    trial = path / "trial.v"
    trial.write_text(source.replace(old, new))
    files["trial"] = trial
    ok, status, scope, result = _verify_public_via_unified_eval(
        "case6", trial, path / "eval", AppConfig(use_cache=False))
    assert ok, (status, scope)
    metrics, base = result["candidate_metrics"], result["baseline_metrics"]
    j = 0.5 * metrics["area_um2"] / base["area_um2"] + 0.3 * metrics["delay_ps"] / base["delay_ps"]
    trial_info = dict(source="V23_r1", old=old, new=new, status=status, scope=scope,
                      metrics=metrics, score=j)
    for level in ("0", "1", "x", "z"):
        (path / "tb.v").write_text(TB.replace("PROBE", level))
        traces = results[level] = {}
        for tag, rtl in files.items():
            subprocess.run(["iverilog", "-g2012", "-s", "tb", "-o", "test.vvp", "tb.v", str(rtl)], cwd=path, check=True)
            lines = subprocess.check_output(["vvp", "test.vvp"], cwd=path, text=True).splitlines()
            traces[tag] = lines[:3]
            assert len(traces[tag]) == 3 and traces[tag][0] == "1 x 0000"
        if level in ("0", "1"):
            assert all(values == traces["gold"] for values in traces.values())
        assert traces["trial"] == traces["gold"]
report = dict(columns=["EMPTY", "FULL", "dataOut"], steps=["reset", "probe reset with push", "pop"],
              trial=trial_info, traces=results)
print(json.dumps(report, indent=2))
(HERE / "reset_probe.json").write_text(json.dumps(report, indent=2) + "\n")
