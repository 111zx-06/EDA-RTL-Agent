# RTL 自动优化评测报告 — `case7` (`verified_adder_64bit`)

- 最终交付状态：**`PASS`** (`PROVEN`, Trust Tier `1`)
- 证明范围 (`ProofScope`)：`unified_eval(sby:PASS; unified:PASS, official:PASS) + alt[PROVEN,PROVEN]`
- 交付候选：`r3_e3a3b84a`（是否回退 Gold：`False`）
- 终止原因：`max_rounds_reached(6/6)`
- Token 账本：Prompt `61232` / Completion `26693` / Total `87925`（估算 `¥0.33601`），耗时 `206.29s`

## 性能对比（Nangate45, `BUF_X1` / `load 10`）

| 指标 | Baseline (Gold) | Delivered (`optimized.v`) | 变化 |
| :--- | :---: | :---: | :---: |
| Area (µm²) | 2498.804 | 2479.386 | -0.78% |
| Delay (ps) | 581.7 | 560.58 | -3.63% |
| LTP Depth | 18 | 18 | +0.00% |
| Proxy Score `J` | 0.8000 | 0.78522 | -1.85% |

## 迭代轨迹摘要

- Round 2: strategy=`carry_select_precompute`, status=`PATCH_TRUNCATED`, area=None, delay=None, J=None — patch#1 finish=length: Truncated patch
- Round 3: strategy=`carry_chain_prefix_tree`, status=`PROVEN(BEST)`, area=2479.386, delay=560.58, J=0.7852 — Accepted into ElitePool
- Round 4: strategy=`mux_tree_restructure`, status=`PROVEN(POOL)`, area=2555.196, delay=546.5, J=0.7931 — Accepted into ElitePool
- Round 5: strategy=`fsm_encoding_opt`, status=`PROVEN(POOL)`, area=2510.508, delay=549.45, J=0.7857 — Accepted into ElitePool
- Round 6: strategy=`resource_sharing_cse`, status=`PROVEN(DUP_PPA_RETRY)`, area=2498.804, delay=581.7, J=0.8 — Duplicate PPA fingerprint with gold -> free anti-dup rewrite
- Round 6: strategy=`resource_sharing_cse`, status=`PROVEN(POOL)`, area=2569.028, delay=673.0, J=0.8611 — Accepted into ElitePool

## 非默认参数覆盖

- `{'DATA_WIDTH': 32, 'STG_WIDTH': 8}` · invalid · /mnt/c/workspace/EDA/benchmarks/public/case7/rtl.v:65: error: part select adda[15:16] is out of order.
- `{'DATA_WIDTH': 80, 'STG_WIDTH': 20}` · valid · Formal equivalence proven (+ bounded check)
- `{'DATA_WIDTH': 56, 'STG_WIDTH': 16}` · invalid · /mnt/c/workspace/EDA/benchmarks/public/case7/rtl.v:69: Warning: Range [63:48] select out of bounds on signal `\adda': Setting 8 MSB bits to undef.
- `{'DATA_WIDTH': 72, 'STG_WIDTH': 16}` · valid · Formal equivalence proven (+ bounded check)
- `{'DATA_WIDTH': 64, 'STG_WIDTH': 14}` · unverified · self-check limit
- `{'DATA_WIDTH': 64, 'STG_WIDTH': 18}` · invalid · /mnt/c/workspace/EDA/benchmarks/public/case7/rtl.v:69: Warning: Range [71:48] select out of bounds on signal `\adda': Setting 8 MSB bits to undef.

## FinalVerifier 终审与回滚记录

- `r3_e3a3b84a` (J=0.7852): passed=`True`, status=`PROVEN`, scope=`unified_eval(sby:PASS; unified:PASS, official:PASS) + alt[PROVEN,PROVEN]`
  - `{'DATA_WIDTH': 80, 'STG_WIDTH': 20}` · PROVEN · 2state_post_reset_unbounded+bounded_4state_k4
  - `{'DATA_WIDTH': 72, 'STG_WIDTH': 16}` · PROVEN · 2state_post_reset_unbounded+bounded_4state_k4
