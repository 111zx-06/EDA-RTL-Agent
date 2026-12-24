# RTL 自动优化评测报告 — `case2` (`fp_rounding`)

- 最终交付状态：**`PASS`** (`PROVEN`, Trust Tier `1`)
- 证明范围 (`ProofScope`)：`unified_eval(sby:PASS, yosys_extra:PASS, eqy:PASS; unified:PASS, official:PASS) + alt[PROVEN,PROVEN]`
- 交付候选：`r4_401907a2`（是否回退 Gold：`False`）
- 终止原因：`max_rounds_reached(4/4)`
- Token 账本：Prompt `21689` / Completion `5621` / Total `27310`（估算 `¥0.08835`），耗时 `35.71s`

## 性能对比（Nangate45, `BUF_X1` / `load 10`）

| 指标 | Baseline (Gold) | Delivered (`optimized.v`) | 变化 |
| :--- | :---: | :---: | :---: |
| Area (µm²) | 115.178 | 126.616 | +9.93% |
| Delay (ps) | 781.59 | 348.32 | -55.43% |
| LTP Depth | 12 | 7 | -41.67% |
| Proxy Score `J` | 0.8000 | 0.68335 | -14.58% |

## 迭代轨迹摘要

- Round 1: strategy=`control_data_decouple`, status=`PROVEN(BEST)`, area=112.784, delay=585.59, J=0.7144 — Accepted into ElitePool
- Round 2: strategy=`safe_equiv_cleanup`, status=`FAIL(X_STATE_MISMATCH)`, area=None, delay=None, J=None — Formal counterexample found in l1_comb_4state
- Round 3: strategy=`carry_chain_prefix_tree`, status=`FAIL(X_STATE_MISMATCH)`, area=None, delay=None, J=None — Formal counterexample found in l1_comb_4state
- Round 4: strategy=`carry_select_precompute`, status=`PROVEN(BEST)`, area=126.616, delay=348.32, J=0.6834 — Accepted into ElitePool

## 非默认参数覆盖

- `{'DAT_WIDTH': 12}` · valid · Formal equivalence proven
- `{'DAT_WIDTH': 30}` · valid · Formal equivalence proven
- `{'DAT_WIDTH': 21}` · unverified · self-check limit
- `{'DAT_WIDTH': 27}` · unverified · self-check limit

## FinalVerifier 终审与回滚记录

- `r4_401907a2` (J=0.6834): passed=`True`, status=`PROVEN`, scope=`unified_eval(sby:PASS, yosys_extra:PASS, eqy:PASS; unified:PASS, official:PASS) + alt[PROVEN,PROVEN]`
  - `{'DAT_WIDTH': 12}` · PROVEN · full_4state_unbounded_param({'DAT_WIDTH': 12})
  - `{'DAT_WIDTH': 30}` · PROVEN · full_4state_unbounded_param({'DAT_WIDTH': 30})
