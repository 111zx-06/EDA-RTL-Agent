# RTL 自动优化评测报告 — `case8` (`verified_radix2_div`)

- 最终交付状态：**`PASS`** (`PROVEN`, Trust Tier `1`)
- 证明范围 (`ProofScope`)：`unified_eval(sby:PASS; unified:PASS, official:PASS)`
- 交付候选：`r3_12e779d0`（是否回退 Gold：`False`）
- 终止原因：`max_rounds_reached(5/5)`
- Token 账本：Prompt `16797` / Completion `9325` / Total `26122`（估算 `¥0.10819`），耗时 `41.58s`

## 性能对比（Nangate45, `BUF_X1` / `load 10`）

| 指标 | Baseline (Gold) | Delivered (`optimized.v`) | 变化 |
| :--- | :---: | :---: | :---: |
| Area (µm²) | 445.018 | 450.604 | +1.26% |
| Delay (ps) | 476.51 | 408.95 | -14.18% |
| LTP Depth | 11 | 12 | +9.09% |
| Proxy Score `J` | 0.8000 | 0.76374 | -4.53% |

## 迭代轨迹摘要

- Round 1: strategy=`state_reg_pruning`, status=`PROVEN(POOL)`, area=445.018, delay=516.75, J=0.8253 — Accepted into ElitePool
- Round 2: strategy=`carry_chain_prefix_tree`, status=`PROVEN(POOL)`, area=436.24, delay=504.52, J=0.8078 — Accepted into ElitePool
- Round 3: strategy=`fsm_encoding_opt`, status=`PROVEN(BEST)`, area=450.604, delay=408.95, J=0.7637 — Accepted into ElitePool
- Round 4: strategy=`resource_sharing_cse`, status=`PROVEN(POOL)`, area=453.264, delay=457.36, J=0.7972 — Accepted into ElitePool
- Round 5: strategy=`carry_select_precompute`, status=`PROVEN(POOL)`, area=454.86, delay=461.64, J=0.8017 — Accepted into ElitePool

## FinalVerifier 终审与回滚记录

- `r3_12e779d0` (J=0.7637): passed=`True`, status=`PROVEN`, scope=`unified_eval(sby:PASS; unified:PASS, official:PASS)`
