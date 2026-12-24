# RTL 自动优化评测报告 — `case3` (`fixed_point_subtractor`)

- 最终交付状态：**`PASS`** (`PROVEN`, Trust Tier `1`)
- 证明范围 (`ProofScope`)：`unified_eval(sby:PASS, eqy:PASS; unified:PASS, official:PASS) + alt[PROVEN,PROVEN]`
- 交付候选：`r1_d414ad25`（是否回退 Gold：`False`）
- 终止原因：`patience_exhausted(no_improve_streak=2)`
- Token 账本：Prompt `8420` / Completion `2157` / Total `10577`（估算 `¥0.03410`），耗时 `22.12s`

## 性能对比（Nangate45, `BUF_X1` / `load 10`）

| 指标 | Baseline (Gold) | Delivered (`optimized.v`) | 变化 |
| :--- | :---: | :---: | :---: |
| Area (µm²) | 518.966 | 468.16 | -9.79% |
| Delay (ps) | 995.16 | 1011.51 | +1.64% |
| LTP Depth | 32 | 29 | -9.38% |
| Proxy Score `J` | 0.8000 | 0.75598 | -5.50% |

## 迭代轨迹摘要

- Round 1: strategy=`cond_arith_refactor`, status=`PROVEN(BEST)`, area=468.16, delay=1011.51, J=0.756 — Accepted into ElitePool
- Round 2: strategy=`cmp_sub_fusion`, status=`PROVEN(POOL)`, area=510.454, delay=1046.7, J=0.8073 — Accepted into ElitePool
- Round 3: strategy=`resource_sharing_cse`, status=`FAIL(COMB_NEQ)`, area=None, delay=None, J=None — Formal counterexample found in l1_comb_fraig

## 非默认参数覆盖

- `{'Q': 7, 'N': 16}` · valid · Formal equivalence proven
- `{'Q': 18, 'N': 40}` · valid · Formal equivalence proven
- `{'Q': 15, 'N': 28}` · unverified · self-check limit
- `{'Q': 15, 'N': 36}` · unverified · self-check limit
- `{'Q': 14, 'N': 32}` · unverified · self-check limit
- `{'Q': 16, 'N': 32}` · unverified · self-check limit

## FinalVerifier 终审与回滚记录

- `r1_d414ad25` (J=0.756): passed=`True`, status=`PROVEN`, scope=`unified_eval(sby:PASS, eqy:PASS; unified:PASS, official:PASS) + alt[PROVEN,PROVEN]`
  - `{'Q': 7, 'N': 16}` · PROVEN · 2state_unbounded_xfree_param({'Q': 7, 'N': 16})
  - `{'Q': 18, 'N': 40}` · PROVEN · 2state_unbounded_xfree_param({'Q': 18, 'N': 40})
