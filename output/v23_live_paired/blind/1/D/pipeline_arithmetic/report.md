# RTL 自动优化评测报告 — `pipeline_arithmetic` (`pipeline_arithmetic`)

- 最终交付状态：**`PASS`** (`PROVEN`, Trust Tier `1`)
- 证明范围 (`ProofScope`)：`gold_baseline`
- 交付候选：`gold`（是否回退 Gold：`True`）
- 终止原因：`patience_exhausted(no_improve_streak=4)`
- Token 账本：Prompt `36376` / Completion `11348` / Total `47724`（估算 `¥0.16354`），耗时 `50.72s`

## 性能对比（Nangate45, `BUF_X1` / `load 10`）

| 指标 | Baseline (Gold) | Delivered (`optimized.v`) | 变化 |
| :--- | :---: | :---: | :---: |
| Area (µm²) | 677.502 | 677.502 | +0.00% |
| Delay (ps) | 626.69 | 626.69 | +0.00% |
| LTP Depth | 15 | 15 | +0.00% |
| Proxy Score `J` | 0.8000 | 0.8 | +0.00% |

## 迭代轨迹摘要

- Round 1: strategy=`carry_chain_prefix_tree`, status=`FAIL(SEQ_NEQ)`, area=None, delay=None, J=None — SBY counterexample found (abc pdr)
- Round 2: strategy=`resource_sharing_cse`, status=`PROVEN(POOL)`, area=648.774, delay=712.62, J=0.8199 — Accepted into ElitePool
- Round 3: strategy=`carry_select_precompute`, status=`FAIL(SEQ_NEQ)`, area=None, delay=None, J=None — SBY counterexample found (abc pdr)
- Round 4: strategy=`cond_arith_refactor`, status=`PROVEN(POOL)`, area=654.626, delay=717.38, J=0.8265 — Accepted into ElitePool

## 非默认参数覆盖

- `{'W': 6}` · valid · Formal equivalence proven (+ bounded check)
- `{'W': 15}` · valid · Formal equivalence proven (+ bounded check)
- `{'W': 11}` · unverified · self-check limit
- `{'W': 13}` · unverified · self-check limit
