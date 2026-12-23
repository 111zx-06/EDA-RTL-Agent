# RTL 自动优化评测报告 — `case6` (`LIFObuffer`)

- 最终交付状态：**`PASS`** (`PROVEN`, Trust Tier `1`)
- 证明范围 (`ProofScope`)：`unified_eval(sby:PASS, yosys_extra:PASS; unified:PASS, official:PASS)`
- 交付候选：`r4_6c28040f`（是否回退 Gold：`False`）
- 终止原因：`max_rounds_reached(5/5)`
- Token 账本：Prompt `20298` / Completion `6480` / Total `26778`（估算 `¥0.09244`），耗时 `86.10s`

## 性能对比（Nangate45, `BUF_X1` / `load 10`）

| 指标 | Baseline (Gold) | Delivered (`optimized.v`) | 变化 |
| :--- | :---: | :---: | :---: |
| Area (µm²) | 256.158 | 243.922 | -4.78% |
| Delay (ps) | 304.14 | 273.17 | -10.18% |
| LTP Depth | 6 | 7 | +16.67% |
| Proxy Score `J` | 0.8000 | 0.74557 | -6.80% |

## 迭代轨迹摘要

- Round 1: strategy=`state_reg_pruning`, status=`BOUNDED_PASS(POOL)`, area=265.202, delay=329.1, J=0.8423 — Accepted into ElitePool
- Round 2: strategy=`mux_tree_restructure`, status=`FAIL(X_STATE_MISMATCH)`, area=None, delay=None, J=None — Formal counterexample found in l1_seq_4state_bmc
- Round 3: strategy=`fsm_encoding_opt`, status=`BOUNDED_PASS(POOL)`, area=300.58, delay=290.0, J=0.8728 — Accepted into ElitePool
- Round 4: strategy=`carry_chain_prefix_tree`, status=`BOUNDED_PASS(DUP_PPA_RETRY)`, area=256.158, delay=304.14, J=0.8 — Duplicate PPA fingerprint with gold -> free anti-dup rewrite
- Round 4: strategy=`carry_chain_prefix_tree`, status=`BOUNDED_PASS(BEST_T2)`, area=243.922, delay=273.17, J=0.7456 — Accepted into ElitePool
- Round 5: strategy=`resource_sharing_cse`, status=`BOUNDED_PASS(POOL)`, area=242.06, delay=300.09, J=0.7685 — Accepted into ElitePool

## FinalVerifier 终审与回滚记录

- `r4_6c28040f` (J=0.7456): passed=`True`, status=`PROVEN`, scope=`unified_eval(sby:PASS, yosys_extra:PASS; unified:PASS, official:PASS)`
