# RTL 自动优化评测报告 — `sim_h3` (`gated_ring_buf`)

- 最终交付状态：**`PASS`** (`PROVEN`, Trust Tier `1`)
- 证明范围 (`ProofScope`)：`gold_baseline`
- 交付候选：`gold`（是否回退 Gold：`True`）
- 终止原因：`api_error_rollback(APIStatusError: Error code: 402 - Insufficient Balance (request_id: 5983bdfb-1e34-459e-b410-46f80e11e969))`
- Token 账本：Prompt `0` / Completion `0` / Total `0`（估算 `¥0.00000`），耗时 `11.91s`

## 性能对比（Nangate45, `BUF_X1` / `load 10`）

| 指标 | Baseline (Gold) | Delivered (`optimized.v`) | 变化 |
| :--- | :---: | :---: | :---: |
| Area (µm²) | 331.968 | 331.968 | +0.00% |
| Delay (ps) | 261.66 | 261.66 | +0.00% |
| LTP Depth | 6 | 6 | +0.00% |
| Proxy Score `J` | 0.8000 | 0.8 | +0.00% |

## 迭代轨迹摘要

- Round 1: strategy=`state_reg_pruning`, status=`API_ERROR`, area=None, delay=None, J=None — APIStatusError: Error code: 402 - Insufficient Balance (request_id: 5983bdfb-1e34-459e-b410-46f80e11e969)
