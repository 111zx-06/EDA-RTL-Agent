# RTL 自动优化评测报告 — `opcode_mac` (`opcode_mac`)

- 最终交付状态：**`PASS`** (`PROVEN`, Trust Tier `1`)
- 证明范围 (`ProofScope`)：`2state_post_reset_unbounded+bounded_4state_k4+sim_4state_seed_deadbeef+sim_4state_seed_13579bdf+sim_4state_seed_cafebabe`
- 交付候选：`r3_cbea53ee`（是否回退 Gold：`False`）
- 终止原因：`max_rounds_reached(6/6)`
- Token 账本：Prompt `46499` / Completion `15169` / Total `61668`（估算 `¥0.21435`），耗时 `61.49s`

## 性能对比（Nangate45, `BUF_X1` / `load 10`）

| 指标 | Baseline (Gold) | Delivered (`optimized.v`) | 变化 |
| :--- | :---: | :---: | :---: |
| Area (µm²) | 935.256 | 763.42 | -18.37% |
| Delay (ps) | 788.39 | 937.12 | +18.87% |
| LTP Depth | 20 | 22 | +10.00% |
| Proxy Score `J` | 0.8000 | 0.76473 | -4.41% |

## 迭代轨迹摘要

- Round 1: strategy=`state_reg_pruning`, status=`PROVEN(BEST)`, area=754.11, delay=1019.79, J=0.7912 — Accepted into ElitePool
- Round 2: strategy=`mux_tree_restructure`, status=`PROVEN(POOL)`, area=804.384, delay=980.47, J=0.8031 — Accepted into ElitePool
- Round 3: strategy=`pareto_repair_delay`, status=`PROVEN(BEST)`, area=763.42, delay=937.12, J=0.7647 — Accepted into ElitePool
- Round 4: strategy=`carry_chain_prefix_tree`, status=`FAIL(SEQ_NEQ)`, area=None, delay=None, J=None — Formal counterexample found in l1a_clk2ff_bmc
- Round 5: strategy=`local_sharing`, status=`PARSE_ERROR`, area=None, delay=None, J=None — finish=stop | head='<<<<<<< SEARCH     wire [7:0] prod_lo = (pp0 + pp1) + (pp2 + pp3); =======     wire [7:0] prod_lo = (pp0 + pp1) + (pp2 +'
- Round 6: strategy=`carry_select_precompute`, status=`PROVEN(POOL)`, area=762.888, delay=984.44, J=0.7824 — Accepted into ElitePool

## FinalVerifier 终审与回滚记录

- `r3_cbea53ee` (J=0.7647): passed=`True`, status=`PROVEN`, scope=`2state_post_reset_unbounded+bounded_4state_k4+sim_4state_seed_deadbeef+sim_4state_seed_13579bdf+sim_4state_seed_cafebabe`
