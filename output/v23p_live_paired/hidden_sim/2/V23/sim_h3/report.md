# RTL 自动优化评测报告 — `sim_h3` (`gated_ring_buf`)

- 最终交付状态：**`PASS`** (`PROVEN`, Trust Tier `1`)
- 证明范围 (`ProofScope`)：`gold_baseline`
- 交付候选：`gold`（是否回退 Gold：`True`）
- 终止原因：`patience_exhausted(no_improve_streak=3)`
- Token 账本：Prompt `14831` / Completion `4178` / Total `19009`（估算 `¥0.06309`），耗时 `75.36s`

## 性能对比（Nangate45, `BUF_X1` / `load 10`）

| 指标 | Baseline (Gold) | Delivered (`optimized.v`) | 变化 |
| :--- | :---: | :---: | :---: |
| Area (µm²) | 331.968 | 331.968 | +0.00% |
| Delay (ps) | 261.66 | 261.66 | +0.00% |
| LTP Depth | 6 | 6 | +0.00% |
| Proxy Score `J` | 0.8000 | 0.8 | +0.00% |

## 迭代轨迹摘要

- Round 1: strategy=`cmp_sub_fusion`, status=`BOUNDED_PASS(POOL)`, area=353.514, delay=269.14, J=0.841 — Accepted into ElitePool
- Round 2: strategy=`cond_arith_refactor`, status=`BOUNDED_PASS(POOL)`, area=311.752, delay=299.11, J=0.8125 — Accepted into ElitePool
- Round 3: strategy=`resource_sharing_cse`, status=`BOUNDED_PASS(POOL)`, area=288.344, delay=359.44, J=0.8464 — Accepted into ElitePool
- Round 4: strategy=`pareto_repair_delay`, status=`BOUNDED_PASS(POOL)`, area=284.62, delay=344.04, J=0.8231 — Accepted into ElitePool
