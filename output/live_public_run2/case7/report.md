# RTL 自动优化评测报告 — `case7` (`verified_adder_64bit`)

- 最终交付状态：**`PASS`** (`PROVEN`, Trust Tier `1`)
- 证明范围 (`ProofScope`)：`gold_baseline`
- 交付候选：`gold`（是否回退 Gold：`True`）
- 终止原因：`patience_exhausted(no_improve_streak=3)`
- Token 账本：Prompt `17894` / Completion `7135` / Total `25029`（估算 `¥0.09287`），耗时 `137.45s`

## 性能对比（Nangate45, `BUF_X1` / `load 10`）

| 指标 | Baseline (Gold) | Delivered (`optimized.v`) | 变化 |
| :--- | :---: | :---: | :---: |
| Area (µm²) | 2498.804 | 2498.804 | +0.00% |
| Delay (ps) | 581.7 | 581.7 | +0.00% |
| LTP Depth | 18 | 18 | +0.00% |
| Proxy Score `J` | 0.8000 | 0.8 | +0.00% |

## 迭代轨迹摘要

- Round 1: strategy=`carry_chain_prefix_tree`, status=`PROVEN(POOL)`, area=2627.814, delay=624.83, J=0.8481 — Accepted into ElitePool
- Round 2: strategy=`carry_select_precompute`, status=`PROVEN(POOL)`, area=2657.872, delay=602.05, J=0.8423 — Accepted into ElitePool
- Round 3: strategy=`resource_sharing_cse`, status=`PROVEN(POOL)`, area=2542.694, delay=587.63, J=0.8118 — Accepted into ElitePool
