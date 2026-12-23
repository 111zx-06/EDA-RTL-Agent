# RTL 自动优化评测报告 — `case5` (`verified_accu`)

- 最终交付状态：**`PASS`** (`PROVEN`, Trust Tier `1`)
- 证明范围 (`ProofScope`)：`unified_eval(sby:PASS; unified:PASS, official:PASS)`
- 交付候选：`r2_431b3043`（是否回退 Gold：`False`）
- 终止原因：`max_rounds_reached(3/3)`
- Token 账本：Prompt `6807` / Completion `3016` / Total `9823`（估算 `¥0.03774`），耗时 `95.29s`

## 性能对比（Nangate45, `BUF_X1` / `load 10`）

| 指标 | Baseline (Gold) | Delivered (`optimized.v`) | 变化 |
| :--- | :---: | :---: | :---: |
| Area (µm²) | 172.634 | 162.526 | -5.86% |
| Delay (ps) | 361.95 | 370.02 | +2.23% |
| LTP Depth | 10 | 10 | +0.00% |
| Proxy Score `J` | 0.8000 | 0.77741 | -2.82% |

## 迭代轨迹摘要

- Round 1: strategy=`state_reg_pruning`, status=`PROVEN(DROP)`, area=172.634, delay=361.95, J=0.8 — Duplicate PPA fingerprint with gold
- Round 2: strategy=`fsm_encoding_opt`, status=`PROVEN(BEST)`, area=162.526, delay=370.02, J=0.7774 — Accepted into ElitePool
- Round 3: strategy=`resource_sharing_cse`, status=`FAIL(SEQ_NEQ)`, area=None, delay=None, J=None — Formal counterexample found in l1a_clk2ff_bmc

## FinalVerifier 终审与回滚记录

- `r2_431b3043` (J=0.7774): passed=`True`, status=`PROVEN`, scope=`unified_eval(sby:PASS; unified:PASS, official:PASS)`
