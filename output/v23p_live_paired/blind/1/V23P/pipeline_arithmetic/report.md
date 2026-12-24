# RTL 自动优化评测报告 — `pipeline_arithmetic` (`pipeline_arithmetic`)

- 最终交付状态：**`PASS`** (`PROVEN`, Trust Tier `1`)
- 证明范围 (`ProofScope`)：`2state_post_reset_unbounded+bounded_4state_k4+sim_4state_seed_deadbeef+sim_4state_seed_13579bdf+sim_4state_seed_cafebabe + alt[PROVEN,PROVEN]`
- 交付候选：`r5_140a5dd6`（是否回退 Gold：`False`）
- 终止原因：`max_rounds_reached(6/6)`
- Token 账本：Prompt `34290` / Completion `12098` / Total `46388`（估算 `¥0.16536`），耗时 `56.03s`

## 性能对比（Nangate45, `BUF_X1` / `load 10`）

| 指标 | Baseline (Gold) | Delivered (`optimized.v`) | 变化 |
| :--- | :---: | :---: | :---: |
| Area (µm²) | 677.502 | 687.078 | +1.41% |
| Delay (ps) | 626.69 | 509.66 | -18.67% |
| LTP Depth | 15 | 16 | +6.67% |
| Proxy Score `J` | 0.8000 | 0.75104 | -6.12% |

## 迭代轨迹摘要

- Round 1: strategy=`carry_chain_prefix_tree`, status=`FAIL(SEQ_NEQ)`, area=None, delay=None, J=None — SBY counterexample found (abc pdr)
- Round 2: strategy=`local_sharing`, status=`PARSE_ERROR`, area=None, delay=None, J=None — finish=stop | head='<<<<<<< SEARCH     wire         unsigned_ovf = carry_s2 & (~sub_s2); =======     wire         unsigned_ovf = carry_s2 & '
- Round 3: strategy=`carry_select_precompute`, status=`PROVEN(POOL)`, area=666.064, delay=654.48, J=0.8049 — Accepted into ElitePool
- Round 4: strategy=`resource_sharing_cse`, status=`PROVEN(BEST)`, area=661.276, delay=622.27, J=0.7859 — Accepted into ElitePool
- Round 5: strategy=`cond_arith_refactor`, status=`PROVEN(BEST)`, area=687.078, delay=509.66, J=0.751 — Accepted into ElitePool
- Round 6: strategy=`mux_tree_restructure`, status=`PROVEN(POOL)`, area=683.354, delay=539.32, J=0.7625 — Accepted into ElitePool

## 非默认参数覆盖

- `{'W': 6}` · valid · Formal equivalence proven (+ bounded check)
- `{'W': 15}` · valid · Formal equivalence proven (+ bounded check)
- `{'W': 11}` · unverified · self-check limit
- `{'W': 13}` · unverified · self-check limit

## FinalVerifier 终审与回滚记录

- `r5_140a5dd6` (J=0.751): passed=`True`, status=`PROVEN`, scope=`2state_post_reset_unbounded+bounded_4state_k4+sim_4state_seed_deadbeef+sim_4state_seed_13579bdf+sim_4state_seed_cafebabe + alt[PROVEN,PROVEN]`
  - `{'W': 6}` · PROVEN · 2state_post_reset_unbounded+bounded_4state_k4
  - `{'W': 15}` · PROVEN · 2state_post_reset_unbounded+bounded_4state_k4
