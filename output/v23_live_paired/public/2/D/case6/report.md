# RTL 自动优化评测报告 — `case6` (`LIFObuffer`)

- 最终交付状态：**`PASS`** (`PROVEN`, Trust Tier `1`)
- 证明范围 (`ProofScope`)：`unified_eval(sby:PASS, yosys_extra:PASS; unified:PASS, official:PASS)`
- 交付候选：`r5_118c5404`（是否回退 Gold：`False`）
- 终止原因：`max_rounds_reached(5/5)`
- Token 账本：Prompt `20976` / Completion `8640` / Total `29616`（估算 `¥0.11107`），耗时 `59.04s`

## 性能对比（Nangate45, `BUF_X1` / `load 10`）

| 指标 | Baseline (Gold) | Delivered (`optimized.v`) | 变化 |
| :--- | :---: | :---: | :---: |
| Area (µm²) | 256.158 | 247.38 | -3.43% |
| Delay (ps) | 304.14 | 294.94 | -3.02% |
| LTP Depth | 6 | 8 | +33.33% |
| Proxy Score `J` | 0.8000 | 0.77379 | -3.28% |

## 迭代轨迹摘要

- Round 1: strategy=`state_reg_pruning`, status=`BOUNDED_PASS(POOL)`, area=258.552, delay=317.49, J=0.8178 — Accepted into ElitePool
- Round 2: strategy=`mux_tree_restructure`, status=`BOUNDED_PASS(BEST_T2)`, area=240.464, delay=320.7, J=0.7857 — Accepted into ElitePool
- Round 3: strategy=`fsm_encoding_opt`, status=`BOUNDED_PASS(BEST_T2)`, area=237.272, delay=320.7, J=0.7795 — Accepted into ElitePool
- Round 4: strategy=`resource_sharing_cse`, status=`PATCH_TRUNCATED`, area=None, delay=None, J=None — patch#1 finish=length: Truncated patch
- Round 5: strategy=`carry_chain_prefix_tree`, status=`BOUNDED_PASS(BEST_T2)`, area=247.38, delay=294.94, J=0.7738 — Accepted into ElitePool

## FinalVerifier 终审与回滚记录

- `r5_118c5404` (J=0.7738): passed=`True`, status=`PROVEN`, scope=`unified_eval(sby:PASS, yosys_extra:PASS; unified:PASS, official:PASS)`
