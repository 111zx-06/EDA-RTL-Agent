"""Additional k=12 test with up to 180s per candidate. Never changes the archived verdict."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import hashlib
import json
import tempfile

from replay import ROOT, HERE, live, cfg, analyze_rtl, _run_seq_bounded_4state


def run(rep):
    gold = ROOT / "tests/fixtures/hidden_sim/sim_h3.v"
    cand = live / "hidden_sim" / str(rep) / "V23/sim_h3/optimized.v"
    prof, _ = analyze_rtl(gold, config=cfg)
    with tempfile.TemporaryDirectory() as tmp:
        res = _run_seq_bounded_4state(gold, cand, prof, Path(tmp), None, 12, False, 180, cfg.yosys_bin)
        script = (Path(tmp) / (res.name + ".ys")).read_text()
        orig, = (cand.parent / "final_verify").glob("attempt_*/l1/seq_4state/l1_seq_4state_bmc.ys")
        archive = orig.read_text()
        for line in archive.splitlines():
            if line.startswith("read_verilog -sv "):
                old = Path(line.split()[-1])
                new = gold if old.name == gold.name else cand
                assert old.read_bytes() == new.read_bytes()
                archive = archive.replace(str(old), str(new))
        assert archive == script
        data = dict(repeat=rep, sha256=hashlib.sha256(cand.read_bytes()).hexdigest(),
                    same_script=True, status=res.status, seconds=res.elapsed_s,
                    scope=res.proof_scope, timeout=180, detail=res.detail)
        (HERE / f"sim_h3_k12_r{rep}.json").write_text(json.dumps(data, indent=2) + "\n")
        print(data, flush=True)


with ThreadPoolExecutor(max_workers=2) as ex:
    list(ex.map(run, (1, 2)))
