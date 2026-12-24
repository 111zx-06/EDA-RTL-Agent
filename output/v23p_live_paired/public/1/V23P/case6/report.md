# RTL 自动优化评测报告 — `case6` (`LIFObuffer`)

- 最终交付状态：**`PASS`** (`PROVEN`, Trust Tier `1`)
- 证明范围 (`ProofScope`)：`unified_eval(sby:PASS, yosys_extra:PASS; unified:PASS, official:PASS)`
- 交付候选：`r2_5bda9e2e`（是否回退 Gold：`False`）
- 终止原因：`patience_exhausted(no_improve_streak=2)`
- Token 账本：Prompt `20097` / Completion `5092` / Total `25189`（估算 `¥0.08093`），耗时 `61.75s`

## 性能对比（Nangate45, `BUF_X1` / `load 10`）

| 指标 | Baseline (Gold) | Delivered (`optimized.v`) | 变化 |
| :--- | :---: | :---: | :---: |
| Area (µm²) | 256.158 | 274.246 | +7.06% |
| Delay (ps) | 304.14 | 267.99 | -11.89% |
| LTP Depth | 6 | 7 | +16.67% |
| Proxy Score `J` | 0.8000 | 0.79965 | -0.04% |

## 迭代轨迹摘要

- Round 1: strategy=`state_reg_pruning`, status=`BOUNDED_PASS(POOL)`, area=260.148, delay=384.75, J=0.8873 — Accepted into ElitePool
- Round 2: strategy=`mux_tree_restructure`, status=`BOUNDED_PASS(BEST_T2)`, area=274.246, delay=267.99, J=0.7996 — Accepted into ElitePool
- Round 3: strategy=`control_data_decouple`, status=`FAIL(X_STATE_MISMATCH)`, area=None, delay=None, J=None — Formal counterexample found in l1_seq_4state_bmc
- Round 4: strategy=`fsm_encoding_opt`, status=`BOUNDED_PASS(POOL)`, area=245.518, delay=376.1, J=0.8502 — Accepted into ElitePool

## FinalVerifier 终审与回滚记录

- `r2_5bda9e2e` (J=0.7996): passed=`True`, status=`PROVEN`, scope=`unified_eval(sby:PASS, yosys_extra:PASS; unified:PASS, official:PASS)`
