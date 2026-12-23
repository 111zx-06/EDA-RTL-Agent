# RTL 自动优化评测报告 — `case7` (`verified_adder_64bit`)

- 最终交付状态：**`PASS`** (`PROVEN`, Trust Tier `1`)
- 证明范围 (`ProofScope`)：`unified_eval(sby:PASS; unified:PASS, official:PASS)`
- 交付候选：`r3_3d920e2e`（是否回退 Gold：`False`）
- 终止原因：`max_rounds_reached(6/6)`
- Token 账本：Prompt `48170` / Completion `20563` / Total `68733`（估算 `¥0.26084`），耗时 `156.36s`

## 性能对比（Nangate45, `BUF_X1` / `load 10`）

| 指标 | Baseline (Gold) | Delivered (`optimized.v`) | 变化 |
| :--- | :---: | :---: | :---: |
| Area (µm²) | 2498.804 | 2530.99 | +1.29% |
| Delay (ps) | 581.7 | 521.82 | -10.29% |
| LTP Depth | 18 | 12 | -33.33% |
| Proxy Score `J` | 0.8000 | 0.77556 | -3.06% |

## 迭代轨迹摘要

- Round 1: strategy=`state_reg_pruning`, status=`PROVEN(POOL)`, area=2503.858, delay=596.79, J=0.8088 — Accepted into ElitePool
- Round 2: strategy=`carry_select_precompute`, status=`FAIL(SEQ_NEQ)`, area=None, delay=None, J=None — SBY counterexample found (abc pdr)
- Round 3: strategy=`carry_chain_prefix_tree`, status=`PROVEN(BEST)`, area=2530.99, delay=521.82, J=0.7756 — Accepted into ElitePool
- Round 4: strategy=`fsm_encoding_opt`, status=`PROVEN(POOL)`, area=2520.084, delay=601.3, J=0.8144 — Accepted into ElitePool
- Round 5: strategy=`resource_sharing_cse`, status=`PROVEN(POOL)`, area=2575.678, delay=676.15, J=0.8641 — Accepted into ElitePool
- Round 6: strategy=`cond_arith_refactor`, status=`PROVEN(POOL)`, area=2566.102, delay=596.51, J=0.8211 — Accepted into ElitePool

## FinalVerifier 终审与回滚记录

- `r3_3d920e2e` (J=0.7756): passed=`True`, status=`PROVEN`, scope=`unified_eval(sby:PASS; unified:PASS, official:PASS)`
