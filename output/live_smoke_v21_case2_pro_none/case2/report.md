# RTL 自动优化评测报告 — `case2` (`fp_rounding`)

- 最终交付状态：**`PASS`** (`PROVEN`, Trust Tier `1`)
- 证明范围 (`ProofScope`)：`unified_eval(sby:PASS, yosys_extra:PASS, eqy:PASS; unified:PASS, official:PASS)`
- 交付候选：`r4_3c2bdcbb`（是否回退 Gold：`False`）
- 终止原因：`max_rounds_reached(4/4)`
- Token 账本：Prompt `15058` / Completion `3966` / Total `19024`（估算 `¥0.06184`），耗时 `139.89s`

## 性能对比（Nangate45, `BUF_X1` / `load 10`）

| 指标 | Baseline (Gold) | Delivered (`optimized.v`) | 变化 |
| :--- | :---: | :---: | :---: |
| Area (µm²) | 115.178 | 113.316 | -1.62% |
| Delay (ps) | 781.59 | 383.7 | -50.91% |
| LTP Depth | 12 | 7 | -41.67% |
| Proxy Score `J` | 0.8000 | 0.63919 | -20.10% |

## 迭代轨迹摘要

- Round 1: strategy=`control_data_decouple`, status=`PROVEN(BEST)`, area=126.084, delay=381.87, J=0.6939 — Accepted into ElitePool
- Round 2: strategy=`safe_equiv_cleanup`, status=`PROVEN(BEST)`, area=109.858, delay=543.6, J=0.6856 — Accepted into ElitePool
- Round 3: strategy=`mux_tree_restructure`, status=`PROVEN(POOL)`, area=127.68, delay=355.58, J=0.6908 — Accepted into ElitePool
- Round 4: strategy=`resource_sharing_cse`, status=`PROVEN(BEST)`, area=113.316, delay=383.7, J=0.6392 — Accepted into ElitePool

## FinalVerifier 终审与回滚记录

- `r4_3c2bdcbb` (J=0.6392): passed=`True`, status=`PROVEN`, scope=`unified_eval(sby:PASS, yosys_extra:PASS, eqy:PASS; unified:PASS, official:PASS)`
