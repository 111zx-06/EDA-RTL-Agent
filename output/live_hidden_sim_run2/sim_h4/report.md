# RTL 自动优化评测报告 — `sim_h4` (`iter_gcd_unit`)

- 最终交付状态：**`PASS`** (`PROVEN`, Trust Tier `1`)
- 证明范围 (`ProofScope`)：`gold_baseline`
- 交付候选：`gold`（是否回退 Gold：`True`）
- 终止原因：`api_error_rollback(APIStatusError: Error code: 402 - Insufficient Balance (request_id: 3fc22849-edd8-497a-a96d-6a5761054ae2))`
- Token 账本：Prompt `0` / Completion `0` / Total `0`（估算 `¥0.00000`），耗时 `11.75s`

## 性能对比（Nangate45, `BUF_X1` / `load 10`）

| 指标 | Baseline (Gold) | Delivered (`optimized.v`) | 变化 |
| :--- | :---: | :---: | :---: |
| Area (µm²) | 356.174 | 356.174 | +0.00% |
| Delay (ps) | 554.39 | 554.39 | +0.00% |
| LTP Depth | 11 | 11 | +0.00% |
| Proxy Score `J` | 0.8000 | 0.8 | +0.00% |

## 迭代轨迹摘要

- Round 1: strategy=`cmp_sub_fusion`, status=`API_ERROR`, area=None, delay=None, J=None — APIStatusError: Error code: 402 - Insufficient Balance (request_id: 3fc22849-edd8-497a-a96d-6a5761054ae2)
