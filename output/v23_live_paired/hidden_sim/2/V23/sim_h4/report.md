# RTL 自动优化评测报告 — `sim_h4` (`iter_gcd_unit`)

- 最终交付状态：**`PASS`** (`PROVEN`, Trust Tier `1`)
- 证明范围 (`ProofScope`)：`2state_post_reset_unbounded`
- 交付候选：`r1_5526138e`（是否回退 Gold：`False`）
- 终止原因：`patience_exhausted(no_improve_streak=2)`
- Token 账本：Prompt `6978` / Completion `2504` / Total `9482`（估算 `¥0.03399`），耗时 `18.91s`

## 性能对比（Nangate45, `BUF_X1` / `load 10`）

| 指标 | Baseline (Gold) | Delivered (`optimized.v`) | 变化 |
| :--- | :---: | :---: | :---: |
| Area (µm²) | 356.174 | 330.372 | -7.24% |
| Delay (ps) | 554.39 | 454.38 | -18.04% |
| LTP Depth | 11 | 12 | +9.09% |
| Proxy Score `J` | 0.8000 | 0.70966 | -11.29% |

## 迭代轨迹摘要

- Round 1: strategy=`cmp_sub_fusion`, status=`PROVEN(BEST)`, area=330.372, delay=454.38, J=0.7097 — Accepted into ElitePool
- Round 2: strategy=`cond_arith_refactor`, status=`PROVEN(POOL)`, area=334.362, delay=445.91, J=0.7107 — Accepted into ElitePool
- Round 3: strategy=`state_reg_pruning`, status=`PROVEN(POOL)`, area=336.756, delay=465.12, J=0.7244 — Accepted into ElitePool

## FinalVerifier 终审与回滚记录

- `r1_5526138e` (J=0.7097): passed=`True`, status=`PROVEN`, scope=`2state_post_reset_unbounded`
