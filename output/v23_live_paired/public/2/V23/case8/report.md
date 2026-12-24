# RTL 自动优化评测报告 — `case8` (`verified_radix2_div`)

- 最终交付状态：**`PASS`** (`PROVEN`, Trust Tier `1`)
- 证明范围 (`ProofScope`)：`unified_eval(sby:PASS; unified:PASS, official:PASS)`
- 交付候选：`r2_1b2b497d`（是否回退 Gold：`False`）
- 终止原因：`patience_exhausted(no_improve_streak=2)`
- Token 账本：Prompt `18669` / Completion `6685` / Total `25354`（估算 `¥0.09082`），耗时 `39.24s`

## 性能对比（Nangate45, `BUF_X1` / `load 10`）

| 指标 | Baseline (Gold) | Delivered (`optimized.v`) | 变化 |
| :--- | :---: | :---: | :---: |
| Area (µm²) | 445.018 | 449.806 | +1.08% |
| Delay (ps) | 476.51 | 442.45 | -7.15% |
| LTP Depth | 11 | 11 | +0.00% |
| Proxy Score `J` | 0.8000 | 0.78394 | -2.01% |

## 迭代轨迹摘要

- Round 1: strategy=`state_reg_pruning`, status=`PROVEN(DUP_PPA_RETRY)`, area=445.018, delay=476.51, J=0.8 — Duplicate PPA fingerprint with gold -> free anti-dup rewrite
- Round 1: strategy=`state_reg_pruning`, status=`PROVEN(BEST)`, area=443.422, delay=456.45, J=0.7856 — Accepted into ElitePool
- Round 2: strategy=`carry_chain_prefix_tree`, status=`PROVEN(BEST)`, area=449.806, delay=442.45, J=0.7839 — Accepted into ElitePool
- Round 3: strategy=`control_data_decouple`, status=`PROVEN(POOL)`, area=429.058, delay=489.6, J=0.7903 — Accepted into ElitePool
- Round 4: strategy=`fsm_encoding_opt`, status=`PROVEN(POOL)`, area=455.658, delay=468.94, J=0.8072 — Accepted into ElitePool

## FinalVerifier 终审与回滚记录

- `r2_1b2b497d` (J=0.7839): passed=`True`, status=`PROVEN`, scope=`unified_eval(sby:PASS; unified:PASS, official:PASS)`
