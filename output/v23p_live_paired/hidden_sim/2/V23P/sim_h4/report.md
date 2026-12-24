# RTL 自动优化评测报告 — `sim_h4` (`iter_gcd_unit`)

- 最终交付状态：**`PASS`** (`PROVEN`, Trust Tier `1`)
- 证明范围 (`ProofScope`)：`2state_post_reset_unbounded`
- 交付候选：`r2_d37cab15`（是否回退 Gold：`False`）
- 终止原因：`patience_exhausted(no_improve_streak=2)`
- Token 账本：Prompt `12142` / Completion `4529` / Total `16671`（估算 `¥0.06052`），耗时 `26.68s`

## 性能对比（Nangate45, `BUF_X1` / `load 10`）

| 指标 | Baseline (Gold) | Delivered (`optimized.v`) | 变化 |
| :--- | :---: | :---: | :---: |
| Area (µm²) | 356.174 | 334.362 | -6.12% |
| Delay (ps) | 554.39 | 445.91 | -19.57% |
| LTP Depth | 11 | 12 | +9.09% |
| Proxy Score `J` | 0.8000 | 0.71068 | -11.17% |

## 迭代轨迹摘要

- Round 1: strategy=`cmp_sub_fusion`, status=`PROVEN(POOL)`, area=323.988, delay=644.49, J=0.8036 — Accepted into ElitePool
- Round 2: strategy=`cond_arith_refactor`, status=`PROVEN(BEST)`, area=334.362, delay=445.91, J=0.7107 — Accepted into ElitePool
- Round 3: strategy=`state_reg_pruning`, status=`PROVEN(POOL)`, area=389.158, delay=613.59, J=0.8783 — Accepted into ElitePool
- Round 4: strategy=`fsm_encoding_opt`, status=`PROVEN(POOL)`, area=368.676, delay=515.73, J=0.7966 — Accepted into ElitePool

## FinalVerifier 终审与回滚记录

- `r2_d37cab15` (J=0.7107): passed=`True`, status=`PROVEN`, scope=`2state_post_reset_unbounded`
