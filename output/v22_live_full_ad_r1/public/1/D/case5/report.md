# RTL 自动优化评测报告 — `case5` (`verified_accu`)

- 最终交付状态：**`PASS`** (`PROVEN`, Trust Tier `1`)
- 证明范围 (`ProofScope`)：`gold_baseline`
- 交付候选：`gold`（是否回退 Gold：`True`）
- 终止原因：`patience_exhausted(no_improve_streak=4)`
- Token 账本：Prompt `11363` / Completion `5210` / Total `16573`（估算 `¥0.06441`），耗时 `36.74s`

## 性能对比（Nangate45, `BUF_X1` / `load 10`）

| 指标 | Baseline (Gold) | Delivered (`optimized.v`) | 变化 |
| :--- | :---: | :---: | :---: |
| Area (µm²) | 172.634 | 172.634 | +0.00% |
| Delay (ps) | 361.95 | 361.95 | +0.00% |
| LTP Depth | 10 | 10 | +0.00% |
| Proxy Score `J` | 0.8000 | 0.8 | +0.00% |

## 迭代轨迹摘要

- Round 1: strategy=`state_reg_pruning`, status=`PROVEN(POOL)`, area=188.062, delay=391.22, J=0.8689 — Accepted into ElitePool
- Round 2: strategy=`carry_chain_prefix_tree`, status=`PROVEN(POOL)`, area=162.26, delay=523.1, J=0.9035 — Accepted into ElitePool
- Round 3: strategy=`fsm_encoding_opt`, status=`PROVEN(POOL)`, area=179.816, delay=391.63, J=0.8454 — Accepted into ElitePool
- Round 4: strategy=`carry_select_precompute`, status=`PROVEN(POOL)`, area=197.106, delay=379.33, J=0.8853 — Accepted into ElitePool
