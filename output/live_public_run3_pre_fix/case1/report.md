# RTL 自动优化评测报告 — `case1` (`barrel_shifter`)

- 最终交付状态：**`PASS`** (`PROVEN`, Trust Tier `1`)
- 证明范围 (`ProofScope`)：`gold_baseline`
- 交付候选：`gold`（是否回退 Gold：`True`）
- 终止原因：`patience_exhausted(no_improve_streak=3)`
- Token 账本：Prompt `18040` / Completion `7484` / Total `25524`（估算 `¥0.09595`），耗时 `139.27s`

## 性能对比（Nangate45, `BUF_X1` / `load 10`）

| 指标 | Baseline (Gold) | Delivered (`optimized.v`) | 变化 |
| :--- | :---: | :---: | :---: |
| Area (µm²) | 45.752 | 45.752 | +0.00% |
| Delay (ps) | 213.25 | 213.25 | +0.00% |
| LTP Depth | 5 | 5 | +0.00% |
| Proxy Score `J` | 0.8000 | 0.8 | +0.00% |

## 迭代轨迹摘要

- Round 1: strategy=`mux_tree_restructure`, status=`PROVEN(DUP_PPA_RETRY)`, area=45.752, delay=213.25, J=0.8 — Duplicate PPA fingerprint with gold -> free anti-dup rewrite
- Round 1: strategy=`mux_tree_restructure`, status=`PROVEN(POOL)`, area=52.934, delay=219.79, J=0.8877 — Accepted into ElitePool
- Round 2: strategy=`safe_equiv_cleanup`, status=`PROVEN(POOL)`, area=59.318, delay=211.8, J=0.9462 — Accepted into ElitePool
- Round 3: strategy=`resource_sharing_cse`, status=`PROVEN(POOL)`, area=63.042, delay=207.6, J=0.981 — Accepted into ElitePool
