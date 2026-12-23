# RTL 自动优化评测报告 — `case4` (`div_16bit`)

- 最终交付状态：**`PASS`** (`PROVEN`, Trust Tier `1`)
- 证明范围 (`ProofScope`)：`unified_eval(sby:PASS, yosys_extra:PASS; unified:PASS, official:PASS)`
- 交付候选：`r1_bfdfd5a6`（是否回退 Gold：`False`）
- 终止原因：`structural_search_complete`
- Token 账本：Prompt `0` / Completion `0` / Total `0`（估算 `¥0.00000`），耗时 `346.66s`

## 性能对比（Nangate45, `BUF_X1` / `load 10`）

| 指标 | Baseline (Gold) | Delivered (`optimized.v`) | 变化 |
| :--- | :---: | :---: | :---: |
| Area (µm²) | 840.56 | 792.148 | -5.76% |
| Delay (ps) | 2775.26 | 2640.0 | -4.87% |
| LTP Depth | 67 | 62 | -7.46% |
| Proxy Score `J` | 0.8000 | 0.75658 | -5.43% |

## 迭代轨迹摘要

- Round 1: strategy=`shared_mux`, status=`PROVEN(BEST)`, area=792.148, delay=2640.0, J=0.7566 — Accepted into ElitePool
- Round 2: strategy=`shared_xor`, status=`PROVEN(BEST)`, area=705.166, delay=2731.61, J=0.7147 — Accepted into ElitePool

## FinalVerifier 终审与回滚记录

- `r2_02478b88` (J=0.7147): passed=`False`, status=`TIMEOUT`, scope=`unified_eval_failed(verdict=TIMEOUT,flags=[])`
- `r1_bfdfd5a6` (J=0.7566): passed=`True`, status=`PROVEN`, scope=`unified_eval(sby:PASS, yosys_extra:PASS; unified:PASS, official:PASS)`
