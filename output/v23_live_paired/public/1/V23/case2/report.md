# RTL 自动优化评测报告 — `case2` (`fp_rounding`)

- 最终交付状态：**`PASS`** (`PROVEN`, Trust Tier `1`)
- 证明范围 (`ProofScope`)：`unified_eval(sby:PASS, yosys_extra:PASS, eqy:PASS; unified:PASS, official:PASS) + alt[PROVEN,PROVEN]`
- 交付候选：`r1_8e70ca34`（是否回退 Gold：`False`）
- 终止原因：`patience_exhausted(no_improve_streak=2)`
- Token 账本：Prompt `13923` / Completion `4299` / Total `18222`（估算 `¥0.06224`），耗时 `40.52s`

## 性能对比（Nangate45, `BUF_X1` / `load 10`）

| 指标 | Baseline (Gold) | Delivered (`optimized.v`) | 变化 |
| :--- | :---: | :---: | :---: |
| Area (µm²) | 115.178 | 130.606 | +13.39% |
| Delay (ps) | 781.59 | 365.87 | -53.19% |
| LTP Depth | 12 | 7 | -41.67% |
| Proxy Score `J` | 0.8000 | 0.70741 | -11.57% |

## 迭代轨迹摘要

- Round 1: strategy=`control_data_decouple`, status=`PROVEN(BEST)`, area=130.606, delay=365.87, J=0.7074 — Accepted into ElitePool
- Round 2: strategy=`safe_equiv_cleanup`, status=`PROVEN(POOL)`, area=122.892, delay=512.05, J=0.73 — Accepted into ElitePool
- Round 3: strategy=`carry_select_precompute`, status=`PROVEN(POOL)`, area=125.286, delay=578.79, J=0.766 — Accepted into ElitePool

## 非默认参数覆盖

- `{'DAT_WIDTH': 12}` · valid · Formal equivalence proven
- `{'DAT_WIDTH': 30}` · valid · Formal equivalence proven
- `{'DAT_WIDTH': 21}` · unverified · self-check limit
- `{'DAT_WIDTH': 27}` · unverified · self-check limit

## FinalVerifier 终审与回滚记录

- `r1_8e70ca34` (J=0.7074): passed=`True`, status=`PROVEN`, scope=`unified_eval(sby:PASS, yosys_extra:PASS, eqy:PASS; unified:PASS, official:PASS) + alt[PROVEN,PROVEN]`
  - `{'DAT_WIDTH': 12}` · PROVEN · full_4state_unbounded_param({'DAT_WIDTH': 12})
  - `{'DAT_WIDTH': 30}` · PROVEN · full_4state_unbounded_param({'DAT_WIDTH': 30})
