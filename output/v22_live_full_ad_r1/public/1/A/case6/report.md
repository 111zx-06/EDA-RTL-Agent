# RTL 自动优化评测报告 — `case6` (`LIFObuffer`)

- 最终交付状态：**`PASS`** (`PROVEN`, Trust Tier `1`)
- 证明范围 (`ProofScope`)：`unified_eval(sby:PASS, yosys_extra:PASS; unified:PASS, official:PASS)`
- 交付候选：`r2_ab8e9f73`（是否回退 Gold：`False`）
- 终止原因：`max_rounds_reached(5/5)`
- Token 账本：Prompt `20005` / Completion `5439` / Total `25444`（估算 `¥0.08352`），耗时 `92.60s`

## 性能对比（Nangate45, `BUF_X1` / `load 10`）

| 指标 | Baseline (Gold) | Delivered (`optimized.v`) | 变化 |
| :--- | :---: | :---: | :---: |
| Area (µm²) | 256.158 | 244.454 | -4.57% |
| Delay (ps) | 304.14 | 273.88 | -9.95% |
| LTP Depth | 6 | 7 | +16.67% |
| Proxy Score `J` | 0.8000 | 0.74731 | -6.59% |

## 迭代轨迹摘要

- Round 1: strategy=`state_reg_pruning`, status=`BOUNDED_PASS(DUP_PPA_RETRY)`, area=256.158, delay=304.14, J=0.8 — Duplicate PPA fingerprint with gold -> free anti-dup rewrite
- Round 1: strategy=`state_reg_pruning`, status=`BOUNDED_PASS(BEST_T2)`, area=259.882, delay=279.44, J=0.7829 — Accepted into ElitePool
- Round 2: strategy=`mux_tree_restructure`, status=`BOUNDED_PASS(BEST_T2)`, area=244.454, delay=273.88, J=0.7473 — Accepted into ElitePool
- Round 3: strategy=`fsm_encoding_opt`, status=`BOUNDED_PASS(POOL)`, area=245.252, delay=278.86, J=0.7538 — Accepted into ElitePool
- Round 4: strategy=`resource_sharing_cse`, status=`BOUNDED_PASS(POOL)`, area=245.784, delay=279.58, J=0.7555 — Accepted into ElitePool
- Round 5: strategy=`carry_chain_prefix_tree`, status=`BOUNDED_PASS(POOL)`, area=248.976, delay=291.46, J=0.7735 — Accepted into ElitePool

## FinalVerifier 终审与回滚记录

- `r2_ab8e9f73` (J=0.7473): passed=`True`, status=`PROVEN`, scope=`unified_eval(sby:PASS, yosys_extra:PASS; unified:PASS, official:PASS)`
