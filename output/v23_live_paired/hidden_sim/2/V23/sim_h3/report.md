# RTL 自动优化评测报告 — `sim_h3` (`gated_ring_buf`)

- 最终交付状态：**`PASS`** (`SIM_PASS`, Trust Tier `3`)
- 证明范围 (`ProofScope`)：`sim_4state_seed_deadbeef+sim_4state_seed_13579bdf+sim_4state_seed_cafebabe`
- 交付候选：`r4_6a228933`（是否回退 Gold：`False`）
- 终止原因：`max_rounds_reached(5/5)`
- Token 账本：Prompt `19351` / Completion `6740` / Total `26091`（估算 `¥0.09262`），耗时 `138.63s`

## 性能对比（Nangate45, `BUF_X1` / `load 10`）

| 指标 | Baseline (Gold) | Delivered (`optimized.v`) | 变化 |
| :--- | :---: | :---: | :---: |
| Area (µm²) | 331.968 | 300.58 | -9.46% |
| Delay (ps) | 261.66 | 248.17 | -5.16% |
| LTP Depth | 6 | 6 | +0.00% |
| Proxy Score `J` | 0.8000 | 0.73726 | -7.84% |

## 迭代轨迹摘要

- Round 1: strategy=`cmp_sub_fusion`, status=`BOUNDED_PASS(POOL)`, area=296.058, delay=328.2, J=0.8222 — Accepted into ElitePool
- Round 2: strategy=`cond_arith_refactor`, status=`BOUNDED_PASS(BEST_T2)`, area=280.098, delay=319.68, J=0.7884 — Accepted into ElitePool
- Round 3: strategy=`pareto_repair_delay`, status=`BOUNDED_PASS(BEST_T2)`, area=314.146, delay=264.22, J=0.7761 — Accepted into ElitePool
- Round 4: strategy=`state_reg_pruning`, status=`BOUNDED_PASS(BEST_T2)`, area=300.58, delay=248.17, J=0.7373 — Accepted into ElitePool
- Round 5: strategy=`resource_sharing_cse`, status=`FAIL(X_STATE_MISMATCH)`, area=None, delay=None, J=None — Formal counterexample found in l1_seq_4state_bmc

## FinalVerifier 终审与回滚记录

- `r4_6a228933` (J=0.7373): passed=`True`, status=`SIM_PASS`, scope=`sim_4state_seed_deadbeef+sim_4state_seed_13579bdf+sim_4state_seed_cafebabe`
