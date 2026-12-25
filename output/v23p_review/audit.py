"""Read-only audit of v23p_live_paired using archived metrics and fresh public replays."""
from collections import Counter, defaultdict
import csv
import hashlib
import json
from pathlib import Path
from statistics import mean
from xml.etree import ElementTree

here = Path(__file__).resolve().parent
root = here.parents[1]
live = root / "output/v23p_live_paired"
trees = {"V23": root / "output/v23_frozen_candidate", "V23P": root / "output/v23p_frozen_candidate"}


def read(p):
    return json.loads(p.read_text(encoding="utf-8"))


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def key(r):
    return tuple(r[x] for x in ("exp", "suite", "case", "repeat", "variant"))


manifest = read(live / "manifest.json")
batch = read(live / "results.json")
keys = [key(t) for t in manifest["tasks"]]
assert len(set(keys)) == len(keys) == 56 and Counter(keys) == Counter(map(key, batch["rows"]))
assert batch["complete"] and manifest["mode"] == "live"
assert all(sha(root / p) == h for p, h in manifest["locked"].items())
for version, tree in trees.items():
    snap = read(tree / "snapshot.json")
    assert manifest["sources"][version] == snap["legacy_src_digest"]
    for file, h in snap["files"].items():
        assert sha(tree / file) == h
        if version == "V23P":
            assert sha(root / file) == h
    print(version, len(snap["files"]), "snapshot files checked")
assert manifest["sources"]["V23"] == read(root / "output/v23_live_paired/manifest.json")["sources"]["V23"]
test = ElementTree.parse(root / "output/v23p_offline.xml").find("testsuite")
assert manifest["passed"] == int(test.get("tests")) == 94
assert not any(int(test.get(k)) for k in ("failures", "errors", "skipped"))

usage, pending, seen = defaultdict(Counter), {}, set()
for line in (live / "calls.jsonl").read_text().splitlines():
    entry = json.loads(line)
    req = entry["id"]
    if entry["op"] == "reserve":
        assert req not in seen and entry["meta"]["effort"] == "none"
        seen.add(req)
        pending[req] = entry
        continue
    assert entry["op"] == "settle"
    res = pending.pop(req)
    assert res["meta"]["model"] == entry["model"] == "deepseek-flash"
    p, c = entry["prompt_tokens"], entry["completion_tokens"]
    assert 2*p + 8*c == entry["cost"] <= res["cost"]
    usage[key(res["meta"])].update(calls=1, p=p, c=c, cost=entry["cost"], trunc=int(entry["finish"] == "length"))
assert not pending and set(usage) <= set(keys)
assert sum(u["cost"] for u in usage.values()) == batch["balance"]["spent"] <= batch["balance"]["cap"]
assert not batch["balance"]["reserved"] and not batch["balance"]["halted"]
print("Request count", len(seen), "locked files", len(manifest["locked"]))

public = {}
for rep in (1, 2):
    repeat = read(here / f"public_{rep}/summary.json")
    assert repeat["overall_verdict"] == "PASS"
    for item in repeat["cases"]:
        public[rep, item["id"]] = item
assert len(public) == 16
all_rows, bases = {}, {}
for task in batch["rows"]:
    exp, suite, cid, rep, ver = k = key(task)
    wd = live / suite / str(rep) / ver / cid
    s = read(wd / "summary.json")
    v, base = s["final_verdict"], s["baseline_metrics"]
    w = read(wd / "worker.json")
    assert Path(w["source"]) == trees[ver] and Path(w["evaluator"]) == trees[ver] / "scripts/unified_eval.py"
    assert not task["interrupted"] and not s["error_message"] and s["case_id"] == cid
    assert v["overall_status"] == base["status"] == "PASS"
    gold = task["gold"]
    assert gold == v["delivered_is_gold"] and v["score_j"] == task["score"]
    cand = wd / "optimized.v"
    assert sha(cand) == sha(Path(v["delivered_rtl_path"])), k
    if gold:
        assert v["delivered_cand_id"] == "gold" and v["proof_scope"] == "gold_baseline"
    else:
        path = Path(v["delivered_rtl_path"])
        assert path.parent == wd / "candidates" and path.suffix == ".v"
        assert path.stem in [v["delivered_cand_id"] + suffix for suffix in ("", "_p1", "_p2")]
    a, t, depth = ("area_um2", "delay_ps", "depth_ltp")
    values = tuple(base[x] for x in (a, t, depth))
    assert bases.setdefault(cid, values) == values
    area, delay, ltp = (v[x]/base[x] for x in (a, t, depth))
    j = 0.5*area + 0.3*delay
    assert abs(j-task["score"]) <= 0.00000501 and (j == 0.8 if gold else j < 0.8), k
    if suite == "public" and ver == "V23P":
        check = public[rep, cid]
        assert check["case_verdict"] == check["formal"]["status"] == check["sim"]["status"] == "PASS"
        assert all(check["sim"]["subchecks"][tb]["status"] == "PASS" for tb in ("official","unified"))
        for name, obj in (("baseline_metrics", base), ("candidate_metrics", v)):
            assert all(check[name][x] == obj[x] for x in (a, t, depth)), k
    u = usage[k]
    assert s["tokens"]["prompt_tokens"] == u["p"] and s["tokens"]["completion_tokens"] == u["c"], k
    assert task["tokens"] == u["p"] + u["c"] and task["elapsed"] == s["elapsed_seconds"]
    attempts = [r for r in v["attempts"] if r["passed"]]
    assert len(attempts) == int(not gold) and (gold or attempts[0]["cand_id"] == v["delivered_cand_id"])
    alt = attempts[0]["parameter_results"] if attempts else []
    if not gold and s["parameter_checks"]:
        assert [x["params"] for x in alt] == [x["params"] for x in s["parameter_checks"] if x["status"] == "valid"]
        assert alt and all(x["status"] == "PROVEN" for x in alt)
    checks = attempts[0].get("checks", {}) if attempts else {}
    local = [ev for ev in s.get("events", []) if ev.get("kind") == "attempt" and ev.get("local")]
    searches = [ev for ev in s.get("events", []) if ev.get("kind") == "attempt" and ev["strategy"].startswith("pareto_repair")]
    all_rows[k] = dict(suite=suite, case=cid, repeat=rep, version=ver, gold=gold,
        score=j, archive=task["score"], area_pct=100*(area-1), delay_pct=100*(delay-1),
        depth_pct=100*(ltp-1), both=int(area < 1 and delay < 1), tokens=task["tokens"],
        seconds=task["elapsed"], cost=u["cost"]/1e6, requests=u["calls"], calls=task["calls"],
        truncations=u["trunc"], rounds=s["rounds_executed"], reject=len(v["attempts"])-len(attempts),
        status="GOLD" if gold else v["verify_status"], alt=len(alt),
        seed_pass=sum(x["status"] == "SIM_PASS" for name, x in checks.items() if name.startswith("l2_sim_s")),
        pareto=len(searches), pareto_winner=any(ev["cand_id"] == v["delivered_cand_id"] for ev in searches),
        local=len(local), local_winner=any(ev["cand_id"] == v["delivered_cand_id"] for ev in local),
        candidate=v["delivered_cand_id"], sha256=sha(cand), scope=v["proof_scope"],
        stop=task["reason"], failures=json.dumps(task["failures"], separators=(",", ":")))
rows = list(all_rows.values())
with (live / "pairs.csv").open(newline="") as f:
    pairs = list(csv.DictReader(f))
comparisons = []
assert len(pairs) == len({(p["suite"], p["case"], p["repeat"]) for p in pairs}) == 28
for pair in pairs:
    d, v = [all_rows[pair["exp"], pair["suite"], pair["case"], int(pair["repeat"]), x] for x in ("V23", "V23P")]
    comparisons.append((d, v))
    assert pair["complete_pair"] == "True"
    for version, row in (("v23", d), ("v23p", v)):
        assert int(pair[f"{version}_tokens"]) == row["tokens"]
        assert float(pair[f"{version}_elapsed"]) == row["seconds"]
        assert pair[f"{version}_gold"] == str(row["gold"])
    for col, num in (("v23_j",d["score"]), ("v23p_j",v["score"]), ("delta_j",v["score"]-d["score"])):
        assert abs(float(pair[col])-num) < (0.00001001 if col == "delta_j" else 0.00000501), (pair["case"], col, num)
print("Max J error", max(abs(r["score"]-r["archive"]) for r in rows))
with (here / "deliveries.csv").open("w", newline="") as f:
    writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
for suite in ("public", "hidden_sim", "blind", "*"):
    for rep in ([0, 1, 2] if suite in ("public", "hidden_sim") else [0]):
        for ver in ("V23", "V23P"):
            sub = [r for r in rows if r["version"] == ver and (not rep or r["repeat"] == rep)
                   and (suite == "*" or r["suite"] == suite)]
            means = [round(mean(r[k] for r in sub), 7) for k in ("score","area_pct","delay_pct","depth_pct")]
            sums = [round(sum(r[k] for r in sub), 6) for k in
                    ("both","tokens","seconds","cost","requests","calls","truncations","rounds","alt","reject")]
            print(suite, rep, ver, means, sums, dict(Counter(r["status"] for r in sub)))
for cid in sorted(bases):
    v, d = ([r for r in rows if r["case"] == cid and r["version"] == ver] for ver in ("V23P", "V23"))
    print(cid, "V23P then V23", *(round(mean(r["score"] for r in sub), 6) for sub in (v, d)),
          "savings", *(round(sum(r[k] for r in d)-sum(r[k] for r in v), 3) for k in ("tokens","seconds")),
          "local", sum(r["local"] for r in v), sum(r["local_winner"] for r in v))
for suite in ("public", "hidden_sim", "blind", "*"):
    subset = [(d, v) for d, v in comparisons if suite == "*" or v["suite"] == suite]
    targets = [v for d, v in subset]
    deltas = [v["score"] - d["score"] for d, v in subset]
    print(suite, "W/T/L", sum(x<0 for x in deltas), deltas.count(0), sum(x>0 for x in deltas),
          "avg delta", mean(deltas), "Pareto trials and winners", sum(r["pareto"] for r in targets),
          sum(r["pareto_winner"] for r in targets), "local trials and winners",
          sum(r["local"] for r in targets), sum(r["local_winner"] for r in targets))
    if suite == "*":
        for name, sub in [
            ("Both PROVEN", [(d, v) for d, v in subset if d["status"] == v["status"] == "PROVEN"]),
            ("V23P kept Gold", [(d, v) for d, v in subset if v["gold"]]),
            ("V23P changed Gold", [(d, v) for d, v in subset if not v["gold"]]),
        ]:
            print(name, len(sub), "mean delta J", mean(v["score"] - d["score"] for d, v in sub),
                  "delta seconds", sum(v["seconds"] - d["seconds"] for d, v in sub))
