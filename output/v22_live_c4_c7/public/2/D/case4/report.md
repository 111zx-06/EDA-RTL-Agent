# RTL 自动优化评测报告 — `case4` (`div_16bit`)

- 最终交付状态：**`PASS`** (`PROVEN`, Trust Tier `1`)
- 证明范围 (`ProofScope`)：`unified_eval(sby:PASS, yosys_extra:PASS; unified:PASS, official:PASS)`
- 交付候选：`r2_49d95f3b`（是否回退 Gold：`False`）
- 终止原因：`max_rounds_reached(5/5)`
- Token 账本：Prompt `25532` / Completion `10347` / Total `35879`（估算 `¥0.13384`），耗时 `88.88s`

## 性能对比（Nangate45, `BUF_X1` / `load 10`）

| 指标 | Baseline (Gold) | Delivered (`optimized.v`) | 变化 |
| :--- | :---: | :---: | :---: |
| Area (µm²) | 840.56 | 689.738 | -17.94% |
| Delay (ps) | 2775.26 | 2662.54 | -4.06% |
| LTP Depth | 67 | 62 | -7.46% |
| Proxy Score `J` | 0.8000 | 0.6981 | -12.74% |

## 迭代轨迹摘要

- Round 2: strategy=`shared_xor`, status=`PROVEN(BEST)`, area=689.738, delay=2662.54, J=0.6981 — Accepted into ElitePool
- Round 3: strategy=`carry_chain_prefix_tree`, status=`PROVEN(DUP_PPA_RETRY)`, area=689.738, delay=2662.54, J=0.6981 — Duplicate PPA fingerprint with r2_49d95f3b -> free anti-dup rewrite
- Round 3: strategy=`carry_chain_prefix_tree`, status=`FAIL(COMB_NEQ)`, area=None, delay=None, J=None — Formal counterexample found in l1_comb_fraig
- Round 4: strategy=`carry_select_precompute`, status=`PROVEN(POOL)`, area=754.642, delay=3107.6, J=0.7848 — Accepted into ElitePool
- Round 5: strategy=`cmp_sub_fusion`, status=`FAIL(COMB_NEQ)`, area=None, delay=None, J=None — Formal counterexample found in l1_comb_fraig

## FinalVerifier 终审与回滚记录

- `r2_49d95f3b` (J=0.6981): passed=`True`, status=`PROVEN`, scope=`unified_eval(sby:PASS, yosys_extra:PASS; unified:PASS, official:PASS)`
