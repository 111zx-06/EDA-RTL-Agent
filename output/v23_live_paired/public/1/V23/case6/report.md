# RTL 自动优化评测报告 — `case6` (`LIFObuffer`)

- 最终交付状态：**`PASS`** (`PROVEN`, Trust Tier `1`)
- 证明范围 (`ProofScope`)：`unified_eval(sby:PASS, yosys_extra:PASS; unified:PASS, official:PASS)`
- 交付候选：`r3_ea4b203a`（是否回退 Gold：`False`）
- 终止原因：`max_rounds_reached(5/5)`
- Token 账本：Prompt `27696` / Completion `8207` / Total `35903`（估算 `¥0.12105`），耗时 `69.51s`

## 性能对比（Nangate45, `BUF_X1` / `load 10`）

| 指标 | Baseline (Gold) | Delivered (`optimized.v`) | 变化 |
| :--- | :---: | :---: | :---: |
| Area (µm²) | 256.158 | 257.754 | +0.62% |
| Delay (ps) | 304.14 | 299.21 | -1.62% |
| LTP Depth | 6 | 6 | +0.00% |
| Proxy Score `J` | 0.8000 | 0.79825 | -0.22% |

## 迭代轨迹摘要

- Round 1: strategy=`state_reg_pruning`, status=`FAIL(X_STATE_MISMATCH)`, area=None, delay=None, J=None — Formal counterexample found in l1_seq_4state_bmc
- Round 2: strategy=`mux_tree_restructure`, status=`FAIL(X_STATE_MISMATCH)`, area=None, delay=None, J=None — Formal counterexample found in l1_seq_4state_bmc
- Round 3: strategy=`fsm_encoding_opt`, status=`BOUNDED_PASS(BEST_T2)`, area=257.754, delay=299.21, J=0.7983 — Accepted into ElitePool
- Round 4: strategy=`control_data_decouple`, status=`FAIL(X_STATE_MISMATCH)`, area=None, delay=None, J=None — Formal counterexample found in l1_seq_4state_bmc
- Round 5: strategy=`carry_chain_prefix_tree`, status=`BOUNDED_PASS(POOL)`, area=265.468, delay=332.4, J=0.846 — Accepted into ElitePool

## FinalVerifier 终审与回滚记录

- `r3_ea4b203a` (J=0.7983): passed=`True`, status=`PROVEN`, scope=`unified_eval(sby:PASS, yosys_extra:PASS; unified:PASS, official:PASS)`
