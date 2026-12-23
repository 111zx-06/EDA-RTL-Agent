# RTL 自动优化评测报告 — `case8` (`verified_radix2_div`)

- 最终交付状态：**`PASS`** (`PROVEN`, Trust Tier `1`)
- 证明范围 (`ProofScope`)：`unified_eval(sby:PASS; unified:PASS, official:PASS)`
- 交付候选：`r3_c365c8bc`（是否回退 Gold：`False`）
- 终止原因：`low_marginal_gain_early_stop(streak=2)`
- Token 账本：Prompt `7185` / Completion `2719` / Total `9904`（估算 `¥0.03612`），耗时 `79.11s`

## 性能对比（Nangate45, `BUF_X1` / `load 10`）

| 指标 | Baseline (Gold) | Delivered (`optimized.v`) | 变化 |
| :--- | :---: | :---: | :---: |
| Area (µm²) | 445.018 | 443.688 | -0.30% |
| Delay (ps) | 476.51 | 475.86 | -0.14% |
| LTP Depth | 11 | 12 | +9.09% |
| Proxy Score `J` | 0.8000 | 0.7981 | -0.24% |

## 迭代轨迹摘要

- Round 1: strategy=`state_reg_pruning`, status=`PARSE_ERROR`, area=None, delay=None, J=None — No Verilog module block extracted
- Round 2: strategy=`fsm_encoding_opt`, status=`PROVEN(BEST)`, area=444.752, delay=475.86, J=0.7993 — Accepted into ElitePool
- Round 3: strategy=`resource_sharing_cse`, status=`PROVEN(BEST)`, area=443.688, delay=475.86, J=0.7981 — Accepted into ElitePool

## FinalVerifier 终审与回滚记录

- `r3_c365c8bc` (J=0.7981): passed=`True`, status=`PROVEN`, scope=`unified_eval(sby:PASS; unified:PASS, official:PASS)`
