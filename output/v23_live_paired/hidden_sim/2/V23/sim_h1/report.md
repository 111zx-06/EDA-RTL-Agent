# RTL 自动优化评测报告 — `sim_h1` (`pipe_mac_alu`)

- 最终交付状态：**`PASS`** (`PROVEN`, Trust Tier `1`)
- 证明范围 (`ProofScope`)：`2state_post_reset_unbounded+bounded_4state_k4+sim_4state_seed_deadbeef+sim_4state_seed_13579bdf+sim_4state_seed_cafebabe + alt[PROVEN,PROVEN]`
- 交付候选：`r3_dec71ba2`（是否回退 Gold：`False`）
- 终止原因：`max_rounds_reached(5/5)`
- Token 账本：Prompt `24319` / Completion `6664` / Total `30983`（估算 `¥0.10195`），耗时 `52.87s`

## 性能对比（Nangate45, `BUF_X1` / `load 10`）

| 指标 | Baseline (Gold) | Delivered (`optimized.v`) | 变化 |
| :--- | :---: | :---: | :---: |
| Area (µm²) | 997.5 | 884.982 | -11.28% |
| Delay (ps) | 793.46 | 800.78 | +0.92% |
| LTP Depth | 19 | 19 | +0.00% |
| Proxy Score `J` | 0.8000 | 0.74637 | -6.70% |

## 迭代轨迹摘要

- Round 1: strategy=`resource_sharing_cse`, status=`PROVEN(DROP)`, area=997.5, delay=793.46, J=0.8 — Duplicate normalized RTL hash
- Round 2: strategy=`control_data_decouple`, status=`FAIL(SEQ_NEQ)`, area=None, delay=None, J=None — SBY counterexample found (smtbmc bitwuzla)
- Round 3: strategy=`local_sharing`, status=`PROVEN(BEST)`, area=884.982, delay=800.78, J=0.7464 — Accepted into ElitePool
- Round 4: strategy=`state_reg_pruning`, status=`FAIL(SEQ_NEQ)`, area=None, delay=None, J=None — SBY counterexample found (smtbmc bitwuzla)
- Round 5: strategy=`local_sharing`, status=`DUPLICATE`, area=None, delay=None, J=None — Duplicate RTL hash dec71ba28d (after anti-dup retry=False)

## 非默认参数覆盖

- `{'W': 8}` · valid · Formal equivalence proven (+ bounded check)
- `{'W': 20}` · valid · Formal equivalence proven (+ bounded check)
- `{'W': 14}` · unverified · self-check limit
- `{'W': 18}` · unverified · self-check limit

## FinalVerifier 终审与回滚记录

- `r3_dec71ba2` (J=0.7464): passed=`True`, status=`PROVEN`, scope=`2state_post_reset_unbounded+bounded_4state_k4+sim_4state_seed_deadbeef+sim_4state_seed_13579bdf+sim_4state_seed_cafebabe + alt[PROVEN,PROVEN]`
  - `{'W': 8}` · PROVEN · 2state_post_reset_unbounded+bounded_4state_k4
  - `{'W': 20}` · PROVEN · 2state_post_reset_unbounded+bounded_4state_k4
