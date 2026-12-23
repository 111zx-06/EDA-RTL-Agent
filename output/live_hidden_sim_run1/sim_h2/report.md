# RTL 自动优化评测报告 — `sim_h2` (`packet_fsm_ctrl`)

- 最终交付状态：**`PASS`** (`PROVEN`, Trust Tier `1`)
- 证明范围 (`ProofScope`)：`gold_baseline`
- 交付候选：`gold`（是否回退 Gold：`True`）
- 终止原因：`patience_exhausted(no_improve_streak=3)`
- Token 账本：Prompt `12361` / Completion `4576` / Total `16937`（估算 `¥0.06133`），耗时 `117.77s`

## 性能对比（Nangate45, `BUF_X1` / `load 10`）

| 指标 | Baseline (Gold) | Delivered (`optimized.v`) | 变化 |
| :--- | :---: | :---: | :---: |
| Area (µm²) | 483.854 | 483.854 | +0.00% |
| Delay (ps) | 519.76 | 519.76 | +0.00% |
| LTP Depth | 13 | 13 | +0.00% |
| Proxy Score `J` | 0.8000 | 0.8 | +0.00% |

## 迭代轨迹摘要

- Round 1: strategy=`state_reg_pruning`, status=`PROVEN(DROP)`, area=483.854, delay=519.76, J=0.8 — Duplicate normalized RTL hash
- Round 2: strategy=`fsm_encoding_opt`, status=`PROVEN(POOL)`, area=475.874, delay=556.38, J=0.8129 — Accepted into ElitePool
- Round 3: strategy=`carry_chain_prefix_tree`, status=`PROVEN(DROP)`, area=483.854, delay=519.76, J=0.8 — Duplicate PPA fingerprint with gold
