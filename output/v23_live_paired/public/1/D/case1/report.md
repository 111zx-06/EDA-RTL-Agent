# RTL 自动优化评测报告 — `case1` (`barrel_shifter`)

- 最终交付状态：**`PASS`** (`PROVEN`, Trust Tier `1`)
- 证明范围 (`ProofScope`)：`unified_eval(sby:PASS, eqy:PASS; unified:PASS, official:PASS)`
- 交付候选：`r3_3d7ccd32`（是否回退 Gold：`False`）
- 终止原因：`max_rounds_reached(4/4)`
- Token 账本：Prompt `8280` / Completion `2694` / Total `10974`（估算 `¥0.03811`），耗时 `22.66s`

## 性能对比（Nangate45, `BUF_X1` / `load 10`）

| 指标 | Baseline (Gold) | Delivered (`optimized.v`) | 变化 |
| :--- | :---: | :---: | :---: |
| Area (µm²) | 45.752 | 43.624 | -4.65% |
| Delay (ps) | 213.25 | 214.26 | +0.47% |
| LTP Depth | 5 | 5 | +0.00% |
| Proxy Score `J` | 0.8000 | 0.77817 | -2.73% |

## 迭代轨迹摘要

- Round 1: strategy=`mux_tree_restructure`, status=`PROVEN(POOL)`, area=46.816, delay=213.02, J=0.8113 — Accepted into ElitePool
- Round 2: strategy=`safe_equiv_cleanup`, status=`PROVEN(BEST)`, area=44.688, delay=214.26, J=0.7898 — Accepted into ElitePool
- Round 3: strategy=`boolean_algebra_simplify`, status=`PROVEN(BEST)`, area=43.624, delay=214.26, J=0.7782 — Accepted into ElitePool
- Round 4: strategy=`bitwidth_pruning`, status=`PROVEN(POOL)`, area=59.318, delay=206.18, J=0.9383 — Accepted into ElitePool

## FinalVerifier 终审与回滚记录

- `r3_3d7ccd32` (J=0.7782): passed=`True`, status=`PROVEN`, scope=`unified_eval(sby:PASS, eqy:PASS; unified:PASS, official:PASS)`
