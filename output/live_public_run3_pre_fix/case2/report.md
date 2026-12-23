# RTL 自动优化评测报告 — `case2` (`fp_rounding`)

- 最终交付状态：**`PASS`** (`PROVEN`, Trust Tier `1`)
- 证明范围 (`ProofScope`)：`unified_eval(sby:PASS, yosys_extra:PASS, eqy:PASS; unified:PASS, official:PASS)`
- 交付候选：`r2_f8a23bba`（是否回退 Gold：`False`）
- 终止原因：`max_rounds_reached(4/4)`
- Token 账本：Prompt `13714` / Completion `4949` / Total `18663`（估算 `¥0.06702`），耗时 `248.04s`

## 性能对比（Nangate45, `BUF_X1` / `load 10`）

| 指标 | Baseline (Gold) | Delivered (`optimized.v`) | 变化 |
| :--- | :---: | :---: | :---: |
| Area (µm²) | 115.178 | 118.636 | +3.00% |
| Delay (ps) | 781.59 | 705.75 | -9.70% |
| LTP Depth | 12 | 12 | +0.00% |
| Proxy Score `J` | 0.8000 | 0.7859 | -1.76% |

## 迭代轨迹摘要

- Round 1: strategy=`control_data_decouple`, status=`PROVEN(BEST)`, area=109.592, delay=563.68, J=0.6921 — Accepted into ElitePool
- Round 2: strategy=`safe_equiv_cleanup`, status=`PROVEN(POOL)`, area=118.636, delay=705.75, J=0.7859 — Accepted into ElitePool
- Round 3: strategy=`resource_sharing_cse`, status=`PROVEN(BEST)`, area=109.06, delay=483.05, J=0.6589 — Accepted into ElitePool
- Round 4: strategy=`carry_chain_prefix_tree`, status=`PROVEN(POOL)`, area=116.508, delay=640.52, J=0.7516 — Accepted into ElitePool

## FinalVerifier 终审与回滚记录

- `r3_894b1836` (J=0.6589): passed=`False`, status=`FAIL`, scope=`unified_eval_failed(verdict=FAIL,flags=[])`
- `r1_1ba0dfd2` (J=0.6921): passed=`False`, status=`FAIL`, scope=`unified_eval_failed(verdict=FAIL,flags=[])`
- `r4_973fb4ab` (J=0.7516): passed=`False`, status=`FAIL`, scope=`unified_eval_failed(verdict=FAIL,flags=[])`
- `r2_f8a23bba` (J=0.7859): passed=`True`, status=`PROVEN`, scope=`unified_eval(sby:PASS, yosys_extra:PASS, eqy:PASS; unified:PASS, official:PASS)`
