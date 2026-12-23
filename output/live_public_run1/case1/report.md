# RTL 自动优化评测报告 — `case1` (`barrel_shifter`)

- 最终交付状态：**`PASS`** (`PROVEN`, Trust Tier `1`)
- 证明范围 (`ProofScope`)：`unified_eval(sby:PASS, eqy:PASS; unified:PASS, official:PASS)`
- 交付候选：`r2_7d968e90`（是否回退 Gold：`False`）
- 终止原因：`max_rounds_reached(3/3)`
- Token 账本：Prompt `4790` / Completion `1613` / Total `6403`（估算 `¥0.02248`），耗时 `58.94s`

## 性能对比（Nangate45, `BUF_X1` / `load 10`）

| 指标 | Baseline (Gold) | Delivered (`optimized.v`) | 变化 |
| :--- | :---: | :---: | :---: |
| Area (µm²) | 45.752 | 44.156 | -3.49% |
| Delay (ps) | 213.25 | 214.26 | +0.47% |
| LTP Depth | 5 | 5 | +0.00% |
| Proxy Score `J` | 0.8000 | 0.78398 | -2.00% |

## 迭代轨迹摘要

- Round 1: strategy=`mux_tree_restructure`, status=`PROVEN(POOL)`, area=60.116, delay=215.54, J=0.9602 — Accepted into ElitePool
- Round 2: strategy=`safe_equiv_cleanup`, status=`PROVEN(BEST)`, area=44.156, delay=214.26, J=0.784 — Accepted into ElitePool
- Round 3: strategy=`boolean_algebra_simplify`, status=`PROVEN(POOL)`, area=46.55, delay=213.25, J=0.8087 — Accepted into ElitePool

## FinalVerifier 终审与回滚记录

- `r2_7d968e90` (J=0.784): passed=`True`, status=`PROVEN`, scope=`unified_eval(sby:PASS, eqy:PASS; unified:PASS, official:PASS)`
