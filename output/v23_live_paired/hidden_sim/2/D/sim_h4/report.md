# RTL 自动优化评测报告 — `sim_h4` (`iter_gcd_unit`)

- 最终交付状态：**`PASS`** (`PROVEN`, Trust Tier `1`)
- 证明范围 (`ProofScope`)：`2state_post_reset_unbounded`
- 交付候选：`r2_075fb36d`（是否回退 Gold：`False`）
- 终止原因：`max_rounds_reached(5/5)`
- Token 账本：Prompt `14647` / Completion `6759` / Total `21406`（估算 `¥0.08337`），耗时 `37.65s`

## 性能对比（Nangate45, `BUF_X1` / `load 10`）

| 指标 | Baseline (Gold) | Delivered (`optimized.v`) | 变化 |
| :--- | :---: | :---: | :---: |
| Area (µm²) | 356.174 | 309.89 | -12.99% |
| Delay (ps) | 554.39 | 506.09 | -8.71% |
| LTP Depth | 11 | 12 | +9.09% |
| Proxy Score `J` | 0.8000 | 0.70889 | -11.39% |

## 迭代轨迹摘要

- Round 1: strategy=`cmp_sub_fusion`, status=`PROVEN(BEST)`, area=330.372, delay=454.38, J=0.7097 — Accepted into ElitePool
- Round 2: strategy=`carry_chain_prefix_tree`, status=`PROVEN(BEST)`, area=309.89, delay=506.09, J=0.7089 — Accepted into ElitePool
- Round 3: strategy=`control_data_decouple`, status=`PROVEN(POOL)`, area=337.554, delay=460.42, J=0.723 — Accepted into ElitePool
- Round 4: strategy=`state_reg_pruning`, status=`PROVEN(POOL)`, area=324.786, delay=472.31, J=0.7115 — Accepted into ElitePool
- Round 5: strategy=`carry_select_precompute`, status=`PROVEN(POOL)`, area=354.844, delay=489.9, J=0.7632 — Accepted into ElitePool

## FinalVerifier 终审与回滚记录

- `r2_075fb36d` (J=0.7089): passed=`True`, status=`PROVEN`, scope=`2state_post_reset_unbounded`
