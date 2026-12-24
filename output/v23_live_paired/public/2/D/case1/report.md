# RTL 自动优化评测报告 — `case1` (`barrel_shifter`)

- 最终交付状态：**`PASS`** (`PROVEN`, Trust Tier `1`)
- 证明范围 (`ProofScope`)：`unified_eval(sby:PASS, eqy:PASS; unified:PASS, official:PASS)`
- 交付候选：`r4_7d968e90`（是否回退 Gold：`False`）
- 终止原因：`max_rounds_reached(4/4)`
- Token 账本：Prompt `15517` / Completion `4039` / Total `19556`（估算 `¥0.06335`），耗时 `26.12s`

## 性能对比（Nangate45, `BUF_X1` / `load 10`）

| 指标 | Baseline (Gold) | Delivered (`optimized.v`) | 变化 |
| :--- | :---: | :---: | :---: |
| Area (µm²) | 45.752 | 44.156 | -3.49% |
| Delay (ps) | 213.25 | 214.26 | +0.47% |
| LTP Depth | 5 | 5 | +0.00% |
| Proxy Score `J` | 0.8000 | 0.78398 | -2.00% |

## 迭代轨迹摘要

- Round 1: strategy=`mux_tree_restructure`, status=`PROVEN(BEST)`, area=44.954, delay=215.7, J=0.7947 — Accepted into ElitePool
- Round 2: strategy=`safe_equiv_cleanup`, status=`PROVEN(POOL)`, area=45.752, delay=214.56, J=0.8018 — Accepted into ElitePool
- Round 3: strategy=`resource_sharing_cse`, status=`PROVEN(POOL)`, area=53.732, delay=191.54, J=0.8567 — Accepted into ElitePool
- Round 4: strategy=`cond_arith_refactor`, status=`PROVEN(BEST)`, area=44.156, delay=214.26, J=0.784 — Accepted into ElitePool

## FinalVerifier 终审与回滚记录

- `r4_7d968e90` (J=0.784): passed=`True`, status=`PROVEN`, scope=`unified_eval(sby:PASS, eqy:PASS; unified:PASS, official:PASS)`
