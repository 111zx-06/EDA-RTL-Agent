# RTL 自动优化评测报告 — `protocol_arbiter` (`protocol_arbiter`)

- 最终交付状态：**`PASS`** (`BOUNDED_PASS`, Trust Tier `2`)
- 证明范围 (`ProofScope`)：`bounded_4state_k12+sim_4state_seed_deadbeef+sim_4state_seed_13579bdf+sim_4state_seed_cafebabe`
- 交付候选：`r4_ba654efb`（是否回退 Gold：`False`）
- 终止原因：`max_rounds_reached(6/6)`
- Token 账本：Prompt `57893` / Completion `17524` / Total `75417`（估算 `¥0.25598`），耗时 `115.21s`

## 性能对比（Nangate45, `BUF_X1` / `load 10`）

| 指标 | Baseline (Gold) | Delivered (`optimized.v`) | 变化 |
| :--- | :---: | :---: | :---: |
| Area (µm²) | 389.424 | 343.672 | -11.75% |
| Delay (ps) | 383.98 | 402.26 | +4.76% |
| LTP Depth | 9 | 10 | +11.11% |
| Proxy Score `J` | 0.8000 | 0.75554 | -5.56% |

## 迭代轨迹摘要

- Round 2: strategy=`cond_arith_refactor`, status=`BOUNDED_PASS(POOL)`, area=397.404, delay=521.2, J=0.9174 — Accepted into ElitePool
- Round 3: strategy=`resource_sharing_cse`, status=`FAIL(X_STATE_MISMATCH)`, area=None, delay=None, J=None — Formal counterexample found in l1_seq_4state_bmc
- Round 4: strategy=`mux_tree_restructure`, status=`BOUNDED_PASS(BEST_T2)`, area=343.672, delay=402.26, J=0.7555 — Accepted into ElitePool
- Round 5: strategy=`state_reg_pruning`, status=`BOUNDED_PASS(POOL)`, area=364.952, delay=391.65, J=0.7746 — Accepted into ElitePool
- Round 6: strategy=`safe_equiv_cleanup`, status=`FAIL(X_STATE_MISMATCH)`, area=None, delay=None, J=None — Formal counterexample found in l1_seq_4state_bmc

## FinalVerifier 终审与回滚记录

- `r4_ba654efb` (J=0.7555): passed=`True`, status=`BOUNDED_PASS`, scope=`bounded_4state_k12+sim_4state_seed_deadbeef+sim_4state_seed_13579bdf+sim_4state_seed_cafebabe`
