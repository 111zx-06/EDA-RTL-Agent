# RTL 自动优化评测报告 — `case4` (`div_16bit`)

- 最终交付状态：**`PASS`** (`PROVEN`, Trust Tier `1`)
- 证明范围 (`ProofScope`)：`gold_baseline`
- 交付候选：`gold`（是否回退 Gold：`True`）
- 终止原因：`runtime_budget_exhausted(419.5s/360.0s)`
- Token 账本：Prompt `6040` / Completion `30022` / Total `36062`（估算 `¥0.25226`），耗时 `419.54s`

## 性能对比（Nangate45, `BUF_X1` / `load 10`）

| 指标 | Baseline (Gold) | Delivered (`optimized.v`) | 变化 |
| :--- | :---: | :---: | :---: |
| Area (µm²) | 840.56 | 840.56 | +0.00% |
| Delay (ps) | 2775.26 | 2775.26 | +0.00% |
| LTP Depth | 67 | 67 | +0.00% |
| Proxy Score `J` | 0.8000 | 0.8 | +0.00% |

## 迭代轨迹摘要

- Round 1: strategy=`cmp_sub_fusion`, status=`PROVEN(POOL)`, area=960.526, delay=3056.93, J=0.9018 — Accepted into ElitePool
- Round 2: strategy=`carry_chain_prefix_tree`, status=`PARSE_ERROR`, area=None, delay=None, J=None — finish=length | head=''
