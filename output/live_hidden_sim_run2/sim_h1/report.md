# RTL 自动优化评测报告 — `sim_h1` (`pipe_mac_alu`)

- 最终交付状态：**`PASS`** (`PROVEN`, Trust Tier `1`)
- 证明范围 (`ProofScope`)：`gold_baseline`
- 交付候选：`gold`（是否回退 Gold：`True`）
- 终止原因：`api_error_rollback(APIStatusError: Error code: 402 - Insufficient Balance (request_id: 5377afa1-39cb-459f-a618-706434f1b163))`
- Token 账本：Prompt `17109` / Completion `4394` / Total `21503`（估算 `¥0.06937`），耗时 `156.85s`

## 性能对比（Nangate45, `BUF_X1` / `load 10`）

| 指标 | Baseline (Gold) | Delivered (`optimized.v`) | 变化 |
| :--- | :---: | :---: | :---: |
| Area (µm²) | 997.5 | 997.5 | +0.00% |
| Delay (ps) | 793.46 | 793.46 | +0.00% |
| LTP Depth | 19 | 19 | +0.00% |
| Proxy Score `J` | 0.8000 | 0.8 | +0.00% |

## 迭代轨迹摘要

- Round 1: strategy=`state_reg_pruning`, status=`FAIL(SEQ_NEQ)`, area=None, delay=None, J=None — SBY counterexample found (abc pdr)
- Round 2: strategy=`mux_tree_restructure`, status=`PATCH_API_ERROR`, area=None, delay=None, J=None — patch#1 API error: APIStatusError: Error code: 402 - Insufficient Balance (request_id: ae85e9a9-0262-48d4-b65b-01cd215f
- Round 3: strategy=`carry_chain_prefix_tree`, status=`API_ERROR`, area=None, delay=None, J=None — APIStatusError: Error code: 402 - Insufficient Balance (request_id: 5377afa1-39cb-459f-a618-706434f1b163)
