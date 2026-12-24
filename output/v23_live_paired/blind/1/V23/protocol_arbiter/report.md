# RTL 自动优化评测报告 — `protocol_arbiter` (`protocol_arbiter`)

- 最终交付状态：**`PASS`** (`PROVEN`, Trust Tier `1`)
- 证明范围 (`ProofScope`)：`gold_baseline`
- 交付候选：`gold`（是否回退 Gold：`True`）
- 终止原因：`patience_exhausted(no_improve_streak=3)`
- Token 账本：Prompt `36103` / Completion `13032` / Total `49135`（估算 `¥0.17646`），耗时 `66.90s`

## 性能对比（Nangate45, `BUF_X1` / `load 10`）

| 指标 | Baseline (Gold) | Delivered (`optimized.v`) | 变化 |
| :--- | :---: | :---: | :---: |
| Area (µm²) | 389.424 | 389.424 | +0.00% |
| Delay (ps) | 383.98 | 383.98 | +0.00% |
| LTP Depth | 9 | 9 | +0.00% |
| Proxy Score `J` | 0.8000 | 0.8 | +0.00% |

## 迭代轨迹摘要

- Round 1: strategy=`cmp_sub_fusion`, status=`PATCH_TRUNCATED`, area=None, delay=None, J=None — patch#1 finish=length: Truncated patch
- Round 2: strategy=`cond_arith_refactor`, status=`BOUNDED_PASS(POOL)`, area=413.63, delay=523.61, J=0.9402 — Accepted into ElitePool
- Round 3: strategy=`resource_sharing_cse`, status=`BOUNDED_PASS(POOL)`, area=379.05, delay=528.77, J=0.8998 — Accepted into ElitePool
- Round 4: strategy=`mux_tree_restructure`, status=`BOUNDED_PASS(POOL)`, area=405.916, delay=466.06, J=0.8853 — Accepted into ElitePool
