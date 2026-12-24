# RTL 自动优化评测报告 — `sim_h2` (`packet_fsm_ctrl`)

- 最终交付状态：**`PASS`** (`PROVEN`, Trust Tier `1`)
- 证明范围 (`ProofScope`)：`2state_post_reset_unbounded`
- 交付候选：`r2_3acf6401`（是否回退 Gold：`False`）
- 终止原因：`patience_exhausted(no_improve_streak=2)`
- Token 账本：Prompt `14099` / Completion `6035` / Total `20134`（估算 `¥0.07648`），耗时 `28.63s`

## 性能对比（Nangate45, `BUF_X1` / `load 10`）

| 指标 | Baseline (Gold) | Delivered (`optimized.v`) | 变化 |
| :--- | :---: | :---: | :---: |
| Area (µm²) | 483.854 | 484.918 | +0.22% |
| Delay (ps) | 519.76 | 477.67 | -8.10% |
| LTP Depth | 13 | 12 | -7.69% |
| Proxy Score `J` | 0.8000 | 0.77681 | -2.90% |

## 迭代轨迹摘要

- Round 1: strategy=`resource_sharing_cse`, status=`PROVEN(POOL)`, area=544.768, delay=556.02, J=0.8839 — Accepted into ElitePool
- Round 2: strategy=`control_data_decouple`, status=`PROVEN(BEST)`, area=484.918, delay=477.67, J=0.7768 — Accepted into ElitePool
- Round 3: strategy=`state_reg_pruning`, status=`PROVEN(DROP)`, area=483.854, delay=519.76, J=0.8 — Duplicate normalized RTL hash
- Round 4: strategy=`mux_tree_restructure`, status=`PROVEN(POOL)`, area=498.484, delay=476.79, J=0.7903 — Accepted into ElitePool

## FinalVerifier 终审与回滚记录

- `r2_3acf6401` (J=0.7768): passed=`True`, status=`PROVEN`, scope=`2state_post_reset_unbounded`
