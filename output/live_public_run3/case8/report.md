# RTL 自动优化评测报告 — `case8` (`verified_radix2_div`)

- 最终交付状态：**`PASS`** (`PROVEN`, Trust Tier `1`)
- 证明范围 (`ProofScope`)：`unified_eval(sby:PASS; unified:PASS, official:PASS)`
- 交付候选：`r2_e7b8b457`（是否回退 Gold：`False`）
- 终止原因：`max_rounds_reached(5/5)`
- Token 账本：Prompt `29474` / Completion `7256` / Total `36730`（估算 `¥0.11700`），耗时 `243.44s`

## 性能对比（Nangate45, `BUF_X1` / `load 10`）

| 指标 | Baseline (Gold) | Delivered (`optimized.v`) | 变化 |
| :--- | :---: | :---: | :---: |
| Area (µm²) | 445.018 | 449.806 | +1.08% |
| Delay (ps) | 476.51 | 447.79 | -6.03% |
| LTP Depth | 11 | 11 | +0.00% |
| Proxy Score `J` | 0.8000 | 0.7873 | -1.59% |

## 迭代轨迹摘要

- Round 1: strategy=`state_reg_pruning`, status=`PROVEN(BEST)`, area=435.176, delay=475.54, J=0.7883 — Accepted into ElitePool
- Round 2: strategy=`carry_chain_prefix_tree`, status=`PROVEN(BEST)`, area=449.806, delay=447.79, J=0.7873 — Accepted into ElitePool
- Round 3: strategy=`control_data_decouple`, status=`FAIL(SEQ_NEQ)`, area=None, delay=None, J=None — SBY counterexample found (abc pdr)
- Round 4: strategy=`carry_select_precompute`, status=`PROVEN(POOL)`, area=449.54, delay=462.42, J=0.7962 — Accepted into ElitePool
- Round 5: strategy=`fsm_encoding_opt`, status=`FAIL(SEQ_NEQ)`, area=None, delay=None, J=None — SBY counterexample found (abc pdr)

## FinalVerifier 终审与回滚记录

- `r2_e7b8b457` (J=0.7873): passed=`True`, status=`PROVEN`, scope=`unified_eval(sby:PASS; unified:PASS, official:PASS)`
