# RTL 自动优化评测报告 — `case8` (`verified_radix2_div`)

- 最终交付状态：**`PASS`** (`PROVEN`, Trust Tier `1`)
- 证明范围 (`ProofScope`)：`unified_eval(sby:PASS; unified:PASS, official:PASS)`
- 交付候选：`r1_809bc5fc`（是否回退 Gold：`False`）
- 终止原因：`patience_exhausted(no_improve_streak=3)`
- Token 账本：Prompt `18024` / Completion `9577` / Total `27601`（估算 `¥0.11266`），耗时 `222.58s`

## 性能对比（Nangate45, `BUF_X1` / `load 10`）

| 指标 | Baseline (Gold) | Delivered (`optimized.v`) | 变化 |
| :--- | :---: | :---: | :---: |
| Area (µm²) | 445.018 | 439.698 | -1.20% |
| Delay (ps) | 476.51 | 434.05 | -8.91% |
| LTP Depth | 11 | 12 | +9.09% |
| Proxy Score `J` | 0.8000 | 0.76729 | -4.09% |

## 迭代轨迹摘要

- Round 1: strategy=`state_reg_pruning`, status=`PROVEN(BEST)`, area=439.698, delay=434.05, J=0.7673 — Accepted into ElitePool
- Round 2: strategy=`carry_chain_prefix_tree`, status=`PROVEN(POOL)`, area=455.126, delay=466.6, J=0.8051 — Accepted into ElitePool
- Round 3: strategy=`fsm_encoding_opt`, status=`PROVEN(POOL)`, area=474.278, delay=505.35, J=0.851 — Accepted into ElitePool
- Round 4: strategy=`carry_select_precompute`, status=`PROVEN(POOL)`, area=450.072, delay=421.21, J=0.7709 — Accepted into ElitePool

## FinalVerifier 终审与回滚记录

- `r1_809bc5fc` (J=0.7673): passed=`True`, status=`PROVEN`, scope=`unified_eval(sby:PASS; unified:PASS, official:PASS)`
