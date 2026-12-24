# RTL 自动优化评测报告 — `case3` (`fixed_point_subtractor`)

- 最终交付状态：**`PASS`** (`PROVEN`, Trust Tier `1`)
- 证明范围 (`ProofScope`)：`unified_eval(sby:PASS, eqy:PASS; unified:PASS, official:PASS) + alt[PROVEN,PROVEN]`
- 交付候选：`r3_24e609c0`（是否回退 Gold：`False`）
- 终止原因：`max_rounds_reached(4/4)`
- Token 账本：Prompt `17858` / Completion `5127` / Total `22985`（估算 `¥0.07673`），耗时 `34.81s`

## 性能对比（Nangate45, `BUF_X1` / `load 10`）

| 指标 | Baseline (Gold) | Delivered (`optimized.v`) | 变化 |
| :--- | :---: | :---: | :---: |
| Area (µm²) | 518.966 | 593.18 | +14.30% |
| Delay (ps) | 995.16 | 713.52 | -28.30% |
| LTP Depth | 32 | 17 | -46.88% |
| Proxy Score `J` | 0.8000 | 0.7866 | -1.68% |

## 迭代轨迹摘要

- Round 1: strategy=`cond_arith_refactor`, status=`PROVEN(POOL)`, area=505.666, delay=1051.81, J=0.8043 — Accepted into ElitePool
- Round 2: strategy=`cmp_sub_fusion`, status=`PROVEN(BEST)`, area=496.622, delay=1023.19, J=0.7869 — Accepted into ElitePool
- Round 3: strategy=`carry_chain_prefix_tree`, status=`PROVEN(BEST)`, area=593.18, delay=713.52, J=0.7866 — Accepted into ElitePool
- Round 4: strategy=`pareto_repair_area`, status=`FAIL(COMB_NEQ)`, area=None, delay=None, J=None — Formal counterexample found in l1_comb_fraig

## 非默认参数覆盖

- `{'Q': 7, 'N': 16}` · valid · Formal equivalence proven
- `{'Q': 18, 'N': 40}` · valid · Formal equivalence proven
- `{'Q': 15, 'N': 28}` · unverified · self-check limit
- `{'Q': 15, 'N': 36}` · unverified · self-check limit
- `{'Q': 14, 'N': 32}` · unverified · self-check limit
- `{'Q': 16, 'N': 32}` · unverified · self-check limit

## FinalVerifier 终审与回滚记录

- `r3_24e609c0` (J=0.7866): passed=`True`, status=`PROVEN`, scope=`unified_eval(sby:PASS, eqy:PASS; unified:PASS, official:PASS) + alt[PROVEN,PROVEN]`
  - `{'Q': 7, 'N': 16}` · PROVEN · 2state_unbounded_xfree_param({'Q': 7, 'N': 16})
  - `{'Q': 18, 'N': 40}` · PROVEN · 2state_unbounded_xfree_param({'Q': 18, 'N': 40})
