# RTL 自动优化评测报告 — `case7` (`verified_adder_64bit`)

- 最终交付状态：**`PASS`** (`BOUNDED_PASS`, Trust Tier `2`)
- 证明范围 (`ProofScope`)：`unified_eval(sby:PASS; unified:PASS, official:PASS) + alt[BOUNDED_PASS,BOUNDED_PASS]`
- 交付候选：`r3_15cd7547`（是否回退 Gold：`False`）
- 终止原因：`max_rounds_reached(6/6)`
- Token 账本：Prompt `48210` / Completion `16409` / Total `64619`（估算 `¥0.22769`），耗时 `262.94s`

## 性能对比（Nangate45, `BUF_X1` / `load 10`）

| 指标 | Baseline (Gold) | Delivered (`optimized.v`) | 变化 |
| :--- | :---: | :---: | :---: |
| Area (µm²) | 2498.804 | 1960.952 | -21.52% |
| Delay (ps) | 581.7 | 543.45 | -6.58% |
| LTP Depth | 18 | 16 | -11.11% |
| Proxy Score `J` | 0.8000 | 0.67265 | -15.92% |

## 迭代轨迹摘要

- Round 1: strategy=`presum_reset`, status=`BOUNDED_PASS(BEST_T2)`, area=2116.828, delay=546.67, J=0.7055 — Accepted into ElitePool
- Round 2: strategy=`carry_select_precompute`, status=`PATCH_TRUNCATED`, area=None, delay=None, J=None — patch#1 finish=length: Truncated patch
- Round 3: strategy=`state_reg_pruning`, status=`BOUNDED_PASS(BEST_T2)`, area=1960.952, delay=543.45, J=0.6726 — Accepted into ElitePool
- Round 4: strategy=`carry_chain_prefix_tree`, status=`BOUNDED_PASS(DROP)`, area=1960.952, delay=543.45, J=0.6726 — Duplicate normalized RTL hash
- Round 5: strategy=`resource_sharing_cse`, status=`FAIL(SEQ_NEQ)`, area=None, delay=None, J=None — SBY counterexample found (abc pdr)
- Round 6: strategy=`cond_arith_refactor`, status=`PROVEN(POOL)`, area=2575.678, delay=676.15, J=0.8641 — Accepted into ElitePool

## 非默认参数覆盖

- `{'DATA_WIDTH': 32, 'STG_WIDTH': 8}` · invalid · /mnt/c/workspace/EDA/benchmarks/public/case7/rtl.v:65: error: part select adda[15:16] is out of order.
- `{'DATA_WIDTH': 80, 'STG_WIDTH': 20}` · valid · Formal equivalence proven (+ bounded check)
- `{'DATA_WIDTH': 56, 'STG_WIDTH': 16}` · invalid · /mnt/c/workspace/EDA/benchmarks/public/case7/rtl.v:69: Warning: Range [63:48] select out of bounds on signal `\adda': Setting 8 MSB bits to undef.
- `{'DATA_WIDTH': 72, 'STG_WIDTH': 16}` · valid · Formal equivalence proven (+ bounded check)
- `{'DATA_WIDTH': 64, 'STG_WIDTH': 14}` · unverified · self-check limit
- `{'DATA_WIDTH': 64, 'STG_WIDTH': 18}` · invalid · /mnt/c/workspace/EDA/benchmarks/public/case7/rtl.v:69: Warning: Range [71:48] select out of bounds on signal `\adda': Setting 8 MSB bits to undef.

## FinalVerifier 终审与回滚记录

- `r3_15cd7547` (J=0.6726): passed=`True`, status=`BOUNDED_PASS`, scope=`unified_eval(sby:PASS; unified:PASS, official:PASS) + alt[BOUNDED_PASS,BOUNDED_PASS]`
  - `{'DATA_WIDTH': 80, 'STG_WIDTH': 20}` · BOUNDED_PASS · bounded_4state_k4+bounded_2state_k12
  - `{'DATA_WIDTH': 72, 'STG_WIDTH': 16}` · BOUNDED_PASS · bounded_4state_k4+bounded_2state_k12
