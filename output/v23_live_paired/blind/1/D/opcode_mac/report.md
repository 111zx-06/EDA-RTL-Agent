# RTL 自动优化评测报告 — `opcode_mac` (`opcode_mac`)

- 最终交付状态：**`PASS`** (`PROVEN`, Trust Tier `1`)
- 证明范围 (`ProofScope`)：`2state_post_reset_unbounded+bounded_4state_k4+sim_4state_seed_deadbeef+sim_4state_seed_13579bdf+sim_4state_seed_cafebabe`
- 交付候选：`r1_386917b2`（是否回退 Gold：`False`）
- 终止原因：`max_rounds_reached(6/6)`
- Token 账本：Prompt `46685` / Completion `17590` / Total `64275`（估算 `¥0.23409`），耗时 `70.84s`

## 性能对比（Nangate45, `BUF_X1` / `load 10`）

| 指标 | Baseline (Gold) | Delivered (`optimized.v`) | 变化 |
| :--- | :---: | :---: | :---: |
| Area (µm²) | 935.256 | 733.362 | -21.59% |
| Delay (ps) | 788.39 | 992.68 | +25.91% |
| LTP Depth | 20 | 22 | +10.00% |
| Proxy Score `J` | 0.8000 | 0.7698 | -3.78% |

## 迭代轨迹摘要

- Round 2: strategy=`mux_tree_restructure`, status=`PROVEN(POOL)`, area=767.41, delay=966.2, J=0.7779 — Accepted into ElitePool
- Round 3: strategy=`carry_chain_prefix_tree`, status=`PATCH_TRUNCATED`, area=None, delay=None, J=None — patch#2 finish=length: Truncated patch
- Round 4: strategy=`carry_select_precompute`, status=`PROVEN(POOL)`, area=733.894, delay=1028.78, J=0.7838 — Accepted into ElitePool
- Round 5: strategy=`resource_sharing_cse`, status=`PROVEN(POOL)`, area=769.804, delay=1033.55, J=0.8048 — Accepted into ElitePool
- Round 6: strategy=`pareto_repair_delay`, status=`FAIL(SEQ_NEQ)`, area=None, delay=None, J=None — Formal counterexample found in l1a_clk2ff_bmc

## FinalVerifier 终审与回滚记录

- `r1_386917b2` (J=0.7698): passed=`True`, status=`PROVEN`, scope=`2state_post_reset_unbounded+bounded_4state_k4+sim_4state_seed_deadbeef+sim_4state_seed_13579bdf+sim_4state_seed_cafebabe`
