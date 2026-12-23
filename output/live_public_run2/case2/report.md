# RTL 自动优化评测报告 — `case2` (`fp_rounding`)

- 最终交付状态：**`PASS`** (`PROVEN`, Trust Tier `1`)
- 证明范围 (`ProofScope`)：`gold_baseline`
- 交付候选：`gold`（是否回退 Gold：`True`）
- 终止原因：`max_rounds_reached(3/3)`
- Token 账本：Prompt `10246` / Completion `3342` / Total `13588`（估算 `¥0.04723`），耗时 `109.37s`

## 性能对比（Nangate45, `BUF_X1` / `load 10`）

| 指标 | Baseline (Gold) | Delivered (`optimized.v`) | 变化 |
| :--- | :---: | :---: | :---: |
| Area (µm²) | 115.178 | 115.178 | +0.00% |
| Delay (ps) | 781.59 | 781.59 | +0.00% |
| LTP Depth | 12 | 12 | +0.00% |
| Proxy Score `J` | 0.8000 | 0.8 | +0.00% |

## 迭代轨迹摘要

- Round 1: strategy=`control_data_decouple`, status=`PROVEN(DROP)`, area=115.178, delay=781.59, J=0.8 — Duplicate PPA fingerprint with gold
- Round 2: strategy=`carry_select_precompute`, status=`PROVEN(DROP)`, area=115.178, delay=781.59, J=0.8 — Duplicate normalized RTL hash
- Round 3: strategy=`carry_chain_prefix_tree`, status=`PROVEN(DROP)`, area=115.178, delay=781.59, J=0.8 — Duplicate normalized RTL hash
