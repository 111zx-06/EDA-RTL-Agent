# RTL 自动优化评测报告 — `case7` (`verified_adder_64bit`)

- 最终交付状态：**`PASS`** (`PROVEN`, Trust Tier `1`)
- 证明范围 (`ProofScope`)：`gold_baseline`
- 交付候选：`gold`（是否回退 Gold：`True`）
- 终止原因：`patience_exhausted(no_improve_streak=3)`
- Token 账本：Prompt `26266` / Completion `12817` / Total `39083`（估算 `¥0.15507`），耗时 `268.55s`

## 性能对比（Nangate45, `BUF_X1` / `load 10`）

| 指标 | Baseline (Gold) | Delivered (`optimized.v`) | 变化 |
| :--- | :---: | :---: | :---: |
| Area (µm²) | 2498.804 | 2498.804 | +0.00% |
| Delay (ps) | 581.7 | 581.7 | +0.00% |
| LTP Depth | 18 | 18 | +0.00% |
| Proxy Score `J` | 0.8000 | 0.8 | +0.00% |

## 迭代轨迹摘要

- Round 1: strategy=`state_reg_pruning`, status=`PROVEN(DUP_PPA_RETRY)`, area=2498.804, delay=581.7, J=0.8 — Duplicate PPA fingerprint with gold -> free anti-dup rewrite
- Round 1: strategy=`state_reg_pruning`, status=`FAIL(SEQ_NEQ)`, area=None, delay=None, J=None — Formal counterexample found in l1a_clk2ff_bmc
- Round 2: strategy=`carry_select_precompute`, status=`PROVEN(POOL)`, area=2479.918, delay=705.32, J=0.86 — Accepted into ElitePool
- Round 3: strategy=`carry_chain_prefix_tree`, status=`PROVEN(POOL)`, area=2565.57, delay=628.56, J=0.8375 — Accepted into ElitePool
