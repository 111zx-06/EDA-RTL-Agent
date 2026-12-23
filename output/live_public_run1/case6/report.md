# RTL 自动优化评测报告 — `case6` (`LIFObuffer`)

- 最终交付状态：**`PASS`** (`PROVEN`, Trust Tier `1`)
- 证明范围 (`ProofScope`)：`unified_eval(sby:PASS, yosys_extra:PASS; unified:PASS, official:PASS)`
- 交付候选：`r3_6097c441`（是否回退 Gold：`False`）
- 终止原因：`patience_exhausted(no_improve_streak=3)`
- Token 账本：Prompt `6822` / Completion `3587` / Total `10409`（估算 `¥0.04234`），耗时 `140.53s`

## 性能对比（Nangate45, `BUF_X1` / `load 10`）

| 指标 | Baseline (Gold) | Delivered (`optimized.v`) | 变化 |
| :--- | :---: | :---: | :---: |
| Area (µm²) | 256.158 | 246.848 | -3.63% |
| Delay (ps) | 304.14 | 274.37 | -9.79% |
| LTP Depth | 6 | 6 | +0.00% |
| Proxy Score `J` | 0.8000 | 0.75246 | -5.94% |

## 迭代轨迹摘要

- Round 1: strategy=`state_reg_pruning`, status=`DUPLICATE`, area=None, delay=None, J=None — Duplicate RTL hash f7d6bb879a
- Round 2: strategy=`fsm_encoding_opt`, status=`FAIL(X_STATE_MISMATCH)`, area=None, delay=None, J=None — Formal counterexample found in l1_seq_4state_bmc
- Round 3: strategy=`carry_chain_prefix_tree`, status=`BOUNDED_PASS(POOL)`, area=246.848, delay=274.37, J=0.7525 — Accepted into ElitePool

## FinalVerifier 终审与回滚记录

- `r3_6097c441` (J=0.7525): passed=`True`, status=`PROVEN`, scope=`unified_eval(sby:PASS, yosys_extra:PASS; unified:PASS, official:PASS)`
