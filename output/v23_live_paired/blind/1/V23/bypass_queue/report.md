# RTL 自动优化评测报告 — `bypass_queue` (`bypass_queue`)

- 最终交付状态：**`PASS`** (`PROVEN`, Trust Tier `1`)
- 证明范围 (`ProofScope`)：`2state_post_reset_unbounded+bounded_4state_k4+sim_4state_seed_deadbeef+sim_4state_seed_13579bdf+sim_4state_seed_cafebabe + alt[PROVEN,PROVEN]`
- 交付候选：`r6_0bac8fe9`（是否回退 Gold：`False`）
- 终止原因：`max_rounds_reached(6/6)`
- Token 账本：Prompt `31304` / Completion `13370` / Total `44674`（估算 `¥0.16957`），耗时 `64.41s`

## 性能对比（Nangate45, `BUF_X1` / `load 10`）

| 指标 | Baseline (Gold) | Delivered (`optimized.v`) | 变化 |
| :--- | :---: | :---: | :---: |
| Area (µm²) | 576.422 | 530.67 | -7.94% |
| Delay (ps) | 341.95 | 323.0 | -5.54% |
| LTP Depth | 7 | 7 | +0.00% |
| Proxy Score `J` | 0.8000 | 0.74369 | -7.04% |

## 迭代轨迹摘要

- Round 1: strategy=`state_reg_pruning`, status=`PATCH_PARSE_ERROR`, area=None, delay=None, J=None — patch#1 finish=stop: Malformed SEARCH/REPLACE markers
- Round 2: strategy=`mux_tree_restructure`, status=`PROVEN(POOL)`, area=577.486, delay=356.69, J=0.8138 — Accepted into ElitePool
- Round 3: strategy=`fsm_encoding_opt`, status=`PROVEN(POOL)`, area=579.082, delay=356.21, J=0.8148 — Accepted into ElitePool
- Round 4: strategy=`resource_sharing_cse`, status=`PROVEN(BEST)`, area=519.764, delay=384.65, J=0.7883 — Accepted into ElitePool
- Round 5: strategy=`cond_arith_refactor`, status=`PROVEN(POOL)`, area=526.148, delay=402.41, J=0.8094 — Accepted into ElitePool
- Round 6: strategy=`pareto_repair_delay`, status=`PROVEN(BEST)`, area=530.67, delay=323.0, J=0.7437 — Accepted into ElitePool

## 非默认参数覆盖

- `{'W': 4}` · valid · Formal equivalence proven (+ bounded check)
- `{'W': 10}` · valid · Formal equivalence proven (+ bounded check)
- `{'W': 7}` · unverified · self-check limit
- `{'W': 9}` · unverified · self-check limit

## FinalVerifier 终审与回滚记录

- `r6_0bac8fe9` (J=0.7437): passed=`True`, status=`PROVEN`, scope=`2state_post_reset_unbounded+bounded_4state_k4+sim_4state_seed_deadbeef+sim_4state_seed_13579bdf+sim_4state_seed_cafebabe + alt[PROVEN,PROVEN]`
  - `{'W': 4}` · PROVEN · 2state_post_reset_unbounded+bounded_4state_k4
  - `{'W': 10}` · PROVEN · 2state_post_reset_unbounded+bounded_4state_k4
