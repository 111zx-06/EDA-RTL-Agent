# RTL 自动优化评测报告 — `case8` (`verified_radix2_div`)

- 最终交付状态：**`PASS`** (`PROVEN`, Trust Tier `1`)
- 证明范围 (`ProofScope`)：`unified_eval(sby:PASS; unified:PASS, official:PASS)`
- 交付候选：`r3_0f5b6f7d`（是否回退 Gold：`False`）
- 终止原因：`max_rounds_reached(5/5)`
- Token 账本：Prompt `28647` / Completion `13016` / Total `41663`（估算 `¥0.16142`），耗时 `54.78s`

## 性能对比（Nangate45, `BUF_X1` / `load 10`）

| 指标 | Baseline (Gold) | Delivered (`optimized.v`) | 变化 |
| :--- | :---: | :---: | :---: |
| Area (µm²) | 445.018 | 430.92 | -3.17% |
| Delay (ps) | 476.51 | 442.92 | -7.05% |
| LTP Depth | 11 | 10 | -9.09% |
| Proxy Score `J` | 0.8000 | 0.76301 | -4.62% |

## 迭代轨迹摘要

- Round 1: strategy=`state_reg_pruning`, status=`PROVEN(BEST)`, area=443.422, delay=456.45, J=0.7856 — Accepted into ElitePool
- Round 2: strategy=`carry_chain_prefix_tree`, status=`PROVEN(BEST)`, area=443.688, delay=455.56, J=0.7853 — Accepted into ElitePool
- Round 3: strategy=`control_data_decouple`, status=`PROVEN(BEST)`, area=430.92, delay=442.92, J=0.763 — Accepted into ElitePool
- Round 4: strategy=`fsm_encoding_opt`, status=`PATCH_TRUNCATED`, area=None, delay=None, J=None — patch#2 finish=length: Truncated patch
- Round 5: strategy=`resource_sharing_cse`, status=`PATCH_TRUNCATED`, area=None, delay=None, J=None — patch#2 finish=length: Truncated patch

## FinalVerifier 终审与回滚记录

- `r3_0f5b6f7d` (J=0.763): passed=`True`, status=`PROVEN`, scope=`unified_eval(sby:PASS; unified:PASS, official:PASS)`
