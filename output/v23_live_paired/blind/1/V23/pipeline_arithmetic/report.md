# RTL 自动优化评测报告 — `pipeline_arithmetic` (`pipeline_arithmetic`)

- 最终交付状态：**`PASS`** (`PROVEN`, Trust Tier `1`)
- 证明范围 (`ProofScope`)：`2state_post_reset_unbounded+bounded_4state_k4+sim_4state_seed_deadbeef+sim_4state_seed_13579bdf+sim_4state_seed_cafebabe + alt[PROVEN,PROVEN]`
- 交付候选：`r1_430cc01c`（是否回退 Gold：`False`）
- 终止原因：`patience_exhausted(no_improve_streak=4)`
- Token 账本：Prompt `35994` / Completion `12160` / Total `48154`（估算 `¥0.16927`），耗时 `61.40s`

## 性能对比（Nangate45, `BUF_X1` / `load 10`）

| 指标 | Baseline (Gold) | Delivered (`optimized.v`) | 变化 |
| :--- | :---: | :---: | :---: |
| Area (µm²) | 677.502 | 637.602 | -5.89% |
| Delay (ps) | 626.69 | 554.31 | -11.55% |
| LTP Depth | 15 | 13 | -13.33% |
| Proxy Score `J` | 0.8000 | 0.7359 | -8.01% |

## 迭代轨迹摘要

- Round 1: strategy=`carry_chain_prefix_tree`, status=`PROVEN(BEST)`, area=637.602, delay=554.31, J=0.7359 — Accepted into ElitePool
- Round 2: strategy=`resource_sharing_cse`, status=`PROVEN(POOL)`, area=661.276, delay=622.27, J=0.7859 — Accepted into ElitePool
- Round 3: strategy=`state_reg_pruning`, status=`PROVEN(POOL)`, area=618.716, delay=597.35, J=0.7426 — Accepted into ElitePool
- Round 4: strategy=`carry_select_precompute`, status=`FAIL(SEQ_NEQ)`, area=None, delay=None, J=None — SBY counterexample found (abc pdr)
- Round 5: strategy=`local_sharing`, status=`PARSE_ERROR`, area=None, delay=None, J=None — finish=stop | head='<<<<<<< SEARCH     wire         unsigned_ovf = carry_s2 & (~sub_s2); =======     wire         unsigned_ovf = carry_s2 & '

## 非默认参数覆盖

- `{'W': 6}` · valid · Formal equivalence proven (+ bounded check)
- `{'W': 15}` · valid · Formal equivalence proven (+ bounded check)
- `{'W': 11}` · unverified · self-check limit
- `{'W': 13}` · unverified · self-check limit

## FinalVerifier 终审与回滚记录

- `r1_430cc01c` (J=0.7359): passed=`True`, status=`PROVEN`, scope=`2state_post_reset_unbounded+bounded_4state_k4+sim_4state_seed_deadbeef+sim_4state_seed_13579bdf+sim_4state_seed_cafebabe + alt[PROVEN,PROVEN]`
  - `{'W': 6}` · PROVEN · 2state_post_reset_unbounded+bounded_4state_k4
  - `{'W': 15}` · PROVEN · 2state_post_reset_unbounded+bounded_4state_k4
