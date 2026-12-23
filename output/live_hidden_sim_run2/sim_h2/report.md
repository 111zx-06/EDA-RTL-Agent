# RTL 自动优化评测报告 — `sim_h2` (`packet_fsm_ctrl`)

- 最终交付状态：**`PASS`** (`PROVEN`, Trust Tier `1`)
- 证明范围 (`ProofScope`)：`gold_baseline`
- 交付候选：`gold`（是否回退 Gold：`True`）
- 终止原因：`api_error_rollback(APIStatusError: Error code: 402 - Insufficient Balance (request_id: 4f1e280e-91b9-49e7-a480-c8f10aa5a4c8))`
- Token 账本：Prompt `0` / Completion `0` / Total `0`（估算 `¥0.00000`），耗时 `11.99s`

## 性能对比（Nangate45, `BUF_X1` / `load 10`）

| 指标 | Baseline (Gold) | Delivered (`optimized.v`) | 变化 |
| :--- | :---: | :---: | :---: |
| Area (µm²) | 483.854 | 483.854 | +0.00% |
| Delay (ps) | 519.76 | 519.76 | +0.00% |
| LTP Depth | 13 | 13 | +0.00% |
| Proxy Score `J` | 0.8000 | 0.8 | +0.00% |

## 迭代轨迹摘要

- Round 1: strategy=`state_reg_pruning`, status=`API_ERROR`, area=None, delay=None, J=None — APIStatusError: Error code: 402 - Insufficient Balance (request_id: 4f1e280e-91b9-49e7-a480-c8f10aa5a4c8)
