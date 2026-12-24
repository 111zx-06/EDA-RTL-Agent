# RTL 自动优化评测报告 — `opcode_mac` (`opcode_mac`)

- 最终交付状态：**`PASS`** (`PROVEN`, Trust Tier `1`)
- 证明范围 (`ProofScope`)：`2state_post_reset_unbounded+bounded_4state_k4+sim_4state_seed_deadbeef+sim_4state_seed_13579bdf+sim_4state_seed_cafebabe`
- 交付候选：`r1_93b0e57b`（是否回退 Gold：`False`）
- 终止原因：`patience_exhausted(no_improve_streak=3)`
- Token 账本：Prompt `30545` / Completion `14867` / Total `45412`（估算 `¥0.18003`），耗时 `49.58s`

## 性能对比（Nangate45, `BUF_X1` / `load 10`）

| 指标 | Baseline (Gold) | Delivered (`optimized.v`) | 变化 |
| :--- | :---: | :---: | :---: |
| Area (µm²) | 935.256 | 726.18 | -22.35% |
| Delay (ps) | 788.39 | 1054.59 | +33.77% |
| LTP Depth | 20 | 21 | +5.00% |
| Proxy Score `J` | 0.8000 | 0.78952 | -1.31% |

## 迭代轨迹摘要

- Round 1: strategy=`state_reg_pruning`, status=`PROVEN(BEST)`, area=726.18, delay=1054.59, J=0.7895 — Accepted into ElitePool
- Round 2: strategy=`mux_tree_restructure`, status=`PROVEN(POOL)`, area=799.596, delay=964.5, J=0.7945 — Accepted into ElitePool
- Round 3: strategy=`carry_chain_prefix_tree`, status=`FAIL(SEQ_NEQ)`, area=None, delay=None, J=None — Formal counterexample found in l1a_clk2ff_bmc
- Round 4: strategy=`local_sharing`, status=`PARSE_ERROR`, area=None, delay=None, J=None — finish=stop | head='<<<<<<< SEARCH         carry_comb  = alu_wide[12]; =======         carry_comb  = alu_wide[12]; >>>>>>> REPLACE <<<<<<< S'

## FinalVerifier 终审与回滚记录

- `r1_93b0e57b` (J=0.7895): passed=`True`, status=`PROVEN`, scope=`2state_post_reset_unbounded+bounded_4state_k4+sim_4state_seed_deadbeef+sim_4state_seed_13579bdf+sim_4state_seed_cafebabe`
