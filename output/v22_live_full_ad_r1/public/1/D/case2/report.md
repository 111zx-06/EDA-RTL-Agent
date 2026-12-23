# RTL 自动优化评测报告 — `case2` (`fp_rounding`)

- 最终交付状态：**`PASS`** (`PROVEN`, Trust Tier `1`)
- 证明范围 (`ProofScope`)：`unified_eval(sby:PASS, yosys_extra:PASS, eqy:PASS; unified:PASS, official:PASS) + alt[PROVEN,PROVEN]`
- 交付候选：`r1_d34cb013`（是否回退 Gold：`False`）
- 终止原因：`max_rounds_reached(4/4)`
- Token 账本：Prompt `21146` / Completion `6029` / Total `27175`（估算 `¥0.09052`），耗时 `48.35s`

## 性能对比（Nangate45, `BUF_X1` / `load 10`）

| 指标 | Baseline (Gold) | Delivered (`optimized.v`) | 变化 |
| :--- | :---: | :---: | :---: |
| Area (µm²) | 115.178 | 104.272 | -9.47% |
| Delay (ps) | 781.59 | 450.9 | -42.31% |
| LTP Depth | 12 | 7 | -41.67% |
| Proxy Score `J` | 0.8000 | 0.62573 | -21.78% |

## 迭代轨迹摘要

- Round 1: strategy=`control_data_decouple`, status=`PROVEN(BEST)`, area=104.272, delay=450.9, J=0.6257 — Accepted into ElitePool
- Round 2: strategy=`safe_equiv_cleanup`, status=`PROVEN(POOL)`, area=141.778, delay=392.93, J=0.7663 — Accepted into ElitePool
- Round 3: strategy=`carry_chain_prefix_tree`, status=`PROVEN(POOL)`, area=120.232, delay=587.99, J=0.7476 — Accepted into ElitePool
- Round 4: strategy=`carry_select_precompute`, status=`FAIL(X_STATE_MISMATCH)`, area=None, delay=None, J=None — Formal counterexample found in l1_comb_4state

## 非默认参数覆盖

- `{'DAT_WIDTH': 12}` · valid · Formal equivalence proven
- `{'DAT_WIDTH': 30}` · valid · Formal equivalence proven
- `{'DAT_WIDTH': 21}` · unverified · self-check limit
- `{'DAT_WIDTH': 27}` · unverified · self-check limit

## FinalVerifier 终审与回滚记录

- `r1_d34cb013` (J=0.6257): passed=`True`, status=`PROVEN`, scope=`unified_eval(sby:PASS, yosys_extra:PASS, eqy:PASS; unified:PASS, official:PASS) + alt[PROVEN,PROVEN]`
  - `{'DAT_WIDTH': 12}` · PROVEN · full_4state_unbounded_param({'DAT_WIDTH': 12})
  - `{'DAT_WIDTH': 30}` · PROVEN · full_4state_unbounded_param({'DAT_WIDTH': 30})
