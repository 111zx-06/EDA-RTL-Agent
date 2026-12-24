# RTL 自动优化评测报告 — `case3` (`fixed_point_subtractor`)

- 最终交付状态：**`PASS`** (`PROVEN`, Trust Tier `1`)
- 证明范围 (`ProofScope`)：`unified_eval(sby:PASS, eqy:PASS; unified:PASS, official:PASS) + alt[PROVEN,PROVEN]`
- 交付候选：`r3_8a8bb5f5`（是否回退 Gold：`False`）
- 终止原因：`max_rounds_reached(4/4)`
- Token 账本：Prompt `13247` / Completion `3951` / Total `17198`（估算 `¥0.05810`），耗时 `28.93s`

## 性能对比（Nangate45, `BUF_X1` / `load 10`）

| 指标 | Baseline (Gold) | Delivered (`optimized.v`) | 变化 |
| :--- | :---: | :---: | :---: |
| Area (µm²) | 518.966 | 491.302 | -5.33% |
| Delay (ps) | 995.16 | 1020.28 | +2.52% |
| LTP Depth | 32 | 31 | -3.12% |
| Proxy Score `J` | 0.8000 | 0.78092 | -2.39% |

## 迭代轨迹摘要

- Round 1: strategy=`cond_arith_refactor`, status=`PROVEN(BEST)`, area=514.444, delay=1005.33, J=0.7987 — Accepted into ElitePool
- Round 2: strategy=`cmp_sub_fusion`, status=`PROVEN(POOL)`, area=504.868, delay=1147.06, J=0.8322 — Accepted into ElitePool
- Round 3: strategy=`resource_sharing_cse`, status=`PROVEN(BEST)`, area=491.302, delay=1020.28, J=0.7809 — Accepted into ElitePool
- Round 4: strategy=`carry_chain_prefix_tree`, status=`FAIL(COMB_NEQ)`, area=None, delay=None, J=None — Formal counterexample found in l1_comb_fraig

## 非默认参数覆盖

- `{'Q': 7, 'N': 16}` · valid · Formal equivalence proven
- `{'Q': 18, 'N': 40}` · valid · Formal equivalence proven
- `{'Q': 15, 'N': 28}` · unverified · self-check limit
- `{'Q': 15, 'N': 36}` · unverified · self-check limit
- `{'Q': 14, 'N': 32}` · unverified · self-check limit
- `{'Q': 16, 'N': 32}` · unverified · self-check limit

## FinalVerifier 终审与回滚记录

- `r3_8a8bb5f5` (J=0.7809): passed=`True`, status=`PROVEN`, scope=`unified_eval(sby:PASS, eqy:PASS; unified:PASS, official:PASS) + alt[PROVEN,PROVEN]`
  - `{'Q': 7, 'N': 16}` · PROVEN · 2state_unbounded_xfree_param({'Q': 7, 'N': 16})
  - `{'Q': 18, 'N': 40}` · PROVEN · 2state_unbounded_xfree_param({'Q': 18, 'N': 40})
