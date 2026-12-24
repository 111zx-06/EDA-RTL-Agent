# RTL 自动优化评测报告 — `pipeline_arithmetic` (`pipeline_arithmetic`)

- 最终交付状态：**`PASS`** (`PROVEN`, Trust Tier `1`)
- 证明范围 (`ProofScope`)：`2state_post_reset_unbounded+bounded_4state_k4+sim_4state_seed_deadbeef+sim_4state_seed_13579bdf+sim_4state_seed_cafebabe + alt[PROVEN,PROVEN]`
- 交付候选：`r1_39bb3eb7`（是否回退 Gold：`False`）
- 终止原因：`patience_exhausted(no_improve_streak=3)`
- Token 账本：Prompt `24418` / Completion `10446` / Total `34864`（估算 `¥0.13240`），耗时 `50.24s`

## 性能对比（Nangate45, `BUF_X1` / `load 10`）

| 指标 | Baseline (Gold) | Delivered (`optimized.v`) | 变化 |
| :--- | :---: | :---: | :---: |
| Area (µm²) | 677.502 | 685.748 | +1.22% |
| Delay (ps) | 626.69 | 527.66 | -15.80% |
| LTP Depth | 15 | 13 | -13.33% |
| Proxy Score `J` | 0.8000 | 0.75868 | -5.17% |

## 迭代轨迹摘要

- Round 1: strategy=`carry_chain_prefix_tree`, status=`PROVEN(BEST)`, area=685.748, delay=527.66, J=0.7587 — Accepted into ElitePool
- Round 2: strategy=`resource_sharing_cse`, status=`PROVEN(POOL)`, area=646.912, delay=712.62, J=0.8186 — Accepted into ElitePool
- Round 3: strategy=`state_reg_pruning`, status=`PROVEN(POOL)`, area=597.968, delay=775.27, J=0.8124 — Accepted into ElitePool
- Round 4: strategy=`pareto_repair_delay`, status=`PROVEN(POOL)`, area=623.504, delay=663.08, J=0.7776 — Accepted into ElitePool

## 非默认参数覆盖

- `{'W': 6}` · valid · Formal equivalence proven (+ bounded check)
- `{'W': 15}` · valid · Formal equivalence proven (+ bounded check)
- `{'W': 11}` · unverified · self-check limit
- `{'W': 13}` · unverified · self-check limit

## FinalVerifier 终审与回滚记录

- `r1_39bb3eb7` (J=0.7587): passed=`True`, status=`PROVEN`, scope=`2state_post_reset_unbounded+bounded_4state_k4+sim_4state_seed_deadbeef+sim_4state_seed_13579bdf+sim_4state_seed_cafebabe + alt[PROVEN,PROVEN]`
  - `{'W': 6}` · PROVEN · 2state_post_reset_unbounded+bounded_4state_k4
  - `{'W': 15}` · PROVEN · 2state_post_reset_unbounded+bounded_4state_k4
