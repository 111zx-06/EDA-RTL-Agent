# RTL 自动优化评测报告 — `case2` (`fp_rounding`)

- 最终交付状态：**`PASS`** (`PROVEN`, Trust Tier `1`)
- 证明范围 (`ProofScope`)：`unified_eval(sby:PASS, yosys_extra:PASS, eqy:PASS; unified:PASS, official:PASS)`
- 交付候选：`r2_dac4cebd`（是否回退 Gold：`False`）
- 终止原因：`max_rounds_reached(4/4)`
- Token 账本：Prompt `16187` / Completion `5329` / Total `21516`（估算 `¥0.07501`），耗时 `54.95s`

## 性能对比（Nangate45, `BUF_X1` / `load 10`）

| 指标 | Baseline (Gold) | Delivered (`optimized.v`) | 变化 |
| :--- | :---: | :---: | :---: |
| Area (µm²) | 115.178 | 107.996 | -6.24% |
| Delay (ps) | 781.59 | 550.57 | -29.56% |
| LTP Depth | 12 | 9 | -25.00% |
| Proxy Score `J` | 0.8000 | 0.68015 | -14.98% |

## 迭代轨迹摘要

- Round 1: strategy=`control_data_decouple`, status=`PROVEN(BEST)`, area=126.084, delay=381.87, J=0.6939 — Accepted into ElitePool
- Round 2: strategy=`safe_equiv_cleanup`, status=`PROVEN(BEST)`, area=107.996, delay=550.57, J=0.6802 — Accepted into ElitePool
- Round 3: strategy=`carry_chain_prefix_tree`, status=`PROVEN(POOL)`, area=116.774, delay=719.69, J=0.7832 — Accepted into ElitePool
- Round 4: strategy=`carry_select_precompute`, status=`PROVEN(POOL)`, area=108.262, delay=622.26, J=0.7088 — Accepted into ElitePool

## FinalVerifier 终审与回滚记录

- `r2_dac4cebd` (J=0.6802): passed=`True`, status=`PROVEN`, scope=`unified_eval(sby:PASS, yosys_extra:PASS, eqy:PASS; unified:PASS, official:PASS)`
