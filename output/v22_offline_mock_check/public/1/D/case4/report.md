# RTL 自动优化评测报告 — `case4` (`div_16bit`)

- 最终交付状态：**`PASS`** (`PROVEN`, Trust Tier `1`)
- 证明范围 (`ProofScope`)：`unified_eval(sby:PASS, yosys_extra:PASS; unified:PASS, official:PASS)`
- 交付候选：`r2_49d95f3b`（是否回退 Gold：`False`）
- 终止原因：`max_rounds_reached(5/5)`
- Token 账本：Prompt `15014` / Completion `5754` / Total `20768`（估算 `¥0.07606`），耗时 `65.60s`

## 性能对比（Nangate45, `BUF_X1` / `load 10`）

| 指标 | Baseline (Gold) | Delivered (`optimized.v`) | 变化 |
| :--- | :---: | :---: | :---: |
| Area (µm²) | 840.56 | 689.738 | -17.94% |
| Delay (ps) | 2775.26 | 2662.54 | -4.06% |
| LTP Depth | 67 | 62 | -7.46% |
| Proxy Score `J` | 0.8000 | 0.6981 | -12.74% |

## 迭代轨迹摘要

- Round 1: strategy=`shared_mux`, status=`PROVEN(BEST)`, area=787.36, delay=2711.75, J=0.7615 — Accepted into ElitePool
- Round 2: strategy=`shared_xor`, status=`PROVEN(BEST)`, area=689.738, delay=2662.54, J=0.6981 — Accepted into ElitePool
- Round 3: strategy=`carry_chain_prefix_tree`, status=`DUPLICATE`, area=None, delay=None, J=None — Duplicate RTL hash c34e0402dd (after anti-dup retry=True)
- Round 4: strategy=`carry_select_precompute`, status=`DUPLICATE`, area=None, delay=None, J=None — Duplicate RTL hash c34e0402dd (after anti-dup retry=True)
- Round 5: strategy=`cmp_sub_fusion`, status=`DUPLICATE`, area=None, delay=None, J=None — Duplicate RTL hash c34e0402dd (after anti-dup retry=True)

## FinalVerifier 终审与回滚记录

- `r2_49d95f3b` (J=0.6981): passed=`True`, status=`PROVEN`, scope=`unified_eval(sby:PASS, yosys_extra:PASS; unified:PASS, official:PASS)`
