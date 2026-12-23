# RTL 自动优化评测报告 — `case7` (`verified_adder_64bit`)

- 最终交付状态：**`PASS`** (`PROVEN`, Trust Tier `1`)
- 证明范围 (`ProofScope`)：`unified_eval(sby:PASS; unified:PASS, official:PASS)`
- 交付候选：`r3_e9891823`（是否回退 Gold：`False`）
- 终止原因：`max_rounds_reached(6/6)`
- Token 账本：Prompt `37005` / Completion `16997` / Total `54002`（估算 `¥0.20999`），耗时 `143.77s`

## 性能对比（Nangate45, `BUF_X1` / `load 10`）

| 指标 | Baseline (Gold) | Delivered (`optimized.v`) | 变化 |
| :--- | :---: | :---: | :---: |
| Area (µm²) | 2498.804 | 2535.512 | +1.47% |
| Delay (ps) | 581.7 | 528.82 | -9.09% |
| LTP Depth | 18 | 12 | -33.33% |
| Proxy Score `J` | 0.8000 | 0.78007 | -2.49% |

## 迭代轨迹摘要

- Round 1: strategy=`state_reg_pruning`, status=`PROVEN(BEST)`, area=2554.398, delay=541.79, J=0.7905 — Accepted into ElitePool
- Round 2: strategy=`carry_select_precompute`, status=`PROVEN(POOL)`, area=2613.184, delay=611.67, J=0.8383 — Accepted into ElitePool
- Round 3: strategy=`carry_chain_prefix_tree`, status=`PROVEN(BEST)`, area=2535.512, delay=528.82, J=0.7801 — Accepted into ElitePool
- Round 4: strategy=`fsm_encoding_opt`, status=`PROVEN(POOL)`, area=2501.996, delay=573.27, J=0.7963 — Accepted into ElitePool
- Round 5: strategy=`resource_sharing_cse`, status=`PROVEN(POOL)`, area=2536.576, delay=551.92, J=0.7922 — Accepted into ElitePool
- Round 6: strategy=`cond_arith_refactor`, status=`PROVEN(POOL)`, area=2551.206, delay=541.79, J=0.7899 — Accepted into ElitePool

## FinalVerifier 终审与回滚记录

- `r3_e9891823` (J=0.7801): passed=`True`, status=`PROVEN`, scope=`unified_eval(sby:PASS; unified:PASS, official:PASS)`
