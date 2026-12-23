# RTL 自动优化评测报告 — `case1` (`barrel_shifter`)

- 最终交付状态：**`PASS`** (`PROVEN`, Trust Tier `1`)
- 证明范围 (`ProofScope`)：`unified_eval(sby:PASS, eqy:PASS; unified:PASS, official:PASS)`
- 交付候选：`r4_7b5b9367`（是否回退 Gold：`False`）
- 终止原因：`max_rounds_reached(4/4)`
- Token 账本：Prompt `10057` / Completion `2496` / Total `12553`（估算 `¥0.04008`），耗时 `26.80s`

## 性能对比（Nangate45, `BUF_X1` / `load 10`）

| 指标 | Baseline (Gold) | Delivered (`optimized.v`) | 变化 |
| :--- | :---: | :---: | :---: |
| Area (µm²) | 45.752 | 43.624 | -4.65% |
| Delay (ps) | 213.25 | 214.75 | +0.70% |
| LTP Depth | 5 | 5 | +0.00% |
| Proxy Score `J` | 0.8000 | 0.77885 | -2.64% |

## 迭代轨迹摘要

- Round 1: strategy=`mux_tree_restructure`, status=`PROVEN(POOL)`, area=46.816, delay=213.02, J=0.8113 — Accepted into ElitePool
- Round 2: strategy=`safe_equiv_cleanup`, status=`PROVEN(POOL)`, area=46.284, delay=215.6, J=0.8091 — Accepted into ElitePool
- Round 3: strategy=`resource_sharing_cse`, status=`PROVEN(POOL)`, area=46.55, delay=213.25, J=0.8087 — Accepted into ElitePool
- Round 4: strategy=`cond_arith_refactor`, status=`PROVEN(BEST)`, area=43.624, delay=214.75, J=0.7789 — Accepted into ElitePool

## FinalVerifier 终审与回滚记录

- `r4_7b5b9367` (J=0.7789): passed=`True`, status=`PROVEN`, scope=`unified_eval(sby:PASS, eqy:PASS; unified:PASS, official:PASS)`
