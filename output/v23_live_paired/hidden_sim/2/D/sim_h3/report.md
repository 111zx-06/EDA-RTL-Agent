# RTL 自动优化评测报告 — `sim_h3` (`gated_ring_buf`)

- 最终交付状态：**`PASS`** (`BOUNDED_PASS`, Trust Tier `2`)
- 证明范围 (`ProofScope`)：`bounded_4state_k12+sim_4state_seed_deadbeef+sim_4state_seed_13579bdf+sim_4state_seed_cafebabe`
- 交付候选：`r1_87952483`（是否回退 Gold：`False`）
- 终止原因：`max_rounds_reached(5/5)`
- Token 账本：Prompt `17834` / Completion `6385` / Total `24219`（估算 `¥0.08675`），耗时 `131.72s`

## 性能对比（Nangate45, `BUF_X1` / `load 10`）

| 指标 | Baseline (Gold) | Delivered (`optimized.v`) | 变化 |
| :--- | :---: | :---: | :---: |
| Area (µm²) | 331.968 | 305.634 | -7.93% |
| Delay (ps) | 261.66 | 272.73 | +4.23% |
| LTP Depth | 6 | 6 | +0.00% |
| Proxy Score `J` | 0.8000 | 0.77303 | -3.37% |

## 迭代轨迹摘要

- Round 1: strategy=`state_reg_pruning`, status=`BOUNDED_PASS(BEST_T2)`, area=305.634, delay=272.73, J=0.773 — Accepted into ElitePool
- Round 2: strategy=`cmp_sub_fusion`, status=`BOUNDED_PASS(POOL)`, area=286.482, delay=336.87, J=0.8177 — Accepted into ElitePool
- Round 3: strategy=`pareto_repair_delay`, status=`BOUNDED_PASS(POOL)`, area=285.152, delay=300.5, J=0.774 — Accepted into ElitePool
- Round 4: strategy=`fsm_encoding_opt`, status=`BOUNDED_PASS(POOL)`, area=280.896, delay=323.39, J=0.7938 — Accepted into ElitePool
- Round 5: strategy=`resource_sharing_cse`, status=`BOUNDED_PASS(POOL)`, area=281.694, delay=323.39, J=0.7951 — Accepted into ElitePool

## FinalVerifier 终审与回滚记录

- `r1_87952483` (J=0.773): passed=`True`, status=`BOUNDED_PASS`, scope=`bounded_4state_k12+sim_4state_seed_deadbeef+sim_4state_seed_13579bdf+sim_4state_seed_cafebabe`
