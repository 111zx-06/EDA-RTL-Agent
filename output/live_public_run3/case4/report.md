# RTL 自动优化评测报告 — `case4` (`div_16bit`)

- 最终交付状态：**`PASS`** (`PROVEN`, Trust Tier `1`)
- 证明范围 (`ProofScope`)：`gold_baseline`
- 交付候选：`gold`（是否回退 Gold：`True`）
- 终止原因：`patience_exhausted(no_improve_streak=4)`
- Token 账本：Prompt `48676` / Completion `16408` / Total `65084`（估算 `¥0.22862`），耗时 `226.27s`

## 性能对比（Nangate45, `BUF_X1` / `load 10`）

| 指标 | Baseline (Gold) | Delivered (`optimized.v`) | 变化 |
| :--- | :---: | :---: | :---: |
| Area (µm²) | 840.56 | 840.56 | +0.00% |
| Delay (ps) | 2775.26 | 2775.26 | +0.00% |
| LTP Depth | 67 | 67 | +0.00% |
| Proxy Score `J` | 0.8000 | 0.8 | +0.00% |

## 迭代轨迹摘要

- Round 1: strategy=`cmp_sub_fusion`, status=`FAIL(SYNTAX_ERROR)`, area=None, delay=None, J=None — iverilog syntax error: /mnt/c/workspace/EDA/output/live_public_run3/case4/candidates/r1_abfdcd93_p2.
- Round 2: strategy=`carry_chain_prefix_tree`, status=`FAIL(COMB_NEQ)`, area=None, delay=None, J=None — Formal counterexample found in l1_comb_fraig
- Round 3: strategy=`carry_select_precompute`, status=`FAIL(SYNTAX_ERROR)`, area=None, delay=None, J=None — iverilog syntax error: /mnt/c/workspace/EDA/output/live_public_run3/case4/candidates/r3_bd73df42_p2.
- Round 4: strategy=`resource_sharing_cse`, status=`PROVEN(POOL)`, area=674.576, delay=4014.16, J=0.8352 — Accepted into ElitePool
