# RTL 自动优化评测报告 — `case7` (`verified_adder_64bit`)

- 最终交付状态：**`FALLBACK_GOLD`** (`PROVEN`, Trust Tier `1`)
- 证明范围 (`ProofScope`)：`gold_baseline`
- 交付候选：`gold`（是否回退 Gold：`True`）
- 终止原因：`max_rounds_reached(6/6)`
- Token 账本：Prompt `37832` / Completion `19546` / Total `57378`（估算 `¥0.23203`），耗时 `156.91s`

## 性能对比（Nangate45, `BUF_X1` / `load 10`）

| 指标 | Baseline (Gold) | Delivered (`optimized.v`) | 变化 |
| :--- | :---: | :---: | :---: |
| Area (µm²) | 2498.804 | 2498.804 | +0.00% |
| Delay (ps) | 581.7 | 581.7 | +0.00% |
| LTP Depth | 18 | 18 | +0.00% |
| Proxy Score `J` | 0.8000 | 0.8 | +0.00% |

## 迭代轨迹摘要

- Round 2: strategy=`carry_select_precompute`, status=`PROVEN(POOL)`, area=2564.772, delay=634.14, J=0.8402 — Accepted into ElitePool
- Round 3: strategy=`carry_chain_prefix_tree`, status=`PROVEN(BEST)`, area=2530.99, delay=521.82, J=0.7756 — Accepted into ElitePool
- Round 4: strategy=`fsm_encoding_opt`, status=`PROVEN(POOL)`, area=2467.416, delay=655.89, J=0.832 — Accepted into ElitePool
- Round 5: strategy=`mux_tree_restructure`, status=`PROVEN(DUP_PPA_RETRY)`, area=2530.99, delay=521.82, J=0.7756 — Duplicate PPA fingerprint with r3_c75f7f28 -> free anti-dup rewrite
- Round 5: strategy=`mux_tree_restructure`, status=`FAIL(SEQ_NEQ)`, area=None, delay=None, J=None — SBY counterexample found (abc pdr)
- Round 6: strategy=`resource_sharing_cse`, status=`PROVEN(POOL)`, area=2566.9, delay=686.02, J=0.8674 — Accepted into ElitePool

## 非默认参数覆盖

- `{'DATA_WIDTH': 32, 'STG_WIDTH': 8}` · invalid · /mnt/c/workspace/EDA/benchmarks/public/case7/rtl.v:65: error: part select adda[15:16] is out of order.
- `{'DATA_WIDTH': 80, 'STG_WIDTH': 20}` · valid · Formal equivalence proven (+ bounded check)
- `{'DATA_WIDTH': 56, 'STG_WIDTH': 16}` · invalid · /mnt/c/workspace/EDA/benchmarks/public/case7/rtl.v:69: Warning: Range [63:48] select out of bounds on signal `\adda': Setting 8 MSB bits to undef.
- `{'DATA_WIDTH': 72, 'STG_WIDTH': 16}` · valid · Formal equivalence proven (+ bounded check)
- `{'DATA_WIDTH': 64, 'STG_WIDTH': 14}` · unverified · self-check limit
- `{'DATA_WIDTH': 64, 'STG_WIDTH': 18}` · invalid · /mnt/c/workspace/EDA/benchmarks/public/case7/rtl.v:69: Warning: Range [71:48] select out of bounds on signal `\adda': Setting 8 MSB bits to undef.

## FinalVerifier 终审与回滚记录

- `r3_c75f7f28` (J=0.7756): passed=`False`, status=`FAIL`, scope=`non_default_param_fail({'DATA_WIDTH': 80, 'STG_WIDTH': 20})`
  - `{'DATA_WIDTH': 80, 'STG_WIDTH': 20}` · FAIL · 2state_post_reset_unbounded
