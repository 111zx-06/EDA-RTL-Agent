# RTL 自动优化评测报告 — `case2` (`fp_rounding`)

- 最终交付状态：**`PASS`** (`PROVEN`, Trust Tier `1`)
- 证明范围 (`ProofScope`)：`unified_eval(sby:PASS, yosys_extra:PASS, eqy:PASS; unified:PASS, official:PASS) + alt[PROVEN,PROVEN]`
- 交付候选：`r1_cc0424fc`（是否回退 Gold：`False`）
- 终止原因：`patience_exhausted(no_improve_streak=2)`
- Token 账本：Prompt `10669` / Completion `3667` / Total `14336`（估算 `¥0.05067`），耗时 `27.34s`

## 性能对比（Nangate45, `BUF_X1` / `load 10`）

| 指标 | Baseline (Gold) | Delivered (`optimized.v`) | 变化 |
| :--- | :---: | :---: | :---: |
| Area (µm²) | 115.178 | 105.07 | -8.78% |
| Delay (ps) | 781.59 | 455.53 | -41.72% |
| LTP Depth | 12 | 8 | -33.33% |
| Proxy Score `J` | 0.8000 | 0.63097 | -21.13% |

## 迭代轨迹摘要

- Round 1: strategy=`control_data_decouple`, status=`PROVEN(BEST)`, area=105.07, delay=455.53, J=0.631 — Accepted into ElitePool
- Round 2: strategy=`safe_equiv_cleanup`, status=`PROVEN(POOL)`, area=141.778, delay=392.93, J=0.7663 — Accepted into ElitePool
- Round 3: strategy=`carry_chain_prefix_tree`, status=`PROVEN(POOL)`, area=120.232, delay=587.99, J=0.7476 — Accepted into ElitePool

## 非默认参数覆盖

- `{'DAT_WIDTH': 12}` · valid · Formal equivalence proven
- `{'DAT_WIDTH': 30}` · valid · Formal equivalence proven
- `{'DAT_WIDTH': 21}` · unverified · self-check limit
- `{'DAT_WIDTH': 27}` · unverified · self-check limit

## FinalVerifier 终审与回滚记录

- `r1_cc0424fc` (J=0.631): passed=`True`, status=`PROVEN`, scope=`unified_eval(sby:PASS, yosys_extra:PASS, eqy:PASS; unified:PASS, official:PASS) + alt[PROVEN,PROVEN]`
  - `{'DAT_WIDTH': 12}` · PROVEN · full_4state_unbounded_param({'DAT_WIDTH': 12})
  - `{'DAT_WIDTH': 30}` · PROVEN · full_4state_unbounded_param({'DAT_WIDTH': 30})
