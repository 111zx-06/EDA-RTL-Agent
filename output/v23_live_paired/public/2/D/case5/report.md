# RTL 自动优化评测报告 — `case5` (`verified_accu`)

- 最终交付状态：**`PASS`** (`PROVEN`, Trust Tier `1`)
- 证明范围 (`ProofScope`)：`unified_eval(sby:PASS; unified:PASS, official:PASS)`
- 交付候选：`r1_b51aeb76`（是否回退 Gold：`False`）
- 终止原因：`max_rounds_reached(5/5)`
- Token 账本：Prompt `19025` / Completion `5214` / Total `24239`（估算 `¥0.07976`），耗时 `38.09s`

## 性能对比（Nangate45, `BUF_X1` / `load 10`）

| 指标 | Baseline (Gold) | Delivered (`optimized.v`) | 变化 |
| :--- | :---: | :---: | :---: |
| Area (µm²) | 172.634 | 162.526 | -5.86% |
| Delay (ps) | 361.95 | 370.02 | +2.23% |
| LTP Depth | 10 | 10 | +0.00% |
| Proxy Score `J` | 0.8000 | 0.77741 | -2.82% |

## 迭代轨迹摘要

- Round 1: strategy=`state_reg_pruning`, status=`PROVEN(BEST)`, area=162.526, delay=370.02, J=0.7774 — Accepted into ElitePool
- Round 2: strategy=`carry_chain_prefix_tree`, status=`PROVEN(POOL)`, area=199.234, delay=387.0, J=0.8978 — Accepted into ElitePool
- Round 3: strategy=`fsm_encoding_opt`, status=`PROVEN(POOL)`, area=176.358, delay=342.74, J=0.7949 — Accepted into ElitePool
- Round 4: strategy=`carry_select_precompute`, status=`PROVEN(POOL)`, area=183.008, delay=470.79, J=0.9203 — Accepted into ElitePool
- Round 5: strategy=`resource_sharing_cse`, status=`PROVEN(DUP_PPA_RETRY)`, area=162.526, delay=370.02, J=0.7774 — Duplicate PPA fingerprint with r1_b51aeb76 -> free anti-dup rewrite
- Round 5: strategy=`resource_sharing_cse`, status=`PROVEN(POOL)`, area=179.816, delay=391.63, J=0.8454 — Accepted into ElitePool

## FinalVerifier 终审与回滚记录

- `r1_b51aeb76` (J=0.7774): passed=`True`, status=`PROVEN`, scope=`unified_eval(sby:PASS; unified:PASS, official:PASS)`
