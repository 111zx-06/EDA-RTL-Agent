# RTL 自动优化评测报告 — `sim_h4` (`iter_gcd_unit`)

- 最终交付状态：**`PASS`** (`PROVEN`, Trust Tier `1`)
- 证明范围 (`ProofScope`)：`2state_post_reset_unbounded`
- 交付候选：`r2_55f70100`（是否回退 Gold：`False`）
- 终止原因：`max_rounds_reached(5/5)`
- Token 账本：Prompt `16129` / Completion `11131` / Total `27260`（估算 `¥0.12131`），耗时 `43.26s`

## 性能对比（Nangate45, `BUF_X1` / `load 10`）

| 指标 | Baseline (Gold) | Delivered (`optimized.v`) | 变化 |
| :--- | :---: | :---: | :---: |
| Area (µm²) | 356.174 | 313.88 | -11.87% |
| Delay (ps) | 554.39 | 445.59 | -19.63% |
| LTP Depth | 11 | 12 | +9.09% |
| Proxy Score `J` | 0.8000 | 0.68175 | -14.78% |

## 迭代轨迹摘要

- Round 1: strategy=`cmp_sub_fusion`, status=`PROVEN(BEST)`, area=328.51, delay=462.77, J=0.7116 — Accepted into ElitePool
- Round 2: strategy=`carry_chain_prefix_tree`, status=`PROVEN(BEST)`, area=313.88, delay=445.59, J=0.6817 — Accepted into ElitePool
- Round 3: strategy=`state_reg_pruning`, status=`PROVEN(POOL)`, area=380.38, delay=365.76, J=0.7319 — Accepted into ElitePool
- Round 4: strategy=`mux_tree_restructure`, status=`PROVEN(POOL)`, area=347.662, delay=465.75, J=0.7401 — Accepted into ElitePool
- Round 5: strategy=`carry_select_precompute`, status=`PROVEN(POOL)`, area=385.7, delay=402.31, J=0.7591 — Accepted into ElitePool

## FinalVerifier 终审与回滚记录

- `r2_55f70100` (J=0.6817): passed=`True`, status=`PROVEN`, scope=`2state_post_reset_unbounded`
