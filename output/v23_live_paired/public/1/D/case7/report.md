# RTL 自动优化评测报告 — `case7` (`verified_adder_64bit`)

- 最终交付状态：**`PASS`** (`PROVEN`, Trust Tier `1`)
- 证明范围 (`ProofScope`)：`unified_eval(sby:PASS; unified:PASS, official:PASS) + alt[PROVEN,PROVEN]`
- 交付候选：`r4_9b060005`（是否回退 Gold：`False`）
- 终止原因：`max_rounds_reached(6/6)`
- Token 账本：Prompt `8585` / Completion `5415` / Total `14000`（估算 `¥0.06049`），耗时 `64.72s`

## 性能对比（Nangate45, `BUF_X1` / `load 10`）

| 指标 | Baseline (Gold) | Delivered (`optimized.v`) | 变化 |
| :--- | :---: | :---: | :---: |
| Area (µm²) | 2498.804 | 2052.988 | -17.84% |
| Delay (ps) | 581.7 | 440.24 | -24.32% |
| LTP Depth | 18 | 10 | -44.44% |
| Proxy Score `J` | 0.8000 | 0.63784 | -20.27% |

## 迭代轨迹摘要

- Round 1: strategy=`presum_reset`, status=`PROVEN(BEST)`, area=2116.828, delay=546.67, J=0.7055 — Accepted into ElitePool
- Round 2: strategy=`presum_trim`, status=`PROVEN(BEST)`, area=1956.43, delay=546.67, J=0.6734 — Accepted into ElitePool
- Round 3: strategy=`presum_blocks`, status=`PROVEN(BEST)`, area=2213.386, delay=440.24, J=0.6699 — Accepted into ElitePool
- Round 4: strategy=`presum_blocks_trim`, status=`PROVEN(BEST)`, area=2052.988, delay=440.24, J=0.6378 — Accepted into ElitePool
- Round 5: strategy=`state_reg_pruning`, status=`PROVEN(BEST)`, area=2054.052, delay=438.89, J=0.6374 — Accepted into ElitePool
- Round 6: strategy=`control_data_decouple`, status=`PROVEN(POOL)`, area=1960.952, delay=543.45, J=0.6726 — Accepted into ElitePool

## 非默认参数覆盖

- `{'DATA_WIDTH': 32, 'STG_WIDTH': 8}` · invalid · /mnt/c/workspace/EDA/output/v23_frozen_d/benchmarks/public/case7/rtl.v:65: error: part select adda[15:16] is out of order.
- `{'DATA_WIDTH': 80, 'STG_WIDTH': 20}` · valid · Formal equivalence proven (+ bounded check)
- `{'DATA_WIDTH': 56, 'STG_WIDTH': 16}` · invalid · /mnt/c/workspace/EDA/output/v23_frozen_d/benchmarks/public/case7/rtl.v:69: Warning: Range [63:48] select out of bounds on signal `\adda': Setting 8 MSB bits to undef.
- `{'DATA_WIDTH': 72, 'STG_WIDTH': 16}` · valid · Formal equivalence proven (+ bounded check)
- `{'DATA_WIDTH': 64, 'STG_WIDTH': 14}` · unverified · self-check limit
- `{'DATA_WIDTH': 64, 'STG_WIDTH': 18}` · invalid · /mnt/c/workspace/EDA/output/v23_frozen_d/benchmarks/public/case7/rtl.v:69: Warning: Range [71:48] select out of bounds on signal `\adda': Setting 8 MSB bits to undef.

## FinalVerifier 终审与回滚记录

- `r5_2efe6a94` (J=0.6374): passed=`False`, status=`FAIL`, scope=`non_default_param_fail({'DATA_WIDTH': 72, 'STG_WIDTH': 16})`
  - `{'DATA_WIDTH': 80, 'STG_WIDTH': 20}` · PROVEN · 2state_post_reset_unbounded+bounded_4state_k4
  - `{'DATA_WIDTH': 72, 'STG_WIDTH': 16}` · FAIL · bounded_4state_k4
- `r4_9b060005` (J=0.6378): passed=`True`, status=`PROVEN`, scope=`unified_eval(sby:PASS; unified:PASS, official:PASS) + alt[PROVEN,PROVEN]`
  - `{'DATA_WIDTH': 80, 'STG_WIDTH': 20}` · PROVEN · 2state_post_reset_unbounded+bounded_4state_k4
  - `{'DATA_WIDTH': 72, 'STG_WIDTH': 16}` · PROVEN · 2state_post_reset_unbounded+bounded_4state_k4
