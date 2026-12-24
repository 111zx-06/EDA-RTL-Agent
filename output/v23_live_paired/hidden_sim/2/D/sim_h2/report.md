# RTL 自动优化评测报告 — `sim_h2` (`packet_fsm_ctrl`)

- 最终交付状态：**`PASS`** (`PROVEN`, Trust Tier `1`)
- 证明范围 (`ProofScope`)：`2state_post_reset_unbounded`
- 交付候选：`r2_1bc1ec41`（是否回退 Gold：`False`）
- 终止原因：`max_rounds_reached(5/5)`
- Token 账本：Prompt `31862` / Completion `11594` / Total `43456`（估算 `¥0.15648`），耗时 `49.79s`

## 性能对比（Nangate45, `BUF_X1` / `load 10`）

| 指标 | Baseline (Gold) | Delivered (`optimized.v`) | 变化 |
| :--- | :---: | :---: | :---: |
| Area (µm²) | 483.854 | 481.194 | -0.55% |
| Delay (ps) | 519.76 | 522.03 | +0.44% |
| LTP Depth | 13 | 12 | -7.69% |
| Proxy Score `J` | 0.8000 | 0.79856 | -0.18% |

## 迭代轨迹摘要

- Round 2: strategy=`mux_tree_restructure`, status=`PROVEN(BEST)`, area=481.194, delay=522.03, J=0.7986 — Accepted into ElitePool
- Round 3: strategy=`control_data_decouple`, status=`PROVEN(POOL)`, area=494.76, delay=499.38, J=0.7995 — Accepted into ElitePool
- Round 4: strategy=`fsm_encoding_opt`, status=`PROVEN(DUP_PPA_RETRY)`, area=481.194, delay=522.03, J=0.7986 — Duplicate PPA fingerprint with r2_1bc1ec41 -> free anti-dup rewrite
- Round 4: strategy=`fsm_encoding_opt`, status=`PATCH_TRUNCATED`, area=None, delay=None, J=None — patch#1 finish=length: Truncated patch
- Round 5: strategy=`carry_chain_prefix_tree`, status=`FAIL(SEQ_NEQ)`, area=None, delay=None, J=None — SBY counterexample found (abc pdr)

## FinalVerifier 终审与回滚记录

- `r2_1bc1ec41` (J=0.7986): passed=`True`, status=`PROVEN`, scope=`2state_post_reset_unbounded`
