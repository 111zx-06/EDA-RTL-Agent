# RTL 自动优化评测报告 — `case4` (`div_16bit`)

- 最终交付状态：**`PASS`** (`PROVEN`, Trust Tier `1`)
- 证明范围 (`ProofScope`)：`gold_baseline`
- 交付候选：`gold`（是否回退 Gold：`True`）
- 终止原因：`patience_exhausted(no_improve_streak=4)`
- Token 账本：Prompt `32171` / Completion `11440` / Total `43611`（估算 `¥0.15586`），耗时 `62.28s`

## 性能对比（Nangate45, `BUF_X1` / `load 10`）

| 指标 | Baseline (Gold) | Delivered (`optimized.v`) | 变化 |
| :--- | :---: | :---: | :---: |
| Area (µm²) | 840.56 | 840.56 | +0.00% |
| Delay (ps) | 2775.26 | 2775.26 | +0.00% |
| LTP Depth | 67 | 67 | +0.00% |
| Proxy Score `J` | 0.8000 | 0.8 | +0.00% |

## 迭代轨迹摘要

- Round 1: strategy=`cmp_sub_fusion`, status=`PATCH_TRUNCATED`, area=None, delay=None, J=None — patch#1 finish=length: Truncated patch
- Round 2: strategy=`carry_chain_prefix_tree`, status=`FAIL(COMB_NEQ)`, area=None, delay=None, J=None — Formal counterexample found in l1_comb_fraig
- Round 3: strategy=`carry_select_precompute`, status=`PROVEN(POOL)`, area=709.954, delay=3953.4, J=0.8497 — Accepted into ElitePool
- Round 4: strategy=`pareto_repair_delay`, status=`FAIL(COMB_NEQ)`, area=None, delay=None, J=None — Formal counterexample found in l1_comb_fraig
