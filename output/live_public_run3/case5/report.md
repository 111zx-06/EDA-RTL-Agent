# RTL 自动优化评测报告 — `case5` (`verified_accu`)

- 最终交付状态：**`PASS`** (`PROVEN`, Trust Tier `1`)
- 证明范围 (`ProofScope`)：`unified_eval(sby:PASS; unified:PASS, official:PASS)`
- 交付候选：`r4_20e67a08`（是否回退 Gold：`False`）
- 终止原因：`pre_call_gate: runtime budget exceeded (358.4+10.0s > 360.0s)`
- Token 账本：Prompt `26071` / Completion `7898` / Total `33969`（估算 `¥0.11533`），耗时 `367.01s`

## 性能对比（Nangate45, `BUF_X1` / `load 10`）

| 指标 | Baseline (Gold) | Delivered (`optimized.v`) | 变化 |
| :--- | :---: | :---: | :---: |
| Area (µm²) | 172.634 | 176.624 | +2.31% |
| Delay (ps) | 361.95 | 340.9 | -5.82% |
| LTP Depth | 10 | 10 | +0.00% |
| Proxy Score `J` | 0.8000 | 0.79411 | -0.74% |

## 迭代轨迹摘要

- Round 1: strategy=`state_reg_pruning`, status=`PROVEN(POOL)`, area=176.624, delay=369.88, J=0.8181 — Accepted into ElitePool
- Round 2: strategy=`carry_chain_prefix_tree`, status=`FAIL(SEQ_NEQ)`, area=None, delay=None, J=None — SBY counterexample found (abc pdr)
- Round 3: strategy=`fsm_encoding_opt`, status=`PROVEN(POOL)`, area=180.348, delay=383.37, J=0.8401 — Accepted into ElitePool
- Round 4: strategy=`carry_select_precompute`, status=`PROVEN(BEST)`, area=176.624, delay=340.9, J=0.7941 — Accepted into ElitePool

## FinalVerifier 终审与回滚记录

- `r4_20e67a08` (J=0.7941): passed=`True`, status=`PROVEN`, scope=`unified_eval(sby:PASS; unified:PASS, official:PASS)`
