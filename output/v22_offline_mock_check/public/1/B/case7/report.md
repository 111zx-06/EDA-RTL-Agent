# RTL 自动优化评测报告 — `case7` (`verified_adder_64bit`)

- 最终交付状态：**`PASS`** (`PROVEN`, Trust Tier `1`)
- 证明范围 (`ProofScope`)：`gold_baseline`
- 交付候选：`gold`（是否回退 Gold：`True`）
- 终止原因：`patience_exhausted(no_improve_streak=4)`
- Token 账本：Prompt `19932` / Completion `7648` / Total `27580`（估算 `¥0.10105`），耗时 `10.80s`

## 性能对比（Nangate45, `BUF_X1` / `load 10`）

| 指标 | Baseline (Gold) | Delivered (`optimized.v`) | 变化 |
| :--- | :---: | :---: | :---: |
| Area (µm²) | 2498.804 | 2498.804 | +0.00% |
| Delay (ps) | 581.7 | 581.7 | +0.00% |
| LTP Depth | 18 | 18 | +0.00% |
| Proxy Score `J` | 0.8000 | 0.8 | +0.00% |

## 迭代轨迹摘要

- Round 1: strategy=`state_reg_pruning`, status=`DUPLICATE`, area=None, delay=None, J=None — Duplicate RTL hash 9bd75e1ece (after anti-dup retry=True)
- Round 2: strategy=`carry_select_precompute`, status=`DUPLICATE`, area=None, delay=None, J=None — Duplicate RTL hash 9bd75e1ece (after anti-dup retry=True)
- Round 3: strategy=`carry_chain_prefix_tree`, status=`DUPLICATE`, area=None, delay=None, J=None — Duplicate RTL hash 9bd75e1ece (after anti-dup retry=True)
- Round 4: strategy=`resource_sharing_cse`, status=`DUPLICATE`, area=None, delay=None, J=None — Duplicate RTL hash 9bd75e1ece (after anti-dup retry=True)

## 非默认参数覆盖

- `{'DATA_WIDTH': 32, 'STG_WIDTH': 8}` · invalid · /mnt/c/workspace/EDA/benchmarks/public/case7/rtl.v:65: error: part select adda[15:16] is out of order.
- `{'DATA_WIDTH': 80, 'STG_WIDTH': 20}` · valid · Formal equivalence proven (+ bounded check)
- `{'DATA_WIDTH': 56, 'STG_WIDTH': 16}` · invalid · /mnt/c/workspace/EDA/benchmarks/public/case7/rtl.v:69: Warning: Range [63:48] select out of bounds on signal `\adda': Setting 8 MSB bits to undef.
- `{'DATA_WIDTH': 72, 'STG_WIDTH': 16}` · valid · Formal equivalence proven (+ bounded check)
- `{'DATA_WIDTH': 64, 'STG_WIDTH': 14}` · unverified · self-check limit
- `{'DATA_WIDTH': 64, 'STG_WIDTH': 18}` · invalid · /mnt/c/workspace/EDA/benchmarks/public/case7/rtl.v:69: Warning: Range [71:48] select out of bounds on signal `\adda': Setting 8 MSB bits to undef.
