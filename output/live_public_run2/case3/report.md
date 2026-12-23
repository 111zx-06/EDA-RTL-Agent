# RTL 自动优化评测报告 — `case3` (`fixed_point_subtractor`)

- 最终交付状态：**`PASS`** (`PROVEN`, Trust Tier `1`)
- 证明范围 (`ProofScope`)：`gold_baseline`
- 交付候选：`gold`（是否回退 Gold：`True`）
- 终止原因：`max_rounds_reached(3/3)`
- Token 账本：Prompt `10128` / Completion `3279` / Total `13407`（估算 `¥0.04649`），耗时 `48.67s`

## 性能对比（Nangate45, `BUF_X1` / `load 10`）

| 指标 | Baseline (Gold) | Delivered (`optimized.v`) | 变化 |
| :--- | :---: | :---: | :---: |
| Area (µm²) | 518.966 | 518.966 | +0.00% |
| Delay (ps) | 995.16 | 995.16 | +0.00% |
| LTP Depth | 32 | 32 | +0.00% |
| Proxy Score `J` | 0.8000 | 0.8 | +0.00% |

## 迭代轨迹摘要

- Round 1: strategy=`carry_chain_prefix_tree`, status=`FAIL(SYNTAX_ERROR)`, area=None, delay=None, J=None — iverilog syntax error: /mnt/c/workspace/EDA/output/live_public_run2/case3/candidates/r1_468235d9_p2.
- Round 2: strategy=`carry_select_precompute`, status=`PROVEN(POOL)`, area=389.158, delay=1702.78, J=0.8882 — Accepted into ElitePool
- Round 3: strategy=`resource_sharing_cse`, status=`PROVEN(POOL)`, area=504.602, delay=1130.75, J=0.827 — Accepted into ElitePool
