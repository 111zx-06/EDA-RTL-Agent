# RTL 自动优化评测报告 — `case1` (`barrel_shifter`)

- 最终交付状态：**`PASS`** (`PROVEN`, Trust Tier `1`)
- 证明范围 (`ProofScope`)：`gold_baseline`
- 交付候选：`gold`（是否回退 Gold：`True`）
- 终止原因：`max_rounds_reached(3/3)`
- Token 账本：Prompt `5677` / Completion `2392` / Total `8069`（估算 `¥0.03049`），耗时 `41.16s`

## 性能对比（Nangate45, `BUF_X1` / `load 10`）

| 指标 | Baseline (Gold) | Delivered (`optimized.v`) | 变化 |
| :--- | :---: | :---: | :---: |
| Area (µm²) | 45.752 | 45.752 | +0.00% |
| Delay (ps) | 213.25 | 213.25 | +0.00% |
| LTP Depth | 5 | 5 | +0.00% |
| Proxy Score `J` | 0.8000 | 0.8 | +0.00% |

## 迭代轨迹摘要

- Round 1: strategy=`mux_tree_restructure`, status=`PROVEN(POOL)`, area=46.816, delay=213.02, J=0.8113 — Accepted into ElitePool
- Round 2: strategy=`safe_equiv_cleanup`, status=`DUPLICATE`, area=None, delay=None, J=None — Duplicate RTL hash 44456d2409
- Round 3: strategy=`resource_sharing_cse`, status=`PROVEN(DROP)`, area=45.752, delay=213.25, J=0.8 — Duplicate PPA fingerprint with gold
