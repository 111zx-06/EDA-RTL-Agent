# RTL 自动优化评测报告 — `case5` (`verified_accu`)

- 最终交付状态：**`PASS`** (`PROVEN`, Trust Tier `1`)
- 证明范围 (`ProofScope`)：`unified_eval(sby:PASS; unified:PASS, official:PASS)`
- 交付候选：`r1_74bbedf2`（是否回退 Gold：`False`）
- 终止原因：`patience_exhausted(no_improve_streak=2)`
- Token 账本：Prompt `11553` / Completion `3330` / Total `14883`（估算 `¥0.04975`），耗时 `27.02s`

## 性能对比（Nangate45, `BUF_X1` / `load 10`）

| 指标 | Baseline (Gold) | Delivered (`optimized.v`) | 变化 |
| :--- | :---: | :---: | :---: |
| Area (µm²) | 172.634 | 176.358 | +2.16% |
| Delay (ps) | 361.95 | 342.74 | -5.31% |
| LTP Depth | 10 | 10 | +0.00% |
| Proxy Score `J` | 0.8000 | 0.79486 | -0.64% |

## 迭代轨迹摘要

- Round 1: strategy=`resource_sharing_cse`, status=`PROVEN(BEST)`, area=176.358, delay=342.74, J=0.7949 — Accepted into ElitePool
- Round 2: strategy=`control_data_decouple`, status=`PROVEN(DUP_PPA_RETRY)`, area=176.358, delay=342.74, J=0.7949 — Duplicate PPA fingerprint with r1_74bbedf2 -> free anti-dup rewrite
- Round 2: strategy=`control_data_decouple`, status=`PROVEN(POOL)`, area=176.89, delay=371.11, J=0.8199 — Accepted into ElitePool
- Round 3: strategy=`state_reg_pruning`, status=`PROVEN(DUP_PPA_RETRY)`, area=172.634, delay=361.95, J=0.8 — Duplicate PPA fingerprint with gold -> free anti-dup rewrite
- Round 3: strategy=`state_reg_pruning`, status=`PROVEN(DROP)`, area=172.634, delay=361.95, J=0.8 — Duplicate PPA fingerprint with gold

## FinalVerifier 终审与回滚记录

- `r1_74bbedf2` (J=0.7949): passed=`True`, status=`PROVEN`, scope=`unified_eval(sby:PASS; unified:PASS, official:PASS)`
