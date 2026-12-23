# RTL 自动优化评测报告 — `case4` (`div_16bit`)

- 最终交付状态：**`PASS`** (`PROVEN`, Trust Tier `1`)
- 证明范围 (`ProofScope`)：`gold_baseline`
- 交付候选：`gold`（是否回退 Gold：`True`）
- 终止原因：`patience_exhausted(no_improve_streak=4)`
- Token 账本：Prompt `32747` / Completion `15307` / Total `48054`（估算 `¥0.18795`），耗时 `100.17s`

## 性能对比（Nangate45, `BUF_X1` / `load 10`）

| 指标 | Baseline (Gold) | Delivered (`optimized.v`) | 变化 |
| :--- | :---: | :---: | :---: |
| Area (µm²) | 840.56 | 840.56 | +0.00% |
| Delay (ps) | 2775.26 | 2775.26 | +0.00% |
| LTP Depth | 67 | 67 | +0.00% |
| Proxy Score `J` | 0.8000 | 0.8 | +0.00% |

## 迭代轨迹摘要

- Round 1: strategy=`cmp_sub_fusion`, status=`FAIL(COMB_NEQ)`, area=None, delay=None, J=None — Formal counterexample found in l1_comb_fraig
- Round 2: strategy=`carry_chain_prefix_tree`, status=`PATCH_TRUNCATED`, area=None, delay=None, J=None — patch#2 finish=length: Truncated patch
- Round 3: strategy=`carry_select_precompute`, status=`PROVEN(POOL)`, area=692.398, delay=4021.8, J=0.8466 — Accepted into ElitePool
- Round 4: strategy=`pareto_repair_delay`, status=`PROVEN(POOL)`, area=982.604, delay=2627.33, J=0.8685 — Accepted into ElitePool
