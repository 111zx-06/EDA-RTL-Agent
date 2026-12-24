# RTL 自动优化评测报告 — `case3` (`fixed_point_subtractor`)

- 最终交付状态：**`PASS`** (`PROVEN`, Trust Tier `1`)
- 证明范围 (`ProofScope`)：`unified_eval(sby:PASS, eqy:PASS; unified:PASS, official:PASS) + alt[PROVEN,PROVEN]`
- 交付候选：`r2_663c3700`（是否回退 Gold：`False`）
- 终止原因：`max_rounds_reached(4/4)`
- Token 账本：Prompt `11742` / Completion `4101` / Total `15843`（估算 `¥0.05629`），耗时 `31.27s`

## 性能对比（Nangate45, `BUF_X1` / `load 10`）

| 指标 | Baseline (Gold) | Delivered (`optimized.v`) | 变化 |
| :--- | :---: | :---: | :---: |
| Area (µm²) | 518.966 | 502.74 | -3.13% |
| Delay (ps) | 995.16 | 932.63 | -6.28% |
| LTP Depth | 32 | 25 | -21.88% |
| Proxy Score `J` | 0.8000 | 0.76552 | -4.31% |

## 迭代轨迹摘要

- Round 1: strategy=`cond_arith_refactor`, status=`PROVEN(POOL)`, area=505.666, delay=1051.81, J=0.8043 — Accepted into ElitePool
- Round 2: strategy=`cmp_sub_fusion`, status=`PROVEN(BEST)`, area=502.74, delay=932.63, J=0.7655 — Accepted into ElitePool
- Round 3: strategy=`resource_sharing_cse`, status=`PROVEN(POOL)`, area=589.988, delay=1198.06, J=0.9296 — Accepted into ElitePool
- Round 4: strategy=`carry_chain_prefix_tree`, status=`PROVEN(POOL)`, area=631.484, delay=626.09, J=0.7972 — Accepted into ElitePool

## 非默认参数覆盖

- `{'Q': 7, 'N': 16}` · valid · Formal equivalence proven
- `{'Q': 18, 'N': 40}` · valid · Formal equivalence proven
- `{'Q': 15, 'N': 28}` · unverified · self-check limit
- `{'Q': 15, 'N': 36}` · unverified · self-check limit
- `{'Q': 14, 'N': 32}` · unverified · self-check limit
- `{'Q': 16, 'N': 32}` · unverified · self-check limit

## FinalVerifier 终审与回滚记录

- `r2_663c3700` (J=0.7655): passed=`True`, status=`PROVEN`, scope=`unified_eval(sby:PASS, eqy:PASS; unified:PASS, official:PASS) + alt[PROVEN,PROVEN]`
  - `{'Q': 7, 'N': 16}` · PROVEN · 2state_unbounded_xfree_param({'Q': 7, 'N': 16})
  - `{'Q': 18, 'N': 40}` · PROVEN · 2state_unbounded_xfree_param({'Q': 18, 'N': 40})
