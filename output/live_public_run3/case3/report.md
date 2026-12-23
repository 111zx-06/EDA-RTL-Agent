# RTL 自动优化评测报告 — `case3` (`fixed_point_subtractor`)

- 最终交付状态：**`PASS`** (`PROVEN`, Trust Tier `1`)
- 证明范围 (`ProofScope`)：`gold_baseline`
- 交付候选：`gold`（是否回退 Gold：`True`）
- 终止原因：`max_rounds_reached(4/4)`
- Token 账本：Prompt `24404` / Completion `7469` / Total `31873`（估算 `¥0.10856`），耗时 `178.13s`

## 性能对比（Nangate45, `BUF_X1` / `load 10`）

| 指标 | Baseline (Gold) | Delivered (`optimized.v`) | 变化 |
| :--- | :---: | :---: | :---: |
| Area (µm²) | 518.966 | 518.966 | +0.00% |
| Delay (ps) | 995.16 | 995.16 | +0.00% |
| LTP Depth | 32 | 32 | +0.00% |
| Proxy Score `J` | 0.8000 | 0.8 | +0.00% |

## 迭代轨迹摘要

- Round 1: strategy=`cmp_sub_fusion`, status=`PROVEN(POOL)`, area=503.272, delay=1100.62, J=0.8167 — Accepted into ElitePool
- Round 2: strategy=`carry_chain_prefix_tree`, status=`FAIL(COMB_NEQ)`, area=None, delay=None, J=None — Formal counterexample found in l1_comb_fraig
- Round 3: strategy=`cond_arith_refactor`, status=`PROVEN(POOL)`, area=505.666, delay=1051.81, J=0.8043 — Accepted into ElitePool
- Round 4: strategy=`carry_select_precompute`, status=`PATCH_APPLY_FAIL`, area=None, delay=None, J=None — patch#2 finish=stop: Block #2 SEARCH snippet is ambiguous (2 matches)
