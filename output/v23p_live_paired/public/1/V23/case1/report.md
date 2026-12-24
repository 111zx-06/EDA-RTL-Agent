# RTL 自动优化评测报告 — `case1` (`barrel_shifter`)

- 最终交付状态：**`PASS`** (`PROVEN`, Trust Tier `1`)
- 证明范围 (`ProofScope`)：`unified_eval(sby:PASS, eqy:PASS; unified:PASS, official:PASS)`
- 交付候选：`r1_5e559fa8`（是否回退 Gold：`False`）
- 终止原因：`patience_exhausted(no_improve_streak=2)`
- Token 账本：Prompt `10129` / Completion `2905` / Total `13034`（估算 `¥0.04350`），耗时 `19.75s`

## 性能对比（Nangate45, `BUF_X1` / `load 10`）

| 指标 | Baseline (Gold) | Delivered (`optimized.v`) | 变化 |
| :--- | :---: | :---: | :---: |
| Area (µm²) | 45.752 | 43.092 | -5.81% |
| Delay (ps) | 213.25 | 216.86 | +1.69% |
| LTP Depth | 5 | 5 | +0.00% |
| Proxy Score `J` | 0.8000 | 0.77601 | -3.00% |

## 迭代轨迹摘要

- Round 1: strategy=`mux_tree_restructure`, status=`PROVEN(BEST)`, area=43.092, delay=216.86, J=0.776 — Accepted into ElitePool
- Round 2: strategy=`safe_equiv_cleanup`, status=`PROVEN(POOL)`, area=46.55, delay=213.25, J=0.8087 — Accepted into ElitePool
- Round 3: strategy=`resource_sharing_cse`, status=`PROVEN(DUP_PPA_RETRY)`, area=45.752, delay=213.25, J=0.8 — Duplicate PPA fingerprint with gold -> free anti-dup rewrite
- Round 3: strategy=`resource_sharing_cse`, status=`PROVEN(POOL)`, area=61.446, delay=204.66, J=0.9594 — Accepted into ElitePool

## FinalVerifier 终审与回滚记录

- `r1_5e559fa8` (J=0.776): passed=`True`, status=`PROVEN`, scope=`unified_eval(sby:PASS, eqy:PASS; unified:PASS, official:PASS)`
