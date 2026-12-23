# RTL 自动优化评测报告 — `case7` (`verified_adder_64bit`)

- 最终交付状态：**`PASS`** (`PROVEN`, Trust Tier `1`)
- 证明范围 (`ProofScope`)：`unified_eval(sby:PASS; unified:PASS, official:PASS)`
- 交付候选：`r4_5c72d94c`（是否回退 Gold：`False`）
- 终止原因：`pre_call_gate: input token budget exceeded (67717+3991 > 70000)`
- Token 账本：Prompt `67717` / Completion `24695` / Total `92412`（估算 `¥0.33299`），耗时 `189.66s`

## 性能对比（Nangate45, `BUF_X1` / `load 10`）

| 指标 | Baseline (Gold) | Delivered (`optimized.v`) | 变化 |
| :--- | :---: | :---: | :---: |
| Area (µm²) | 2498.804 | 2134.118 | -14.59% |
| Delay (ps) | 581.7 | 560.43 | -3.66% |
| LTP Depth | 18 | 17 | -5.56% |
| Proxy Score `J` | 0.8000 | 0.71606 | -10.49% |

## 迭代轨迹摘要

- Round 2: strategy=`carry_select_precompute`, status=`PATCH_TRUNCATED`, area=None, delay=None, J=None — patch#2 finish=length: No SEARCH/REPLACE blocks found
- Round 3: strategy=`carry_chain_prefix_tree`, status=`FAIL(SYNTAX_ERROR)`, area=None, delay=None, J=None — iverilog syntax error: /mnt/c/workspace/EDA/output/v22_live_c4_c7/public/3/A/case7/candidates/r3_87c
- Round 4: strategy=`resource_sharing_cse`, status=`PROVEN(DUP_PPA_RETRY)`, area=2498.804, delay=581.7, J=0.8 — Duplicate PPA fingerprint with gold -> free anti-dup rewrite
- Round 4: strategy=`resource_sharing_cse`, status=`BOUNDED_PASS(BEST_T2)`, area=2134.118, delay=560.43, J=0.7161 — Accepted into ElitePool
- Round 5: strategy=`cond_arith_refactor`, status=`PROVEN(POOL)`, area=2477.258, delay=602.87, J=0.8066 — Accepted into ElitePool
- Round 6: strategy=`safe_equiv_cleanup`, status=`PROVEN(DUP_PPA_RETRY)`, area=2498.804, delay=581.7, J=0.8 — Duplicate PPA fingerprint with gold -> free anti-dup rewrite

## FinalVerifier 终审与回滚记录

- `r4_5c72d94c` (J=0.7161): passed=`True`, status=`PROVEN`, scope=`unified_eval(sby:PASS; unified:PASS, official:PASS)`
