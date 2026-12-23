# RTL 自动优化评测报告 — `case4` (`div_16bit`)

- 最终交付状态：**`PASS`** (`PROVEN`, Trust Tier `1`)
- 证明范围 (`ProofScope`)：`gold_baseline`
- 交付候选：`gold`（是否回退 Gold：`True`）
- 终止原因：`patience_exhausted(no_improve_streak=4)`
- Token 账本：Prompt `19194` / Completion `7672` / Total `26866`（估算 `¥0.09976`），耗时 `1.63s`

## 性能对比（Nangate45, `BUF_X1` / `load 10`）

| 指标 | Baseline (Gold) | Delivered (`optimized.v`) | 变化 |
| :--- | :---: | :---: | :---: |
| Area (µm²) | 840.56 | 840.56 | +0.00% |
| Delay (ps) | 2775.26 | 2775.26 | +0.00% |
| LTP Depth | 67 | 67 | +0.00% |
| Proxy Score `J` | 0.8000 | 0.8 | +0.00% |

## 迭代轨迹摘要

- Round 1: strategy=`cmp_sub_fusion`, status=`DUPLICATE`, area=None, delay=None, J=None — Duplicate RTL hash c34e0402dd (after anti-dup retry=True)
- Round 2: strategy=`carry_chain_prefix_tree`, status=`DUPLICATE`, area=None, delay=None, J=None — Duplicate RTL hash c34e0402dd (after anti-dup retry=True)
- Round 3: strategy=`carry_select_precompute`, status=`DUPLICATE`, area=None, delay=None, J=None — Duplicate RTL hash c34e0402dd (after anti-dup retry=True)
- Round 4: strategy=`resource_sharing_cse`, status=`DUPLICATE`, area=None, delay=None, J=None — Duplicate RTL hash c34e0402dd (after anti-dup retry=True)
