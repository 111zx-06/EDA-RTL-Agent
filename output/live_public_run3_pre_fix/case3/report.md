# RTL 自动优化评测报告 — `case3` (`fixed_point_subtractor`)

- 最终交付状态：**`PASS`** (`PROVEN`, Trust Tier `1`)
- 证明范围 (`ProofScope`)：`unified_eval(sby:PASS, eqy:PASS; unified:PASS, official:PASS)`
- 交付候选：`r4_26f73474`（是否回退 Gold：`False`）
- 终止原因：`max_rounds_reached(4/4)`
- Token 账本：Prompt `17542` / Completion `5606` / Total `23148`（估算 `¥0.07993`），耗时 `147.64s`

## 性能对比（Nangate45, `BUF_X1` / `load 10`）

| 指标 | Baseline (Gold) | Delivered (`optimized.v`) | 变化 |
| :--- | :---: | :---: | :---: |
| Area (µm²) | 518.966 | 534.394 | +2.97% |
| Delay (ps) | 995.16 | 888.97 | -10.67% |
| LTP Depth | 32 | 30 | -6.25% |
| Proxy Score `J` | 0.8000 | 0.78285 | -2.14% |

## 迭代轨迹摘要

- Round 1: strategy=`cmp_sub_fusion`, status=`PROVEN(BEST)`, area=513.38, delay=1008.49, J=0.7986 — Accepted into ElitePool
- Round 2: strategy=`carry_chain_prefix_tree`, status=`FAIL(COMB_NEQ)`, area=None, delay=None, J=None — Formal counterexample found in l1_comb_fraig
- Round 3: strategy=`control_data_decouple`, status=`PROVEN(POOL)`, area=504.07, delay=1048.09, J=0.8016 — Accepted into ElitePool
- Round 4: strategy=`cond_arith_refactor`, status=`PROVEN(BEST)`, area=534.394, delay=888.97, J=0.7829 — Accepted into ElitePool

## FinalVerifier 终审与回滚记录

- `r4_26f73474` (J=0.7829): passed=`True`, status=`PROVEN`, scope=`unified_eval(sby:PASS, eqy:PASS; unified:PASS, official:PASS)`
