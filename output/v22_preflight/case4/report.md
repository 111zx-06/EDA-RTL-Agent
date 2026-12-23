# RTL 自动优化评测报告 — `case4` (`div_16bit`)

- 最终交付状态：**`PASS`** (`PROVEN`, Trust Tier `1`)
- 证明范围 (`ProofScope`)：`unified_eval(sby:PASS, yosys_extra:PASS; unified:PASS, official:PASS)`
- 交付候选：`r2_0da934ee`（是否回退 Gold：`False`）
- 终止原因：`structural_search_complete`
- Token 账本：Prompt `0` / Completion `0` / Total `0`（估算 `¥0.00000`），耗时 `79.01s`

## 性能对比（Nangate45, `BUF_X1` / `load 10`）

| 指标 | Baseline (Gold) | Delivered (`optimized.v`) | 变化 |
| :--- | :---: | :---: | :---: |
| Area (µm²) | 840.56 | 734.692 | -12.59% |
| Delay (ps) | 2775.26 | 2824.03 | +1.76% |
| LTP Depth | 67 | 60 | -10.45% |
| Proxy Score `J` | 0.8000 | 0.7423 | -7.21% |

## 迭代轨迹摘要

- Round 1: strategy=`shared_mux`, status=`PROVEN(BEST)`, area=784.434, delay=2834.56, J=0.773 — Accepted into ElitePool
- Round 2: strategy=`shared_xor`, status=`PROVEN(BEST)`, area=734.692, delay=2824.03, J=0.7423 — Accepted into ElitePool

## FinalVerifier 终审与回滚记录

- `r2_0da934ee` (J=0.7423): passed=`True`, status=`PROVEN`, scope=`unified_eval(sby:PASS, yosys_extra:PASS; unified:PASS, official:PASS)`
