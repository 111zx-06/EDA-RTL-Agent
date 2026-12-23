# RTL 自动优化评测报告 — `case3` (`fixed_point_subtractor`)

- 最终交付状态：**`PASS`** (`PROVEN`, Trust Tier `1`)
- 证明范围 (`ProofScope`)：`unified_eval(sby:PASS, eqy:PASS; unified:PASS, official:PASS)`
- 交付候选：`r3_6e61beab`（是否回退 Gold：`False`）
- 终止原因：`max_rounds_reached(4/4)`
- Token 账本：Prompt `16843` / Completion `4962` / Total `21805`（估算 `¥0.07338`），耗时 `39.51s`

## 性能对比（Nangate45, `BUF_X1` / `load 10`）

| 指标 | Baseline (Gold) | Delivered (`optimized.v`) | 变化 |
| :--- | :---: | :---: | :---: |
| Area (µm²) | 518.966 | 486.248 | -6.30% |
| Delay (ps) | 995.16 | 1085.97 | +9.13% |
| LTP Depth | 32 | 19 | -40.62% |
| Proxy Score `J` | 0.8000 | 0.79585 | -0.52% |

## 迭代轨迹摘要

- Round 1: strategy=`cmp_sub_fusion`, status=`PROVEN(BEST)`, area=517.104, delay=990.33, J=0.7967 — Accepted into ElitePool
- Round 2: strategy=`carry_chain_prefix_tree`, status=`PROVEN(POOL)`, area=411.502, delay=1419.67, J=0.8244 — Accepted into ElitePool
- Round 3: strategy=`pareto_repair_delay`, status=`PROVEN(BEST)`, area=486.248, delay=1085.97, J=0.7958 — Accepted into ElitePool
- Round 4: strategy=`control_data_decouple`, status=`PROVEN(POOL)`, area=401.128, delay=1556.42, J=0.8557 — Accepted into ElitePool

## FinalVerifier 终审与回滚记录

- `r3_6e61beab` (J=0.7958): passed=`True`, status=`PROVEN`, scope=`unified_eval(sby:PASS, eqy:PASS; unified:PASS, official:PASS)`
