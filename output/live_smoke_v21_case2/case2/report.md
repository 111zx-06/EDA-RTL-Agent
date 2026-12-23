# RTL 自动优化评测报告 — `case2` (`fp_rounding`)

- 最终交付状态：**`PASS`** (`PROVEN`, Trust Tier `1`)
- 证明范围 (`ProofScope`)：`unified_eval(sby:PASS, yosys_extra:PASS, eqy:PASS; unified:PASS, official:PASS)`
- 交付候选：`r1_62a2a01f`（是否回退 Gold：`False`）
- 终止原因：`output_token_budget_exhausted(32812/32000)`
- Token 账本：Prompt `10073` / Completion `32812` / Total `42885`（估算 `¥0.28264`），耗时 `278.48s`

## 性能对比（Nangate45, `BUF_X1` / `load 10`）

| 指标 | Baseline (Gold) | Delivered (`optimized.v`) | 变化 |
| :--- | :---: | :---: | :---: |
| Area (µm²) | 115.178 | 116.774 | +1.39% |
| Delay (ps) | 781.59 | 719.77 | -7.91% |
| LTP Depth | 12 | 11 | -8.33% |
| Proxy Score `J` | 0.8000 | 0.7832 | -2.10% |

## 迭代轨迹摘要

- Round 1: strategy=`control_data_decouple`, status=`PROVEN(BEST)`, area=116.774, delay=719.77, J=0.7832 — Accepted into ElitePool
- Round 2: strategy=`safe_equiv_cleanup`, status=`PROVEN(POOL)`, area=117.838, delay=712.15, J=0.7849 — Accepted into ElitePool

## FinalVerifier 终审与回滚记录

- `r1_62a2a01f` (J=0.7832): passed=`True`, status=`PROVEN`, scope=`unified_eval(sby:PASS, yosys_extra:PASS, eqy:PASS; unified:PASS, official:PASS)`
