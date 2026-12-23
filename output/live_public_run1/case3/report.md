# RTL 自动优化评测报告 — `case3` (`fixed_point_subtractor`)

- 最终交付状态：**`FALLBACK_GOLD`** (`PROVEN`, Trust Tier `1`)
- 证明范围 (`ProofScope`)：`gold_baseline`
- 交付候选：`gold`（是否回退 Gold：`True`）
- 终止原因：`max_rounds_reached(3/3)`
- Token 账本：Prompt `6114` / Completion `8310` / Total `14424`（估算 `¥0.07871`），耗时 `65.13s`

## 性能对比（Nangate45, `BUF_X1` / `load 10`）

| 指标 | Baseline (Gold) | Delivered (`optimized.v`) | 变化 |
| :--- | :---: | :---: | :---: |
| Area (µm²) | 518.966 | 518.966 | +0.00% |
| Delay (ps) | 995.16 | 995.16 | +0.00% |
| LTP Depth | 32 | 32 | +0.00% |
| Proxy Score `J` | 0.8000 | 0.8 | +0.00% |

## 迭代轨迹摘要

- Round 1: strategy=`carry_chain_prefix_tree`, status=`PROVEN(POOL)`, area=406.448, delay=1638.07, J=0.8854 — Accepted into ElitePool
- Round 3: strategy=`resource_sharing_cse`, status=`PARSE_ERROR`, area=None, delay=None, J=None — No Verilog module block extracted

## FinalVerifier 终审与回滚记录

- `r1_f0f7a260` (J=0.8854): passed=`False`, status=`FAIL`, scope=`unified_eval_failed(verdict=FAIL,flags=[])`
