# RTL 自动优化评测报告 — `case2` (`fp_rounding`)

- 最终交付状态：**`PASS`** (`PROVEN`, Trust Tier `1`)
- 证明范围 (`ProofScope`)：`unified_eval(sby:PASS, yosys_extra:PASS, eqy:PASS; unified:PASS, official:PASS)`
- 交付候选：`r3_95e83cc0`（是否回退 Gold：`False`）
- 终止原因：`runtime_budget_exhausted(249.6s/240.0s)`
- Token 账本：Prompt `18518` / Completion `4513` / Total `23031`（估算 `¥0.07314`），耗时 `258.16s`

## 性能对比（Nangate45, `BUF_X1` / `load 10`）

| 指标 | Baseline (Gold) | Delivered (`optimized.v`) | 变化 |
| :--- | :---: | :---: | :---: |
| Area (µm²) | 115.178 | 127.148 | +10.39% |
| Delay (ps) | 781.59 | 423.28 | -45.84% |
| LTP Depth | 12 | 8 | -33.33% |
| Proxy Score `J` | 0.8000 | 0.71443 | -10.70% |

## 迭代轨迹摘要

- Round 1: strategy=`control_data_decouple`, status=`PROVEN(BEST)`, area=125.286, delay=578.79, J=0.766 — Accepted into ElitePool
- Round 2: strategy=`safe_equiv_cleanup`, status=`FAIL(X_STATE_MISMATCH)`, area=None, delay=None, J=None — Formal counterexample found in l1_comb_4state
- Round 3: strategy=`carry_select_precompute`, status=`PROVEN(BEST)`, area=127.148, delay=423.28, J=0.7144 — Accepted into ElitePool

## FinalVerifier 终审与回滚记录

- `r3_95e83cc0` (J=0.7144): passed=`True`, status=`PROVEN`, scope=`unified_eval(sby:PASS, yosys_extra:PASS, eqy:PASS; unified:PASS, official:PASS)`
