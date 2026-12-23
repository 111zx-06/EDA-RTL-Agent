# RTL 自动优化评测报告 — `sim_h3` (`gated_ring_buf`)

- 最终交付状态：**`PASS`** (`PROVEN`, Trust Tier `1`)
- 证明范围 (`ProofScope`)：`gold_baseline`
- 交付候选：`gold`（是否回退 Gold：`True`）
- 终止原因：`patience_exhausted(no_improve_streak=3)`
- Token 账本：Prompt `9744` / Completion `2541` / Total `12285`（估算 `¥0.03982`），耗时 `149.45s`

## 性能对比（Nangate45, `BUF_X1` / `load 10`）

| 指标 | Baseline (Gold) | Delivered (`optimized.v`) | 变化 |
| :--- | :---: | :---: | :---: |
| Area (µm²) | 331.968 | 331.968 | +0.00% |
| Delay (ps) | 261.66 | 261.66 | +0.00% |
| LTP Depth | 6 | 6 | +0.00% |
| Proxy Score `J` | 0.8000 | 0.8 | +0.00% |

## 迭代轨迹摘要

- Round 1: strategy=`state_reg_pruning`, status=`DUPLICATE`, area=None, delay=None, J=None — Duplicate RTL hash 8432739c37
- Round 2: strategy=`fsm_encoding_opt`, status=`SIM_PASS(POOL)`, area=318.934, delay=306.42, J=0.8317 — Accepted into ElitePool
- Round 3: strategy=`resource_sharing_cse`, status=`SIM_PASS(POOL)`, area=293.398, delay=357.33, J=0.8516 — Accepted into ElitePool
