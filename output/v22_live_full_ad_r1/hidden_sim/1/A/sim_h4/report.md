# RTL 自动优化评测报告 — `sim_h4` (`iter_gcd_unit`)

- 最终交付状态：**`PASS`** (`PROVEN`, Trust Tier `1`)
- 证明范围 (`ProofScope`)：`2state_post_reset_unbounded`
- 交付候选：`r1_58b75dd5`（是否回退 Gold：`False`）
- 终止原因：`max_rounds_reached(5/5)`
- Token 账本：Prompt `21967` / Completion `8097` / Total `30064`（估算 `¥0.10871`），耗时 `49.19s`

## 性能对比（Nangate45, `BUF_X1` / `load 10`）

| 指标 | Baseline (Gold) | Delivered (`optimized.v`) | 变化 |
| :--- | :---: | :---: | :---: |
| Area (µm²) | 356.174 | 330.372 | -7.24% |
| Delay (ps) | 554.39 | 454.38 | -18.04% |
| LTP Depth | 11 | 12 | +9.09% |
| Proxy Score `J` | 0.8000 | 0.70966 | -11.29% |

## 迭代轨迹摘要

- Round 1: strategy=`cmp_sub_fusion`, status=`PROVEN(BEST)`, area=330.372, delay=454.38, J=0.7097 — Accepted into ElitePool
- Round 2: strategy=`carry_chain_prefix_tree`, status=`PROVEN(POOL)`, area=315.21, delay=495.56, J=0.7107 — Accepted into ElitePool
- Round 3: strategy=`state_reg_pruning`, status=`PATCH_APPLY_FAIL`, area=None, delay=None, J=None — patch#1 finish=stop: Block #3 SEARCH snippet is ambiguous (2 matches)
- Round 4: strategy=`carry_select_precompute`, status=`PROVEN(POOL)`, area=366.282, delay=549.82, J=0.8117 — Accepted into ElitePool
- Round 5: strategy=`resource_sharing_cse`, status=`PROVEN(DUP_PPA_RETRY)`, area=330.372, delay=454.38, J=0.7097 — Duplicate PPA fingerprint with r1_58b75dd5 -> free anti-dup rewrite
- Round 5: strategy=`resource_sharing_cse`, status=`DUPLICATE`, area=None, delay=None, J=None — Duplicate RTL hash 58b75dd5c3 (after anti-dup retry=True)

## FinalVerifier 终审与回滚记录

- `r1_58b75dd5` (J=0.7097): passed=`True`, status=`PROVEN`, scope=`2state_post_reset_unbounded`
