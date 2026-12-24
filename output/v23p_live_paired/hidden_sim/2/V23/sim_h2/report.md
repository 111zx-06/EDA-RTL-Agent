# RTL 自动优化评测报告 — `sim_h2` (`packet_fsm_ctrl`)

- 最终交付状态：**`PASS`** (`PROVEN`, Trust Tier `1`)
- 证明范围 (`ProofScope`)：`2state_post_reset_unbounded`
- 交付候选：`r2_3eabbb4f`（是否回退 Gold：`False`）
- 终止原因：`patience_exhausted(no_improve_streak=2)`
- Token 账本：Prompt `13867` / Completion `6684` / Total `20551`（估算 `¥0.08121`），耗时 `30.89s`

## 性能对比（Nangate45, `BUF_X1` / `load 10`）

| 指标 | Baseline (Gold) | Delivered (`optimized.v`) | 变化 |
| :--- | :---: | :---: | :---: |
| Area (µm²) | 483.854 | 484.918 | +0.22% |
| Delay (ps) | 519.76 | 477.67 | -8.10% |
| LTP Depth | 13 | 12 | -7.69% |
| Proxy Score `J` | 0.8000 | 0.77681 | -2.90% |

## 迭代轨迹摘要

- Round 1: strategy=`resource_sharing_cse`, status=`PROVEN(POOL)`, area=529.34, delay=571.53, J=0.8769 — Accepted into ElitePool
- Round 2: strategy=`control_data_decouple`, status=`PROVEN(BEST)`, area=484.918, delay=477.67, J=0.7768 — Accepted into ElitePool
- Round 3: strategy=`state_reg_pruning`, status=`PROVEN(POOL)`, area=494.76, delay=482.26, J=0.7896 — Accepted into ElitePool
- Round 4: strategy=`mux_tree_restructure`, status=`PROVEN(DUP_PPA_RETRY)`, area=484.918, delay=477.67, J=0.7768 — Duplicate PPA fingerprint with r2_3eabbb4f -> free anti-dup rewrite
- Round 4: strategy=`mux_tree_restructure`, status=`PROVEN(POOL)`, area=486.78, delay=502.23, J=0.7929 — Accepted into ElitePool

## FinalVerifier 终审与回滚记录

- `r2_3eabbb4f` (J=0.7768): passed=`True`, status=`PROVEN`, scope=`2state_post_reset_unbounded`
