# RTL 自动优化评测报告 — `sim_h3` (`gated_ring_buf`)

- 最终交付状态：**`PASS`** (`SIM_PASS`, Trust Tier `3`)
- 证明范围 (`ProofScope`)：`sim_4state_seed_deadbeef+sim_4state_seed_13579bdf+sim_4state_seed_cafebabe`
- 交付候选：`r4_e57e93ad`（是否回退 Gold：`False`）
- 终止原因：`max_rounds_reached(5/5)`
- Token 账本：Prompt `21202` / Completion `9153` / Total `30355`（估算 `¥0.11563`），耗时 `132.67s`

## 性能对比（Nangate45, `BUF_X1` / `load 10`）

| 指标 | Baseline (Gold) | Delivered (`optimized.v`) | 变化 |
| :--- | :---: | :---: | :---: |
| Area (µm²) | 331.968 | 287.546 | -13.38% |
| Delay (ps) | 261.66 | 267.93 | +2.40% |
| LTP Depth | 6 | 7 | +16.67% |
| Proxy Score `J` | 0.8000 | 0.74028 | -7.46% |

## 迭代轨迹摘要

- Round 1: strategy=`cmp_sub_fusion`, status=`PATCH_TRUNCATED`, area=None, delay=None, J=None — patch#1 finish=length: Truncated patch
- Round 2: strategy=`cond_arith_refactor`, status=`BOUNDED_PASS(BEST_T2)`, area=282.492, delay=326.58, J=0.7999 — Accepted into ElitePool
- Round 3: strategy=`control_data_decouple`, status=`BOUNDED_PASS(POOL)`, area=283.822, delay=354.0, J=0.8334 — Accepted into ElitePool
- Round 4: strategy=`pareto_repair_delay`, status=`BOUNDED_PASS(BEST_T2)`, area=287.546, delay=267.93, J=0.7403 — Accepted into ElitePool
- Round 5: strategy=`state_reg_pruning`, status=`BOUNDED_PASS(POOL)`, area=285.95, delay=323.02, J=0.801 — Accepted into ElitePool

## FinalVerifier 终审与回滚记录

- `r4_e57e93ad` (J=0.7403): passed=`True`, status=`SIM_PASS`, scope=`sim_4state_seed_deadbeef+sim_4state_seed_13579bdf+sim_4state_seed_cafebabe`
