# RTL 自动优化评测报告 — `case8` (`verified_radix2_div`)

- 最终交付状态：**`PASS`** (`PROVEN`, Trust Tier `1`)
- 证明范围 (`ProofScope`)：`unified_eval(sby:PASS; unified:PASS, official:PASS)`
- 交付候选：`r4_4222bf66`（是否回退 Gold：`False`）
- 终止原因：`max_rounds_reached(5/5)`
- Token 账本：Prompt `31302` / Completion `13518` / Total `44820`（估算 `¥0.17075`），耗时 `54.64s`

## 性能对比（Nangate45, `BUF_X1` / `load 10`）

| 指标 | Baseline (Gold) | Delivered (`optimized.v`) | 变化 |
| :--- | :---: | :---: | :---: |
| Area (µm²) | 445.018 | 438.368 | -1.49% |
| Delay (ps) | 476.51 | 460.18 | -3.43% |
| LTP Depth | 11 | 12 | +9.09% |
| Proxy Score `J` | 0.8000 | 0.78225 | -2.22% |

## 迭代轨迹摘要

- Round 1: strategy=`state_reg_pruning`, status=`PATCH_TRUNCATED`, area=None, delay=None, J=None — patch#1 finish=length: Truncated patch
- Round 2: strategy=`carry_chain_prefix_tree`, status=`PROVEN(BEST)`, area=449.806, delay=442.45, J=0.7839 — Accepted into ElitePool
- Round 3: strategy=`fsm_encoding_opt`, status=`PROVEN(POOL)`, area=439.698, delay=464.01, J=0.7862 — Accepted into ElitePool
- Round 4: strategy=`carry_select_precompute`, status=`PROVEN(BEST)`, area=438.368, delay=460.18, J=0.7823 — Accepted into ElitePool
- Round 5: strategy=`control_data_decouple`, status=`PROVEN(POOL)`, area=451.668, delay=506.1, J=0.8261 — Accepted into ElitePool

## FinalVerifier 终审与回滚记录

- `r4_4222bf66` (J=0.7823): passed=`True`, status=`PROVEN`, scope=`unified_eval(sby:PASS; unified:PASS, official:PASS)`
