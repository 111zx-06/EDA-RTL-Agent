# RTL 自动优化评测报告 — `bypass_queue` (`bypass_queue`)

- 最终交付状态：**`PASS`** (`PROVEN`, Trust Tier `1`)
- 证明范围 (`ProofScope`)：`2state_post_reset_unbounded+bounded_4state_k4+sim_4state_seed_deadbeef+sim_4state_seed_13579bdf+sim_4state_seed_cafebabe + alt[PROVEN,PROVEN]`
- 交付候选：`r5_17f24459`（是否回退 Gold：`False`）
- 终止原因：`max_rounds_reached(6/6)`
- Token 账本：Prompt `48937` / Completion `12387` / Total `61324`（估算 `¥0.19697`），耗时 `67.06s`

## 性能对比（Nangate45, `BUF_X1` / `load 10`）

| 指标 | Baseline (Gold) | Delivered (`optimized.v`) | 变化 |
| :--- | :---: | :---: | :---: |
| Area (µm²) | 576.422 | 528.542 | -8.31% |
| Delay (ps) | 341.95 | 338.35 | -1.05% |
| LTP Depth | 7 | 8 | +14.29% |
| Proxy Score `J` | 0.8000 | 0.75531 | -5.59% |

## 迭代轨迹摘要

- Round 2: strategy=`mux_tree_restructure`, status=`PROVEN(POOL)`, area=535.724, delay=388.54, J=0.8056 — Accepted into ElitePool
- Round 3: strategy=`local_sharing`, status=`PARSE_ERROR`, area=None, delay=None, J=None — finish=stop | head='<<<<<<< SEARCH     assign observed = dout_vld_o ^ empty_o ^ full_o ^ almost_full_o ^ rw_conflict_o                     ^'
- Round 4: strategy=`fsm_encoding_opt`, status=`PROVEN(BEST)`, area=510.72, delay=381.93, J=0.7781 — Accepted into ElitePool
- Round 5: strategy=`resource_sharing_cse`, status=`PROVEN(BEST)`, area=528.542, delay=338.35, J=0.7553 — Accepted into ElitePool
- Round 6: strategy=`cond_arith_refactor`, status=`FAIL(SEQ_NEQ)`, area=None, delay=None, J=None — SBY counterexample found (abc pdr)

## 非默认参数覆盖

- `{'W': 4}` · valid · Formal equivalence proven (+ bounded check)
- `{'W': 10}` · valid · Formal equivalence proven (+ bounded check)
- `{'W': 7}` · unverified · self-check limit
- `{'W': 9}` · unverified · self-check limit

## FinalVerifier 终审与回滚记录

- `r5_17f24459` (J=0.7553): passed=`True`, status=`PROVEN`, scope=`2state_post_reset_unbounded+bounded_4state_k4+sim_4state_seed_deadbeef+sim_4state_seed_13579bdf+sim_4state_seed_cafebabe + alt[PROVEN,PROVEN]`
  - `{'W': 4}` · PROVEN · 2state_post_reset_unbounded+bounded_4state_k4
  - `{'W': 10}` · PROVEN · 2state_post_reset_unbounded+bounded_4state_k4
