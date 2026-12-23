# RTL 自动优化评测报告 — `case4` (`div_16bit`)

- 最终交付状态：**`PASS`** (`PROVEN`, Trust Tier `1`)
- 证明范围 (`ProofScope`)：`gold_baseline`
- 交付候选：`gold`（是否回退 Gold：`True`）
- 终止原因：`patience_exhausted(no_improve_streak=4)`
- Token 账本：Prompt `30880` / Completion `10072` / Total `40952`（估算 `¥0.14234`），耗时 `66.01s`

## 性能对比（Nangate45, `BUF_X1` / `load 10`）

| 指标 | Baseline (Gold) | Delivered (`optimized.v`) | 变化 |
| :--- | :---: | :---: | :---: |
| Area (µm²) | 840.56 | 840.56 | +0.00% |
| Delay (ps) | 2775.26 | 2775.26 | +0.00% |
| LTP Depth | 67 | 67 | +0.00% |
| Proxy Score `J` | 0.8000 | 0.8 | +0.00% |

## 迭代轨迹摘要

- Round 1: strategy=`cmp_sub_fusion`, status=`FAIL(COMB_NEQ)`, area=None, delay=None, J=None — Formal counterexample found in l1_comb_fraig
- Round 2: strategy=`carry_chain_prefix_tree`, status=`PROVEN(POOL)`, area=701.176, delay=4057.98, J=0.8558 — Accepted into ElitePool
- Round 3: strategy=`pareto_repair_delay`, status=`FAIL(SYNTAX_ERROR)`, area=None, delay=None, J=None — iverilog syntax error: /mnt/c/workspace/EDA/output/v22_live_c4_c7/public/1/A/case4/candidates/r3_c4e
- Round 4: strategy=`carry_select_precompute`, status=`PROVEN(POOL)`, area=716.072, delay=3930.06, J=0.8508 — Accepted into ElitePool
