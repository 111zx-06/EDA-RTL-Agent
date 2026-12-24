# RTL 自动优化评测报告 — `sim_h3` (`gated_ring_buf`)

- 最终交付状态：**`PASS`** (`BOUNDED_PASS`, Trust Tier `2`)
- 证明范围 (`ProofScope`)：`bounded_4state_k12+sim_4state_seed_deadbeef+sim_4state_seed_13579bdf+sim_4state_seed_cafebabe`
- 交付候选：`r3_e99f8aaa`（是否回退 Gold：`False`）
- 终止原因：`max_rounds_reached(5/5)`
- Token 账本：Prompt `25758` / Completion `10276` / Total `36034`（估算 `¥0.13372`），耗时 `116.70s`

## 性能对比（Nangate45, `BUF_X1` / `load 10`）

| 指标 | Baseline (Gold) | Delivered (`optimized.v`) | 变化 |
| :--- | :---: | :---: | :---: |
| Area (µm²) | 331.968 | 271.32 | -18.27% |
| Delay (ps) | 261.66 | 284.86 | +8.87% |
| LTP Depth | 6 | 6 | +0.00% |
| Proxy Score `J` | 0.8000 | 0.73525 | -8.09% |

## 迭代轨迹摘要

- Round 1: strategy=`state_reg_pruning`, status=`BOUNDED_PASS(POOL)`, area=280.896, delay=329.81, J=0.8012 — Accepted into ElitePool
- Round 2: strategy=`cmp_sub_fusion`, status=`PATCH_TRUNCATED`, area=None, delay=None, J=None — patch#2 finish=length: Truncated patch
- Round 3: strategy=`pareto_repair_delay`, status=`BOUNDED_PASS(BEST_T2)`, area=271.32, delay=284.86, J=0.7352 — Accepted into ElitePool
- Round 4: strategy=`mux_tree_restructure`, status=`BOUNDED_PASS(POOL)`, area=269.724, delay=385.86, J=0.8487 — Accepted into ElitePool
- Round 5: strategy=`pareto_repair_delay`, status=`FAIL(X_STATE_MISMATCH)`, area=None, delay=None, J=None — Formal counterexample found in l1_seq_4state_bmc

## FinalVerifier 终审与回滚记录

- `r3_e99f8aaa` (J=0.7352): passed=`True`, status=`BOUNDED_PASS`, scope=`bounded_4state_k12+sim_4state_seed_deadbeef+sim_4state_seed_13579bdf+sim_4state_seed_cafebabe`
