# RTL 自动优化评测报告 — `case6` (`LIFObuffer`)

- 最终交付状态：**`PASS`** (`PROVEN`, Trust Tier `1`)
- 证明范围 (`ProofScope`)：`unified_eval(sby:PASS, yosys_extra:PASS; unified:PASS, official:PASS)`
- 交付候选：`r2_6c1948fc`（是否回退 Gold：`False`）
- 终止原因：`max_rounds_reached(5/5)`
- Token 账本：Prompt `15940` / Completion `6209` / Total `22149`（估算 `¥0.08155`），耗时 `56.90s`

## 性能对比（Nangate45, `BUF_X1` / `load 10`）

| 指标 | Baseline (Gold) | Delivered (`optimized.v`) | 变化 |
| :--- | :---: | :---: | :---: |
| Area (µm²) | 256.158 | 253.232 | -1.14% |
| Delay (ps) | 304.14 | 304.89 | +0.25% |
| LTP Depth | 6 | 6 | +0.00% |
| Proxy Score `J` | 0.8000 | 0.79503 | -0.62% |

## 迭代轨迹摘要

- Round 1: strategy=`state_reg_pruning`, status=`BOUNDED_PASS(POOL)`, area=264.138, delay=306.13, J=0.8175 — Accepted into ElitePool
- Round 2: strategy=`mux_tree_restructure`, status=`BOUNDED_PASS(BEST_T2)`, area=253.232, delay=304.89, J=0.795 — Accepted into ElitePool
- Round 3: strategy=`control_data_decouple`, status=`BOUNDED_PASS(POOL)`, area=273.98, delay=310.54, J=0.8411 — Accepted into ElitePool
- Round 4: strategy=`fsm_encoding_opt`, status=`FAIL(SEQ_NEQ)`, area=None, delay=None, J=None — Global earliest mismatch at t=65 on ['FULL']: FULL gold=0 vs cand=1
- Round 5: strategy=`local_sharing`, status=`PARSE_ERROR`, area=None, delay=None, J=None — finish=stop | head="<<<<<<< SEARCH                 FULL = SP ? 0 : 1; =======                 FULL = (SP == 3'd0); >>>>>>> REPLACE <<<<<<< S"

## FinalVerifier 终审与回滚记录

- `r2_6c1948fc` (J=0.795): passed=`True`, status=`PROVEN`, scope=`unified_eval(sby:PASS, yosys_extra:PASS; unified:PASS, official:PASS)`
