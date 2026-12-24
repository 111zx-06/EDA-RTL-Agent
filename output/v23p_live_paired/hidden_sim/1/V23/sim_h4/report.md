# RTL 自动优化评测报告 — `sim_h4` (`iter_gcd_unit`)

- 最终交付状态：**`PASS`** (`PROVEN`, Trust Tier `1`)
- 证明范围 (`ProofScope`)：`2state_post_reset_unbounded`
- 交付候选：`r1_8ec87b11`（是否回退 Gold：`False`）
- 终止原因：`patience_exhausted(no_improve_streak=2)`
- Token 账本：Prompt `9510` / Completion `3091` / Total `12601`（估算 `¥0.04375`），耗时 `22.00s`

## 性能对比（Nangate45, `BUF_X1` / `load 10`）

| 指标 | Baseline (Gold) | Delivered (`optimized.v`) | 变化 |
| :--- | :---: | :---: | :---: |
| Area (µm²) | 356.174 | 330.372 | -7.24% |
| Delay (ps) | 554.39 | 454.38 | -18.04% |
| LTP Depth | 11 | 12 | +9.09% |
| Proxy Score `J` | 0.8000 | 0.70966 | -11.29% |

## 迭代轨迹摘要

- Round 1: strategy=`cmp_sub_fusion`, status=`PROVEN(BEST)`, area=330.372, delay=454.38, J=0.7097 — Accepted into ElitePool
- Round 2: strategy=`cond_arith_refactor`, status=`PROVEN(POOL)`, area=344.204, delay=631.29, J=0.8248 — Accepted into ElitePool
- Round 3: strategy=`state_reg_pruning`, status=`PROVEN(POOL)`, area=354.312, delay=448.45, J=0.7401 — Accepted into ElitePool

## FinalVerifier 终审与回滚记录

- `r1_8ec87b11` (J=0.7097): passed=`True`, status=`PROVEN`, scope=`2state_post_reset_unbounded`
