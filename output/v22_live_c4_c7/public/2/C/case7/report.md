# RTL 自动优化评测报告 — `case7` (`verified_adder_64bit`)

- 最终交付状态：**`PASS`** (`PROVEN`, Trust Tier `1`)
- 证明范围 (`ProofScope`)：`unified_eval(sby:PASS; unified:PASS, official:PASS) + alt[PROVEN,PROVEN]`
- 交付候选：`r3_591ee704`（是否回退 Gold：`False`）
- 终止原因：`max_rounds_reached(6/6)`
- Token 账本：Prompt `43084` / Completion `20628` / Total `63712`（估算 `¥0.25119`），耗时 `183.73s`

## 性能对比（Nangate45, `BUF_X1` / `load 10`）

| 指标 | Baseline (Gold) | Delivered (`optimized.v`) | 变化 |
| :--- | :---: | :---: | :---: |
| Area (µm²) | 2498.804 | 2551.206 | +2.10% |
| Delay (ps) | 581.7 | 541.79 | -6.86% |
| LTP Depth | 18 | 13 | -27.78% |
| Proxy Score `J` | 0.8000 | 0.7899 | -1.26% |

## 迭代轨迹摘要

- Round 3: strategy=`state_reg_pruning`, status=`PROVEN(BEST)`, area=2551.206, delay=541.79, J=0.7899 — Accepted into ElitePool
- Round 4: strategy=`fsm_encoding_opt`, status=`PROVEN(DUP_PPA_RETRY)`, area=2498.804, delay=581.7, J=0.8 — Duplicate PPA fingerprint with gold -> free anti-dup rewrite
- Round 4: strategy=`fsm_encoding_opt`, status=`FAIL(SEQ_NEQ)`, area=None, delay=None, J=None — Formal counterexample found in l1a_clk2ff_bmc
- Round 5: strategy=`carry_chain_prefix_tree`, status=`PROVEN(DUP_PPA_RETRY)`, area=2551.206, delay=541.79, J=0.7899 — Duplicate PPA fingerprint with r3_591ee704 -> free anti-dup rewrite
- Round 5: strategy=`carry_chain_prefix_tree`, status=`FAIL(SYNTAX_ERROR)`, area=None, delay=None, J=None — iverilog syntax error: /mnt/c/workspace/EDA/output/v22_live_c4_c7/public/2/C/case7/candidates/r5_7ed
- Round 6: strategy=`resource_sharing_cse`, status=`PROVEN(POOL)`, area=2557.59, delay=541.67, J=0.7911 — Accepted into ElitePool

## 非默认参数覆盖

- `{'DATA_WIDTH': 32, 'STG_WIDTH': 8}` · invalid · /mnt/c/workspace/EDA/benchmarks/public/case7/rtl.v:65: error: part select adda[15:16] is out of order.
- `{'DATA_WIDTH': 80, 'STG_WIDTH': 20}` · valid · Formal equivalence proven (+ bounded check)
- `{'DATA_WIDTH': 56, 'STG_WIDTH': 16}` · invalid · /mnt/c/workspace/EDA/benchmarks/public/case7/rtl.v:69: Warning: Range [63:48] select out of bounds on signal `\adda': Setting 8 MSB bits to undef.
- `{'DATA_WIDTH': 72, 'STG_WIDTH': 16}` · valid · Formal equivalence proven (+ bounded check)
- `{'DATA_WIDTH': 64, 'STG_WIDTH': 14}` · unverified · self-check limit
- `{'DATA_WIDTH': 64, 'STG_WIDTH': 18}` · invalid · /mnt/c/workspace/EDA/benchmarks/public/case7/rtl.v:69: Warning: Range [71:48] select out of bounds on signal `\adda': Setting 8 MSB bits to undef.

## FinalVerifier 终审与回滚记录

- `r3_591ee704` (J=0.7899): passed=`True`, status=`PROVEN`, scope=`unified_eval(sby:PASS; unified:PASS, official:PASS) + alt[PROVEN,PROVEN]`
  - `{'DATA_WIDTH': 80, 'STG_WIDTH': 20}` · PROVEN · 2state_post_reset_unbounded+bounded_4state_k4
  - `{'DATA_WIDTH': 72, 'STG_WIDTH': 16}` · PROVEN · 2state_post_reset_unbounded+bounded_4state_k4
