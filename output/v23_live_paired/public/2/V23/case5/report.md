# RTL 自动优化评测报告 — `case5` (`verified_accu`)

- 最终交付状态：**`PASS`** (`PROVEN`, Trust Tier `1`)
- 证明范围 (`ProofScope`)：`unified_eval(sby:PASS; unified:PASS, official:PASS)`
- 交付候选：`r2_f8826019`（是否回退 Gold：`False`）
- 终止原因：`patience_exhausted(no_improve_streak=2)`
- Token 账本：Prompt `11386` / Completion `3514` / Total `14900`（估算 `¥0.05088`），耗时 `27.86s`

## 性能对比（Nangate45, `BUF_X1` / `load 10`）

| 指标 | Baseline (Gold) | Delivered (`optimized.v`) | 变化 |
| :--- | :---: | :---: | :---: |
| Area (µm²) | 172.634 | 162.526 | -5.86% |
| Delay (ps) | 361.95 | 370.02 | +2.23% |
| LTP Depth | 10 | 10 | +0.00% |
| Proxy Score `J` | 0.8000 | 0.77741 | -2.82% |

## 迭代轨迹摘要

- Round 1: strategy=`resource_sharing_cse`, status=`PROVEN(POOL)`, area=179.816, delay=391.63, J=0.8454 — Accepted into ElitePool
- Round 2: strategy=`control_data_decouple`, status=`PROVEN(DUP_PPA_RETRY)`, area=172.634, delay=361.95, J=0.8 — Duplicate PPA fingerprint with gold -> free anti-dup rewrite
- Round 2: strategy=`control_data_decouple`, status=`PROVEN(BEST)`, area=162.526, delay=370.02, J=0.7774 — Accepted into ElitePool
- Round 3: strategy=`state_reg_pruning`, status=`PROVEN(POOL)`, area=178.752, delay=471.19, J=0.9083 — Accepted into ElitePool
- Round 4: strategy=`fsm_encoding_opt`, status=`PROVEN(POOL)`, area=176.358, delay=342.74, J=0.7949 — Accepted into ElitePool

## FinalVerifier 终审与回滚记录

- `r2_f8826019` (J=0.7774): passed=`True`, status=`PROVEN`, scope=`unified_eval(sby:PASS; unified:PASS, official:PASS)`
