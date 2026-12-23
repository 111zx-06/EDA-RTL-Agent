# RTL 自动优化评测报告 — `sim_h2` (`packet_fsm_ctrl`)

- 最终交付状态：**`PASS`** (`PROVEN`, Trust Tier `1`)
- 证明范围 (`ProofScope`)：`2state_post_reset_unbounded`
- 交付候选：`r2_2c0eb0f6`（是否回退 Gold：`False`）
- 终止原因：`max_rounds_reached(5/5)`
- Token 账本：Prompt `14017` / Completion `7196` / Total `21213`（估算 `¥0.08560`），耗时 `48.92s`

## 性能对比（Nangate45, `BUF_X1` / `load 10`）

| 指标 | Baseline (Gold) | Delivered (`optimized.v`) | 变化 |
| :--- | :---: | :---: | :---: |
| Area (µm²) | 483.854 | 484.918 | +0.22% |
| Delay (ps) | 519.76 | 477.67 | -8.10% |
| LTP Depth | 13 | 12 | -7.69% |
| Proxy Score `J` | 0.8000 | 0.77681 | -2.90% |

## 迭代轨迹摘要

- Round 1: strategy=`state_reg_pruning`, status=`PROVEN(POOL)`, area=494.228, delay=512.46, J=0.8065 — Accepted into ElitePool
- Round 2: strategy=`mux_tree_restructure`, status=`PROVEN(BEST)`, area=484.918, delay=477.67, J=0.7768 — Accepted into ElitePool
- Round 3: strategy=`fsm_encoding_opt`, status=`PROVEN(POOL)`, area=498.484, delay=508.0, J=0.8083 — Accepted into ElitePool
- Round 4: strategy=`carry_chain_prefix_tree`, status=`PROVEN(POOL)`, area=485.982, delay=489.33, J=0.7846 — Accepted into ElitePool
- Round 5: strategy=`carry_select_precompute`, status=`PROVEN(POOL)`, area=478.534, delay=605.6, J=0.844 — Accepted into ElitePool

## FinalVerifier 终审与回滚记录

- `r2_2c0eb0f6` (J=0.7768): passed=`True`, status=`PROVEN`, scope=`2state_post_reset_unbounded`
