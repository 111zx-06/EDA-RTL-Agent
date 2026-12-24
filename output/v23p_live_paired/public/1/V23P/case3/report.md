# RTL 自动优化评测报告 — `case3` (`fixed_point_subtractor`)

- 最终交付状态：**`PASS`** (`PROVEN`, Trust Tier `1`)
- 证明范围 (`ProofScope`)：`unified_eval(sby:PASS, eqy:PASS; unified:PASS, official:PASS) + alt[PROVEN,PROVEN]`
- 交付候选：`r1_aec60d78`（是否回退 Gold：`False`）
- 终止原因：`max_rounds_reached(4/4)`
- Token 账本：Prompt `11021` / Completion `3178` / Total `14199`（估算 `¥0.04747`），耗时 `28.20s`

## 性能对比（Nangate45, `BUF_X1` / `load 10`）

| 指标 | Baseline (Gold) | Delivered (`optimized.v`) | 变化 |
| :--- | :---: | :---: | :---: |
| Area (µm²) | 518.966 | 505.666 | -2.56% |
| Delay (ps) | 995.16 | 1004.84 | +0.97% |
| LTP Depth | 32 | 32 | +0.00% |
| Proxy Score `J` | 0.8000 | 0.7901 | -1.24% |

## 迭代轨迹摘要

- Round 1: strategy=`cond_arith_refactor`, status=`PROVEN(BEST)`, area=505.666, delay=1004.84, J=0.7901 — Accepted into ElitePool
- Round 2: strategy=`cmp_sub_fusion`, status=`PROVEN(POOL)`, area=484.652, delay=1131.95, J=0.8082 — Accepted into ElitePool
- Round 3: strategy=`pareto_repair_delay`, status=`PROVEN(POOL)`, area=517.37, delay=1137.92, J=0.8415 — Accepted into ElitePool
- Round 4: strategy=`resource_sharing_cse`, status=`PROVEN(POOL)`, area=427.994, delay=1318.69, J=0.8099 — Accepted into ElitePool

## 非默认参数覆盖

- `{'Q': 7, 'N': 16}` · valid · Formal equivalence proven
- `{'Q': 18, 'N': 40}` · valid · Formal equivalence proven
- `{'Q': 15, 'N': 28}` · unverified · self-check limit
- `{'Q': 15, 'N': 36}` · unverified · self-check limit
- `{'Q': 14, 'N': 32}` · unverified · self-check limit
- `{'Q': 16, 'N': 32}` · unverified · self-check limit

## FinalVerifier 终审与回滚记录

- `r1_aec60d78` (J=0.7901): passed=`True`, status=`PROVEN`, scope=`unified_eval(sby:PASS, eqy:PASS; unified:PASS, official:PASS) + alt[PROVEN,PROVEN]`
  - `{'Q': 7, 'N': 16}` · PROVEN · 2state_unbounded_xfree_param({'Q': 7, 'N': 16})
  - `{'Q': 18, 'N': 40}` · PROVEN · 2state_unbounded_xfree_param({'Q': 18, 'N': 40})
