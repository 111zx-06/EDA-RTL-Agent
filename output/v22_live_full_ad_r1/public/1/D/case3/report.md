# RTL 自动优化评测报告 — `case3` (`fixed_point_subtractor`)

- 最终交付状态：**`FALLBACK_GOLD`** (`PROVEN`, Trust Tier `1`)
- 证明范围 (`ProofScope`)：`gold_baseline`
- 交付候选：`gold`（是否回退 Gold：`True`）
- 终止原因：`max_rounds_reached(4/4)`
- Token 账本：Prompt `18684` / Completion `5624` / Total `24308`（估算 `¥0.08236`），耗时 `45.81s`

## 性能对比（Nangate45, `BUF_X1` / `load 10`）

| 指标 | Baseline (Gold) | Delivered (`optimized.v`) | 变化 |
| :--- | :---: | :---: | :---: |
| Area (µm²) | 518.966 | 518.966 | +0.00% |
| Delay (ps) | 995.16 | 995.16 | +0.00% |
| LTP Depth | 32 | 32 | +0.00% |
| Proxy Score `J` | 0.8000 | 0.8 | +0.00% |

## 迭代轨迹摘要

- Round 1: strategy=`cmp_sub_fusion`, status=`PROVEN(POOL)`, area=505.4, delay=1120.13, J=0.8246 — Accepted into ElitePool
- Round 2: strategy=`carry_chain_prefix_tree`, status=`PROVEN(POOL)`, area=583.604, delay=895.74, J=0.8323 — Accepted into ElitePool
- Round 3: strategy=`cond_arith_refactor`, status=`PROVEN(BEST)`, area=484.918, delay=845.21, J=0.722 — Accepted into ElitePool
- Round 4: strategy=`carry_select_precompute`, status=`FAIL(COMB_NEQ)`, area=None, delay=None, J=None — Formal counterexample found in l1_comb_fraig

## 非默认参数覆盖

- `{'Q': 7, 'N': 16}` · valid · Formal equivalence proven
- `{'Q': 18, 'N': 40}` · valid · Formal equivalence proven
- `{'Q': 15, 'N': 28}` · unverified · self-check limit
- `{'Q': 15, 'N': 36}` · unverified · self-check limit
- `{'Q': 14, 'N': 32}` · unverified · self-check limit
- `{'Q': 16, 'N': 32}` · unverified · self-check limit

## FinalVerifier 终审与回滚记录

- `r3_ebcb8aee` (J=0.722): passed=`False`, status=`FAIL`, scope=`unified_eval_failed(verdict=FAIL,flags=[])`
