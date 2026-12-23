# RTL 自动优化评测报告 — `sim_h1` (`pipe_mac_alu`)

- 最终交付状态：**`PASS`** (`PROVEN`, Trust Tier `1`)
- 证明范围 (`ProofScope`)：`gold_baseline`
- 交付候选：`gold`（是否回退 Gold：`True`）
- 终止原因：`patience_exhausted(no_improve_streak=3)`
- Token 账本：Prompt `25506` / Completion `8503` / Total `34009`（估算 `¥0.11904`），耗时 `233.17s`

## 性能对比（Nangate45, `BUF_X1` / `load 10`）

| 指标 | Baseline (Gold) | Delivered (`optimized.v`) | 变化 |
| :--- | :---: | :---: | :---: |
| Area (µm²) | 997.5 | 997.5 | +0.00% |
| Delay (ps) | 793.46 | 793.46 | +0.00% |
| LTP Depth | 19 | 19 | +0.00% |
| Proxy Score `J` | 0.8000 | 0.8 | +0.00% |

## 迭代轨迹摘要

- Round 1: strategy=`carry_chain_prefix_tree`, status=`FAIL(SEQ_NEQ)`, area=None, delay=None, J=None — SBY counterexample found (abc pdr)
- Round 2: strategy=`carry_select_precompute`, status=`PROVEN(DROP)`, area=997.5, delay=793.46, J=0.8 — Duplicate normalized RTL hash
- Round 3: strategy=`resource_sharing_cse`, status=`PROVEN(POOL)`, area=1000.16, delay=853.87, J=0.8242 — Accepted into ElitePool
