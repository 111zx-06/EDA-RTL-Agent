# RTL 自动优化评测报告 — `case8` (`verified_radix2_div`)

- 最终交付状态：**`PASS`** (`PROVEN`, Trust Tier `1`)
- 证明范围 (`ProofScope`)：`gold_baseline`
- 交付候选：`gold`（是否回退 Gold：`True`）
- 终止原因：`patience_exhausted(no_improve_streak=4)`
- Token 账本：Prompt `23029` / Completion `10229` / Total `33258`（估算 `¥0.12789`），耗时 `45.00s`

## 性能对比（Nangate45, `BUF_X1` / `load 10`）

| 指标 | Baseline (Gold) | Delivered (`optimized.v`) | 变化 |
| :--- | :---: | :---: | :---: |
| Area (µm²) | 445.018 | 445.018 | +0.00% |
| Delay (ps) | 476.51 | 476.51 | +0.00% |
| LTP Depth | 11 | 11 | +0.00% |
| Proxy Score `J` | 0.8000 | 0.8 | +0.00% |

## 迭代轨迹摘要

- Round 1: strategy=`state_reg_pruning`, status=`PROVEN(POOL)`, area=451.934, delay=506.1, J=0.8264 — Accepted into ElitePool
- Round 2: strategy=`carry_chain_prefix_tree`, status=`PATCH_TRUNCATED`, area=None, delay=None, J=None — patch#1 finish=length: Truncated patch
- Round 3: strategy=`fsm_encoding_opt`, status=`PROVEN(DUP_PPA_RETRY)`, area=445.018, delay=476.51, J=0.8 — Duplicate PPA fingerprint with gold -> free anti-dup rewrite
- Round 3: strategy=`fsm_encoding_opt`, status=`PROVEN(POOL)`, area=444.752, delay=486.81, J=0.8062 — Accepted into ElitePool
- Round 4: strategy=`carry_select_precompute`, status=`PROVEN(POOL)`, area=454.86, delay=461.64, J=0.8017 — Accepted into ElitePool
