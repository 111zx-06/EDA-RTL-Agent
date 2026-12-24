"""WSL paired experiment. Run as python -m scripts.v23_matrix, default plan only."""
import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
import hashlib
import json
import os
from pathlib import Path
import signal
import subprocess
import sys
import threading
import time
import xml.etree.ElementTree as ET

from scripts.v22_matrix import ROOT, inventory, record, write
from scripts.v23_freeze import verify, signatures
from scripts.v23_ledger import Ledger, instrument

TREES = {"D": ROOT/"output/v23_frozen_d", "V23": ROOT/"output/v23_frozen_candidate"}
BLIND = ROOT/"tests/fixtures/hidden_blind_v23"
ENV = {"DEEPSEEK_"+k: "deepseek-flash" for k in ("MODEL","EXPLORE_MODEL","REVIEWER_MODEL")}
ENV.update(DEEPSEEK_REASONING_EFFORT="none",DEEPSEEK_EXPLORE_REASONING_EFFORT="none",
           DEEPSEEK_MAX_TOKENS="16384",INIT_BEAM_K="2")


def build_tasks(repeats, blind):
    tasks = []
    for exp, names, n in [("A", inventory(), repeats), ("B", blind, 1)]:
        for r in range(1,n+1):
            for i,cid in enumerate(names):
                for v in (("D","V23") if (i+r)%2 else ("V23","D")):
                    tasks.append(dict(exp=exp, suite=names[cid][0] if exp=="A" else "blind",
                                      case=cid, repeat=r, variant=v))
    return tasks


def directory(out,t):
    if t["exp"] == "C":
        return out/"planning"/str(t["repeat"])/("on" if t["plans"] else "off")/t["case"]
    return out/t["suite"]/str(t["repeat"])/t["variant"]/t["case"]


def worker(args):
    task = json.loads(args.worker)
    root = TREES[task["variant"]]
    sys.path.insert(0,str(root))
    from src.utils.config import REPO_ROOT,load_config
    from src.optimizer.llm_client import DeepSeekClient,MockLLMClient,LLMResponse
    from src.workflow.graph import run_optimization_case
    if REPO_ROOT != root:
        raise RuntimeError("Mixed imports")
    cfg = load_config(ROOT/".env")
    cfg.use_cache = False
    cfg.agent_variant = "D"
    cfg.model_plans = task.get("plans",False)
    cfg.techlib = root/"pdk/NangateOpenCellLibrary_typical.lib"
    os.environ["TECHLIB"] = str(cfg.techlib)
    os.environ.pop("VERILATOR_BIN",None)
    cid = task["case"]
    if task["suite"] == "blind":
        path, top = BLIND/(cid+".v"), None
    else:
        _, path, top = inventory()[cid]
        path = root/path.relative_to(ROOT)
    if args.mode == "live":
        client = DeepSeekClient(cfg)
        instrument(client, Ledger(args.out,args.max_cost_cny),task)
    else:
        client = MockLLMClient([LLMResponse(path.read_text(),0,0,0,"mock")])
    wd = directory(args.out,task)
    wd.mkdir(parents=True)
    write(wd/"worker.json",dict(source=str(root), evaluator=str(root/"scripts/unified_eval.py"),
                                model=cfg.deepseek_model, effort=cfg.deepseek_reasoning_effort))
    r = run_optimization_case(path,wd,cid,top,task["suite"]=="public",config=cfg,llm_client=client,
                              max_rounds=1 if args.mode=="mock" else None)
    return int(bool(r.get("error_message")))


def locked_inputs():
    paths = [*BLIND.glob("*.v"), *ROOT.glob("scripts/v23*.py"), *ROOT.glob("tests/*.py")]
    return {str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}


def offline_gate(xml):
    suite = ET.parse(xml).find("testsuite")
    ids = [t.get("name") for t in suite.findall("testcase")]
    if (len(ids)<=52 or "test_zero_hardcoding_in_src" not in ids
            or any(int(suite.get(k)) for k in ("failures","skipped","errors"))):
        raise ValueError("Offline regression incomplete")
    return len(ids)


def run(args):
    blind = sorted(p.stem for p in BLIND.glob("*.v"))
    if len(blind)!=4 or len(inventory())!=12:
        raise ValueError("Incomplete inventory")
    snapshots = {k:verify(p) for k,p in TREES.items()}
    if snapshots["V23"]["files"] != signatures(ROOT):
        raise ValueError("Current code differs from locked candidate")
    for path,digest in snapshots["D"]["files"].items():
        if not path.startswith("src/") and snapshots["V23"]["files"][path]!=digest:
            raise ValueError("Different shared input "+path)
    tasks = build_tasks(args.repeats,blind)
    out = args.out
    manifest = dict(mode=args.mode,tasks=tasks,jobs=args.jobs,config=ENV,max_cost_cny=args.max_cost_cny,
                    sources={k:m["legacy_src_digest"] for k,m in snapshots.items()},locked=locked_inputs())
    if args.mode=="live":
        from dotenv import dotenv_values
        if not (os.getenv("DEEPSEEK_API_KEY") or dotenv_values(ROOT/".env").get("DEEPSEEK_API_KEY")):
            raise ValueError("Missing API key")
        manifest["passed"] = offline_gate(args.offline)
        prior = json.loads((args.mock/"manifest.json").read_text())
        results = json.loads((args.mock/"results.json").read_text())
        if (prior["mode"]!="mock" or prior["locked"]!=manifest["locked"] or prior["sources"]!=manifest["sources"]
                or not results["complete"] or prior["tasks"]!=tasks):
            raise ValueError("Mock mismatch")
    out.mkdir(parents=True)
    write(out/"manifest.json",manifest)
    if args.mode == "plan":
        return 0
    ledger = Ledger(out,args.max_cost_cny)
    stop = threading.Event()
    lock = threading.Lock()
    rows = []
    start = time.monotonic()

    def save():
        balance = ledger.balance()
        complete = (len(rows)==len(tasks) and not any(r["interrupted"] for r in rows)
                    and not balance["reserved"] and not balance["halted"])
        write(out/"pending.json",dict(rows=rows,complete=complete,balance=balance,
                                       wall=round(time.monotonic()-start,3)))
        (out/"pending.json").replace(out/"results.json")
        return complete

    def pair(a,b):
        for t in (a,b):
            if stop.is_set() or ledger.balance()["halted"]:
                return
            cmd = [sys.executable,"-B","-m","scripts.v23_matrix","--mode",args.mode,"--worker",json.dumps(t),
                   "--out",str(out),"--max-cost-cny",str(args.max_cost_cny)]
            p = subprocess.Popen(cmd,cwd=ROOT,start_new_session=True)
            try:
                rc = p.wait(timeout=900)
            except subprocess.TimeoutExpired:
                os.killpg(p.pid,signal.SIGKILL)
                rc = p.wait()
            f = directory(out,t)/"summary.json"
            if f.is_file():
                summary = json.loads(f.read_text())
                row = record(t,summary)
                row.update(calls=summary["llm_calls_used"],reason=summary["stop_reason"])
                row["interrupted"] |= bool(rc)
            else:
                row = dict(t,interrupted=True,score=None,reason=f"worker_rc={rc}")
            if row["interrupted"]:
                stop.set()
            with lock:
                rows.append(row)
                save()
                print(len(rows),t,row["score"],row.get("reason"),ledger.balance(),flush=True)

    with ThreadPoolExecutor(args.jobs) as pool:
        futures = [pool.submit(pair,a,b) for a,b in zip(tasks[::2],tasks[1::2])]
        for f in as_completed(futures):
            try:
                f.result()
            except Exception:
                stop.set()
                raise
    completed = save()
    # Reserve the worst-case six L workloads before launching optional tests.
    if args.plans and completed and args.mode == "live":
        b = ledger.balance()
        if b["cap"] - b["spent"] >= 6 * (70_000*2 + 64_000*8):
            extra = [dict(case="case7", repeat=i, exp="C", suite="public", variant="V23", plans=on)
                     for i in range(1,4) for on in ([True,False] if i%2==0 else [False,True])]
            tasks.extend(extra)
            write(out/"manifest.json",manifest)
            with ThreadPoolExecutor(args.jobs) as pool:
                jobs = [pool.submit(pair,a,b) for a,b in zip(extra[::2],extra[1::2])]
                for j in jobs:
                    j.result()
            completed = save()
    return int(not completed)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out",type=Path,required=True)
    parser.add_argument("--mode",choices=["plan","mock","live"],default="plan")
    parser.add_argument("--jobs",type=int,default=3)
    parser.add_argument("--repeats",type=int,default=2)
    parser.add_argument("--max-cost-cny",type=float,default=10)
    parser.add_argument("--offline",type=Path,default=ROOT/"output/v23_offline.xml")
    parser.add_argument("--mock",type=Path,default=ROOT/"output/v23_mock")
    parser.add_argument("--worker",help=argparse.SUPPRESS)
    parser.add_argument("--plans", action="store_true", help="Consider C only if enough for all six runs")
    args=parser.parse_args()
    args.out=args.out.resolve()
    os.environ.update(ENV)
    os.environ.pop("VERILATOR_BIN",None)
    if not 0<args.max_cost_cny<=10 or args.repeats<2 or args.jobs<1:
        parser.error("Invalid limits")
    sys.exit(worker(args) if args.worker else run(args))
