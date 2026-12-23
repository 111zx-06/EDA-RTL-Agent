# RTL 自动优化评测报告 — `sim_h3` (`gated_ring_buf`)

- 最终交付状态：**`PASS`** (`PROVEN`, Trust Tier `1`)
- 证明范围 (`ProofScope`)：`gold_baseline`
- 交付候选：`gold`（是否回退 Gold：`True`）
- 终止原因：`patience_exhausted(no_improve_streak=4)`
- Token 账本：Prompt `22848` / Completion `7442` / Total `30290`（估算 `¥0.10523`），耗时 `102.99s`

## 性能对比（Nangate45, `BUF_X1` / `load 10`）

| 指标 | Baseline (Gold) | Delivered (`optimized.v`) | 变化 |
| :--- | :---: | :---: | :---: |
| Area (µm²) | 331.968 | 331.968 | +0.00% |
| Delay (ps) | 261.66 | 261.66 | +0.00% |
| LTP Depth | 6 | 6 | +0.00% |
| Proxy Score `J` | 0.8000 | 0.8 | +0.00% |

## 迭代轨迹摘要

- Round 1: strategy=`state_reg_pruning`, status=`BOUNDED_PASS(POOL)`, area=313.614, delay=358.58, J=0.8835 — Accepted into ElitePool
- Round 2: strategy=`cmp_sub_fusion`, status=`BOUNDED_PASS(POOL)`, area=294.994, delay=321.97, J=0.8135 — Accepted into ElitePool
- Round 3: strategy=`pareto_repair_delay`, status=`PATCH_TRUNCATED`, area=None, delay=None, J=None — patch#1 finish=length: Truncated patch
- Round 4: strategy=`fsm_encoding_opt`, status=`FAIL(X_STATE_MISMATCH)`, area=None, delay=None, J=None — Formal counterexample found in l1_seq_4state_bmc
