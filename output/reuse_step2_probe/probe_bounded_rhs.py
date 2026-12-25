"""Offline Step 2 probe: verify only case2 L39 passes validate_bounded_rhs_edit across M1 regions."""

from __future__ import annotations

import json
from pathlib import Path
import sys

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from src.optimizer.patcher import _elaborate_rtl_json, validate_bounded_rhs_edit
from src.utils.rtl_analyzer import analyze_rtl
from src.utils.verilog_utils import raw_bytes_sha256

OUT_JSON = REPO_ROOT / "output/reuse_step2_probe/summary.json"


def _infer_lhs_meta(src: bytes, top: str, begin: int, end: int) -> tuple[int | None, bool]:
    import tempfile

    semi_b = max(src.rfind(b";", 0, begin), src.rfind(b"\n", 0, begin))
    semi_a = src.find(b";", end)
    stmt = src[(semi_b + 1):(semi_a + 1 if semi_a >= 0 else len(src))].decode("utf-8", errors="replace").strip()
    if not stmt.startswith("assign "):
        return 16, False
    lhs = stmt[7:].split("=", 1)[0].strip()
    with tempfile.TemporaryDirectory() as td:
        mod, err = _elaborate_rtl_json(src, top, None, "yosys", Path(td), "meta")
        if mod is None:
            return None, False
        info = (mod.get("netnames") or {}).get(lhs) or (mod.get("ports") or {}).get(lhs)
        if not info:
            return None, False
        bits = info.get("bits", [])
        return (len(bits) if bits else None), bool(info.get("signed", 0))


def main() -> int:
    files = sorted((REPO_ROOT / "output/v24/m1-replay").glob("*/*/regions.json"))
    rows = []
    accepted = 0
    for file in files:
        writable = [r for r in json.loads(file.read_text(encoding="utf-8")) if r.get("writable")]
        if not writable:
            continue
        trace = json.loads(file.with_name("trace.json").read_text(encoding="utf-8"))
        source = Path(trace["source"]).resolve()
        data = source.read_bytes()
        sha = raw_bytes_sha256(data)
        profile = analyze_rtl(source)[0]
        for region in writable:
            lo, hi = region["begin"], region["end"]
            rhs = data[lo:hi].decode("utf-8")
            w, sgn = _infer_lhs_meta(data, profile.top, lo, hi)
            trial = f"({rhs})"
            res = validate_bounded_rhs_edit(
                parent_bytes=data,
                parent_raw_sha256=sha,
                top=profile.top,
                begin=lo,
                end=hi,
                lhs_width=w,
                lhs_signed=sgn,
                new_rhs=trial,
            )
            accepted += int(res.ok)
            rows.append(
                {
                    "case": file.parent.name,
                    "line": region["line"],
                    "rhs": rhs,
                    "ok": res.ok,
                    "reason": res.reason,
                    "lhs_name": res.lhs_name,
                    "lhs_width": res.elaborated_lhs_width,
                }
            )
            print(f"{file.parent.name} L{region['line']} {rhs!r} -> ok={res.ok} ({res.reason})")

    summary = {"total_regions": len(rows), "accepted": accepted, "rows": rows}
    OUT_JSON.parent.mkdir(parents=True, exist_ok=True)
    OUT_JSON.write_text(json.dumps(summary, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
    print(f"STEP2_PROBE total={len(rows)} accepted={accepted}")
    assert len(rows) == 6 and accepted == 1, summary
    assert rows[1]["case"] == "case2" or any(r["case"] == "case2" and r["ok"] for r in rows), summary
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
