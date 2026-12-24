# RTL 自动优化评测报告 — `case8` (`verified_radix2_div`)

- 最终交付状态：**`PASS`** (`PROVEN`, Trust Tier `1`)
- 证明范围 (`ProofScope`)：`unified_eval(sby:PASS; unified:PASS, official:PASS)`
- 交付候选：`r1_5a6d4b49`（是否回退 Gold：`False`）
- 终止原因：`patience_exhausted(no_improve_streak=3)`
- Token 账本：Prompt `13863` / Completion `5455` / Total `19318`（估算 `¥0.07137`），耗时 `32.45s`

## 性能对比（Nangate45, `BUF_X1` / `load 10`）

| 指标 | Baseline (Gold) | Delivered (`optimized.v`) | 变化 |
| :--- | :---: | :---: | :---: |
| Area (µm²) | 445.018 | 435.442 | -2.15% |
| Delay (ps) | 476.51 | 475.55 | -0.20% |
| LTP Depth | 11 | 12 | +9.09% |
| Proxy Score `J` | 0.8000 | 0.78864 | -1.42% |

## 迭代轨迹摘要

- Round 1: strategy=`state_reg_pruning`, status=`PROVEN(BEST)`, area=435.442, delay=475.55, J=0.7886 — Accepted into ElitePool
- Round 2: strategy=`carry_chain_prefix_tree`, status=`PROVEN(POOL)`, area=436.24, delay=504.52, J=0.8078 — Accepted into ElitePool
- Round 3: strategy=`fsm_encoding_opt`, status=`PROVEN(DROP)`, area=445.018, delay=476.51, J=0.8 — Duplicate PPA fingerprint with gold
- Round 4: strategy=`local_sharing`, status=`PARSE_ERROR`, area=None, delay=None, J=None — finish=stop | head='<<<<<<< SEARCH     assign data_go = res_valid & res_ready; =======     assign data_go = res_valid & res_ready; >>>>>>> R'

## FinalVerifier 终审与回滚记录

- `r1_5a6d4b49` (J=0.7886): passed=`True`, status=`PROVEN`, scope=`unified_eval(sby:PASS; unified:PASS, official:PASS)`
