# RTL 自动优化评测报告 — `case8` (`verified_radix2_div`)

- 最终交付状态：**`PASS`** (`PROVEN`, Trust Tier `1`)
- 证明范围 (`ProofScope`)：`unified_eval(sby:PASS; unified:PASS, official:PASS)`
- 交付候选：`r5_d31fcca9`（是否回退 Gold：`False`）
- 终止原因：`max_rounds_reached(5/5)`
- Token 账本：Prompt `22333` / Completion `8332` / Total `30665`（估算 `¥0.11132`），耗时 `63.35s`

## 性能对比（Nangate45, `BUF_X1` / `load 10`）

| 指标 | Baseline (Gold) | Delivered (`optimized.v`) | 变化 |
| :--- | :---: | :---: | :---: |
| Area (µm²) | 445.018 | 439.166 | -1.32% |
| Delay (ps) | 476.51 | 455.56 | -4.40% |
| LTP Depth | 11 | 12 | +9.09% |
| Proxy Score `J` | 0.8000 | 0.78024 | -2.47% |

## 迭代轨迹摘要

- Round 1: strategy=`state_reg_pruning`, status=`PROVEN(POOL)`, area=443.688, delay=514.24, J=0.8223 — Accepted into ElitePool
- Round 2: strategy=`carry_chain_prefix_tree`, status=`FAIL(SEQ_NEQ)`, area=None, delay=None, J=None — SBY counterexample found (abc pdr)
- Round 3: strategy=`fsm_encoding_opt`, status=`PROVEN(POOL)`, area=493.696, delay=488.94, J=0.8625 — Accepted into ElitePool
- Round 4: strategy=`carry_select_precompute`, status=`PROVEN(BEST)`, area=453.53, delay=449.1, J=0.7923 — Accepted into ElitePool
- Round 5: strategy=`resource_sharing_cse`, status=`PROVEN(BEST)`, area=439.166, delay=455.56, J=0.7802 — Accepted into ElitePool

## FinalVerifier 终审与回滚记录

- `r5_d31fcca9` (J=0.7802): passed=`True`, status=`PROVEN`, scope=`unified_eval(sby:PASS; unified:PASS, official:PASS)`
