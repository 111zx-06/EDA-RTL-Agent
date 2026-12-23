# RTL 自动优化评测报告 — `case8` (`verified_radix2_div`)

- 最终交付状态：**`PASS`** (`PROVEN`, Trust Tier `1`)
- 证明范围 (`ProofScope`)：`unified_eval(sby:PASS; unified:PASS, official:PASS)`
- 交付候选：`r3_d9debc7e`（是否回退 Gold：`False`）
- 终止原因：`max_rounds_reached(5/5)`
- Token 账本：Prompt `26957` / Completion `10069` / Total `37026`（估算 `¥0.13447`），耗时 `83.34s`

## 性能对比（Nangate45, `BUF_X1` / `load 10`）

| 指标 | Baseline (Gold) | Delivered (`optimized.v`) | 变化 |
| :--- | :---: | :---: | :---: |
| Area (µm²) | 445.018 | 449.806 | +1.08% |
| Delay (ps) | 476.51 | 421.21 | -11.61% |
| LTP Depth | 11 | 9 | -18.18% |
| Proxy Score `J` | 0.8000 | 0.77056 | -3.68% |

## 迭代轨迹摘要

- Round 1: strategy=`state_reg_pruning`, status=`PROVEN(BEST)`, area=435.442, delay=475.55, J=0.7886 — Accepted into ElitePool
- Round 2: strategy=`carry_chain_prefix_tree`, status=`PROVEN(POOL)`, area=454.86, delay=453.83, J=0.7968 — Accepted into ElitePool
- Round 3: strategy=`fsm_encoding_opt`, status=`PROVEN(BEST)`, area=449.806, delay=421.21, J=0.7706 — Accepted into ElitePool
- Round 4: strategy=`carry_select_precompute`, status=`PROVEN(POOL)`, area=442.89, delay=467.05, J=0.7916 — Accepted into ElitePool
- Round 5: strategy=`resource_sharing_cse`, status=`PROVEN(DUP_PPA_RETRY)`, area=445.018, delay=476.51, J=0.8 — Duplicate PPA fingerprint with gold -> free anti-dup rewrite
- Round 5: strategy=`resource_sharing_cse`, status=`PROVEN(POOL)`, area=433.314, delay=514.06, J=0.8105 — Accepted into ElitePool

## FinalVerifier 终审与回滚记录

- `r3_d9debc7e` (J=0.7706): passed=`True`, status=`PROVEN`, scope=`unified_eval(sby:PASS; unified:PASS, official:PASS)`
