# RTL 自动优化评测报告 — `opcode_mac` (`opcode_mac`)

- 最终交付状态：**`PASS`** (`PROVEN`, Trust Tier `1`)
- 证明范围 (`ProofScope`)：`2state_post_reset_unbounded+bounded_4state_k4+sim_4state_seed_deadbeef+sim_4state_seed_13579bdf+sim_4state_seed_cafebabe`
- 交付候选：`r1_9b3e73cc`（是否回退 Gold：`False`）
- 终止原因：`patience_exhausted(no_improve_streak=3)`
- Token 账本：Prompt `30245` / Completion `27620` / Total `57865`（估算 `¥0.28145`），耗时 `71.22s`

## 性能对比（Nangate45, `BUF_X1` / `load 10`）

| 指标 | Baseline (Gold) | Delivered (`optimized.v`) | 变化 |
| :--- | :---: | :---: | :---: |
| Area (µm²) | 935.256 | 750.386 | -19.77% |
| Delay (ps) | 788.39 | 1024.64 | +29.97% |
| LTP Depth | 20 | 23 | +15.00% |
| Proxy Score `J` | 0.8000 | 0.79106 | -1.12% |

## 迭代轨迹摘要

- Round 1: strategy=`state_reg_pruning`, status=`PROVEN(BEST)`, area=750.386, delay=1024.64, J=0.7911 — Accepted into ElitePool
- Round 2: strategy=`mux_tree_restructure`, status=`PATCH_TRUNCATED`, area=None, delay=None, J=None — patch#1 finish=length: Truncated patch
- Round 3: strategy=`carry_chain_prefix_tree`, status=`FAIL(SEQ_NEQ)`, area=None, delay=None, J=None — Formal counterexample found in l1a_clk2ff_bmc
- Round 4: strategy=`local_sharing`, status=`PARSE_ERROR`, area=None, delay=None, J=None — finish=length | head='<<<<<<< SEARCH         carry_comb  = alu_wide[12]; =======         carry_comb  = alu_wide[12]; >>>>>>> REPLACE <<<<<<< S'

## FinalVerifier 终审与回滚记录

- `r1_9b3e73cc` (J=0.7911): passed=`True`, status=`PROVEN`, scope=`2state_post_reset_unbounded+bounded_4state_k4+sim_4state_seed_deadbeef+sim_4state_seed_13579bdf+sim_4state_seed_cafebabe`
