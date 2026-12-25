"""Reconcile a paired batch with the original schedule and the common X/Z replay."""
import csv
import hashlib
import json
from collections import Counter, defaultdict
from pathlib import Path
from statistics import mean

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
RUN = ROOT / "output/v23p_live_xz"


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def key(task):
    return tuple(task[k] for k in ("suite", "case", "repeat", "variant"))


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def audit():
    manifest = read(RUN / "manifest.json")
    previous = read(ROOT / "output/v23p_live_paired/manifest.json")
    mock = read(ROOT / "output/v23p_mock_xz_release/manifest.json")
    batch = read(RUN / "results.json")
    assert batch["complete"] and manifest["mode"] == "live"
    for k in ("tasks", "config", "jobs", "repeats", "max_cost_cny", "agent_variant", "model_plans", "use_cache"):
        assert previous[k] == manifest[k] == mock[k], k
    assert previous["sources"]["V23"] == manifest["sources"]["V23"]
    assert manifest["sources"] == mock["sources"] and manifest["locked"] == mock["locked"]
    assert all(sha(ROOT / path) == h for path, h in manifest["locked"].items())
    trees = {v: Path(path) for v, path in manifest["trees"].items()}
    for v, tree in trees.items():
        snap = read(tree / "snapshot.json")
        assert snap["legacy_src_digest"] == manifest["sources"][v]
        for file, h in snap["files"].items():
            assert sha(tree / file) == h
            if v == "V23P" or not file.startswith("src/"):
                assert sha(ROOT / file) == h
    assert sha(trees["V23"] / "src/utils/config.py") == sha(trees["V23P"] / "src/utils/config.py")
    assert Counter(map(key, manifest["tasks"])) == Counter(map(key, batch["rows"]))
    assert len(set(map(key, batch["rows"]))) == 56
    pending, seen, usage = {}, set(), defaultdict(Counter)
    for line in (RUN / "calls.jsonl").read_text().splitlines():
        r = json.loads(line)
        uid = r["id"]
        if r["op"] == "reserve":
            assert uid not in seen
            seen.add(uid)
            pending[uid] = r
        else:
            assert r["op"] == "settle"
            request = pending.pop(uid)
            assert r["model"] == request["meta"]["model"] == "deepseek-flash"
            assert request["meta"]["effort"] == "none"
            p, c = r["prompt_tokens"], r["completion_tokens"]
            assert 2 * p + 8 * c == r["cost"] <= request["cost"]
            usage[key(request["meta"])].update(calls=1, prompt=p, completion=c, cost=r["cost"])
    bal = batch["balance"]
    assert not pending and not bal["reserved"] and not bal["halted"]
    assert sum(u["cost"] for u in usage.values()) == bal["spent"] <= bal["cap"] == 10_000_000
    probes = defaultdict(list)
    for test in read(HERE / "controls.json"):
        probes[key(test)].append(test)
    assert set(probes) <= set(map(key, batch["rows"]))
    deliveries, bases = {}, {}
    for task in batch["rows"]:
        k = key(task)
        suite, case, repeat, v = k
        wd = RUN / suite / str(repeat) / v / case
        worker = read(wd / "worker.json")
        assert Path(worker["source"]) == Path(worker["repo_root"]) == trees[v]
        assert Path(worker["evaluator"]) == trees[v] / "scripts/unified_eval.py"
        assert worker["init_beam_k"] == 2 and worker["max_tokens"] == 16384 and not worker["use_cache"]
        s = read(wd / "summary.json")
        b, f = s["baseline_metrics"], s["final_verdict"]
        assert not task["interrupted"] and task["rc"] == 0 and not s["error_message"]
        assert f["overall_status"] in {"PASS", "FALLBACK_GOLD"} and b["status"] == "PASS"
        assert task["gold"] == f["delivered_is_gold"]
        assert sha(wd / "optimized.v") == sha(Path(f["delivered_rtl_path"]))
        base = b["area_um2"], b["delay_ps"], b["depth_ltp"]
        assert bases.setdefault(case, base) == base
        a, d = f["area_um2"] / base[0], f["delay_ps"] / base[1]
        j = .5 * a + .3 * d
        assert abs(j - task["score"]) < .00000501 and (j == .8 if task["gold"] else j < .8)
        u = usage[k]
        assert task["tokens"] == u["prompt"] + u["completion"] and u["calls"] == task["calls"]
        assert u["prompt"] == s["tokens"]["prompt_tokens"] and u["completion"] == s["tokens"]["completion_tokens"]
        assert round(u["cost"] / 1e6, 5) == s["tokens"]["est_cost_cny"]
        checks = probes[k]
        if s["is_sequential"]:
            settings = [None] + [p["params"] for p in s["parameter_checks"] if p["status"] == "valid"]
            assert [t["params"] for t in checks] == settings
            assert all(t["gold"] == task["gold"] for t in checks)
            other = probes[suite, case, repeat, "V23P" if v == "V23" else "V23"]
            assert [(t["params"], t["scope"]) for t in checks] == [(t["params"], t["scope"]) for t in other]
        else:
            assert not checks
        statuses = {t["status"] for t in checks}
        assert statuses <= {"FAIL", "SIM_PASS"}, (k, statuses)
        failed = "FAIL" in statuses
        assert not (task["gold"] and failed)
        if v == "V23P" and checks and not task["gold"]:
            accepted = next(t for t in f["attempts"] if t["passed"])
            assert accepted["checks"]["sync_reset_xz_guard"]["status"] == "SIM_PASS"
        vetoes = {e["cand_hash"] for e in s["events"] if e["kind"] == "counterexample"
                  and e["checks"].get("sync_reset_xz_guard", [None])[0] == "FAIL"}
        deliveries[k] = dict(suite=suite, case=case, repeat=repeat, version=v, gold=task["gold"],
                             area_pct=100*(a-1), delay_pct=100*(d-1), j=j, control_checks=len(checks),
                             control_fail=failed, j_if_reverted=.8 if failed else j,
                             control_vetoes=len(vetoes), tokens=task["tokens"], seconds=task["elapsed"],
                             requests=u["calls"], cost_cny=u["cost"]/1e6, status=f["verify_status"],
                             sha256=sha(wd / "optimized.v"))
    pairs = list(csv.DictReader((RUN / "pairs.csv").read_text().splitlines()))
    assert len(pairs) == len({(p["suite"], p["case"], p["repeat"]) for p in pairs}) == 28
    for pair in pairs:
        assert pair["complete_pair"] == "True"
        for v in ("V23", "V23P"):
            row = deliveries[pair["suite"], pair["case"], int(pair["repeat"]), v]
            assert abs(row["j"] - float(pair[v.lower() + "_j"])) < .00000501
    return deliveries


def summarize(data):
    result = {}
    for suite, rep in (("public", 1), ("public", 2), ("public", 0), ("hidden_sim", 0),
                       ("blind", 0), ("all", 0)):
        keys = sorted(k[:3] for k in data if k[3] == "V23" and
                      (suite == "all" or suite == k[0]) and (not rep or rep == k[2]))
        if not keys:
            continue
        group = result[f"{suite}_{rep}"] = {}
        for v in ("V23", "V23P"):
            items = [data[k + (v,)] for k in keys]
            stats = group[v] = {metric: mean(r[metric] for r in items)
                                for metric in ("j", "j_if_reverted", "area_pct", "delay_pct")}
            stats.update({metric: round(sum(r[metric] for r in items), 6)
                          for metric in ("tokens", "seconds", "requests", "cost_cny", "control_checks",
                                         "control_fail", "control_vetoes")})
            stats.update(n=len(items), improved=sum(r["j"] < .8 for r in items),
                         improved_if_reverted=sum(r["j_if_reverted"] < .8 for r in items))
        for metric in ("j", "j_if_reverted"):
            deltas = [data[k + ("V23P",)][metric] - data[k + ("V23",)][metric] for k in keys]
            group[metric + "_wtl"] = [sum(x < -1e-6 for x in deltas), sum(abs(x) <= 1e-6 for x in deltas),
                                     sum(x > 1e-6 for x in deltas)]
    return result


if __name__ == "__main__":
    data = audit()
    with (HERE / "deliveries.csv").open("w", newline="") as fp:
        writer = csv.DictWriter(fp, fieldnames=list(next(iter(data.values()))), lineterminator="\n")
        writer.writeheader()
        writer.writerows(data[k] for k in sorted(data))
    stats = summarize(data)
    failed_pairs = {k[:3] for k, row in data.items() if row["control_fail"]}
    remaining = {k: r for k, r in data.items() if k[:3] not in failed_pairs}
    if remaining:
        stats["no_control_mismatch"] = summarize(remaining)["all_0"]
    (HERE / "summary.json").write_text(json.dumps(stats, indent=2) + "\n")
    print(stats["all_0"])
