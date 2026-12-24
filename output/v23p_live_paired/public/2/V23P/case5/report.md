# RTL 自动优化评测报告 — `case5` (`verified_accu`)

- 最终交付状态：**`PASS`** (`PROVEN`, Trust Tier `1`)
- 证明范围 (`ProofScope`)：`unified_eval(sby:PASS; unified:PASS, official:PASS)`
- 交付候选：`r1_87b7eb65`（是否回退 Gold：`False`）
- 终止原因：`patience_exhausted(no_improve_streak=2)`
- Token 账本：Prompt `11408` / Completion `3419` / Total `14827`（估算 `¥0.05017`），耗时 `25.71s`

## 性能对比（Nangate45, `BUF_X1` / `load 10`）

| 指标 | Baseline (Gold) | Delivered (`optimized.v`) | 变化 |
| :--- | :---: | :---: | :---: |
| Area (µm²) | 172.634 | 160.93 | -6.78% |
| Delay (ps) | 361.95 | 395.6 | +9.30% |
| LTP Depth | 10 | 10 | +0.00% |
| Proxy Score `J` | 0.8000 | 0.79399 | -0.75% |

## 迭代轨迹摘要

- Round 1: strategy=`resource_sharing_cse`, status=`PROVEN(BEST)`, area=160.93, delay=395.6, J=0.794 — Accepted into ElitePool
- Round 2: strategy=`control_data_decouple`, status=`PROVEN(DUP_PPA_RETRY)`, area=172.634, delay=361.95, J=0.8 — Duplicate PPA fingerprint with gold -> free anti-dup rewrite
- Round 2: strategy=`control_data_decouple`, status=`PROVEN(POOL)`, area=176.358, delay=342.74, J=0.7949 — Accepted into ElitePool
- Round 3: strategy=`pareto_repair_delay`, status=`PROVEN(POOL)`, area=173.432, delay=370.1, J=0.8091 — Accepted into ElitePool
- Round 4: strategy=`state_reg_pruning`, status=`PROVEN(POOL)`, area=179.816, delay=391.63, J=0.8454 — Accepted into ElitePool

## FinalVerifier 终审与回滚记录

- `r1_87b7eb65` (J=0.794): passed=`True`, status=`PROVEN`, scope=`unified_eval(sby:PASS; unified:PASS, official:PASS)`
