# RTL 自动优化评测报告 — `case1` (`barrel_shifter`)

- 最终交付状态：**`PASS`** (`PROVEN`, Trust Tier `1`)
- 证明范围 (`ProofScope`)：`gold_baseline`
- 交付候选：`gold`（是否回退 Gold：`True`）
- 终止原因：`max_rounds_reached(4/4)`
- Token 账本：Prompt `18385` / Completion `8039` / Total `26424`（估算 `¥0.10108`），耗时 `179.45s`

## 性能对比（Nangate45, `BUF_X1` / `load 10`）

| 指标 | Baseline (Gold) | Delivered (`optimized.v`) | 变化 |
| :--- | :---: | :---: | :---: |
| Area (µm²) | 45.752 | 45.752 | +0.00% |
| Delay (ps) | 213.25 | 213.25 | +0.00% |
| LTP Depth | 5 | 5 | +0.00% |
| Proxy Score `J` | 0.8000 | 0.8 | +0.00% |

## 迭代轨迹摘要

- Round 1: strategy=`mux_tree_restructure`, status=`PROVEN(POOL)`, area=52.934, delay=219.79, J=0.8877 — Accepted into ElitePool
- Round 2: strategy=`safe_equiv_cleanup`, status=`PROVEN(DUP_PPA_RETRY)`, area=52.934, delay=219.79, J=0.8877 — Duplicate PPA fingerprint with r1_4f570a5d -> free anti-dup rewrite
- Round 2: strategy=`safe_equiv_cleanup`, status=`PROVEN(DROP)`, area=45.752, delay=213.25, J=0.8 — Duplicate PPA fingerprint with gold
- Round 3: strategy=`resource_sharing_cse`, status=`PROVEN(POOL)`, area=59.318, delay=206.18, J=0.9383 — Accepted into ElitePool
- Round 4: strategy=`cond_arith_refactor`, status=`PROVEN(POOL)`, area=59.318, delay=211.8, J=0.9462 — Accepted into ElitePool
