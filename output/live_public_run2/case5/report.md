# RTL 自动优化评测报告 — `case5` (`verified_accu`)

- 最终交付状态：**`PASS`** (`PROVEN`, Trust Tier `1`)
- 证明范围 (`ProofScope`)：`gold_baseline`
- 交付候选：`gold`（是否回退 Gold：`True`）
- 终止原因：`patience_exhausted(no_improve_streak=3)`
- Token 账本：Prompt `4786` / Completion `1701` / Total `6487`（估算 `¥0.02318`），耗时 `63.57s`

## 性能对比（Nangate45, `BUF_X1` / `load 10`）

| 指标 | Baseline (Gold) | Delivered (`optimized.v`) | 变化 |
| :--- | :---: | :---: | :---: |
| Area (µm²) | 172.634 | 172.634 | +0.00% |
| Delay (ps) | 361.95 | 361.95 | +0.00% |
| LTP Depth | 10 | 10 | +0.00% |
| Proxy Score `J` | 0.8000 | 0.8 | +0.00% |

## 迭代轨迹摘要

- Round 1: strategy=`state_reg_pruning`, status=`PROVEN(DROP)`, area=172.634, delay=361.95, J=0.8 — Duplicate PPA fingerprint with gold
- Round 2: strategy=`fsm_encoding_opt`, status=`PROVEN(DROP)`, area=172.634, delay=361.95, J=0.8 — Duplicate PPA fingerprint with gold
- Round 3: strategy=`carry_chain_prefix_tree`, status=`PROVEN(POOL)`, area=181.412, delay=376.16, J=0.8372 — Accepted into ElitePool
