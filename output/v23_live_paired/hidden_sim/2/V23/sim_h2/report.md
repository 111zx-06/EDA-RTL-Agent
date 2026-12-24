# RTL 自动优化评测报告 — `sim_h2` (`packet_fsm_ctrl`)

- 最终交付状态：**`PASS`** (`PROVEN`, Trust Tier `1`)
- 证明范围 (`ProofScope`)：`2state_post_reset_unbounded`
- 交付候选：`r1_05bae5a9`（是否回退 Gold：`False`）
- 终止原因：`patience_exhausted(no_improve_streak=2)`
- Token 账本：Prompt `8101` / Completion `3835` / Total `11936`（估算 `¥0.04688`），耗时 `20.79s`

## 性能对比（Nangate45, `BUF_X1` / `load 10`）

| 指标 | Baseline (Gold) | Delivered (`optimized.v`) | 变化 |
| :--- | :---: | :---: | :---: |
| Area (µm²) | 483.854 | 466.298 | -3.63% |
| Delay (ps) | 519.76 | 499.06 | -3.98% |
| LTP Depth | 13 | 12 | -7.69% |
| Proxy Score `J` | 0.8000 | 0.76991 | -3.76% |

## 迭代轨迹摘要

- Round 1: strategy=`resource_sharing_cse`, status=`PROVEN(BEST)`, area=466.298, delay=499.06, J=0.7699 — Accepted into ElitePool
- Round 2: strategy=`control_data_decouple`, status=`PROVEN(POOL)`, area=494.76, delay=482.26, J=0.7896 — Accepted into ElitePool
- Round 3: strategy=`state_reg_pruning`, status=`PROVEN(POOL)`, area=484.918, delay=477.67, J=0.7768 — Accepted into ElitePool

## FinalVerifier 终审与回滚记录

- `r1_05bae5a9` (J=0.7699): passed=`True`, status=`PROVEN`, scope=`2state_post_reset_unbounded`
