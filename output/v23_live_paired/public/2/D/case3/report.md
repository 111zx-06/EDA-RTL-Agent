# RTL 自动优化评测报告 — `case3` (`fixed_point_subtractor`)

- 最终交付状态：**`PASS`** (`PROVEN`, Trust Tier `1`)
- 证明范围 (`ProofScope`)：`unified_eval(sby:PASS, eqy:PASS; unified:PASS, official:PASS) + alt[PROVEN,PROVEN]`
- 交付候选：`r3_d770df71`（是否回退 Gold：`False`）
- 终止原因：`max_rounds_reached(4/4)`
- Token 账本：Prompt `18623` / Completion `6507` / Total `25130`（估算 `¥0.08930`），耗时 `37.39s`

## 性能对比（Nangate45, `BUF_X1` / `load 10`）

| 指标 | Baseline (Gold) | Delivered (`optimized.v`) | 变化 |
| :--- | :---: | :---: | :---: |
| Area (µm²) | 518.966 | 496.356 | -4.36% |
| Delay (ps) | 995.16 | 1000.56 | +0.54% |
| LTP Depth | 32 | 29 | -9.38% |
| Proxy Score `J` | 0.8000 | 0.77984 | -2.52% |

## 迭代轨迹摘要

- Round 1: strategy=`cmp_sub_fusion`, status=`PROVEN(POOL)`, area=516.572, delay=1019.33, J=0.805 — Accepted into ElitePool
- Round 2: strategy=`carry_chain_prefix_tree`, status=`PROVEN(POOL)`, area=550.354, delay=932.33, J=0.8113 — Accepted into ElitePool
- Round 3: strategy=`cond_arith_refactor`, status=`PROVEN(BEST)`, area=496.356, delay=1000.56, J=0.7798 — Accepted into ElitePool
- Round 4: strategy=`carry_select_precompute`, status=`PROVEN(POOL)`, area=516.04, delay=1077.16, J=0.8219 — Accepted into ElitePool

## 非默认参数覆盖

- `{'Q': 7, 'N': 16}` · valid · Formal equivalence proven
- `{'Q': 18, 'N': 40}` · valid · Formal equivalence proven
- `{'Q': 15, 'N': 28}` · unverified · self-check limit
- `{'Q': 15, 'N': 36}` · unverified · self-check limit
- `{'Q': 14, 'N': 32}` · unverified · self-check limit
- `{'Q': 16, 'N': 32}` · unverified · self-check limit

## FinalVerifier 终审与回滚记录

- `r3_d770df71` (J=0.7798): passed=`True`, status=`PROVEN`, scope=`unified_eval(sby:PASS, eqy:PASS; unified:PASS, official:PASS) + alt[PROVEN,PROVEN]`
  - `{'Q': 7, 'N': 16}` · PROVEN · 2state_unbounded_xfree_param({'Q': 7, 'N': 16})
  - `{'Q': 18, 'N': 40}` · PROVEN · 2state_unbounded_xfree_param({'Q': 18, 'N': 40})
