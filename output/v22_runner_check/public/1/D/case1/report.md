# RTL 自动优化评测报告 — `case1` (`barrel_shifter`)

- 最终交付状态：**`PASS`** (`PROVEN`, Trust Tier `1`)
- 证明范围 (`ProofScope`)：`gold_baseline`
- 交付候选：`gold`（是否回退 Gold：`True`）
- 终止原因：`max_rounds_reached(1/1)`
- Token 账本：Prompt `3439` / Completion `944` / Total `4383`（估算 `¥0.01443`），耗时 `16.25s`

## 性能对比（Nangate45, `BUF_X1` / `load 10`）

| 指标 | Baseline (Gold) | Delivered (`optimized.v`) | 变化 |
| :--- | :---: | :---: | :---: |
| Area (µm²) | 45.752 | 45.752 | +0.00% |
| Delay (ps) | 213.25 | 213.25 | +0.00% |
| LTP Depth | 5 | 5 | +0.00% |
| Proxy Score `J` | 0.8000 | 0.8 | +0.00% |

## 迭代轨迹摘要

- Round 1: strategy=`mux_tree_restructure`, status=`DUPLICATE`, area=None, delay=None, J=None — Duplicate RTL hash cd05bb530e (after anti-dup retry=True)
