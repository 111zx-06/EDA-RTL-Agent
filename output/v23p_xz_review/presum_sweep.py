"""Compare width-relative carry splits after making the valid shift four-state safe."""
import json
from pathlib import Path
import sys
import tempfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))
from src.synthesis.evaluator import run_synthesis
from src.optimizer.structures import emit_structure
from src.utils.rtl_analyzer import analyze_rtl
from src.utils.config import AppConfig

cfg = AppConfig(use_cache=False)
gold = ROOT / "benchmarks/public/case7/rtl.v"
profile = analyze_rtl(gold, config=cfg)[0]
results = []
with tempfile.TemporaryDirectory() as tmp:
    work = Path(tmp)
    base = run_synthesis(gold, profile.top, work / "gold", config=cfg)[0]
    code = emit_structure(gold.read_text(), profile, "presum_blocks_trim", work, cfg)
    for split in ["rtlo_W / 3", "(rtlo_W + 2) / 3", "rtlo_W / 4"]:
        for inc in ["rtlo_W / 2 + 1", "rtlo_W / 2", "rtlo_W / 2 - 1", "rtlo_W * 2 / 3", "rtlo_W / 3"]:
            path = work / "test.v"
            text = code.replace("(rtlo_W / 3) : 1;", f"({split}) : 1;")
            text = text.replace("(rtlo_W * 2 / 3) : 1;", f"({inc}) : 1;")
            path.write_text(text)
            m = run_synthesis(path, profile.top, work / str(len(results)), config=cfg)[0]
            assert m.status == base.status == "PASS"
            j = 0.5 * m.area_um2 / base.area_um2 + 0.3 * m.delay_ps / base.delay_ps
            row = dict(split=split, inc=inc, area=m.area_um2, delay=m.delay_ps, score=j)
            results.append(row)
            print(row, flush=True)
            (HERE / "presum_sweep.json").write_text(json.dumps(results, indent=2) + "\n")
