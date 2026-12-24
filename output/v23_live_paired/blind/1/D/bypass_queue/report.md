# RTL 自动优化评测报告 — `bypass_queue` (`bypass_queue`)

- 最终交付状态：**`PASS`** (`PROVEN`, Trust Tier `1`)
- 证明范围 (`ProofScope`)：`2state_post_reset_unbounded+bounded_4state_k4+sim_4state_seed_deadbeef+sim_4state_seed_13579bdf+sim_4state_seed_cafebabe + alt[PROVEN,PROVEN]`
- 交付候选：`r4_61066fa1`（是否回退 Gold：`False`）
- 终止原因：`max_rounds_reached(6/6)`
- Token 账本：Prompt `34962` / Completion `11926` / Total `46888`（估算 `¥0.16533`），耗时 `69.93s`

## 性能对比（Nangate45, `BUF_X1` / `load 10`）

| 指标 | Baseline (Gold) | Delivered (`optimized.v`) | 变化 |
| :--- | :---: | :---: | :---: |
| Area (µm²) | 576.422 | 486.78 | -15.55% |
| Delay (ps) | 341.95 | 319.73 | -6.50% |
| LTP Depth | 7 | 9 | +28.57% |
| Proxy Score `J` | 0.8000 | 0.70275 | -12.16% |

## 迭代轨迹摘要

- Round 1: strategy=`state_reg_pruning`, status=`PROVEN(BEST)`, area=537.32, delay=359.06, J=0.7811 — Accepted into ElitePool
- Round 2: strategy=`mux_tree_restructure`, status=`FAIL(SEQ_NEQ)`, area=None, delay=None, J=None — SBY counterexample found (abc pdr)
- Round 3: strategy=`fsm_encoding_opt`, status=`PROVEN(BEST)`, area=522.424, delay=366.15, J=0.7744 — Accepted into ElitePool
- Round 4: strategy=`resource_sharing_cse`, status=`PROVEN(BEST)`, area=486.78, delay=319.73, J=0.7027 — Accepted into ElitePool
- Round 5: strategy=`cond_arith_refactor`, status=`PROVEN(POOL)`, area=485.45, delay=360.56, J=0.7374 — Accepted into ElitePool
- Round 6: strategy=`safe_equiv_cleanup`, status=`PROVEN(POOL)`, area=503.006, delay=350.1, J=0.7435 — Accepted into ElitePool

## 非默认参数覆盖

- `{'W': 4}` · valid · Formal equivalence proven (+ bounded check)
- `{'W': 10}` · valid · Formal equivalence proven (+ bounded check)
- `{'W': 7}` · unverified · self-check limit
- `{'W': 9}` · unverified · self-check limit

## FinalVerifier 终审与回滚记录

- `r4_61066fa1` (J=0.7027): passed=`True`, status=`PROVEN`, scope=`2state_post_reset_unbounded+bounded_4state_k4+sim_4state_seed_deadbeef+sim_4state_seed_13579bdf+sim_4state_seed_cafebabe + alt[PROVEN,PROVEN]`
  - `{'W': 4}` · PROVEN · 2state_post_reset_unbounded+bounded_4state_k4
  - `{'W': 10}` · PROVEN · 2state_post_reset_unbounded+bounded_4state_k4
