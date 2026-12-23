# RTL 自动优化评测报告 — `case2` (`fp_rounding`)

- 最终交付状态：**`PASS`** (`PROVEN`, Trust Tier `1`)
- 证明范围 (`ProofScope`)：`gold_baseline`
- 交付候选：`gold`（是否回退 Gold：`True`）
- 终止原因：`max_rounds_reached(3/3)`
- Token 账本：Prompt `8735` / Completion `8919` / Total `17654`（估算 `¥0.08882`），耗时 `90.32s`

## 性能对比（Nangate45, `BUF_X1` / `load 10`）

| 指标 | Baseline (Gold) | Delivered (`optimized.v`) | 变化 |
| :--- | :---: | :---: | :---: |
| Area (µm²) | 115.178 | 115.178 | +0.00% |
| Delay (ps) | 781.59 | 781.59 | +0.00% |
| LTP Depth | 12 | 12 | +0.00% |
| Proxy Score `J` | 0.8000 | 0.8 | +0.00% |

## 迭代轨迹摘要

- Round 1: strategy=`control_data_decouple`, status=`FAIL(X_STATE_MISMATCH)`, area=None, delay=None, J=None — Formal counterexample found in l1_comb_4state
- Round 2: strategy=`carry_select_precompute`, status=`PARSE_ERROR`, area=None, delay=None, J=None — No Verilog module block extracted
