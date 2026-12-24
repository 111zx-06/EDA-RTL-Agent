"""Immutable, independently importable experiment trees with a byte inventory."""
import argparse
import hashlib
import json
from pathlib import Path
from scripts.v22_matrix import digest, inventory, ROOT


def files(root):
    paths = [*root.glob("src/**/*.py"), root / "scripts/unified_eval.py",
             root / "scripts/v22_matrix.py", root / "pdk/NangateOpenCellLibrary_typical.lib"]
    manifest = root / "benchmarks/unified/manifest.json"
    paths.append(manifest)
    for item in json.loads(manifest.read_text()):
        paths.extend(root / item[k] for k in ("gold_rtl", "unified_tb", "official_tb"))
        paths.extend(root / v for v in item["formal"].values() if isinstance(v, str) and v.startswith("benchmarks/"))
    paths.extend(root.glob("tests/fixtures/hidden_sim/sim_h*.v"))
    return sorted(set(paths))


def signatures(root):
    return {str(p.relative_to(root)): hashlib.sha256(p.read_bytes()).hexdigest() for p in files(root)}


def verify(dest):
    m = json.loads((dest / "snapshot.json").read_text())
    if m["files"] != signatures(dest):
        raise ValueError("Snapshot drift")
    return m


def freeze(root: Path, dest: Path, label: str) -> dict:
    dest.mkdir(parents=True, exist_ok=False)
    legacy = digest(root.glob("src/**/*.py"))
    inputs = {cid: digest([v[1]]) for cid, v in inventory().items()}
    if label == "v22d":
        archive = json.loads((root / "output/v22_live_full_ad_r1/manifest.json").read_text())
        if (legacy != archive["sources"]["D"] or inputs != archive["inputs"]
                or digest([root / "pdk/NangateOpenCellLibrary_typical.lib"]) != archive["techlib"]):
            raise ValueError("D sources or inputs differ from archive")
    m = dict(label=label, legacy_src_digest=legacy, inputs=inputs, files=signatures(root))
    for rel in m["files"]:
        p = dest / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes((root / rel).read_bytes())
    (dest / "snapshot.json").write_text(json.dumps(m, indent=2) + "\n")
    return verify(dest)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--label", required=True)
    a = parser.parse_args()
    print(freeze(ROOT, a.out, a.label)["legacy_src_digest"])
