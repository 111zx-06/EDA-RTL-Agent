# RTL 自动优化评测报告 — `case2` (`fp_rounding`)

- 最终交付状态：**`PASS`** (`PROVEN`, Trust Tier `1`)
- 证明范围 (`ProofScope`)：`unified_eval(sby:PASS, yosys_extra:PASS, eqy:PASS; unified:PASS, official:PASS)`
- 交付候选：`r1_cdf4ddab`（是否回退 Gold：`False`）
- 终止原因：`output_token_budget_exhausted(33737/32000)`
- Token 账本：Prompt `8100` / Completion `33737` / Total `41837`（估算 `¥0.28610`），耗时 `325.90s`

## 性能对比（Nangate45, `BUF_X1` / `load 10`）

| 指标 | Baseline (Gold) | Delivered (`optimized.v`) | 变化 |
| :--- | :---: | :---: | :---: |
| Area (µm²) | 115.178 | 143.906 | +24.94% |
| Delay (ps) | 781.59 | 386.99 | -50.49% |
| LTP Depth | 12 | 8 | -33.33% |
| Proxy Score `J` | 0.8000 | 0.77325 | -3.34% |

## 迭代轨迹摘要

- Round 1: strategy=`control_data_decouple`, status=`PROVEN(BEST)`, area=143.906, delay=386.99, J=0.7732 — Accepted into ElitePool
- Round 2: strategy=`safe_equiv_cleanup`, status=`PARSE_ERROR`, area=None, delay=None, J=None — finish=length | head=''

## FinalVerifier 终审与回滚记录

- `r1_cdf4ddab` (J=0.7732): passed=`True`, status=`PROVEN`, scope=`unified_eval(sby:PASS, yosys_extra:PASS, eqy:PASS; unified:PASS, official:PASS)`
