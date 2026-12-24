# RTL 自动优化评测报告 — `case6` (`LIFObuffer`)

- 最终交付状态：**`PASS`** (`PROVEN`, Trust Tier `1`)
- 证明范围 (`ProofScope`)：`unified_eval(sby:PASS, yosys_extra:PASS; unified:PASS, official:PASS)`
- 交付候选：`r1_cae5f7ed`（是否回退 Gold：`False`）
- 终止原因：`patience_exhausted(no_improve_streak=2)`
- Token 账本：Prompt `18008` / Completion `4194` / Total `22202`（估算 `¥0.06957`），耗时 `42.43s`

## 性能对比（Nangate45, `BUF_X1` / `load 10`）

| 指标 | Baseline (Gold) | Delivered (`optimized.v`) | 变化 |
| :--- | :---: | :---: | :---: |
| Area (µm²) | 256.158 | 254.562 | -0.62% |
| Delay (ps) | 304.14 | 290.12 | -4.61% |
| LTP Depth | 6 | 6 | +0.00% |
| Proxy Score `J` | 0.8000 | 0.78306 | -2.12% |

## 迭代轨迹摘要

- Round 1: strategy=`state_reg_pruning`, status=`BOUNDED_PASS(BEST_T2)`, area=254.562, delay=290.12, J=0.7831 — Accepted into ElitePool
- Round 2: strategy=`mux_tree_restructure`, status=`FAIL(SEQ_NEQ)`, area=None, delay=None, J=None — Global earliest mismatch at t=65 on ['FULL']: FULL gold=0 vs cand=1
- Round 3: strategy=`fsm_encoding_opt`, status=`FAIL(X_STATE_MISMATCH)`, area=None, delay=None, J=None — Formal counterexample found in l1_seq_4state_bmc

## FinalVerifier 终审与回滚记录

- `r1_cae5f7ed` (J=0.7831): passed=`True`, status=`PROVEN`, scope=`unified_eval(sby:PASS, yosys_extra:PASS; unified:PASS, official:PASS)`
