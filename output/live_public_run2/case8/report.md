# RTL 自动优化评测报告 — `case8` (`verified_radix2_div`)

- 最终交付状态：**`PASS`** (`PROVEN`, Trust Tier `1`)
- 证明范围 (`ProofScope`)：`unified_eval(sby:PASS; unified:PASS, official:PASS)`
- 交付候选：`r1_c01dff99`（是否回退 Gold：`False`）
- 终止原因：`max_rounds_reached(4/4)`
- Token 账本：Prompt `15234` / Completion `4863` / Total `20097`（估算 `¥0.06937`），耗时 `138.88s`

## 性能对比（Nangate45, `BUF_X1` / `load 10`）

| 指标 | Baseline (Gold) | Delivered (`optimized.v`) | 变化 |
| :--- | :---: | :---: | :---: |
| Area (µm²) | 445.018 | 443.422 | -0.36% |
| Delay (ps) | 476.51 | 456.45 | -4.21% |
| LTP Depth | 11 | 12 | +9.09% |
| Proxy Score `J` | 0.8000 | 0.78558 | -1.80% |

## 迭代轨迹摘要

- Round 1: strategy=`state_reg_pruning`, status=`PROVEN(BEST)`, area=443.422, delay=456.45, J=0.7856 — Accepted into ElitePool
- Round 2: strategy=`fsm_encoding_opt`, status=`PROVEN(DROP)`, area=445.018, delay=476.51, J=0.8 — Duplicate PPA fingerprint with gold
- Round 3: strategy=`carry_chain_prefix_tree`, status=`DUPLICATE`, area=None, delay=None, J=None — Duplicate RTL hash c01dff99ed
- Round 4: strategy=`carry_select_precompute`, status=`FAIL(SEQ_NEQ)`, area=None, delay=None, J=None — SBY counterexample found (abc pdr)

## FinalVerifier 终审与回滚记录

- `r1_c01dff99` (J=0.7856): passed=`True`, status=`PROVEN`, scope=`unified_eval(sby:PASS; unified:PASS, official:PASS)`
