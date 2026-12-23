# RTL 自动优化评测报告 — `case6` (`LIFObuffer`)

- 最终交付状态：**`PASS`** (`PROVEN`, Trust Tier `1`)
- 证明范围 (`ProofScope`)：`unified_eval(sby:PASS, yosys_extra:PASS; unified:PASS, official:PASS)`
- 交付候选：`r4_65e0ca68`（是否回退 Gold：`False`）
- 终止原因：`max_rounds_reached(5/5)`
- Token 账本：Prompt `15643` / Completion `6250` / Total `21893`（估算 `¥0.08129`），耗时 `287.83s`

## 性能对比（Nangate45, `BUF_X1` / `load 10`）

| 指标 | Baseline (Gold) | Delivered (`optimized.v`) | 变化 |
| :--- | :---: | :---: | :---: |
| Area (µm²) | 256.158 | 240.198 | -6.23% |
| Delay (ps) | 304.14 | 280.0 | -7.94% |
| LTP Depth | 6 | 7 | +16.67% |
| Proxy Score `J` | 0.8000 | 0.74504 | -6.87% |

## 迭代轨迹摘要

- Round 1: strategy=`state_reg_pruning`, status=`BOUNDED_PASS(BEST_T2)`, area=269.99, delay=262.44, J=0.7859 — Accepted into ElitePool
- Round 2: strategy=`mux_tree_restructure`, status=`BOUNDED_PASS(BEST_T2)`, area=246.848, delay=292.06, J=0.7699 — Accepted into ElitePool
- Round 3: strategy=`fsm_encoding_opt`, status=`BOUNDED_PASS(POOL)`, area=250.306, delay=285.51, J=0.7702 — Accepted into ElitePool
- Round 4: strategy=`resource_sharing_cse`, status=`BOUNDED_PASS(BEST_T2)`, area=240.198, delay=280.0, J=0.745 — Accepted into ElitePool
- Round 5: strategy=`cond_arith_refactor`, status=`BOUNDED_PASS(POOL)`, area=241.528, delay=282.08, J=0.7497 — Accepted into ElitePool

## FinalVerifier 终审与回滚记录

- `r4_65e0ca68` (J=0.745): passed=`True`, status=`PROVEN`, scope=`unified_eval(sby:PASS, yosys_extra:PASS; unified:PASS, official:PASS)`
