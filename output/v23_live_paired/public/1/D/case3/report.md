# RTL 自动优化评测报告 — `case3` (`fixed_point_subtractor`)

- 最终交付状态：**`PASS`** (`PROVEN`, Trust Tier `1`)
- 证明范围 (`ProofScope`)：`gold_baseline`
- 交付候选：`gold`（是否回退 Gold：`True`）
- 终止原因：`max_rounds_reached(4/4)`
- Token 账本：Prompt `18723` / Completion `8231` / Total `26954`（估算 `¥0.10329`），耗时 `34.18s`

## 性能对比（Nangate45, `BUF_X1` / `load 10`）

| 指标 | Baseline (Gold) | Delivered (`optimized.v`) | 变化 |
| :--- | :---: | :---: | :---: |
| Area (µm²) | 518.966 | 518.966 | +0.00% |
| Delay (ps) | 995.16 | 995.16 | +0.00% |
| LTP Depth | 32 | 32 | +0.00% |
| Proxy Score `J` | 0.8000 | 0.8 | +0.00% |

## 迭代轨迹摘要

- Round 1: strategy=`cmp_sub_fusion`, status=`PROVEN(POOL)`, area=393.68, delay=1650.57, J=0.8769 — Accepted into ElitePool
- Round 2: strategy=`carry_chain_prefix_tree`, status=`PROVEN(POOL)`, area=592.648, delay=833.81, J=0.8224 — Accepted into ElitePool
- Round 3: strategy=`pareto_repair_delay`, status=`PROVEN(POOL)`, area=433.314, delay=1499.13, J=0.8694 — Accepted into ElitePool
- Round 4: strategy=`pareto_repair_area`, status=`PATCH_TRUNCATED`, area=None, delay=None, J=None — patch#1 finish=length: Truncated patch

## 非默认参数覆盖

- `{'Q': 7, 'N': 16}` · valid · Formal equivalence proven
- `{'Q': 18, 'N': 40}` · valid · Formal equivalence proven
- `{'Q': 15, 'N': 28}` · unverified · self-check limit
- `{'Q': 15, 'N': 36}` · unverified · self-check limit
- `{'Q': 14, 'N': 32}` · unverified · self-check limit
- `{'Q': 16, 'N': 32}` · unverified · self-check limit
