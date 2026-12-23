# RTL 自动优化评测报告 — `case7` (`verified_adder_64bit`)

- 最终交付状态：**`PASS`** (`PROVEN`, Trust Tier `1`)
- 证明范围 (`ProofScope`)：`gold_baseline`
- 交付候选：`gold`（是否回退 Gold：`True`）
- 终止原因：`patience_exhausted(no_improve_streak=4)`
- Token 账本：Prompt `62968` / Completion `34439` / Total `97407`（估算 `¥0.40145`），耗时 `475.68s`

## 性能对比（Nangate45, `BUF_X1` / `load 10`）

| 指标 | Baseline (Gold) | Delivered (`optimized.v`) | 变化 |
| :--- | :---: | :---: | :---: |
| Area (µm²) | 2498.804 | 2498.804 | +0.00% |
| Delay (ps) | 581.7 | 581.7 | +0.00% |
| LTP Depth | 18 | 18 | +0.00% |
| Proxy Score `J` | 0.8000 | 0.8 | +0.00% |

## 迭代轨迹摘要

- Round 1: strategy=`state_reg_pruning`, status=`PROVEN(DUP_PPA_RETRY)`, area=2498.804, delay=581.7, J=0.8 — Duplicate PPA fingerprint with gold -> free anti-dup rewrite
- Round 1: strategy=`state_reg_pruning`, status=`FAIL(SYNTAX_ERROR)`, area=None, delay=None, J=None — iverilog syntax error: /mnt/c/workspace/EDA/output/live_public_run3/case7/candidates/r1_b2dd023b_p2.
- Round 2: strategy=`carry_select_precompute`, status=`FAIL(SEQ_NEQ)`, area=None, delay=None, J=None — SBY counterexample found (abc pdr)
- Round 3: strategy=`carry_chain_prefix_tree`, status=`PROVEN(POOL)`, area=2492.686, delay=590.5, J=0.8033 — Accepted into ElitePool
- Round 4: strategy=`resource_sharing_cse`, status=`FAIL(SEQ_NEQ)`, area=None, delay=None, J=None — SBY counterexample found (abc pdr)
