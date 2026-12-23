# RTL 自动优化评测报告 — `case5` (`verified_accu`)

- 最终交付状态：**`PASS`** (`PROVEN`, Trust Tier `1`)
- 证明范围 (`ProofScope`)：`gold_baseline`
- 交付候选：`gold`（是否回退 Gold：`True`）
- 终止原因：`max_rounds_reached(3/3)`
- Token 账本：Prompt `4730` / Completion `7500` / Total `12230`（估算 `¥0.06946`），耗时 `39.48s`

## 性能对比（Nangate45, `BUF_X1` / `load 10`）

| 指标 | Baseline (Gold) | Delivered (`optimized.v`) | 变化 |
| :--- | :---: | :---: | :---: |
| Area (µm²) | 172.634 | 172.634 | +0.00% |
| Delay (ps) | 361.95 | 361.95 | +0.00% |
| LTP Depth | 10 | 10 | +0.00% |
| Proxy Score `J` | 0.8000 | 0.8 | +0.00% |

## 迭代轨迹摘要

- Round 1: strategy=`carry_chain_prefix_tree`, status=`PARSE_ERROR`, area=None, delay=None, J=None — No Verilog module block extracted
- Round 2: strategy=`carry_select_precompute`, status=`PARSE_ERROR`, area=None, delay=None, J=None — No Verilog module block extracted
- Round 3: strategy=`resource_sharing_cse`, status=`PARSE_ERROR`, area=None, delay=None, J=None — No Verilog module block extracted
