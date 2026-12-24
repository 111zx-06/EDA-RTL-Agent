# RTL 自动优化评测报告 — `case8` (`verified_radix2_div`)

- 最终交付状态：**`PASS`** (`PROVEN`, Trust Tier `1`)
- 证明范围 (`ProofScope`)：`unified_eval(sby:PASS; unified:PASS, official:PASS)`
- 交付候选：`r4_06e9a27e`（是否回退 Gold：`False`）
- 终止原因：`max_rounds_reached(5/5)`
- Token 账本：Prompt `18059` / Completion `8357` / Total `26416`（估算 `¥0.10297`），耗时 `38.05s`

## 性能对比（Nangate45, `BUF_X1` / `load 10`）

| 指标 | Baseline (Gold) | Delivered (`optimized.v`) | 变化 |
| :--- | :---: | :---: | :---: |
| Area (µm²) | 445.018 | 448.742 | +0.84% |
| Delay (ps) | 476.51 | 415.43 | -12.82% |
| LTP Depth | 11 | 12 | +9.09% |
| Proxy Score `J` | 0.8000 | 0.76573 | -4.28% |

## 迭代轨迹摘要

- Round 1: strategy=`state_reg_pruning`, status=`PROVEN(BEST)`, area=455.126, delay=437.58, J=0.7869 — Accepted into ElitePool
- Round 2: strategy=`carry_chain_prefix_tree`, status=`PROVEN(BEST)`, area=449.806, delay=442.45, J=0.7839 — Accepted into ElitePool
- Round 3: strategy=`control_data_decouple`, status=`PROVEN(POOL)`, area=447.146, delay=516.49, J=0.8276 — Accepted into ElitePool
- Round 4: strategy=`fsm_encoding_opt`, status=`PROVEN(BEST)`, area=448.742, delay=415.43, J=0.7657 — Accepted into ElitePool
- Round 5: strategy=`carry_select_precompute`, status=`PROVEN(POOL)`, area=443.422, delay=454.44, J=0.7843 — Accepted into ElitePool

## FinalVerifier 终审与回滚记录

- `r4_06e9a27e` (J=0.7657): passed=`True`, status=`PROVEN`, scope=`unified_eval(sby:PASS; unified:PASS, official:PASS)`
