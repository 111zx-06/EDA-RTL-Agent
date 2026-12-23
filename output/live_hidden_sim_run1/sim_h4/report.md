# RTL 自动优化评测报告 — `sim_h4` (`iter_gcd_unit`)

- 最终交付状态：**`PASS`** (`PROVEN`, Trust Tier `1`)
- 证明范围 (`ProofScope`)：`2state_post_reset_unbounded`
- 交付候选：`r4_7c129212`（是否回退 Gold：`False`）
- 终止原因：`max_rounds_reached(4/4)`
- Token 账本：Prompt `11075` / Completion `3396` / Total `14471`（估算 `¥0.04932`），耗时 `148.51s`

## 性能对比（Nangate45, `BUF_X1` / `load 10`）

| 指标 | Baseline (Gold) | Delivered (`optimized.v`) | 变化 |
| :--- | :---: | :---: | :---: |
| Area (µm²) | 356.174 | 336.224 | -5.60% |
| Delay (ps) | 554.39 | 415.87 | -24.99% |
| LTP Depth | 11 | 10 | -9.09% |
| Proxy Score `J` | 0.8000 | 0.69704 | -12.87% |

## 迭代轨迹摘要

- Round 1: strategy=`carry_chain_prefix_tree`, status=`PROVEN(BEST)`, area=317.87, delay=506.72, J=0.7204 — Accepted into ElitePool
- Round 2: strategy=`state_reg_pruning`, status=`PROVEN(BEST)`, area=312.816, delay=488.23, J=0.7033 — Accepted into ElitePool
- Round 3: strategy=`fsm_encoding_opt`, status=`DUPLICATE`, area=None, delay=None, J=None — Duplicate RTL hash 1049ecc79b
- Round 4: strategy=`carry_select_precompute`, status=`PROVEN(BEST)`, area=336.224, delay=415.87, J=0.697 — Accepted into ElitePool

## FinalVerifier 终审与回滚记录

- `r4_7c129212` (J=0.697): passed=`True`, status=`PROVEN`, scope=`2state_post_reset_unbounded`
