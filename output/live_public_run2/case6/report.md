# RTL 自动优化评测报告 — `case6` (`LIFObuffer`)

- 最终交付状态：**`PASS`** (`PROVEN`, Trust Tier `1`)
- 证明范围 (`ProofScope`)：`gold_baseline`
- 交付候选：`gold`（是否回退 Gold：`True`）
- 终止原因：`patience_exhausted(no_improve_streak=3)`
- Token 账本：Prompt `4711` / Completion `1247` / Total `5958`（估算 `¥0.01940`），耗时 `57.23s`

## 性能对比（Nangate45, `BUF_X1` / `load 10`）

| 指标 | Baseline (Gold) | Delivered (`optimized.v`) | 变化 |
| :--- | :---: | :---: | :---: |
| Area (µm²) | 256.158 | 256.158 | +0.00% |
| Delay (ps) | 304.14 | 304.14 | +0.00% |
| LTP Depth | 6 | 6 | +0.00% |
| Proxy Score `J` | 0.8000 | 0.8 | +0.00% |

## 迭代轨迹摘要

- Round 1: strategy=`state_reg_pruning`, status=`DUPLICATE`, area=None, delay=None, J=None — Duplicate RTL hash f7d6bb879a
- Round 2: strategy=`fsm_encoding_opt`, status=`BOUNDED_PASS(POOL)`, area=265.734, delay=290.78, J=0.8055 — Accepted into ElitePool
- Round 3: strategy=`carry_chain_prefix_tree`, status=`BOUNDED_PASS(DROP)`, area=256.158, delay=304.14, J=0.8 — Duplicate PPA fingerprint with gold
