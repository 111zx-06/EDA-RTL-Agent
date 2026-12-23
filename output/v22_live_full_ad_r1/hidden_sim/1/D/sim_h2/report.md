# RTL 自动优化评测报告 — `sim_h2` (`packet_fsm_ctrl`)

- 最终交付状态：**`PASS`** (`PROVEN`, Trust Tier `1`)
- 证明范围 (`ProofScope`)：`2state_post_reset_unbounded`
- 交付候选：`r2_2c0eb0f6`（是否回退 Gold：`False`）
- 终止原因：`max_rounds_reached(5/5)`
- Token 账本：Prompt `17308` / Completion `7118` / Total `24426`（估算 `¥0.09156`），耗时 `51.86s`

## 性能对比（Nangate45, `BUF_X1` / `load 10`）

| 指标 | Baseline (Gold) | Delivered (`optimized.v`) | 变化 |
| :--- | :---: | :---: | :---: |
| Area (µm²) | 483.854 | 484.918 | +0.22% |
| Delay (ps) | 519.76 | 477.67 | -8.10% |
| LTP Depth | 13 | 12 | -7.69% |
| Proxy Score `J` | 0.8000 | 0.77681 | -2.90% |

## 迭代轨迹摘要

- Round 1: strategy=`state_reg_pruning`, status=`PROVEN(POOL)`, area=480.13, delay=530.69, J=0.8025 — Accepted into ElitePool
- Round 2: strategy=`mux_tree_restructure`, status=`PROVEN(BEST)`, area=484.918, delay=477.67, J=0.7768 — Accepted into ElitePool
- Round 3: strategy=`fsm_encoding_opt`, status=`PROVEN(POOL)`, area=493.43, delay=501.36, J=0.7993 — Accepted into ElitePool
- Round 4: strategy=`resource_sharing_cse`, status=`PROVEN(POOL)`, area=494.76, delay=482.26, J=0.7896 — Accepted into ElitePool
- Round 5: strategy=`carry_chain_prefix_tree`, status=`PROVEN(POOL)`, area=483.588, delay=513.07, J=0.7959 — Accepted into ElitePool

## FinalVerifier 终审与回滚记录

- `r2_2c0eb0f6` (J=0.7768): passed=`True`, status=`PROVEN`, scope=`2state_post_reset_unbounded`
