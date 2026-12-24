# RTL 自动优化评测报告 — `sim_h2` (`packet_fsm_ctrl`)

- 最终交付状态：**`PASS`** (`PROVEN`, Trust Tier `1`)
- 证明范围 (`ProofScope`)：`gold_baseline`
- 交付候选：`gold`（是否回退 Gold：`True`）
- 终止原因：`patience_exhausted(no_improve_streak=4)`
- Token 账本：Prompt `14047` / Completion `5448` / Total `19495`（估算 `¥0.07168`），耗时 `25.30s`

## 性能对比（Nangate45, `BUF_X1` / `load 10`）

| 指标 | Baseline (Gold) | Delivered (`optimized.v`) | 变化 |
| :--- | :---: | :---: | :---: |
| Area (µm²) | 483.854 | 483.854 | +0.00% |
| Delay (ps) | 519.76 | 519.76 | +0.00% |
| LTP Depth | 13 | 13 | +0.00% |
| Proxy Score `J` | 0.8000 | 0.8 | +0.00% |

## 迭代轨迹摘要

- Round 1: strategy=`state_reg_pruning`, status=`FAIL(SEQ_NEQ)`, area=None, delay=None, J=None — SBY counterexample found (abc pdr)
- Round 2: strategy=`mux_tree_restructure`, status=`PROVEN(POOL)`, area=492.1, delay=515.0, J=0.8058 — Accepted into ElitePool
- Round 3: strategy=`fsm_encoding_opt`, status=`PROVEN(POOL)`, area=495.824, delay=504.56, J=0.8036 — Accepted into ElitePool
- Round 4: strategy=`carry_chain_prefix_tree`, status=`PROVEN(POOL)`, area=521.892, delay=539.54, J=0.8507 — Accepted into ElitePool
