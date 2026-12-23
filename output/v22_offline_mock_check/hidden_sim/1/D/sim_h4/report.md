# RTL 自动优化评测报告 — `sim_h4` (`iter_gcd_unit`)

- 最终交付状态：**`PASS`** (`PROVEN`, Trust Tier `1`)
- 证明范围 (`ProofScope`)：`gold_baseline`
- 交付候选：`gold`（是否回退 Gold：`True`）
- 终止原因：`patience_exhausted(no_improve_streak=4)`
- Token 账本：Prompt `16624` / Completion `4088` / Total `20712`（估算 `¥0.06595`），耗时 `171.49s`

## 性能对比（Nangate45, `BUF_X1` / `load 10`）

| 指标 | Baseline (Gold) | Delivered (`optimized.v`) | 变化 |
| :--- | :---: | :---: | :---: |
| Area (µm²) | 356.174 | 356.174 | +0.00% |
| Delay (ps) | 554.39 | 554.39 | +0.00% |
| LTP Depth | 11 | 11 | +0.00% |
| Proxy Score `J` | 0.8000 | 0.8 | +0.00% |

## 迭代轨迹摘要

- Round 2: strategy=`carry_chain_prefix_tree`, status=`PROVEN(DUP_PPA_RETRY)`, area=356.174, delay=554.39, J=0.8 — Duplicate PPA fingerprint with gold -> free anti-dup rewrite
- Round 2: strategy=`carry_chain_prefix_tree`, status=`PROVEN(DROP)`, area=356.174, delay=554.39, J=0.8 — Duplicate PPA fingerprint with gold
- Round 3: strategy=`carry_select_precompute`, status=`PROVEN(DUP_PPA_RETRY)`, area=356.174, delay=554.39, J=0.8 — Duplicate PPA fingerprint with gold -> free anti-dup rewrite
- Round 3: strategy=`carry_select_precompute`, status=`PROVEN(DROP)`, area=356.174, delay=554.39, J=0.8 — Duplicate PPA fingerprint with gold
- Round 4: strategy=`resource_sharing_cse`, status=`PROVEN(DUP_PPA_RETRY)`, area=356.174, delay=554.39, J=0.8 — Duplicate PPA fingerprint with gold -> free anti-dup rewrite
- Round 4: strategy=`resource_sharing_cse`, status=`PROVEN(DROP)`, area=356.174, delay=554.39, J=0.8 — Duplicate PPA fingerprint with gold
