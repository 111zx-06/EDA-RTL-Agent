"""Cold, repeated simulation of archived candidates. No model or archived writes."""
import json
from pathlib import Path
from statistics import median
from tempfile import TemporaryDirectory

from src.utils.rtl_analyzer import analyze_rtl
from src.verifier.l2_sim import run_l2_simulation

if __name__ == "__main__":
    gold = Path("benchmarks/public/case3/rtl.v")
    profile = analyze_rtl(gold)[0]
    bad = Path("output/v22_live_full_ad_r1/public/1/D/case3/candidates/r3_ebcb8aee_p1.v")
    good = Path("output/v22_review/trial/case3/sensitivity.v")
    summary = {}
    for key, path in (("bad",bad),("fixed",good)):
        times = []
        for _ in range(20):
            with TemporaryDirectory() as td:
                result = run_l2_simulation(gold,path,profile,Path(td),random_cycles=64)
                if key == "bad":
                    assert result.status == "FAIL" and result.extra["first_diff_time"] == 0
                else:
                    assert result.status == "SIM_PASS"
                times.append(result.elapsed_s)
        summary[key] = dict(samples=times, median=median(times), p95=sorted(times)[18],
                            maximum=max(times), below=sum(t < .5 for t in times))
    print(json.dumps(summary))
