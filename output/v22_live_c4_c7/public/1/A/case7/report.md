# RTL 自动优化评测报告 — `case7` (`verified_adder_64bit`)

- 最终交付状态：**`PASS`** (`PROVEN`, Trust Tier `1`)
- 证明范围 (`ProofScope`)：`unified_eval(sby:PASS; unified:PASS, official:PASS)`
- 交付候选：`r6_aecd7c6c`（是否回退 Gold：`False`）
- 终止原因：`max_rounds_reached(6/6)`
- Token 账本：Prompt `67570` / Completion `23201` / Total `90771`（估算 `¥0.32075`），耗时 `206.46s`

## 性能对比（Nangate45, `BUF_X1` / `load 10`）

| 指标 | Baseline (Gold) | Delivered (`optimized.v`) | 变化 |
| :--- | :---: | :---: | :---: |
| Area (µm²) | 2498.804 | 2520.616 | +0.87% |
| Delay (ps) | 581.7 | 514.04 | -11.63% |
| LTP Depth | 18 | 13 | -27.78% |
| Proxy Score `J` | 0.8000 | 0.76947 | -3.82% |

## 迭代轨迹摘要

- Round 2: strategy=`carry_select_precompute`, status=`PROVEN(POOL)`, area=2525.936, delay=613.72, J=0.8219 — Accepted into ElitePool
- Round 3: strategy=`carry_chain_prefix_tree`, status=`PROVEN(POOL)`, area=2462.628, delay=658.91, J=0.8326 — Accepted into ElitePool
- Round 4: strategy=`resource_sharing_cse`, status=`PROVEN(DUP_PPA_RETRY)`, area=2498.804, delay=581.7, J=0.8 — Duplicate PPA fingerprint with gold -> free anti-dup rewrite
- Round 4: strategy=`resource_sharing_cse`, status=`PROVEN(BEST)`, area=2561.314, delay=540.78, J=0.7914 — Accepted into ElitePool
- Round 5: strategy=`fsm_encoding_opt`, status=`FAIL(SEQ_NEQ)`, area=None, delay=None, J=None — Formal counterexample found in l1a_clk2ff_bmc
- Round 6: strategy=`mux_tree_restructure`, status=`PROVEN(BEST)`, area=2520.616, delay=514.04, J=0.7695 — Accepted into ElitePool

## FinalVerifier 终审与回滚记录

- `r6_aecd7c6c` (J=0.7695): passed=`True`, status=`PROVEN`, scope=`unified_eval(sby:PASS; unified:PASS, official:PASS)`
