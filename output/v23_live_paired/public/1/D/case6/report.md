# RTL 自动优化评测报告 — `case6` (`LIFObuffer`)

- 最终交付状态：**`PASS`** (`PROVEN`, Trust Tier `1`)
- 证明范围 (`ProofScope`)：`unified_eval(sby:PASS, yosys_extra:PASS; unified:PASS, official:PASS)`
- 交付候选：`r4_39f6e1b1`（是否回退 Gold：`False`）
- 终止原因：`max_rounds_reached(5/5)`
- Token 账本：Prompt `20263` / Completion `5980` / Total `26243`（估算 `¥0.08837`），耗时 `53.36s`

## 性能对比（Nangate45, `BUF_X1` / `load 10`）

| 指标 | Baseline (Gold) | Delivered (`optimized.v`) | 变化 |
| :--- | :---: | :---: | :---: |
| Area (µm²) | 256.158 | 238.336 | -6.96% |
| Delay (ps) | 304.14 | 280.64 | -7.73% |
| LTP Depth | 6 | 7 | +16.67% |
| Proxy Score `J` | 0.8000 | 0.74203 | -7.25% |

## 迭代轨迹摘要

- Round 1: strategy=`state_reg_pruning`, status=`BOUNDED_PASS(BEST_T2)`, area=257.488, delay=293.93, J=0.7925 — Accepted into ElitePool
- Round 2: strategy=`mux_tree_restructure`, status=`FAIL(X_STATE_MISMATCH)`, area=None, delay=None, J=None — Formal counterexample found in l1_seq_4state_bmc
- Round 3: strategy=`fsm_encoding_opt`, status=`BOUNDED_PASS(BEST_T2)`, area=247.646, delay=283.41, J=0.7629 — Accepted into ElitePool
- Round 4: strategy=`resource_sharing_cse`, status=`BOUNDED_PASS(BEST_T2)`, area=238.336, delay=280.64, J=0.742 — Accepted into ElitePool
- Round 5: strategy=`cond_arith_refactor`, status=`BOUNDED_PASS(DROP)`, area=238.336, delay=280.64, J=0.742 — Duplicate normalized RTL hash

## FinalVerifier 终审与回滚记录

- `r4_39f6e1b1` (J=0.742): passed=`True`, status=`PROVEN`, scope=`unified_eval(sby:PASS, yosys_extra:PASS; unified:PASS, official:PASS)`
