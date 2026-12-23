# RTL 自动优化评测报告 — `case5` (`verified_accu`)

- 最终交付状态：**`PASS`** (`PROVEN`, Trust Tier `1`)
- 证明范围 (`ProofScope`)：`unified_eval(sby:PASS; unified:PASS, official:PASS)`
- 交付候选：`r2_9abc42fb`（是否回退 Gold：`False`）
- 终止原因：`max_rounds_reached(3/3)`
- Token 账本：Prompt `4583` / Completion `2380` / Total `6963`（估算 `¥0.02821`），耗时 `62.29s`

## 性能对比（Nangate45, `BUF_X1` / `load 10`）

| 指标 | Baseline (Gold) | Delivered (`optimized.v`) | 变化 |
| :--- | :---: | :---: | :---: |
| Area (µm²) | 172.634 | 176.358 | +2.16% |
| Delay (ps) | 361.95 | 342.74 | -5.31% |
| LTP Depth | 10 | 10 | +0.00% |
| Proxy Score `J` | 0.8000 | 0.79486 | -0.64% |

## 迭代轨迹摘要

- Round 1: strategy=`state_reg_pruning`, status=`PROVEN(DROP)`, area=172.634, delay=361.95, J=0.8 — Duplicate PPA fingerprint with gold
- Round 2: strategy=`fsm_encoding_opt`, status=`PROVEN(BEST)`, area=176.358, delay=342.74, J=0.7949 — Accepted into ElitePool
- Round 3: strategy=`carry_chain_prefix_tree`, status=`PROVEN(POOL)`, area=183.274, delay=388.33, J=0.8527 — Accepted into ElitePool

## FinalVerifier 终审与回滚记录

- `r2_9abc42fb` (J=0.7949): passed=`True`, status=`PROVEN`, scope=`unified_eval(sby:PASS; unified:PASS, official:PASS)`
