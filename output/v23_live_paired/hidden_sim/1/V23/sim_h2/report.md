# RTL 自动优化评测报告 — `sim_h2` (`packet_fsm_ctrl`)

- 最终交付状态：**`PASS`** (`PROVEN`, Trust Tier `1`)
- 证明范围 (`ProofScope`)：`2state_post_reset_unbounded`
- 交付候选：`r2_7cee926f`（是否回退 Gold：`False`）
- 终止原因：`patience_exhausted(no_improve_streak=2)`
- Token 账本：Prompt `20561` / Completion `8676` / Total `29237`（估算 `¥0.11053`），耗时 `39.32s`

## 性能对比（Nangate45, `BUF_X1` / `load 10`）

| 指标 | Baseline (Gold) | Delivered (`optimized.v`) | 变化 |
| :--- | :---: | :---: | :---: |
| Area (µm²) | 483.854 | 484.918 | +0.22% |
| Delay (ps) | 519.76 | 477.67 | -8.10% |
| LTP Depth | 13 | 12 | -7.69% |
| Proxy Score `J` | 0.8000 | 0.77681 | -2.90% |

## 迭代轨迹摘要

- Round 1: strategy=`resource_sharing_cse`, status=`PROVEN(POOL)`, area=541.044, delay=555.92, J=0.88 — Accepted into ElitePool
- Round 2: strategy=`control_data_decouple`, status=`PROVEN(BEST)`, area=484.918, delay=477.67, J=0.7768 — Accepted into ElitePool
- Round 3: strategy=`state_reg_pruning`, status=`FAIL(SEQ_NEQ)`, area=None, delay=None, J=None — SBY counterexample found (abc pdr)
- Round 4: strategy=`mux_tree_restructure`, status=`PROVEN(DUP_PPA_RETRY)`, area=484.918, delay=477.67, J=0.7768 — Duplicate PPA fingerprint with r2_7cee926f -> free anti-dup rewrite
- Round 4: strategy=`mux_tree_restructure`, status=`PROVEN(POOL)`, area=470.554, delay=506.43, J=0.7786 — Accepted into ElitePool

## FinalVerifier 终审与回滚记录

- `r2_7cee926f` (J=0.7768): passed=`True`, status=`PROVEN`, scope=`2state_post_reset_unbounded`
