# RTL 自动优化评测报告 — `case7` (`verified_adder_64bit`)

- 最终交付状态：**`PASS`** (`PROVEN`, Trust Tier `1`)
- 证明范围 (`ProofScope`)：`unified_eval(sby:PASS; unified:PASS, official:PASS) + alt[PROVEN,PROVEN]`
- 交付候选：`r4_97232d45`（是否回退 Gold：`False`）
- 终止原因：`max_rounds_reached(6/6)`
- Token 账本：Prompt `44956` / Completion `22040` / Total `66996`（估算 `¥0.26623`），耗时 `176.71s`

## 性能对比（Nangate45, `BUF_X1` / `load 10`）

| 指标 | Baseline (Gold) | Delivered (`optimized.v`) | 变化 |
| :--- | :---: | :---: | :---: |
| Area (µm²) | 2498.804 | 2355.43 | -5.74% |
| Delay (ps) | 581.7 | 586.9 | +0.89% |
| LTP Depth | 18 | 18 | +0.00% |
| Proxy Score `J` | 0.8000 | 0.77399 | -3.25% |

## 迭代轨迹摘要

- Round 2: strategy=`carry_select_precompute`, status=`PROVEN(POOL)`, area=2517.424, delay=584.74, J=0.8053 — Accepted into ElitePool
- Round 3: strategy=`carry_chain_prefix_tree`, status=`PROVEN(BEST)`, area=2496.942, delay=574.8, J=0.7961 — Accepted into ElitePool
- Round 4: strategy=`control_data_decouple`, status=`PROVEN(BEST)`, area=2355.43, delay=586.9, J=0.774 — Accepted into ElitePool
- Round 5: strategy=`mux_tree_restructure`, status=`PROVEN(BEST)`, area=2343.726, delay=574.8, J=0.7654 — Accepted into ElitePool
- Round 6: strategy=`fsm_encoding_opt`, status=`FAIL(SEQ_NEQ)`, area=None, delay=None, J=None — SBY counterexample found (abc pdr)

## 非默认参数覆盖

- `{'DATA_WIDTH': 32, 'STG_WIDTH': 8}` · invalid · /mnt/c/workspace/EDA/benchmarks/public/case7/rtl.v:65: error: part select adda[15:16] is out of order.
- `{'DATA_WIDTH': 80, 'STG_WIDTH': 20}` · valid · Formal equivalence proven (+ bounded check)
- `{'DATA_WIDTH': 56, 'STG_WIDTH': 16}` · invalid · /mnt/c/workspace/EDA/benchmarks/public/case7/rtl.v:69: Warning: Range [63:48] select out of bounds on signal `\adda': Setting 8 MSB bits to undef.
- `{'DATA_WIDTH': 72, 'STG_WIDTH': 16}` · valid · Formal equivalence proven (+ bounded check)
- `{'DATA_WIDTH': 64, 'STG_WIDTH': 14}` · unverified · self-check limit
- `{'DATA_WIDTH': 64, 'STG_WIDTH': 18}` · invalid · /mnt/c/workspace/EDA/benchmarks/public/case7/rtl.v:69: Warning: Range [71:48] select out of bounds on signal `\adda': Setting 8 MSB bits to undef.

## FinalVerifier 终审与回滚记录

- `r5_48678ae0` (J=0.7654): passed=`False`, status=`FAIL`, scope=`non_default_param_fail({'DATA_WIDTH': 80, 'STG_WIDTH': 20})`
  - `{'DATA_WIDTH': 80, 'STG_WIDTH': 20}` · FAIL · 2state_post_reset_unbounded
- `r4_97232d45` (J=0.774): passed=`True`, status=`PROVEN`, scope=`unified_eval(sby:PASS; unified:PASS, official:PASS) + alt[PROVEN,PROVEN]`
  - `{'DATA_WIDTH': 80, 'STG_WIDTH': 20}` · PROVEN · 2state_post_reset_unbounded+bounded_4state_k4
  - `{'DATA_WIDTH': 72, 'STG_WIDTH': 16}` · PROVEN · 2state_post_reset_unbounded+bounded_4state_k4
