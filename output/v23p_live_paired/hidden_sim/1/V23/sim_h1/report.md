# RTL 自动优化评测报告 — `sim_h1` (`pipe_mac_alu`)

- 最终交付状态：**`PASS`** (`PROVEN`, Trust Tier `1`)
- 证明范围 (`ProofScope`)：`2state_post_reset_unbounded+bounded_4state_k4+sim_4state_seed_deadbeef+sim_4state_seed_13579bdf+sim_4state_seed_cafebabe + alt[PROVEN,PROVEN]`
- 交付候选：`r1_a10c4f31`（是否回退 Gold：`False`）
- 终止原因：`patience_exhausted(no_improve_streak=2)`
- Token 账本：Prompt `13428` / Completion `4002` / Total `17430`（估算 `¥0.05887`），耗时 `45.58s`

## 性能对比（Nangate45, `BUF_X1` / `load 10`）

| 指标 | Baseline (Gold) | Delivered (`optimized.v`) | 变化 |
| :--- | :---: | :---: | :---: |
| Area (µm²) | 997.5 | 859.446 | -13.84% |
| Delay (ps) | 793.46 | 760.03 | -4.21% |
| LTP Depth | 19 | 21 | +10.53% |
| Proxy Score `J` | 0.8000 | 0.71816 | -10.23% |

## 迭代轨迹摘要

- Round 1: strategy=`resource_sharing_cse`, status=`PROVEN(BEST)`, area=859.446, delay=760.03, J=0.7182 — Accepted into ElitePool
- Round 2: strategy=`control_data_decouple`, status=`FAIL(SEQ_NEQ)`, area=None, delay=None, J=None — SBY counterexample found (smtbmc bitwuzla)
- Round 3: strategy=`local_sharing`, status=`PROVEN(POOL)`, area=884.982, delay=800.78, J=0.7464 — Accepted into ElitePool

## 非默认参数覆盖

- `{'W': 8}` · valid · Formal equivalence proven (+ bounded check)
- `{'W': 20}` · valid · Formal equivalence proven (+ bounded check)
- `{'W': 14}` · unverified · self-check limit
- `{'W': 18}` · unverified · self-check limit

## FinalVerifier 终审与回滚记录

- `r1_a10c4f31` (J=0.7182): passed=`True`, status=`PROVEN`, scope=`2state_post_reset_unbounded+bounded_4state_k4+sim_4state_seed_deadbeef+sim_4state_seed_13579bdf+sim_4state_seed_cafebabe + alt[PROVEN,PROVEN]`
  - `{'W': 8}` · PROVEN · 2state_post_reset_unbounded+bounded_4state_k4
  - `{'W': 20}` · PROVEN · 2state_post_reset_unbounded+bounded_4state_k4
