# RTL 自动优化评测报告 — `sim_h1` (`pipe_mac_alu`)

- 最终交付状态：**`PASS`** (`PROVEN`, Trust Tier `1`)
- 证明范围 (`ProofScope`)：`gold_baseline`
- 交付候选：`gold`（是否回退 Gold：`True`）
- 终止原因：`patience_exhausted(no_improve_streak=4)`
- Token 账本：Prompt `18741` / Completion `5856` / Total `24597`（估算 `¥0.08433`），耗时 `301.20s`

## 性能对比（Nangate45, `BUF_X1` / `load 10`）

| 指标 | Baseline (Gold) | Delivered (`optimized.v`) | 变化 |
| :--- | :---: | :---: | :---: |
| Area (µm²) | 997.5 | 997.5 | +0.00% |
| Delay (ps) | 793.46 | 793.46 | +0.00% |
| LTP Depth | 19 | 19 | +0.00% |
| Proxy Score `J` | 0.8000 | 0.8 | +0.00% |

## 迭代轨迹摘要

- Round 2: strategy=`mux_tree_restructure`, status=`PROVEN(DUP_PPA_RETRY)`, area=997.5, delay=793.46, J=0.8 — Duplicate PPA fingerprint with gold -> free anti-dup rewrite
- Round 2: strategy=`mux_tree_restructure`, status=`PROVEN(DROP)`, area=997.5, delay=793.46, J=0.8 — Duplicate PPA fingerprint with gold
- Round 3: strategy=`carry_chain_prefix_tree`, status=`PROVEN(DUP_PPA_RETRY)`, area=997.5, delay=793.46, J=0.8 — Duplicate PPA fingerprint with gold -> free anti-dup rewrite
- Round 3: strategy=`carry_chain_prefix_tree`, status=`PROVEN(DROP)`, area=997.5, delay=793.46, J=0.8 — Duplicate PPA fingerprint with gold
- Round 4: strategy=`carry_select_precompute`, status=`PROVEN(DUP_PPA_RETRY)`, area=997.5, delay=793.46, J=0.8 — Duplicate PPA fingerprint with gold -> free anti-dup rewrite
- Round 4: strategy=`carry_select_precompute`, status=`PROVEN(DROP)`, area=997.5, delay=793.46, J=0.8 — Duplicate PPA fingerprint with gold

## 非默认参数覆盖

- `{'W': 8}` · valid · Formal equivalence proven (+ bounded check)
- `{'W': 20}` · valid · Formal equivalence proven (+ bounded check)
- `{'W': 14}` · unverified · self-check limit
- `{'W': 18}` · unverified · self-check limit
