# RTL 自动优化评测报告 — `case1` (`barrel_shifter`)

- 最终交付状态：**`PASS`** (`PROVEN`, Trust Tier `1`)
- 证明范围 (`ProofScope`)：`unified_eval(sby:PASS, eqy:PASS; unified:PASS, official:PASS)`
- 交付候选：`r1_c65dfe2f`（是否回退 Gold：`False`）
- 终止原因：`max_rounds_reached(4/4)`
- Token 账本：Prompt `12836` / Completion `3463` / Total `16299`（估算 `¥0.05338`），耗时 `33.51s`

## 性能对比（Nangate45, `BUF_X1` / `load 10`）

| 指标 | Baseline (Gold) | Delivered (`optimized.v`) | 变化 |
| :--- | :---: | :---: | :---: |
| Area (µm²) | 45.752 | 43.624 | -4.65% |
| Delay (ps) | 213.25 | 214.26 | +0.47% |
| LTP Depth | 5 | 5 | +0.00% |
| Proxy Score `J` | 0.8000 | 0.77817 | -2.73% |

## 迭代轨迹摘要

- Round 1: strategy=`mux_tree_restructure`, status=`PROVEN(BEST)`, area=43.624, delay=214.26, J=0.7782 — Accepted into ElitePool
- Round 2: strategy=`safe_equiv_cleanup`, status=`PROVEN(POOL)`, area=44.688, delay=214.26, J=0.7898 — Accepted into ElitePool
- Round 3: strategy=`resource_sharing_cse`, status=`PROVEN(POOL)`, area=45.752, delay=213.36, J=0.8002 — Accepted into ElitePool
- Round 4: strategy=`cond_arith_refactor`, status=`PROVEN(DUP_PPA_RETRY)`, area=45.752, delay=213.25, J=0.8 — Duplicate PPA fingerprint with gold -> free anti-dup rewrite
- Round 4: strategy=`cond_arith_refactor`, status=`PROVEN(POOL)`, area=56.392, delay=201.35, J=0.8995 — Accepted into ElitePool

## FinalVerifier 终审与回滚记录

- `r1_c65dfe2f` (J=0.7782): passed=`True`, status=`PROVEN`, scope=`unified_eval(sby:PASS, eqy:PASS; unified:PASS, official:PASS)`
