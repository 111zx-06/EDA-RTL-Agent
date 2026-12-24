# RTL 自动优化评测报告 — `case6` (`LIFObuffer`)

- 最终交付状态：**`PASS`** (`PROVEN`, Trust Tier `1`)
- 证明范围 (`ProofScope`)：`unified_eval(sby:PASS, yosys_extra:PASS; unified:PASS, official:PASS)`
- 交付候选：`r3_83b90b2b`（是否回退 Gold：`False`）
- 终止原因：`max_rounds_reached(5/5)`
- Token 账本：Prompt `21975` / Completion `9658` / Total `31633`（估算 `¥0.12121`），耗时 `63.44s`

## 性能对比（Nangate45, `BUF_X1` / `load 10`）

| 指标 | Baseline (Gold) | Delivered (`optimized.v`) | 变化 |
| :--- | :---: | :---: | :---: |
| Area (µm²) | 256.158 | 250.572 | -2.18% |
| Delay (ps) | 304.14 | 296.72 | -2.44% |
| LTP Depth | 6 | 6 | +0.00% |
| Proxy Score `J` | 0.8000 | 0.78178 | -2.28% |

## 迭代轨迹摘要

- Round 1: strategy=`state_reg_pruning`, status=`FAIL(SEQ_NEQ)`, area=None, delay=None, J=None — Global earliest mismatch at t=65 on ['FULL']: FULL gold=0 vs cand=1
- Round 2: strategy=`mux_tree_restructure`, status=`PATCH_TRUNCATED`, area=None, delay=None, J=None — patch#1 finish=length: Truncated patch
- Round 3: strategy=`fsm_encoding_opt`, status=`BOUNDED_PASS(BEST_T2)`, area=250.572, delay=296.72, J=0.7818 — Accepted into ElitePool
- Round 4: strategy=`carry_chain_prefix_tree`, status=`PATCH_TRUNCATED`, area=None, delay=None, J=None — patch#1 finish=length: Truncated patch
- Round 5: strategy=`cond_arith_refactor`, status=`FAIL(X_STATE_MISMATCH)`, area=None, delay=None, J=None — Formal counterexample found in l1_seq_4state_bmc

## FinalVerifier 终审与回滚记录

- `r3_83b90b2b` (J=0.7818): passed=`True`, status=`PROVEN`, scope=`unified_eval(sby:PASS, yosys_extra:PASS; unified:PASS, official:PASS)`
