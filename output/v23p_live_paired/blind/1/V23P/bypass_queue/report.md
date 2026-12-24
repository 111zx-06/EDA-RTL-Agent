# RTL 自动优化评测报告 — `bypass_queue` (`bypass_queue`)

- 最终交付状态：**`PASS`** (`PROVEN`, Trust Tier `1`)
- 证明范围 (`ProofScope`)：`2state_post_reset_unbounded+bounded_4state_k4+sim_4state_seed_deadbeef+sim_4state_seed_13579bdf+sim_4state_seed_cafebabe + alt[PROVEN,PROVEN]`
- 交付候选：`r3_ab9cf875`（是否回退 Gold：`False`）
- 终止原因：`max_rounds_reached(6/6)`
- Token 账本：Prompt `22282` / Completion `9906` / Total `32188`（估算 `¥0.12381`），耗时 `55.19s`

## 性能对比（Nangate45, `BUF_X1` / `load 10`）

| 指标 | Baseline (Gold) | Delivered (`optimized.v`) | 变化 |
| :--- | :---: | :---: | :---: |
| Area (µm²) | 576.422 | 520.828 | -9.64% |
| Delay (ps) | 341.95 | 356.18 | +4.16% |
| LTP Depth | 7 | 8 | +14.29% |
| Proxy Score `J` | 0.8000 | 0.76426 | -4.47% |

## 迭代轨迹摘要

- Round 1: strategy=`state_reg_pruning`, status=`PROVEN(BEST)`, area=553.812, delay=358.45, J=0.7949 — Accepted into ElitePool
- Round 2: strategy=`mux_tree_restructure`, status=`PROVEN(POOL)`, area=547.694, delay=367.65, J=0.7976 — Accepted into ElitePool
- Round 3: strategy=`fsm_encoding_opt`, status=`PROVEN(BEST)`, area=520.828, delay=356.18, J=0.7643 — Accepted into ElitePool
- Round 4: strategy=`pareto_repair_delay`, status=`PROVEN(POOL)`, area=565.516, delay=349.65, J=0.7973 — Accepted into ElitePool
- Round 5: strategy=`resource_sharing_cse`, status=`PROVEN(POOL)`, area=535.99, delay=379.19, J=0.7976 — Accepted into ElitePool
- Round 6: strategy=`cond_arith_refactor`, status=`PROVEN(POOL)`, area=578.018, delay=364.25, J=0.8209 — Accepted into ElitePool

## 非默认参数覆盖

- `{'W': 4}` · valid · Formal equivalence proven (+ bounded check)
- `{'W': 10}` · valid · Formal equivalence proven (+ bounded check)
- `{'W': 7}` · unverified · self-check limit
- `{'W': 9}` · unverified · self-check limit

## FinalVerifier 终审与回滚记录

- `r3_ab9cf875` (J=0.7643): passed=`True`, status=`PROVEN`, scope=`2state_post_reset_unbounded+bounded_4state_k4+sim_4state_seed_deadbeef+sim_4state_seed_13579bdf+sim_4state_seed_cafebabe + alt[PROVEN,PROVEN]`
  - `{'W': 4}` · PROVEN · 2state_post_reset_unbounded+bounded_4state_k4
  - `{'W': 10}` · PROVEN · 2state_post_reset_unbounded+bounded_4state_k4
