# RTL 自动优化评测报告 — `case7` (`verified_adder_64bit`)

- 最终交付状态：**`FALLBACK_GOLD`** (`PROVEN`, Trust Tier `1`)
- 证明范围 (`ProofScope`)：`gold_baseline`
- 交付候选：`gold`（是否回退 Gold：`True`）
- 终止原因：`patience_exhausted(no_improve_streak=3)`
- Token 账本：Prompt `20560` / Completion `15442` / Total `36002`（估算 `¥0.16466`），耗时 `225.86s`

## 性能对比（Nangate45, `BUF_X1` / `load 10`）

| 指标 | Baseline (Gold) | Delivered (`optimized.v`) | 变化 |
| :--- | :---: | :---: | :---: |
| Area (µm²) | 2498.804 | 2498.804 | +0.00% |
| Delay (ps) | 581.7 | 581.7 | +0.00% |
| LTP Depth | 18 | 18 | +0.00% |
| Proxy Score `J` | 0.8000 | 0.8 | +0.00% |

## 迭代轨迹摘要

- Round 1: strategy=`carry_chain_prefix_tree`, status=`PROVEN(BEST)`, area=2535.512, delay=528.82, J=0.7801 — Accepted into ElitePool
- Round 2: strategy=`state_reg_pruning`, status=`PROVEN(POOL)`, area=2554.664, delay=546.5, J=0.793 — Accepted into ElitePool
- Round 3: strategy=`carry_select_precompute`, status=`PARSE_ERROR`, area=None, delay=None, J=None — No Verilog module block extracted
- Round 4: strategy=`resource_sharing_cse`, status=`PROVEN(DROP)`, area=2498.804, delay=581.7, J=0.8 — Duplicate PPA fingerprint with gold

## FinalVerifier 终审与回滚记录

- `r1_bf148769` (J=0.7801): passed=`False`, status=`FAIL`, scope=`non_default_param_fail({'DATA_WIDTH': 32, 'STG_WIDTH': 8})`
- `r2_fe886c80` (J=0.793): passed=`False`, status=`FAIL`, scope=`non_default_param_fail({'DATA_WIDTH': 32, 'STG_WIDTH': 8})`
