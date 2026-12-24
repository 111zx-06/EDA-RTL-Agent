# RTL 自动优化评测报告 — `sim_h3` (`gated_ring_buf`)

- 最终交付状态：**`PASS`** (`SIM_PASS`, Trust Tier `3`)
- 证明范围 (`ProofScope`)：`sim_4state_seed_deadbeef+sim_4state_seed_13579bdf+sim_4state_seed_cafebabe`
- 交付候选：`r2_461def83`（是否回退 Gold：`False`）
- 终止原因：`max_rounds_reached(5/5)`
- Token 账本：Prompt `24457` / Completion `7837` / Total `32294`（估算 `¥0.11161`），耗时 `130.80s`

## 性能对比（Nangate45, `BUF_X1` / `load 10`）

| 指标 | Baseline (Gold) | Delivered (`optimized.v`) | 变化 |
| :--- | :---: | :---: | :---: |
| Area (µm²) | 331.968 | 290.472 | -12.50% |
| Delay (ps) | 261.66 | 293.78 | +12.28% |
| LTP Depth | 6 | 7 | +16.67% |
| Proxy Score `J` | 0.8000 | 0.77433 | -3.21% |

## 迭代轨迹摘要

- Round 1: strategy=`cmp_sub_fusion`, status=`FAIL(X_STATE_MISMATCH)`, area=None, delay=None, J=None — Formal counterexample found in l1_seq_4state_bmc
- Round 2: strategy=`cond_arith_refactor`, status=`BOUNDED_PASS(BEST_T2)`, area=290.472, delay=293.78, J=0.7743 — Accepted into ElitePool
- Round 3: strategy=`resource_sharing_cse`, status=`BOUNDED_PASS(POOL)`, area=288.876, delay=312.74, J=0.7937 — Accepted into ElitePool
- Round 4: strategy=`control_data_decouple`, status=`BOUNDED_PASS(POOL)`, area=298.718, delay=345.81, J=0.8464 — Accepted into ElitePool
- Round 5: strategy=`pareto_repair_delay`, status=`FAIL(X_STATE_MISMATCH)`, area=None, delay=None, J=None — Formal counterexample found in l1_seq_4state_bmc

## FinalVerifier 终审与回滚记录

- `r2_461def83` (J=0.7743): passed=`True`, status=`SIM_PASS`, scope=`sim_4state_seed_deadbeef+sim_4state_seed_13579bdf+sim_4state_seed_cafebabe`
