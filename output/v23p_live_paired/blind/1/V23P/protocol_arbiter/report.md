# RTL 自动优化评测报告 — `protocol_arbiter` (`protocol_arbiter`)

- 最终交付状态：**`PASS`** (`PROVEN`, Trust Tier `1`)
- 证明范围 (`ProofScope`)：`gold_baseline`
- 交付候选：`gold`（是否回退 Gold：`True`）
- 终止原因：`patience_exhausted(no_improve_streak=3)`
- Token 账本：Prompt `53149` / Completion `13285` / Total `66434`（估算 `¥0.21258`），耗时 `54.06s`

## 性能对比（Nangate45, `BUF_X1` / `load 10`）

| 指标 | Baseline (Gold) | Delivered (`optimized.v`) | 变化 |
| :--- | :---: | :---: | :---: |
| Area (µm²) | 389.424 | 389.424 | +0.00% |
| Delay (ps) | 383.98 | 383.98 | +0.00% |
| LTP Depth | 9 | 9 | +0.00% |
| Proxy Score `J` | 0.8000 | 0.8 | +0.00% |

## 迭代轨迹摘要

- Round 1: strategy=`resource_sharing_cse`, status=`FAIL(X_STATE_MISMATCH)`, area=None, delay=None, J=None — Formal counterexample found in l1_seq_4state_bmc
- Round 2: strategy=`mux_tree_restructure`, status=`BOUNDED_PASS(POOL)`, area=388.094, delay=584.2, J=0.9547 — Accepted into ElitePool
- Round 3: strategy=`cond_arith_refactor`, status=`FAIL(X_STATE_MISMATCH)`, area=None, delay=None, J=None — Formal counterexample found in l1_seq_4state_bmc
- Round 4: strategy=`safe_equiv_cleanup`, status=`FAIL(X_STATE_MISMATCH)`, area=None, delay=None, J=None — Formal counterexample found in l1_seq_4state_bmc
