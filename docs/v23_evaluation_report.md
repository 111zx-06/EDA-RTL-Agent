# RTL 优化 Agent v2.3 配对评测报告

**公开题两次均有 8/8 优于 Gold，但平均 J 与逐轮效率未通过验收。** 本报告记录原始裁决。[独立复核](v23_independent_review.md)补充了 `case6` 在 X/Z 复位下的反例和 `sim_h3` 的 12 步有界检查。

- [运行目录](../output/v23_live_paired) · [逐项复算表](../output/v23_review/deliveries.csv)
- 模式：`live` · 并发：`jobs=1` · 预算上限：`¥10.00`
- 完成状态：`complete=True` · 任务行：`56` · 完整配对：`28` · 残缺配对：`0`
- 墙钟时间：`2848.291s` · 离线门禁记录：`87`
- [任务清单](../output/v23_live_paired/manifest.json) · [逐项结果](../output/v23_live_paired/results.json) · [请求账本](../output/v23_live_paired/calls.jsonl) · [配对表](../output/v23_live_paired/pairs.csv)
- [公开题](../output/v23_live_paired/public)、[自建模拟题](../output/v23_live_paired/hidden_sim)和[自建盲测题](../output/v23_live_paired/blind)按轮次、版本和题名分目录，每题包含 `summary.json`、`report.md` 和 `optimized.v`。

## 1. 快照与只读输入完整性

- `D` (`/mnt/c/workspace/EDA/output/v23_frozen_d`): OK (`legacy_src_digest=35310ca3dc39bb1a...`, 87 文件)
- `V23` (`/mnt/c/workspace/EDA/output/v23_frozen_candidate`): OK (`legacy_src_digest=0ce7b0154b4f354a...`, 88 文件)

## 2. 验收口径总表

| 项目 | 结论 | 实测摘要 |
| :--- | :---: | :--- |
| 合规 | 达标 | 非法交付=0；参数化非Gold全过=True (16/16) |
| 公开 8 题 | 未达标 | 完整重复数=2（目标：每次 ≥7/8、均值 ≤0.720、冲刺 ≤0.705） |
| 原模拟 4 题 | 达标 | 完整重复数=2（目标：每次 ≥3/4、均值 ≤0.760） |
| 盲测 4 题 | 达标 | 完整重复数=1（目标：崩溃/失控超时/非法交付均为 0） |
| 公开效率 | 未达标 | 目标：≤145,000 Token、相对同批 D 降 ≥30%、累计用时降 ≥20%、均值不退化 |
| 费用 | 达标 | 已结算 ¥5.50225 + 待核预留 ¥0.00000 = ¥5.50225 / ¥10.00 |

## 3. 分套重复汇总与配对统计

### 实验 A · 公开 8 题

| 重复 | 版本 | 题数 | 优化率 | 均值 J | 中位 J | 最差 J | 总 Token | 累计秒数 |
| :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| 1 | D | 8 | 7/8 (87.5%) | 0.73316 | 0.75972 | 0.80000 | 199169 | 350.77 |
| 1 | V23 | 8 | 8/8 (100.0%) | 0.74755 | 0.77708 | 0.79825 | 129937 | 293.35 |
| 2 | D | 8 | 7/8 (87.5%) | 0.73459 | 0.77560 | 0.80000 | 215946 | 362.07 |
| 2 | V23 | 8 | 8/8 (100.0%) | 0.73068 | 0.76670 | 0.78394 | 115280 | 251.29 |

完整配对 `16` 对（V23 − D）：均值 `+0.00524`、中位 `+0.00000`、最差 `+0.07153`、胜/平/负 `5/5/6`。

### 实验 A · 原模拟 4 题

| 重复 | 版本 | 题数 | 优化率 | 均值 J | 中位 J | 最差 J | 总 Token | 累计秒数 |
| :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| 1 | D | 4 | 2/4 (50.0%) | 0.75425 | 0.76763 | 0.80000 | 127641 | 239.64 |
| 1 | V23 | 4 | 4/4 (100.0%) | 0.74474 | 0.74624 | 0.77681 | 97202 | 240.44 |
| 2 | D | 4 | 3/4 (75.0%) | 0.77012 | 0.78580 | 0.80000 | 134651 | 272.34 |
| 2 | V23 | 4 | 4/4 (100.0%) | 0.74080 | 0.74181 | 0.76991 | 78492 | 231.19 |

完整配对 `8` 对（V23 − D）：均值 `-0.01942`、中位 `-0.02592`、最差 `+0.03907`、胜/平/负 `5/0/3`。

### 实验 B · 盲测 4 题

| 重复 | 版本 | 题数 | 优化率 | 均值 J | 中位 J | 最差 J | 总 Token | 累计秒数 |
| :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| 1 | D | 4 | 2/4 (50.0%) | 0.76814 | 0.78490 | 0.80000 | 208348 | 256.05 |
| 1 | V23 | 4 | 3/4 (75.0%) | 0.76766 | 0.76738 | 0.80000 | 199828 | 263.93 |

完整配对 `4` 对（V23 − D）：均值 `-0.00047`、中位 `+0.01063`、最差 `+0.04094`、胜/平/负 `1/1/2`。

### 残缺/中断配对

无残缺配对。

## 4. `case2` / `case4` / `case7` 逐次追踪

| 题目 | 重复 | 版本 | 重算 J | Gold/回滚 | 终审尝试/否决 | 证明范围 |
| :--- | :---: | :---: | :---: | :---: | :---: | :--- |
| `case2` | 1 | D | 0.63587 | False (-) | 1/0 | `unified_eval(sby:PASS, yosys_extra:PASS, eqy:PASS; unified:PASS, official:PASS) + alt[PROVEN,PROVEN]` |
| `case2` | 1 | V23 | 0.70741 | False (-) | 1/0 | `unified_eval(sby:PASS, yosys_extra:PASS, eqy:PASS; unified:PASS, official:PASS) + alt[PROVEN,PROVEN]` |
| `case2` | 2 | D | 0.62573 | False (-) | 1/0 | `unified_eval(sby:PASS, yosys_extra:PASS, eqy:PASS; unified:PASS, official:PASS) + alt[PROVEN,PROVEN]` |
| `case2` | 2 | V23 | 0.63097 | False (-) | 1/0 | `unified_eval(sby:PASS, yosys_extra:PASS, eqy:PASS; unified:PASS, official:PASS) + alt[PROVEN,PROVEN]` |
| `case4` | 1 | D | 0.69810 | False (-) | 1/0 | `unified_eval(sby:PASS, yosys_extra:PASS; unified:PASS, official:PASS)` |
| `case4` | 1 | V23 | 0.69810 | False (-) | 1/0 | `unified_eval(sby:PASS, yosys_extra:PASS; unified:PASS, official:PASS)` |
| `case4` | 2 | D | 0.69810 | False (-) | 1/0 | `unified_eval(sby:PASS, yosys_extra:PASS; unified:PASS, official:PASS)` |
| `case4` | 2 | V23 | 0.69810 | False (-) | 1/0 | `unified_eval(sby:PASS, yosys_extra:PASS; unified:PASS, official:PASS)` |
| `case7` | 1 | D | 0.63784 | False (-) | 2/1 | `unified_eval(sby:PASS; unified:PASS, official:PASS) + alt[PROVEN,PROVEN]` |
| `case7` | 1 | V23 | 0.63784 | False (-) | 1/0 | `unified_eval(sby:PASS; unified:PASS, official:PASS) + alt[PROVEN,PROVEN]` |
| `case7` | 2 | D | 0.63784 | False (-) | 1/0 | `unified_eval(sby:PASS; unified:PASS, official:PASS) + alt[PROVEN,PROVEN]` |
| `case7` | 2 | V23 | 0.63784 | False (-) | 1/0 | `unified_eval(sby:PASS; unified:PASS, official:PASS) + alt[PROVEN,PROVEN]` |

## 5. 公开 8 题效率对比

历史 D 参照：`211574` Token、`505.513s`、平均 J `0.73321`（合计 `5.86565`）。

| 重复 | D Token | V23 Token | Token 降幅 | D 秒 | V23 秒 | 耗时降幅 | D 均值 J | V23 均值 J |
| :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| 1 | 199169 | 129937 | +34.76% | 350.77 | 293.35 | +16.37% | 0.73316 | 0.74755 |
| 2 | 215946 | 115280 | +46.62% | 362.07 | 251.29 | +30.60% | 0.73459 | 0.73068 |

## 6. 盲测 4 题遥测

| 版本 | 题数 | 优化率 | 崩溃/中断 | 非法交付 | 补丁截断/调用 | 生成截断 | 求解器超时 | 降级(非PROVEN) | Token | 秒 |
| :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| D | 4 | 2/4 (50.0%) | 0 | 0 | 2/14 (14.3%) | 0 | 0 | 0 | 208348 | 256.05 |
| V23 | 4 | 3/4 (75.0%) | 0 | 0 | 2/12 (16.7%) | 1 | 0 | 0 | 199828 | 263.93 |

## 7. 逐题审计明细

| 实验/套件/题/重/版 | 重算 J | 归档差 | 面积 | 时延 | 轮数 | 终止原因 | Gold/原因 | 终审尝试/否决 | 参数覆盖 | 失败类 | RTL SHA256 |
| :--- | :---: | :---: | :---: | :---: | :---: | :--- | :--- | :---: | :--- | :--- | :--- |
| `A/hidden_sim/sim_h1/r1/D` | 0.80000 | 0.000000 | 997.500 | 793.46 | 4 | `patience_exhausted(no_improve_streak=4)` | True/no_improvement | 0/0 | Gold自检(2有效) | PATCH_TRUNCATED:2,SEQ_NEQ:7,SYNTAX_ERROR:1 | `8e1393dd74551ec8` |
| `A/hidden_sim/sim_h1/r1/V23` | 0.71816 | 0.000000 | 859.446 | 760.03 | 3 | `patience_exhausted(no_improve_streak=2)` | False/- | 1/0 | 2/2 | SEQ_NEQ:4 | `4cce40cb0701f1cf` |
| `A/hidden_sim/sim_h1/r2/D` | 0.80000 | 0.000000 | 997.500 | 793.46 | 4 | `patience_exhausted(no_improve_streak=4)` | True/no_improvement | 0/0 | Gold自检(2有效) | SEQ_NEQ:10 | `8e1393dd74551ec8` |
| `A/hidden_sim/sim_h1/r2/V23` | 0.74637 | 0.000002 | 884.982 | 800.78 | 5 | `max_rounds_reached(5/5)` | False/- | 1/0 | 2/2 | SEQ_NEQ:6 | `fa57dc59a17bd869` |
| `A/hidden_sim/sim_h2/r1/D` | 0.80000 | 0.000000 | 483.854 | 519.76 | 4 | `patience_exhausted(no_improve_streak=4)` | True/no_improvement | 0/0 | - | SEQ_NEQ:2 | `c947291da60a3de0` |
| `A/hidden_sim/sim_h2/r1/V23` | 0.77681 | 0.000004 | 484.918 | 477.67 | 4 | `patience_exhausted(no_improve_streak=2)` | False/- | 1/0 | - | SEQ_NEQ:3 | `63ff7fd7dd5297d1` |
| `A/hidden_sim/sim_h2/r2/D` | 0.79856 | 0.000001 | 481.194 | 522.03 | 5 | `max_rounds_reached(5/5)` | False/- | 1/0 | - | PATCH_TRUNCATED:1,SEQ_NEQ:5 | `749e339d225f4854` |
| `A/hidden_sim/sim_h2/r2/V23` | 0.76991 | 0.000000 | 466.298 | 499.06 | 3 | `patience_exhausted(no_improve_streak=2)` | False/- | 1/0 | - | - | `1297802d33ef143c` |
| `A/hidden_sim/sim_h3/r1/D` | 0.73525 | 0.000003 | 271.320 | 284.86 | 5 | `max_rounds_reached(5/5)` | False/- | 1/0 | - | PATCH_TRUNCATED:1,X_STATE_MISMATCH:5 | `ccdd0e862d0e87f3` |
| `A/hidden_sim/sim_h3/r1/V23` | 0.77433 | 0.000004 | 290.472 | 293.78 | 5 | `max_rounds_reached(5/5)` | False/- | 1/0 | - | X_STATE_MISMATCH:6 | `f3c3d953bd884b9d` |
| `A/hidden_sim/sim_h3/r2/D` | 0.77303 | 0.000001 | 305.634 | 272.73 | 5 | `max_rounds_reached(5/5)` | False/- | 1/0 | - | X_STATE_MISMATCH:2 | `f9784724b09ba626` |
| `A/hidden_sim/sim_h3/r2/V23` | 0.73726 | 0.000002 | 300.580 | 248.17 | 5 | `max_rounds_reached(5/5)` | False/- | 1/0 | - | X_STATE_MISMATCH:3 | `77f08065ed6002d4` |
| `A/hidden_sim/sim_h4/r1/D` | 0.68175 | 0.000002 | 313.880 | 445.59 | 5 | `max_rounds_reached(5/5)` | False/- | 1/0 | - | - | `80311af3ed421254` |
| `A/hidden_sim/sim_h4/r1/V23` | 0.70966 | 0.000000 | 330.372 | 454.38 | 3 | `patience_exhausted(no_improve_streak=2)` | False/- | 1/0 | - | - | `a6ea8516fe2ebed2` |
| `A/hidden_sim/sim_h4/r2/D` | 0.70889 | 0.000001 | 309.890 | 506.09 | 5 | `max_rounds_reached(5/5)` | False/- | 1/0 | - | SEQ_NEQ:1 | `42ed420d365b1e7a` |
| `A/hidden_sim/sim_h4/r2/V23` | 0.70966 | 0.000000 | 330.372 | 454.38 | 3 | `patience_exhausted(no_improve_streak=2)` | False/- | 1/0 | - | - | `90b18a8972560c60` |
| `A/public/case1/r1/D` | 0.77817 | 0.000005 | 43.624 | 214.26 | 4 | `max_rounds_reached(4/4)` | False/- | 1/0 | - | - | `a9e6042842c52f71` |
| `A/public/case1/r1/V23` | 0.78979 | 0.000003 | 44.688 | 214.26 | 4 | `max_rounds_reached(4/4)` | False/- | 1/0 | - | - | `762f3cfb11946e87` |
| `A/public/case1/r2/D` | 0.78398 | 0.000001 | 44.156 | 214.26 | 4 | `max_rounds_reached(4/4)` | False/- | 1/0 | - | COMB_NEQ:2 | `f36b0f0cdc601393` |
| `A/public/case1/r2/V23` | 0.77817 | 0.000005 | 43.624 | 214.26 | 4 | `max_rounds_reached(4/4)` | False/- | 1/0 | - | - | `c7291075d89a3293` |
| `A/public/case2/r1/D` | 0.63587 | 0.000004 | 116.242 | 341.96 | 4 | `max_rounds_reached(4/4)` | False/- | 1/0 | 2/2 | X_STATE_MISMATCH:2 | `686842c196666f23` |
| `A/public/case2/r1/V23` | 0.70741 | 0.000002 | 130.606 | 365.87 | 3 | `patience_exhausted(no_improve_streak=2)` | False/- | 1/0 | 2/2 | X_STATE_MISMATCH:3 | `7ba9b7619fb79021` |
| `A/public/case2/r2/D` | 0.62573 | 0.000004 | 104.272 | 450.90 | 4 | `max_rounds_reached(4/4)` | False/- | 1/0 | 2/2 | X_STATE_MISMATCH:2 | `fdb13fe7b5c5789d` |
| `A/public/case2/r2/V23` | 0.63097 | 0.000002 | 105.070 | 455.53 | 3 | `patience_exhausted(no_improve_streak=2)` | False/- | 1/0 | 2/2 | X_STATE_MISMATCH:2 | `bb0905837457d9e2` |
| `A/public/case3/r1/D` | 0.80000 | 0.000000 | 518.966 | 995.16 | 4 | `max_rounds_reached(4/4)` | True/no_improvement | 0/0 | Gold自检(2有效) | COMB_NEQ:3,PATCH_TRUNCATED:1 | `ec8a083638dbd360` |
| `A/public/case3/r1/V23` | 0.76552 | 0.000003 | 502.740 | 932.63 | 4 | `max_rounds_reached(4/4)` | False/- | 1/0 | 2/2 | COMB_NEQ:1 | `cae4272f49a32451` |
| `A/public/case3/r2/D` | 0.77984 | 0.000004 | 496.356 | 1000.56 | 4 | `max_rounds_reached(4/4)` | False/- | 1/0 | 2/2 | COMB_NEQ:2,SYNTAX_ERROR:2 | `8b111f7101b265c8` |
| `A/public/case3/r2/V23` | 0.75598 | 0.000000 | 468.160 | 1011.51 | 3 | `patience_exhausted(no_improve_streak=2)` | False/- | 1/0 | 2/2 | COMB_NEQ:2,X_STATE_MISMATCH:1 | `b9eed33ee4d81c2c` |
| `A/public/case4/r1/D` | 0.69810 | 0.000000 | 689.738 | 2662.54 | 5 | `max_rounds_reached(5/5)` | False/- | 1/0 | - | COMB_NEQ:9 | `6e945f9704a1326a` |
| `A/public/case4/r1/V23` | 0.69810 | 0.000000 | 689.738 | 2662.54 | 3 | `polish_no_gain` | False/- | 1/0 | - | - | `6e945f9704a1326a` |
| `A/public/case4/r2/D` | 0.69810 | 0.000000 | 689.738 | 2662.54 | 5 | `max_rounds_reached(5/5)` | False/- | 1/0 | - | COMB_NEQ:3 | `6e945f9704a1326a` |
| `A/public/case4/r2/V23` | 0.69810 | 0.000000 | 689.738 | 2662.54 | 3 | `polish_no_gain` | False/- | 1/0 | - | - | `6e945f9704a1326a` |
| `A/public/case5/r1/D` | 0.77741 | 0.000003 | 162.526 | 370.02 | 5 | `max_rounds_reached(5/5)` | False/- | 1/0 | - | - | `3027723d988c0054` |
| `A/public/case5/r1/V23` | 0.79486 | 0.000004 | 176.358 | 342.74 | 3 | `patience_exhausted(no_improve_streak=2)` | False/- | 1/0 | - | - | `5df47a6d566a9c0c` |
| `A/public/case5/r2/D` | 0.77741 | 0.000003 | 162.526 | 370.02 | 5 | `max_rounds_reached(5/5)` | False/- | 1/0 | - | SEQ_NEQ:2 | `9846ff6edaf02698` |
| `A/public/case5/r2/V23` | 0.77741 | 0.000003 | 162.526 | 370.02 | 4 | `patience_exhausted(no_improve_streak=2)` | False/- | 1/0 | - | - | `c4be37e39597c3b3` |
| `A/public/case6/r1/D` | 0.74203 | 0.000003 | 238.336 | 280.64 | 5 | `max_rounds_reached(5/5)` | False/- | 1/0 | - | SEQ_NEQ:1,X_STATE_MISMATCH:4 | `f7fb927f8c42e8a4` |
| `A/public/case6/r1/V23` | 0.79825 | 0.000002 | 257.754 | 299.21 | 5 | `max_rounds_reached(5/5)` | False/- | 1/0 | - | X_STATE_MISMATCH:10 | `ff4da55545f9392b` |
| `A/public/case6/r2/D` | 0.77379 | 0.000001 | 247.380 | 294.94 | 5 | `max_rounds_reached(5/5)` | False/- | 1/0 | - | PATCH_TRUNCATED:1,SEQ_NEQ:1,SYNTAX_ERROR:1,X_STATE_MISMATCH:2 | `edb07c03b81cd03f` |
| `A/public/case6/r2/V23` | 0.78306 | 0.000004 | 254.562 | 290.12 | 3 | `patience_exhausted(no_improve_streak=2)` | False/- | 1/0 | - | SEQ_NEQ:1,SYNTAX_ERROR:1,X_STATE_MISMATCH:5 | `c611a9e942885076` |
| `A/public/case7/r1/D` | 0.63784 | 0.000001 | 2052.988 | 440.24 | 6 | `max_rounds_reached(6/6)` | False/- | 2/1 | 2/2 | - | `ae05e77e6f209542` |
| `A/public/case7/r1/V23` | 0.63784 | 0.000001 | 2052.988 | 440.24 | 5 | `polish_no_gain` | False/- | 1/0 | 2/2 | - | `ae05e77e6f209542` |
| `A/public/case7/r2/D` | 0.63784 | 0.000001 | 2052.988 | 440.24 | 6 | `max_rounds_reached(6/6)` | False/- | 1/0 | 2/2 | SEQ_NEQ:5 | `ae05e77e6f209542` |
| `A/public/case7/r2/V23` | 0.63784 | 0.000001 | 2052.988 | 440.24 | 5 | `polish_failed` | False/- | 1/0 | 2/2 | SEQ_NEQ:1 | `ae05e77e6f209542` |
| `A/public/case8/r1/D` | 0.79589 | 0.000001 | 441.826 | 475.68 | 5 | `max_rounds_reached(5/5)` | False/- | 1/0 | - | SEQ_NEQ:5,SYNTAX_ERROR:1 | `003ad565f153acfb` |
| `A/public/case8/r1/V23` | 0.78864 | 0.000004 | 435.442 | 475.55 | 4 | `patience_exhausted(no_improve_streak=3)` | False/- | 1/0 | - | PARSE_ERROR:1,SEQ_NEQ:2 | `15ce38a105a41e5d` |
| `A/public/case8/r2/D` | 0.80000 | 0.000000 | 445.018 | 476.51 | 4 | `patience_exhausted(no_improve_streak=4)` | True/no_improvement | 0/0 | - | PATCH_TRUNCATED:1,SEQ_NEQ:3 | `d0bb171e8b6b701c` |
| `A/public/case8/r2/V23` | 0.78394 | 0.000004 | 449.806 | 442.45 | 4 | `patience_exhausted(no_improve_streak=2)` | False/- | 1/0 | - | SEQ_NEQ:2 | `ee410e03f03ef606` |
| `B/blind/bypass_queue/r1/D` | 0.70275 | 0.000001 | 486.780 | 319.73 | 6 | `max_rounds_reached(6/6)` | False/- | 1/0 | 2/2 | SEQ_NEQ:4 | `d8ad7ea4e294ae48` |
| `B/blind/bypass_queue/r1/V23` | 0.74369 | 0.000001 | 530.670 | 323.00 | 6 | `max_rounds_reached(6/6)` | False/- | 1/0 | 2/2 | PATCH_PARSE_ERROR:1,SEQ_NEQ:2 | `e2ec828413ae206c` |
| `B/blind/opcode_mac/r1/D` | 0.76980 | 0.000002 | 733.362 | 992.68 | 6 | `max_rounds_reached(6/6)` | False/- | 1/0 | - | PATCH_TRUNCATED:1,SEQ_NEQ:5 | `6c619d39b02498ed` |
| `B/blind/opcode_mac/r1/V23` | 0.79106 | 0.000004 | 750.386 | 1024.64 | 4 | `patience_exhausted(no_improve_streak=3)` | False/- | 1/0 | - | PARSE_ERROR:1,PATCH_TRUNCATED:1,SEQ_NEQ:4 | `7f4e9a6e7f114a64` |
| `B/blind/pipeline_arithmetic/r1/D` | 0.80000 | 0.000000 | 677.502 | 626.69 | 4 | `patience_exhausted(no_improve_streak=4)` | True/no_improvement | 0/0 | Gold自检(2有效) | SEQ_NEQ:5,SYNTAX_ERROR:1 | `c47a8c5ad99bdf5c` |
| `B/blind/pipeline_arithmetic/r1/V23` | 0.73590 | 0.000005 | 637.602 | 554.31 | 5 | `patience_exhausted(no_improve_streak=4)` | False/- | 1/0 | 2/2 | PARSE_ERROR:1,SEQ_NEQ:5 | `9836fe26c84b9892` |
| `B/blind/protocol_arbiter/r1/D` | 0.80000 | 0.000000 | 389.424 | 383.98 | 4 | `patience_exhausted(no_improve_streak=4)` | True/no_improvement | 0/0 | - | PATCH_TRUNCATED:1,X_STATE_MISMATCH:3 | `21ebab450a1e0a4d` |
| `B/blind/protocol_arbiter/r1/V23` | 0.80000 | 0.000000 | 389.424 | 383.98 | 4 | `patience_exhausted(no_improve_streak=3)` | True/no_improvement | 0/0 | - | PATCH_TRUNCATED:1,X_STATE_MISMATCH:3 | `21ebab450a1e0a4d` |

## 8. 逐轮轨迹明细

| 任务 | 轮 | 父本 | 策略 | 检查 | 失败类 | 本轮调用 | 累计Token(in/out) | 秒 | 停止/原因 |
| :--- | :---: | :--- | :--- | :--- | :--- | :---: | :---: | :---: | :--- |
| `A/hidden_sim/sim_h1/r1/D` | 1 | `缺失` | `counterexample` | 缺失 | SEQ_NEQ | 缺失 | 缺失 | 缺失 | - |
| `A/hidden_sim/sim_h1/r1/D` | 1 | `缺失` | `counterexample` | 缺失 | SEQ_NEQ | 缺失 | 缺失 | 缺失 | - |
| `A/hidden_sim/sim_h1/r1/D` | 1 | `缺失` | `counterexample` | 缺失 | SEQ_NEQ | 缺失 | 缺失 | 缺失 | - |
| `A/hidden_sim/sim_h1/r1/D` | 1 | `缺失` | `state_reg_pruning` | l0_lint:PROVEN,l1a_clk2ff_bmc:BOUNDED_PASS,l1b_sby_prove_smtbmc_bitwuzla:FAIL | - | 缺失 | 缺失 | 18.00 | - |
| `A/hidden_sim/sim_h1/r1/D` | 2 | `缺失` | `counterexample` | 缺失 | SEQ_NEQ | 缺失 | 缺失 | 缺失 | - |
| `A/hidden_sim/sim_h1/r1/D` | 2 | `缺失` | `counterexample` | 缺失 | SEQ_NEQ | 缺失 | 缺失 | 缺失 | - |
| `A/hidden_sim/sim_h1/r1/D` | 2 | `缺失` | `mux_tree_restructure` | l0_lint:PROVEN,l1a_clk2ff_bmc:BOUNDED_PASS,l1b_sby_prove_smtbmc_bitwuzla:FAIL | - | 缺失 | 缺失 | 33.60 | - |
| `A/hidden_sim/sim_h1/r1/D` | 3 | `缺失` | `counterexample` | 缺失 | SYNTAX_ERROR | 缺失 | 缺失 | 缺失 | - |
| `A/hidden_sim/sim_h1/r1/D` | 3 | `缺失` | `carry_chain_prefix_tree` | l0_lint:FAIL | - | 缺失 | 缺失 | 43.73 | - |
| `A/hidden_sim/sim_h1/r1/D` | 4 | `缺失` | `counterexample` | 缺失 | SEQ_NEQ | 缺失 | 缺失 | 缺失 | - |
| `A/hidden_sim/sim_h1/r1/D` | 4 | `缺失` | `counterexample` | 缺失 | SEQ_NEQ | 缺失 | 缺失 | 缺失 | - |
| `A/hidden_sim/sim_h1/r1/D` | 4 | `缺失` | `carry_select_precompute` | l0_lint:PROVEN,l1a_clk2ff_bmc:BOUNDED_PASS,l1b_sby_prove_smtbmc_bitwuzla:FAIL | - | 缺失 | 缺失 | 54.38 | - |
| `A/hidden_sim/sim_h1/r1/V23` | 1 | `缺失` | `counterexample` | l0_lint:PROVEN,l1a_clk2ff_bmc:BOUNDED_PASS,l1b_sby_prove_smtbmc_bitwuzla:FAIL | SEQ_NEQ | 缺失 | 缺失 | 缺失 | - |
| `A/hidden_sim/sim_h1/r1/V23` | 1 | `gold` | `resource_sharing_cse` | l0_lint:PROVEN,l1a_clk2ff_bmc:BOUNDED_PASS,l1b_sby_prove_smtbmc_bitwuzla:TIMEOUT,l1b_sby_prove_abc_pdr:PROVEN | - | 2 | 6101/2334 | 19.19 |  |
| `A/hidden_sim/sim_h1/r1/V23` | 2 | `缺失` | `counterexample` | l0_lint:PROVEN,l1a_clk2ff_bmc:BOUNDED_PASS,l1b_sby_prove_smtbmc_bitwuzla:FAIL | SEQ_NEQ | 缺失 | 缺失 | 缺失 | - |
| `A/hidden_sim/sim_h1/r1/V23` | 2 | `缺失` | `counterexample` | l0_lint:PROVEN,l1a_clk2ff_bmc:BOUNDED_PASS,l1b_sby_prove_smtbmc_bitwuzla:FAIL | SEQ_NEQ | 缺失 | 缺失 | 缺失 | - |
| `A/hidden_sim/sim_h1/r1/V23` | 2 | `gold` | `control_data_decouple` | l0_lint:PROVEN,l1a_clk2ff_bmc:BOUNDED_PASS,l1b_sby_prove_smtbmc_bitwuzla:FAIL | - | 2 | 12267/4101 | 27.33 |  |
| `A/hidden_sim/sim_h1/r1/V23` | 3 | `缺失` | `counterexample` | l0_lint:PROVEN,l1a_clk2ff_bmc:BOUNDED_PASS,l1b_sby_prove_smtbmc_bitwuzla:FAIL | SEQ_NEQ | 缺失 | 缺失 | 缺失 | - |
| `A/hidden_sim/sim_h1/r1/V23` | 3 | `r1_c125324a` | `state_reg_pruning` | l0_lint:PROVEN,l1a_clk2ff_bmc:BOUNDED_PASS,l1b_sby_prove_smtbmc_bitwuzla:TIMEOUT,l1b_sby_prove_abc_pdr:PROVEN | - | 2 | 18727/7263 | 40.79 | patience_exhausted(no_improve_streak=2) |
| `A/hidden_sim/sim_h1/r2/D` | 1 | `缺失` | `counterexample` | 缺失 | SEQ_NEQ | 缺失 | 缺失 | 缺失 | - |
| `A/hidden_sim/sim_h1/r2/D` | 1 | `缺失` | `counterexample` | 缺失 | SEQ_NEQ | 缺失 | 缺失 | 缺失 | - |
| `A/hidden_sim/sim_h1/r2/D` | 1 | `缺失` | `counterexample` | 缺失 | SEQ_NEQ | 缺失 | 缺失 | 缺失 | - |
| `A/hidden_sim/sim_h1/r2/D` | 1 | `缺失` | `state_reg_pruning` | l0_lint:PROVEN,l1a_clk2ff_bmc:BOUNDED_PASS,l1b_sby_prove_smtbmc_bitwuzla:FAIL | - | 缺失 | 缺失 | 17.07 | - |
| `A/hidden_sim/sim_h1/r2/D` | 2 | `缺失` | `counterexample` | 缺失 | SEQ_NEQ | 缺失 | 缺失 | 缺失 | - |
| `A/hidden_sim/sim_h1/r2/D` | 2 | `缺失` | `counterexample` | 缺失 | SEQ_NEQ | 缺失 | 缺失 | 缺失 | - |
| `A/hidden_sim/sim_h1/r2/D` | 2 | `缺失` | `mux_tree_restructure` | l0_lint:PROVEN,l1a_clk2ff_bmc:BOUNDED_PASS,l1b_sby_prove_smtbmc_bitwuzla:FAIL | - | 缺失 | 缺失 | 25.18 | - |
| `A/hidden_sim/sim_h1/r2/D` | 3 | `缺失` | `counterexample` | 缺失 | SEQ_NEQ | 缺失 | 缺失 | 缺失 | - |
| `A/hidden_sim/sim_h1/r2/D` | 3 | `缺失` | `counterexample` | 缺失 | SEQ_NEQ | 缺失 | 缺失 | 缺失 | - |
| `A/hidden_sim/sim_h1/r2/D` | 3 | `缺失` | `counterexample` | 缺失 | SEQ_NEQ | 缺失 | 缺失 | 缺失 | - |
| `A/hidden_sim/sim_h1/r2/D` | 3 | `缺失` | `carry_chain_prefix_tree` | l0_lint:PROVEN,l1a_clk2ff_bmc:BOUNDED_PASS,l1b_sby_prove_smtbmc_bitwuzla:FAIL | - | 缺失 | 缺失 | 39.23 | - |
| `A/hidden_sim/sim_h1/r2/D` | 4 | `缺失` | `counterexample` | 缺失 | SEQ_NEQ | 缺失 | 缺失 | 缺失 | - |
| `A/hidden_sim/sim_h1/r2/D` | 4 | `缺失` | `counterexample` | 缺失 | SEQ_NEQ | 缺失 | 缺失 | 缺失 | - |
| `A/hidden_sim/sim_h1/r2/D` | 4 | `缺失` | `carry_select_precompute` | l0_lint:PROVEN,l1a_clk2ff_bmc:BOUNDED_PASS,l1b_sby_prove_smtbmc_bitwuzla:FAIL | - | 缺失 | 缺失 | 53.18 | - |
| `A/hidden_sim/sim_h1/r2/V23` | 1 | `缺失` | `counterexample` | l0_lint:PROVEN,l1a_clk2ff_bmc:BOUNDED_PASS,l1b_sby_prove_smtbmc_bitwuzla:FAIL | SEQ_NEQ | 缺失 | 缺失 | 缺失 | - |
| `A/hidden_sim/sim_h1/r2/V23` | 1 | `gold` | `resource_sharing_cse` | l0_lint:PROVEN,l1a_clk2ff_bmc:BOUNDED_PASS,l1b_sby_prove_smtbmc_bitwuzla:TIMEOUT,l1b_sby_prove_abc_pdr:PROVEN | - | 2 | 6008/1774 | 16.68 |  |
| `A/hidden_sim/sim_h1/r2/V23` | 2 | `缺失` | `counterexample` | l0_lint:PROVEN,l1a_clk2ff_bmc:BOUNDED_PASS,l1b_sby_prove_smtbmc_bitwuzla:FAIL | SEQ_NEQ | 缺失 | 缺失 | 缺失 | - |
| `A/hidden_sim/sim_h1/r2/V23` | 2 | `缺失` | `counterexample` | l0_lint:PROVEN,l1a_clk2ff_bmc:BOUNDED_PASS,l1b_sby_prove_smtbmc_bitwuzla:FAIL | SEQ_NEQ | 缺失 | 缺失 | 缺失 | - |
| `A/hidden_sim/sim_h1/r2/V23` | 2 | `gold` | `control_data_decouple` | l0_lint:PROVEN,l1a_clk2ff_bmc:BOUNDED_PASS,l1b_sby_prove_smtbmc_bitwuzla:FAIL | - | 2 | 12501/4177 | 26.40 |  |
| `A/hidden_sim/sim_h1/r2/V23` | 3 | `gold` | `local_sharing` | l0_lint:PROVEN,l1a_clk2ff_bmc:BOUNDED_PASS,l1b_sby_prove_smtbmc_bitwuzla:TIMEOUT,l1b_sby_prove_abc_pdr:PROVEN | - | 1 | 13670/4303 | 31.08 |  |
| `A/hidden_sim/sim_h1/r2/V23` | 4 | `缺失` | `counterexample` | l0_lint:PROVEN,l1a_clk2ff_bmc:BOUNDED_PASS,l1b_sby_prove_smtbmc_bitwuzla:FAIL | SEQ_NEQ | 缺失 | 缺失 | 缺失 | - |
| `A/hidden_sim/sim_h1/r2/V23` | 4 | `缺失` | `counterexample` | l0_lint:PROVEN,l1a_clk2ff_bmc:BOUNDED_PASS,l1b_sby_prove_smtbmc_bitwuzla:FAIL | SEQ_NEQ | 缺失 | 缺失 | 缺失 | - |
| `A/hidden_sim/sim_h1/r2/V23` | 4 | `缺失` | `counterexample` | l0_lint:PROVEN,l1a_clk2ff_bmc:BOUNDED_PASS,l1b_sby_prove_smtbmc_bitwuzla:FAIL | SEQ_NEQ | 缺失 | 缺失 | 缺失 | - |
| `A/hidden_sim/sim_h1/r2/V23` | 4 | `r3_dec71ba2` | `state_reg_pruning` | l0_lint:PROVEN,l1a_clk2ff_bmc:BOUNDED_PASS,l1b_sby_prove_smtbmc_bitwuzla:FAIL | - | 3 | 23150/6538 | 42.61 |  |
| `A/hidden_sim/sim_h1/r2/V23` | 5 | `gold` | `local_sharing` | 缺失 | - | 1 | 24319/6664 | 43.35 | max_rounds_reached(5/5) |
| `A/hidden_sim/sim_h2/r1/D` | 1 | `缺失` | `counterexample` | 缺失 | SEQ_NEQ | 缺失 | 缺失 | 缺失 | - |
| `A/hidden_sim/sim_h2/r1/D` | 1 | `缺失` | `counterexample` | 缺失 | SEQ_NEQ | 缺失 | 缺失 | 缺失 | - |
| `A/hidden_sim/sim_h2/r1/D` | 1 | `缺失` | `state_reg_pruning` | l0_lint:PROVEN,l1b_sby_prove_abc_pdr:FAIL | - | 缺失 | 缺失 | 7.96 | - |
| `A/hidden_sim/sim_h2/r1/D` | 2 | `缺失` | `mux_tree_restructure` | l0_lint:PROVEN,l1b_sby_prove_abc_pdr:PROVEN | - | 缺失 | 缺失 | 13.29 | - |
| `A/hidden_sim/sim_h2/r1/D` | 3 | `缺失` | `fsm_encoding_opt` | l0_lint:PROVEN,l1b_sby_prove_abc_pdr:PROVEN | - | 缺失 | 缺失 | 19.00 | - |
| `A/hidden_sim/sim_h2/r1/D` | 4 | `缺失` | `carry_chain_prefix_tree` | l0_lint:PROVEN,l1b_sby_prove_abc_pdr:PROVEN | - | 缺失 | 缺失 | 25.29 | - |
| `A/hidden_sim/sim_h2/r1/V23` | 1 | `gold` | `resource_sharing_cse` | l0_lint:PROVEN,l1b_sby_prove_abc_pdr:PROVEN | - | 1 | 2602/1245 | 6.77 |  |
| `A/hidden_sim/sim_h2/r1/V23` | 2 | `gold` | `control_data_decouple` | l0_lint:PROVEN,l1b_sby_prove_abc_pdr:PROVEN | - | 1 | 5272/2558 | 12.81 |  |
| `A/hidden_sim/sim_h2/r1/V23` | 3 | `缺失` | `counterexample` | l0_lint:PROVEN,l1b_sby_prove_abc_pdr:FAIL | SEQ_NEQ | 缺失 | 缺失 | 缺失 | - |
| `A/hidden_sim/sim_h2/r1/V23` | 3 | `缺失` | `counterexample` | l0_lint:PROVEN,l1b_sby_prove_abc_pdr:FAIL | SEQ_NEQ | 缺失 | 缺失 | 缺失 | - |
| `A/hidden_sim/sim_h2/r1/V23` | 3 | `缺失` | `counterexample` | l0_lint:PROVEN,l1b_sby_prove_abc_pdr:FAIL | SEQ_NEQ | 缺失 | 缺失 | 缺失 | - |
| `A/hidden_sim/sim_h2/r1/V23` | 3 | `r2_7cee926f` | `state_reg_pruning` | l0_lint:PROVEN,l1b_sby_prove_abc_pdr:FAIL | - | 3 | 14842/6028 | 25.44 |  |
| `A/hidden_sim/sim_h2/r1/V23` | 4 | `gold` | `mux_tree_restructure` | l0_lint:PROVEN,l1b_sby_prove_abc_pdr:PROVEN | - | 1 | 17619/7190 | 30.86 |  |
| `A/hidden_sim/sim_h2/r1/V23` | 4 | `gold` | `mux_tree_restructure` | l0_lint:PROVEN,l1b_sby_prove_abc_pdr:PROVEN | - | 2 | 20561/8676 | 37.30 | patience_exhausted(no_improve_streak=2) |
| `A/hidden_sim/sim_h2/r2/D` | 1 | `缺失` | `state_reg_pruning` | l0_lint:PROVEN,l1b_sby_prove_abc_pdr:PROVEN | - | 缺失 | 缺失 | 6.60 | - |
| `A/hidden_sim/sim_h2/r2/D` | 2 | `缺失` | `counterexample` | 缺失 | SEQ_NEQ | 缺失 | 缺失 | 缺失 | - |
| `A/hidden_sim/sim_h2/r2/D` | 2 | `缺失` | `mux_tree_restructure` | l0_lint:PROVEN,l1b_sby_prove_abc_pdr:PROVEN | - | 缺失 | 缺失 | 14.37 | - |
| `A/hidden_sim/sim_h2/r2/D` | 3 | `缺失` | `control_data_decouple` | l0_lint:PROVEN,l1b_sby_prove_abc_pdr:PROVEN | - | 缺失 | 缺失 | 20.19 | - |
| `A/hidden_sim/sim_h2/r2/D` | 4 | `缺失` | `fsm_encoding_opt` | l0_lint:PROVEN,l1b_sby_prove_abc_pdr:PROVEN | - | 缺失 | 缺失 | 26.00 | - |
| `A/hidden_sim/sim_h2/r2/D` | 4 | `缺失` | `counterexample` | 缺失 | SEQ_NEQ | 缺失 | 缺失 | 缺失 | - |
| `A/hidden_sim/sim_h2/r2/D` | 4 | `缺失` | `fsm_encoding_opt` | l0_lint:PROVEN,l1b_sby_prove_abc_pdr:FAIL | - | 缺失 | 缺失 | 36.35 | - |
| `A/hidden_sim/sim_h2/r2/D` | 5 | `缺失` | `counterexample` | 缺失 | SEQ_NEQ | 缺失 | 缺失 | 缺失 | - |
| `A/hidden_sim/sim_h2/r2/D` | 5 | `缺失` | `counterexample` | 缺失 | SEQ_NEQ | 缺失 | 缺失 | 缺失 | - |
| `A/hidden_sim/sim_h2/r2/D` | 5 | `缺失` | `counterexample` | 缺失 | SEQ_NEQ | 缺失 | 缺失 | 缺失 | - |
| `A/hidden_sim/sim_h2/r2/D` | 5 | `缺失` | `carry_chain_prefix_tree` | l0_lint:PROVEN,l1b_sby_prove_abc_pdr:FAIL | - | 缺失 | 缺失 | 47.82 | - |
| `A/hidden_sim/sim_h2/r2/V23` | 1 | `gold` | `resource_sharing_cse` | l0_lint:PROVEN,l1b_sby_prove_abc_pdr:PROVEN | - | 1 | 2602/1298 | 7.33 |  |
| `A/hidden_sim/sim_h2/r2/V23` | 2 | `gold` | `control_data_decouple` | l0_lint:PROVEN,l1b_sby_prove_abc_pdr:PROVEN | - | 1 | 5273/2587 | 13.01 |  |
| `A/hidden_sim/sim_h2/r2/V23` | 3 | `r2_b4f2e8c6` | `state_reg_pruning` | l0_lint:PROVEN,l1b_sby_prove_abc_pdr:PROVEN | - | 1 | 8101/3835 | 18.88 | patience_exhausted(no_improve_streak=2) |
| `A/hidden_sim/sim_h3/r1/D` | 1 | `缺失` | `state_reg_pruning` | l0_lint:PROVEN,l1_seq_4state_bmc:BOUNDED_PASS,l2_sim:SIM_PASS | - | 缺失 | 缺失 | 18.26 | - |
| `A/hidden_sim/sim_h3/r1/D` | 2 | `缺失` | `counterexample` | 缺失 | X_STATE_MISMATCH | 缺失 | 缺失 | 缺失 | - |
| `A/hidden_sim/sim_h3/r1/D` | 2 | `缺失` | `counterexample` | 缺失 | X_STATE_MISMATCH | 缺失 | 缺失 | 缺失 | - |
| `A/hidden_sim/sim_h3/r1/D` | 2 | `缺失` | `cmp_sub_fusion` | l0_lint:PROVEN,l1_seq_4state_bmc:FAIL | - | 缺失 | 缺失 | 30.73 | - |
| `A/hidden_sim/sim_h3/r1/D` | 3 | `缺失` | `pareto_repair_delay` | l0_lint:PROVEN,l1_seq_4state_bmc:BOUNDED_PASS,l2_sim:SIM_PASS | - | 缺失 | 缺失 | 42.69 | - |
| `A/hidden_sim/sim_h3/r1/D` | 4 | `缺失` | `mux_tree_restructure` | l0_lint:PROVEN,l1_seq_4state_bmc:BOUNDED_PASS,l2_sim:SIM_PASS | - | 缺失 | 缺失 | 55.08 | - |
| `A/hidden_sim/sim_h3/r1/D` | 5 | `缺失` | `counterexample` | 缺失 | X_STATE_MISMATCH | 缺失 | 缺失 | 缺失 | - |
| `A/hidden_sim/sim_h3/r1/D` | 5 | `缺失` | `counterexample` | 缺失 | X_STATE_MISMATCH | 缺失 | 缺失 | 缺失 | - |
| `A/hidden_sim/sim_h3/r1/D` | 5 | `缺失` | `counterexample` | 缺失 | X_STATE_MISMATCH | 缺失 | 缺失 | 缺失 | - |
| `A/hidden_sim/sim_h3/r1/D` | 5 | `缺失` | `pareto_repair_delay` | l0_lint:PROVEN,l1_seq_4state_bmc:FAIL | - | 缺失 | 缺失 | 73.41 | - |
| `A/hidden_sim/sim_h3/r1/V23` | 1 | `缺失` | `counterexample` | l0_lint:PROVEN,l1_seq_4state_bmc:FAIL | X_STATE_MISMATCH | 缺失 | 缺失 | 缺失 | - |
| `A/hidden_sim/sim_h3/r1/V23` | 1 | `缺失` | `counterexample` | l0_lint:PROVEN,l1_seq_4state_bmc:FAIL | X_STATE_MISMATCH | 缺失 | 缺失 | 缺失 | - |
| `A/hidden_sim/sim_h3/r1/V23` | 1 | `缺失` | `counterexample` | l0_lint:PROVEN,l1_seq_4state_bmc:FAIL | X_STATE_MISMATCH | 缺失 | 缺失 | 缺失 | - |
| `A/hidden_sim/sim_h3/r1/V23` | 1 | `gold` | `cmp_sub_fusion` | l0_lint:PROVEN,l1_seq_4state_bmc:FAIL | - | 3 | 7595/2173 | 13.20 |  |
| `A/hidden_sim/sim_h3/r1/V23` | 2 | `gold` | `cond_arith_refactor` | l0_lint:PROVEN,l1_seq_4state_bmc:BOUNDED_PASS,l2_sim:SIM_PASS | - | 1 | 9980/3243 | 35.18 |  |
| `A/hidden_sim/sim_h3/r1/V23` | 3 | `r2_461def83` | `resource_sharing_cse` | l0_lint:PROVEN,l1_seq_4state_bmc:BOUNDED_PASS,l2_sim:SIM_PASS | - | 1 | 12578/4330 | 52.05 |  |
| `A/hidden_sim/sim_h3/r1/V23` | 4 | `gold` | `control_data_decouple` | l0_lint:PROVEN,l1_seq_4state_bmc:BOUNDED_PASS,l2_sim:SIM_PASS | - | 1 | 15095/5495 | 66.96 |  |
| `A/hidden_sim/sim_h3/r1/V23` | 5 | `缺失` | `counterexample` | l0_lint:PROVEN,l1_seq_4state_bmc:FAIL | X_STATE_MISMATCH | 缺失 | 缺失 | 缺失 | - |
| `A/hidden_sim/sim_h3/r1/V23` | 5 | `缺失` | `counterexample` | l0_lint:PROVEN,l1_seq_4state_bmc:FAIL | X_STATE_MISMATCH | 缺失 | 缺失 | 缺失 | - |
| `A/hidden_sim/sim_h3/r1/V23` | 5 | `缺失` | `counterexample` | l0_lint:PROVEN,l1_seq_4state_bmc:FAIL | X_STATE_MISMATCH | 缺失 | 缺失 | 缺失 | - |
| `A/hidden_sim/sim_h3/r1/V23` | 5 | `r4_857b4f9b` | `pareto_repair_delay` | l0_lint:PROVEN,l1_seq_4state_bmc:FAIL | - | 3 | 24457/7837 | 79.44 | max_rounds_reached(5/5) |
| `A/hidden_sim/sim_h3/r2/D` | 1 | `缺失` | `state_reg_pruning` | l0_lint:PROVEN,l1_seq_4state_bmc:BOUNDED_PASS,l2_sim:SIM_PASS | - | 缺失 | 缺失 | 17.03 | - |
| `A/hidden_sim/sim_h3/r2/D` | 2 | `缺失` | `counterexample` | 缺失 | X_STATE_MISMATCH | 缺失 | 缺失 | 缺失 | - |
| `A/hidden_sim/sim_h3/r2/D` | 2 | `缺失` | `cmp_sub_fusion` | l0_lint:PROVEN,l1_seq_4state_bmc:BOUNDED_PASS,l2_sim:SIM_PASS | - | 缺失 | 缺失 | 37.01 | - |
| `A/hidden_sim/sim_h3/r2/D` | 3 | `缺失` | `pareto_repair_delay` | l0_lint:PROVEN,l1_seq_4state_bmc:BOUNDED_PASS,l2_sim:SIM_PASS | - | 缺失 | 缺失 | 50.41 | - |
| `A/hidden_sim/sim_h3/r2/D` | 4 | `缺失` | `fsm_encoding_opt` | l0_lint:PROVEN,l1_seq_4state_bmc:BOUNDED_PASS,l2_sim:SIM_PASS | - | 缺失 | 缺失 | 65.53 | - |
| `A/hidden_sim/sim_h3/r2/D` | 5 | `缺失` | `counterexample` | 缺失 | X_STATE_MISMATCH | 缺失 | 缺失 | 缺失 | - |
| `A/hidden_sim/sim_h3/r2/D` | 5 | `缺失` | `resource_sharing_cse` | l0_lint:PROVEN,l1_seq_4state_bmc:BOUNDED_PASS,l2_sim:SIM_PASS | - | 缺失 | 缺失 | 83.67 | - |
| `A/hidden_sim/sim_h3/r2/V23` | 1 | `gold` | `cmp_sub_fusion` | l0_lint:PROVEN,l1_seq_4state_bmc:BOUNDED_PASS,l2_sim:SIM_PASS | - | 1 | 2334/1044 | 21.52 |  |
| `A/hidden_sim/sim_h3/r2/V23` | 2 | `gold` | `cond_arith_refactor` | l0_lint:PROVEN,l1_seq_4state_bmc:BOUNDED_PASS,l2_sim:SIM_PASS | - | 1 | 4757/2134 | 35.09 |  |
| `A/hidden_sim/sim_h3/r2/V23` | 3 | `r1_53d5b917` | `pareto_repair_delay` | l0_lint:PROVEN,l1_seq_4state_bmc:BOUNDED_PASS,l2_sim:SIM_PASS | - | 1 | 7488/3317 | 56.47 |  |
| `A/hidden_sim/sim_h3/r2/V23` | 4 | `r3_ab67cd1a` | `state_reg_pruning` | l0_lint:PROVEN,l1_seq_4state_bmc:BOUNDED_PASS,l2_sim:SIM_PASS | - | 1 | 10283/4511 | 74.84 |  |
| `A/hidden_sim/sim_h3/r2/V23` | 5 | `缺失` | `counterexample` | l0_lint:PROVEN,l1_seq_4state_bmc:FAIL | X_STATE_MISMATCH | 缺失 | 缺失 | 缺失 | - |
| `A/hidden_sim/sim_h3/r2/V23` | 5 | `缺失` | `counterexample` | l0_lint:PROVEN,l1_seq_4state_bmc:FAIL | X_STATE_MISMATCH | 缺失 | 缺失 | 缺失 | - |
| `A/hidden_sim/sim_h3/r2/V23` | 5 | `缺失` | `counterexample` | l0_lint:PROVEN,l1_seq_4state_bmc:FAIL | X_STATE_MISMATCH | 缺失 | 缺失 | 缺失 | - |
| `A/hidden_sim/sim_h3/r2/V23` | 5 | `r4_6a228933` | `resource_sharing_cse` | l0_lint:PROVEN,l1_seq_4state_bmc:FAIL | - | 3 | 19351/6740 | 87.35 | max_rounds_reached(5/5) |
| `A/hidden_sim/sim_h4/r1/D` | 1 | `缺失` | `cmp_sub_fusion` | l0_lint:PROVEN,l1b_sby_prove_abc_pdr:PROVEN | - | 缺失 | 缺失 | 6.32 | - |
| `A/hidden_sim/sim_h4/r1/D` | 2 | `缺失` | `carry_chain_prefix_tree` | l0_lint:PROVEN,l1b_sby_prove_abc_pdr:PROVEN | - | 缺失 | 缺失 | 14.77 | - |
| `A/hidden_sim/sim_h4/r1/D` | 3 | `缺失` | `state_reg_pruning` | l0_lint:PROVEN,l1b_sby_prove_abc_pdr:PROVEN | - | 缺失 | 缺失 | 25.24 | - |
| `A/hidden_sim/sim_h4/r1/D` | 4 | `缺失` | `mux_tree_restructure` | l0_lint:PROVEN,l1b_sby_prove_abc_pdr:PROVEN | - | 缺失 | 缺失 | 33.38 | - |
| `A/hidden_sim/sim_h4/r1/D` | 5 | `缺失` | `carry_select_precompute` | l0_lint:PROVEN,l1b_sby_prove_abc_pdr:PROVEN | - | 缺失 | 缺失 | 41.15 | - |
| `A/hidden_sim/sim_h4/r1/V23` | 1 | `gold` | `cmp_sub_fusion` | l0_lint:PROVEN,l1b_sby_prove_abc_pdr:PROVEN | - | 1 | 2246/894 | 6.17 |  |
| `A/hidden_sim/sim_h4/r1/V23` | 2 | `gold` | `cond_arith_refactor` | l0_lint:PROVEN,l1b_sby_prove_abc_pdr:PROVEN | - | 1 | 4575/1828 | 11.40 |  |
| `A/hidden_sim/sim_h4/r1/V23` | 3 | `r1_58b75dd5` | `state_reg_pruning` | l0_lint:PROVEN,l1b_sby_prove_abc_pdr:PROVEN | - | 1 | 6990/2691 | 16.81 | patience_exhausted(no_improve_streak=2) |
| `A/hidden_sim/sim_h4/r2/D` | 1 | `缺失` | `cmp_sub_fusion` | l0_lint:PROVEN,l1b_sby_prove_abc_pdr:PROVEN | - | 缺失 | 缺失 | 6.67 | - |
| `A/hidden_sim/sim_h4/r2/D` | 2 | `缺失` | `carry_chain_prefix_tree` | l0_lint:PROVEN,l1b_sby_prove_abc_pdr:PROVEN | - | 缺失 | 缺失 | 14.97 | - |
| `A/hidden_sim/sim_h4/r2/D` | 3 | `缺失` | `control_data_decouple` | l0_lint:PROVEN,l1b_sby_prove_abc_pdr:PROVEN | - | 缺失 | 缺失 | 20.40 | - |
| `A/hidden_sim/sim_h4/r2/D` | 4 | `缺失` | `counterexample` | 缺失 | SEQ_NEQ | 缺失 | 缺失 | 缺失 | - |
| `A/hidden_sim/sim_h4/r2/D` | 4 | `缺失` | `state_reg_pruning` | l0_lint:PROVEN,l1b_sby_prove_abc_pdr:PROVEN | - | 缺失 | 缺失 | 29.01 | - |
| `A/hidden_sim/sim_h4/r2/D` | 5 | `缺失` | `carry_select_precompute` | l0_lint:PROVEN,l1b_sby_prove_abc_pdr:PROVEN | - | 缺失 | 缺失 | 35.41 | - |
| `A/hidden_sim/sim_h4/r2/V23` | 1 | `gold` | `cmp_sub_fusion` | l0_lint:PROVEN,l1b_sby_prove_abc_pdr:PROVEN | - | 1 | 2246/832 | 6.33 |  |
| `A/hidden_sim/sim_h4/r2/V23` | 2 | `gold` | `cond_arith_refactor` | l0_lint:PROVEN,l1b_sby_prove_abc_pdr:PROVEN | - | 1 | 4575/1624 | 11.47 |  |
| `A/hidden_sim/sim_h4/r2/V23` | 3 | `r2_390ecc93` | `state_reg_pruning` | l0_lint:PROVEN,l1b_sby_prove_abc_pdr:PROVEN | - | 1 | 6978/2504 | 16.70 | patience_exhausted(no_improve_streak=2) |
| `A/public/case1/r1/D` | 1 | `缺失` | `mux_tree_restructure` | l0_lint:PROVEN,l1_comb_fraig:PROVEN | - | 缺失 | 缺失 | 6.11 | - |
| `A/public/case1/r1/D` | 2 | `缺失` | `safe_equiv_cleanup` | l0_lint:PROVEN,l1_comb_fraig:PROVEN | - | 缺失 | 缺失 | 9.86 | - |
| `A/public/case1/r1/D` | 3 | `缺失` | `boolean_algebra_simplify` | l0_lint:PROVEN,l1_comb_fraig:PROVEN | - | 缺失 | 缺失 | 14.44 | - |
| `A/public/case1/r1/D` | 4 | `缺失` | `bitwidth_pruning` | l0_lint:PROVEN,l1_comb_fraig:PROVEN | - | 缺失 | 缺失 | 18.87 | - |
| `A/public/case1/r1/V23` | 1 | `gold` | `mux_tree_restructure` | l0_lint:PROVEN,l1_comb_fraig:PROVEN | - | 1 | 2413/778 | 5.23 |  |
| `A/public/case1/r1/V23` | 2 | `gold` | `safe_equiv_cleanup` | l0_lint:PROVEN,l1_comb_fraig:PROVEN | - | 1 | 4900/1717 | 9.73 |  |
| `A/public/case1/r1/V23` | 3 | `gold` | `resource_sharing_cse` | l0_lint:PROVEN,l1_comb_fraig:PROVEN | - | 1 | 7437/2191 | 13.28 |  |
| `A/public/case1/r1/V23` | 4 | `r3_4ea1d4fa` | `boolean_algebra_simplify` | l0_lint:PROVEN,l1_comb_fraig:PROVEN | - | 1 | 9153/2879 | 17.31 | max_rounds_reached(4/4) |
| `A/public/case1/r2/D` | 1 | `缺失` | `mux_tree_restructure` | l0_lint:PROVEN,l1_comb_fraig:PROVEN | - | 缺失 | 缺失 | 5.78 | - |
| `A/public/case1/r2/D` | 2 | `缺失` | `counterexample` | 缺失 | COMB_NEQ | 缺失 | 缺失 | 缺失 | - |
| `A/public/case1/r2/D` | 2 | `缺失` | `counterexample` | 缺失 | COMB_NEQ | 缺失 | 缺失 | 缺失 | - |
| `A/public/case1/r2/D` | 2 | `缺失` | `safe_equiv_cleanup` | l0_lint:PROVEN,l1_comb_fraig:PROVEN | - | 缺失 | 缺失 | 14.43 | - |
| `A/public/case1/r2/D` | 3 | `缺失` | `resource_sharing_cse` | l0_lint:PROVEN,l1_comb_fraig:PROVEN | - | 缺失 | 缺失 | 19.47 | - |
| `A/public/case1/r2/D` | 4 | `缺失` | `cond_arith_refactor` | l0_lint:PROVEN,l1_comb_fraig:PROVEN | - | 缺失 | 缺失 | 22.51 | - |
| `A/public/case1/r2/V23` | 1 | `gold` | `mux_tree_restructure` | l0_lint:PROVEN,l1_comb_fraig:PROVEN | - | 1 | 2413/932 | 5.55 |  |
| `A/public/case1/r2/V23` | 2 | `gold` | `safe_equiv_cleanup` | l0_lint:PROVEN,l1_comb_fraig:PROVEN | - | 1 | 4900/1720 | 9.62 |  |
| `A/public/case1/r2/V23` | 3 | `r2_2b1be44c` | `resource_sharing_cse` | l0_lint:PROVEN,l1_comb_fraig:PROVEN | - | 1 | 7015/2773 | 14.02 |  |
| `A/public/case1/r2/V23` | 4 | `r3_2d71118f` | `cond_arith_refactor` | l0_lint:PROVEN,l1_comb_fraig:PROVEN | - | 1 | 9500/4351 | 19.64 | max_rounds_reached(4/4) |
| `A/public/case2/r1/D` | 1 | `缺失` | `counterexample` | 缺失 | X_STATE_MISMATCH | 缺失 | 缺失 | 缺失 | - |
| `A/public/case2/r1/D` | 1 | `缺失` | `control_data_decouple` | l0_lint:PROVEN,l1_comb_4state:PROVEN | - | 缺失 | 缺失 | 7.90 | - |
| `A/public/case2/r1/D` | 2 | `缺失` | `counterexample` | 缺失 | X_STATE_MISMATCH | 缺失 | 缺失 | 缺失 | - |
| `A/public/case2/r1/D` | 2 | `缺失` | `safe_equiv_cleanup` | l0_lint:PROVEN,l1_comb_4state:PROVEN | - | 缺失 | 缺失 | 14.13 | - |
| `A/public/case2/r1/D` | 3 | `缺失` | `carry_chain_prefix_tree` | l0_lint:PROVEN,l1_comb_4state:PROVEN | - | 缺失 | 缺失 | 19.77 | - |
| `A/public/case2/r1/D` | 4 | `缺失` | `carry_select_precompute` | l0_lint:PROVEN,l1_comb_4state:PROVEN | - | 缺失 | 缺失 | 25.87 | - |
| `A/public/case2/r1/V23` | 1 | `gold` | `control_data_decouple` | l0_lint:PROVEN,l1_comb_4state:PROVEN,l2_sim:SIM_PASS | - | 1 | 2024/818 | 6.53 |  |
| `A/public/case2/r1/V23` | 2 | `缺失` | `counterexample` | l0_lint:PROVEN,l1_comb_4state:FAIL | X_STATE_MISMATCH | 缺失 | 缺失 | 缺失 | - |
| `A/public/case2/r1/V23` | 2 | `gold` | `safe_equiv_cleanup` | l0_lint:PROVEN,l1_comb_4state:PROVEN,l2_sim:SIM_PASS | - | 2 | 6775/2602 | 20.96 |  |
| `A/public/case2/r1/V23` | 3 | `缺失` | `counterexample` | l0_lint:PROVEN,l1_comb_4state:FAIL | X_STATE_MISMATCH | 缺失 | 缺失 | 缺失 | - |
| `A/public/case2/r1/V23` | 3 | `缺失` | `counterexample` | l0_lint:PROVEN,l1_comb_4state:FAIL | X_STATE_MISMATCH | 缺失 | 缺失 | 缺失 | - |
| `A/public/case2/r1/V23` | 3 | `gold` | `carry_select_precompute` | l0_lint:PROVEN,l1_comb_4state:PROVEN,l2_sim:SIM_PASS | - | 3 | 13923/4299 | 36.16 | patience_exhausted(no_improve_streak=2) |
| `A/public/case2/r2/D` | 1 | `缺失` | `counterexample` | 缺失 | X_STATE_MISMATCH | 缺失 | 缺失 | 缺失 | - |
| `A/public/case2/r2/D` | 1 | `缺失` | `control_data_decouple` | l0_lint:PROVEN,l1_comb_4state:PROVEN | - | 缺失 | 缺失 | 15.14 | - |
| `A/public/case2/r2/D` | 2 | `缺失` | `counterexample` | 缺失 | X_STATE_MISMATCH | 缺失 | 缺失 | 缺失 | - |
| `A/public/case2/r2/D` | 2 | `缺失` | `safe_equiv_cleanup` | l0_lint:PROVEN,l1_comb_4state:PROVEN | - | 缺失 | 缺失 | 22.06 | - |
| `A/public/case2/r2/D` | 3 | `缺失` | `carry_chain_prefix_tree` | l0_lint:PROVEN,l1_comb_4state:PROVEN | - | 缺失 | 缺失 | 27.89 | - |
| `A/public/case2/r2/D` | 4 | `缺失` | `carry_select_precompute` | l0_lint:PROVEN,l1_comb_4state:PROVEN | - | 缺失 | 缺失 | 39.05 | - |
| `A/public/case2/r2/V23` | 1 | `缺失` | `counterexample` | l0_lint:PROVEN,l1_comb_4state:FAIL | X_STATE_MISMATCH | 缺失 | 缺失 | 缺失 | - |
| `A/public/case2/r2/V23` | 1 | `gold` | `control_data_decouple` | l0_lint:PROVEN,l1_comb_4state:PROVEN,l2_sim:SIM_PASS | - | 2 | 4219/1158 | 8.81 |  |
| `A/public/case2/r2/V23` | 2 | `缺失` | `counterexample` | l0_lint:PROVEN,l1_comb_4state:FAIL | X_STATE_MISMATCH | 缺失 | 缺失 | 缺失 | - |
| `A/public/case2/r2/V23` | 2 | `gold` | `safe_equiv_cleanup` | l0_lint:PROVEN,l1_comb_4state:PROVEN,l2_sim:SIM_PASS | - | 2 | 8410/2274 | 16.33 |  |
| `A/public/case2/r2/V23` | 3 | `r2_98dad822` | `carry_chain_prefix_tree` | l0_lint:PROVEN,l1_comb_4state:PROVEN,l2_sim:SIM_PASS | - | 1 | 10669/3667 | 22.79 | patience_exhausted(no_improve_streak=2) |
| `A/public/case3/r1/D` | 1 | `缺失` | `cmp_sub_fusion` | l0_lint:PROVEN,l1_comb_fraig:PROVEN | - | 缺失 | 缺失 | 7.37 | - |
| `A/public/case3/r1/D` | 2 | `缺失` | `counterexample` | 缺失 | COMB_NEQ | 缺失 | 缺失 | 缺失 | - |
| `A/public/case3/r1/D` | 2 | `缺失` | `carry_chain_prefix_tree` | l0_lint:PROVEN,l1_comb_fraig:PROVEN | - | 缺失 | 缺失 | 16.42 | - |
| `A/public/case3/r1/D` | 3 | `缺失` | `counterexample` | 缺失 | COMB_NEQ | 缺失 | 缺失 | 缺失 | - |
| `A/public/case3/r1/D` | 3 | `缺失` | `pareto_repair_delay` | l0_lint:PROVEN,l1_comb_fraig:PROVEN | - | 缺失 | 缺失 | 24.91 | - |
| `A/public/case3/r1/D` | 4 | `缺失` | `counterexample` | 缺失 | COMB_NEQ | 缺失 | 缺失 | 缺失 | - |
| `A/public/case3/r1/D` | 4 | `缺失` | `pareto_repair_area` | l0_lint:PROVEN,l1_comb_fraig:FAIL | - | 缺失 | 缺失 | 34.17 | - |
| `A/public/case3/r1/V23` | 1 | `gold` | `cond_arith_refactor` | l0_lint:PROVEN,l1_comb_fraig:PROVEN,l2_sim:SIM_PASS | - | 1 | 2082/562 | 6.69 |  |
| `A/public/case3/r1/V23` | 2 | `gold` | `cmp_sub_fusion` | l0_lint:PROVEN,l1_comb_fraig:PROVEN,l2_sim:SIM_PASS | - | 1 | 4211/1249 | 11.23 |  |
| `A/public/case3/r1/V23` | 3 | `r2_663c3700` | `resource_sharing_cse` | l0_lint:PROVEN,l1_comb_fraig:PROVEN,l2_sim:SIM_PASS | - | 1 | 6423/2176 | 16.60 |  |
| `A/public/case3/r1/V23` | 4 | `缺失` | `counterexample` | l0_lint:PROVEN,l1_comb_fraig:FAIL | COMB_NEQ | 缺失 | 缺失 | 缺失 | - |
| `A/public/case3/r1/V23` | 4 | `r2_663c3700` | `carry_chain_prefix_tree` | l0_lint:PROVEN,l1_comb_fraig:PROVEN,l2_sim:SIM_PASS | - | 2 | 11742/4101 | 26.47 | max_rounds_reached(4/4) |
| `A/public/case3/r2/D` | 1 | `缺失` | `cmp_sub_fusion` | l0_lint:PROVEN,l1_comb_fraig:PROVEN | - | 缺失 | 缺失 | 7.10 | - |
| `A/public/case3/r2/D` | 2 | `缺失` | `counterexample` | 缺失 | SYNTAX_ERROR | 缺失 | 缺失 | 缺失 | - |
| `A/public/case3/r2/D` | 2 | `缺失` | `carry_chain_prefix_tree` | l0_lint:PROVEN,l1_comb_fraig:PROVEN | - | 缺失 | 缺失 | 17.00 | - |
| `A/public/case3/r2/D` | 3 | `缺失` | `counterexample` | 缺失 | COMB_NEQ | 缺失 | 缺失 | 缺失 | - |
| `A/public/case3/r2/D` | 3 | `缺失` | `cond_arith_refactor` | l0_lint:PROVEN,l1_comb_fraig:PROVEN | - | 缺失 | 缺失 | 22.96 | - |
| `A/public/case3/r2/D` | 4 | `缺失` | `counterexample` | 缺失 | SYNTAX_ERROR | 缺失 | 缺失 | 缺失 | - |
| `A/public/case3/r2/D` | 4 | `缺失` | `counterexample` | 缺失 | COMB_NEQ | 缺失 | 缺失 | 缺失 | - |
| `A/public/case3/r2/D` | 4 | `缺失` | `carry_select_precompute` | l0_lint:PROVEN,l1_comb_fraig:PROVEN | - | 缺失 | 缺失 | 32.59 | - |
| `A/public/case3/r2/V23` | 1 | `gold` | `cond_arith_refactor` | l0_lint:PROVEN,l1_comb_fraig:PROVEN,l2_sim:SIM_PASS | - | 1 | 2082/626 | 7.08 |  |
| `A/public/case3/r2/V23` | 2 | `缺失` | `counterexample` | l0_lint:PROVEN,l1_comb_fraig:PROVEN,l2_sim:FAIL | X_STATE_MISMATCH | 缺失 | 缺失 | 缺失 | - |
| `A/public/case3/r2/V23` | 2 | `gold` | `cmp_sub_fusion` | l0_lint:PROVEN,l1_comb_fraig:PROVEN,l2_sim:SIM_PASS | - | 1 | 4208/1328 | 12.67 |  |
| `A/public/case3/r2/V23` | 3 | `缺失` | `counterexample` | l0_lint:PROVEN,l1_comb_fraig:FAIL | COMB_NEQ | 缺失 | 缺失 | 缺失 | - |
| `A/public/case3/r2/V23` | 3 | `缺失` | `counterexample` | l0_lint:PROVEN,l1_comb_fraig:FAIL | COMB_NEQ | 缺失 | 缺失 | 缺失 | - |
| `A/public/case3/r2/V23` | 3 | `gold` | `resource_sharing_cse` | l0_lint:PROVEN,l1_comb_fraig:FAIL | - | 2 | 8420/2157 | 17.37 | patience_exhausted(no_improve_streak=2) |
| `A/public/case4/r1/D` | 1 | `缺失` | `shared_mux` | l0_lint:PROVEN,l1_comb_fraig:PROVEN | - | 缺失 | 缺失 | 3.43 | - |
| `A/public/case4/r1/D` | 2 | `缺失` | `shared_xor` | l0_lint:PROVEN,l1_comb_fraig:PROVEN | - | 缺失 | 缺失 | 5.45 | - |
| `A/public/case4/r1/D` | 3 | `缺失` | `counterexample` | 缺失 | COMB_NEQ | 缺失 | 缺失 | 缺失 | - |
| `A/public/case4/r1/D` | 3 | `缺失` | `counterexample` | 缺失 | COMB_NEQ | 缺失 | 缺失 | 缺失 | - |
| `A/public/case4/r1/D` | 3 | `缺失` | `counterexample` | 缺失 | COMB_NEQ | 缺失 | 缺失 | 缺失 | - |
| `A/public/case4/r1/D` | 3 | `缺失` | `carry_chain_prefix_tree` | l0_lint:PROVEN,l1_comb_fraig:FAIL | - | 缺失 | 缺失 | 18.80 | - |
| `A/public/case4/r1/D` | 4 | `缺失` | `counterexample` | 缺失 | COMB_NEQ | 缺失 | 缺失 | 缺失 | - |
| `A/public/case4/r1/D` | 4 | `缺失` | `counterexample` | 缺失 | COMB_NEQ | 缺失 | 缺失 | 缺失 | - |
| `A/public/case4/r1/D` | 4 | `缺失` | `counterexample` | 缺失 | COMB_NEQ | 缺失 | 缺失 | 缺失 | - |
| `A/public/case4/r1/D` | 4 | `缺失` | `carry_select_precompute` | l0_lint:PROVEN,l1_comb_fraig:FAIL | - | 缺失 | 缺失 | 30.29 | - |
| `A/public/case4/r1/D` | 5 | `缺失` | `counterexample` | 缺失 | COMB_NEQ | 缺失 | 缺失 | 缺失 | - |
| `A/public/case4/r1/D` | 5 | `缺失` | `counterexample` | 缺失 | COMB_NEQ | 缺失 | 缺失 | 缺失 | - |
| `A/public/case4/r1/D` | 5 | `缺失` | `counterexample` | 缺失 | COMB_NEQ | 缺失 | 缺失 | 缺失 | - |
| `A/public/case4/r1/D` | 5 | `缺失` | `cmp_sub_fusion` | l0_lint:PROVEN,l1_comb_fraig:FAIL | - | 缺失 | 缺失 | 47.55 | - |
| `A/public/case4/r1/V23` | 1 | `gold` | `shared_mux` | l0_lint:PROVEN,l1_comb_fraig:PROVEN | - | 0 | 0/0 | 3.38 |  |
| `A/public/case4/r1/V23` | 2 | `gold` | `shared_xor` | l0_lint:PROVEN,l1_comb_fraig:PROVEN | - | 0 | 0/0 | 5.42 |  |
| `A/public/case4/r1/V23` | 3 | `r2_49d95f3b` | `critical_path_polish` | l0_lint:PROVEN,l1_comb_fraig:PROVEN | - | 1 | 3263/2213 | 12.76 | polish_no_gain |
| `A/public/case4/r2/D` | 1 | `缺失` | `shared_mux` | l0_lint:PROVEN,l1_comb_fraig:PROVEN | - | 缺失 | 缺失 | 3.42 | - |
| `A/public/case4/r2/D` | 2 | `缺失` | `shared_xor` | l0_lint:PROVEN,l1_comb_fraig:PROVEN | - | 缺失 | 缺失 | 5.43 | - |
| `A/public/case4/r2/D` | 3 | `缺失` | `carry_chain_prefix_tree` | l0_lint:PROVEN,l1_comb_fraig:PROVEN | - | 缺失 | 缺失 | 12.71 | - |
| `A/public/case4/r2/D` | 4 | `缺失` | `carry_select_precompute` | l0_lint:PROVEN,l1_comb_fraig:PROVEN | - | 缺失 | 缺失 | 19.61 | - |
| `A/public/case4/r2/D` | 5 | `缺失` | `counterexample` | 缺失 | COMB_NEQ | 缺失 | 缺失 | 缺失 | - |
| `A/public/case4/r2/D` | 5 | `缺失` | `counterexample` | 缺失 | COMB_NEQ | 缺失 | 缺失 | 缺失 | - |
| `A/public/case4/r2/D` | 5 | `缺失` | `counterexample` | 缺失 | COMB_NEQ | 缺失 | 缺失 | 缺失 | - |
| `A/public/case4/r2/D` | 5 | `缺失` | `cmp_sub_fusion` | l0_lint:PROVEN,l1_comb_fraig:FAIL | - | 缺失 | 缺失 | 31.33 | - |
| `A/public/case4/r2/V23` | 1 | `gold` | `shared_mux` | l0_lint:PROVEN,l1_comb_fraig:PROVEN | - | 0 | 0/0 | 3.28 |  |
| `A/public/case4/r2/V23` | 2 | `gold` | `shared_xor` | l0_lint:PROVEN,l1_comb_fraig:PROVEN | - | 0 | 0/0 | 5.25 |  |
| `A/public/case4/r2/V23` | 3 | `r2_49d95f3b` | `critical_path_polish` | l0_lint:PROVEN,l1_comb_fraig:PROVEN | - | 1 | 3263/2290 | 12.53 | polish_no_gain |
| `A/public/case5/r1/D` | 1 | `缺失` | `state_reg_pruning` | l0_lint:PROVEN,l1a_clk2ff_bmc:BOUNDED_PASS,l1b_sby_prove_abc_pdr:PROVEN | - | 缺失 | 缺失 | 5.80 | - |
| `A/public/case5/r1/D` | 2 | `缺失` | `carry_chain_prefix_tree` | l0_lint:PROVEN,l1a_clk2ff_bmc:BOUNDED_PASS,l1b_sby_prove_abc_pdr:PROVEN | - | 缺失 | 缺失 | 11.17 | - |
| `A/public/case5/r1/D` | 3 | `缺失` | `fsm_encoding_opt` | l0_lint:PROVEN,l1a_clk2ff_bmc:BOUNDED_PASS,l1b_sby_prove_abc_pdr:PROVEN | - | 缺失 | 缺失 | 15.97 | - |
| `A/public/case5/r1/D` | 3 | `缺失` | `fsm_encoding_opt` | l0_lint:PROVEN,l1a_clk2ff_bmc:BOUNDED_PASS,l1b_sby_prove_abc_pdr:PROVEN | - | 缺失 | 缺失 | 20.20 | - |
| `A/public/case5/r1/D` | 4 | `缺失` | `resource_sharing_cse` | l0_lint:PROVEN,l1a_clk2ff_bmc:BOUNDED_PASS,l1b_sby_prove_abc_pdr:PROVEN | - | 缺失 | 缺失 | 25.05 | - |
| `A/public/case5/r1/D` | 5 | `缺失` | `carry_select_precompute` | l0_lint:PROVEN,l1a_clk2ff_bmc:BOUNDED_PASS,l1b_sby_prove_abc_pdr:PROVEN | - | 缺失 | 缺失 | 30.61 | - |
| `A/public/case5/r1/V23` | 1 | `gold` | `resource_sharing_cse` | l0_lint:PROVEN,l1a_clk2ff_bmc:BOUNDED_PASS,l1b_sby_prove_abc_pdr:PROVEN | - | 1 | 2132/640 | 5.56 |  |
| `A/public/case5/r1/V23` | 2 | `gold` | `control_data_decouple` | l0_lint:PROVEN,l1a_clk2ff_bmc:BOUNDED_PASS,l1b_sby_prove_abc_pdr:PROVEN | - | 1 | 4332/1313 | 10.14 |  |
| `A/public/case5/r1/V23` | 2 | `gold` | `control_data_decouple` | l0_lint:PROVEN,l1a_clk2ff_bmc:BOUNDED_PASS,l1b_sby_prove_abc_pdr:PROVEN | - | 2 | 6695/2036 | 14.62 |  |
| `A/public/case5/r1/V23` | 3 | `gold` | `state_reg_pruning` | l0_lint:PROVEN,l1a_clk2ff_bmc:BOUNDED_PASS,l1b_sby_prove_abc_pdr:PROVEN | - | 1 | 9043/2666 | 19.19 |  |
| `A/public/case5/r1/V23` | 3 | `gold` | `state_reg_pruning` | l0_lint:PROVEN,l1a_clk2ff_bmc:BOUNDED_PASS,l1b_sby_prove_abc_pdr:PROVEN | - | 2 | 11553/3330 | 23.87 | patience_exhausted(no_improve_streak=2) |
| `A/public/case5/r2/D` | 1 | `缺失` | `state_reg_pruning` | l0_lint:PROVEN,l1a_clk2ff_bmc:BOUNDED_PASS,l1b_sby_prove_abc_pdr:PROVEN | - | 缺失 | 缺失 | 5.41 | - |
| `A/public/case5/r2/D` | 2 | `缺失` | `counterexample` | 缺失 | SEQ_NEQ | 缺失 | 缺失 | 缺失 | - |
| `A/public/case5/r2/D` | 2 | `缺失` | `carry_chain_prefix_tree` | l0_lint:PROVEN,l1a_clk2ff_bmc:BOUNDED_PASS,l1b_sby_prove_abc_pdr:PROVEN | - | 缺失 | 缺失 | 13.76 | - |
| `A/public/case5/r2/D` | 3 | `缺失` | `fsm_encoding_opt` | l0_lint:PROVEN,l1a_clk2ff_bmc:BOUNDED_PASS,l1b_sby_prove_abc_pdr:PROVEN | - | 缺失 | 缺失 | 18.62 | - |
| `A/public/case5/r2/D` | 4 | `缺失` | `counterexample` | 缺失 | SEQ_NEQ | 缺失 | 缺失 | 缺失 | - |
| `A/public/case5/r2/D` | 4 | `缺失` | `carry_select_precompute` | l0_lint:PROVEN,l1a_clk2ff_bmc:BOUNDED_PASS,l1b_sby_prove_abc_pdr:PROVEN | - | 缺失 | 缺失 | 25.99 | - |
| `A/public/case5/r2/D` | 5 | `缺失` | `resource_sharing_cse` | l0_lint:PROVEN,l1a_clk2ff_bmc:BOUNDED_PASS,l1b_sby_prove_abc_pdr:PROVEN | - | 缺失 | 缺失 | 30.34 | - |
| `A/public/case5/r2/D` | 5 | `缺失` | `resource_sharing_cse` | l0_lint:PROVEN,l1a_clk2ff_bmc:BOUNDED_PASS,l1b_sby_prove_abc_pdr:PROVEN | - | 缺失 | 缺失 | 35.09 | - |
| `A/public/case5/r2/V23` | 1 | `gold` | `resource_sharing_cse` | l0_lint:PROVEN,l1a_clk2ff_bmc:BOUNDED_PASS,l1b_sby_prove_abc_pdr:PROVEN | - | 1 | 2132/706 | 5.79 |  |
| `A/public/case5/r2/V23` | 2 | `gold` | `control_data_decouple` | l0_lint:PROVEN,l1a_clk2ff_bmc:BOUNDED_PASS,l1b_sby_prove_abc_pdr:PROVEN | - | 1 | 4332/1490 | 10.67 |  |
| `A/public/case5/r2/V23` | 2 | `gold` | `control_data_decouple` | l0_lint:PROVEN,l1a_clk2ff_bmc:BOUNDED_PASS,l1b_sby_prove_abc_pdr:PROVEN | - | 2 | 6694/2135 | 15.06 |  |
| `A/public/case5/r2/V23` | 3 | `r2_f8826019` | `state_reg_pruning` | l0_lint:PROVEN,l1a_clk2ff_bmc:BOUNDED_PASS,l1b_sby_prove_abc_pdr:PROVEN | - | 1 | 8979/2795 | 19.89 |  |
| `A/public/case5/r2/V23` | 4 | `gold` | `fsm_encoding_opt` | l0_lint:PROVEN,l1a_clk2ff_bmc:BOUNDED_PASS,l1b_sby_prove_abc_pdr:PROVEN | - | 1 | 11386/3514 | 24.80 | patience_exhausted(no_improve_streak=2) |
| `A/public/case6/r1/D` | 1 | `缺失` | `counterexample` | 缺失 | SEQ_NEQ | 缺失 | 缺失 | 缺失 | - |
| `A/public/case6/r1/D` | 1 | `缺失` | `state_reg_pruning` | l0_lint:PROVEN,l1_seq_4state_bmc:BOUNDED_PASS,l2_sim:SIM_PASS | - | 缺失 | 缺失 | 13.26 | - |
| `A/public/case6/r1/D` | 2 | `缺失` | `counterexample` | 缺失 | X_STATE_MISMATCH | 缺失 | 缺失 | 缺失 | - |
| `A/public/case6/r1/D` | 2 | `缺失` | `counterexample` | 缺失 | X_STATE_MISMATCH | 缺失 | 缺失 | 缺失 | - |
| `A/public/case6/r1/D` | 2 | `缺失` | `counterexample` | 缺失 | X_STATE_MISMATCH | 缺失 | 缺失 | 缺失 | - |
| `A/public/case6/r1/D` | 2 | `缺失` | `mux_tree_restructure` | l0_lint:PROVEN,l1_seq_4state_bmc:FAIL | - | 缺失 | 缺失 | 24.43 | - |
| `A/public/case6/r1/D` | 3 | `缺失` | `fsm_encoding_opt` | l0_lint:PROVEN,l1_seq_4state_bmc:BOUNDED_PASS,l2_sim:SIM_PASS | - | 缺失 | 缺失 | 30.41 | - |
| `A/public/case6/r1/D` | 4 | `缺失` | `resource_sharing_cse` | l0_lint:PROVEN,l1_seq_4state_bmc:BOUNDED_PASS,l2_sim:SIM_PASS | - | 缺失 | 缺失 | 35.95 | - |
| `A/public/case6/r1/D` | 5 | `缺失` | `counterexample` | 缺失 | X_STATE_MISMATCH | 缺失 | 缺失 | 缺失 | - |
| `A/public/case6/r1/D` | 5 | `缺失` | `cond_arith_refactor` | l0_lint:PROVEN,l1_seq_4state_bmc:BOUNDED_PASS,l2_sim:SIM_PASS | - | 缺失 | 缺失 | 44.76 | - |
| `A/public/case6/r1/V23` | 1 | `缺失` | `counterexample` | l0_lint:PROVEN,l1_seq_4state_bmc:FAIL | X_STATE_MISMATCH | 缺失 | 缺失 | 缺失 | - |
| `A/public/case6/r1/V23` | 1 | `缺失` | `counterexample` | l0_lint:PROVEN,l1_seq_4state_bmc:FAIL | X_STATE_MISMATCH | 缺失 | 缺失 | 缺失 | - |
| `A/public/case6/r1/V23` | 1 | `缺失` | `counterexample` | l0_lint:PROVEN,l1_seq_4state_bmc:FAIL | X_STATE_MISMATCH | 缺失 | 缺失 | 缺失 | - |
| `A/public/case6/r1/V23` | 1 | `gold` | `state_reg_pruning` | l0_lint:PROVEN,l1_seq_4state_bmc:FAIL | - | 3 | 7162/1784 | 11.43 |  |
| `A/public/case6/r1/V23` | 2 | `缺失` | `counterexample` | l0_lint:PROVEN,l1_seq_4state_bmc:FAIL | X_STATE_MISMATCH | 缺失 | 缺失 | 缺失 | - |
| `A/public/case6/r1/V23` | 2 | `缺失` | `counterexample` | l0_lint:PROVEN,l1_seq_4state_bmc:FAIL | X_STATE_MISMATCH | 缺失 | 缺失 | 缺失 | - |
| `A/public/case6/r1/V23` | 2 | `缺失` | `counterexample` | l0_lint:PROVEN,l1_seq_4state_bmc:FAIL | X_STATE_MISMATCH | 缺失 | 缺失 | 缺失 | - |
| `A/public/case6/r1/V23` | 2 | `gold` | `mux_tree_restructure` | l0_lint:PROVEN,l1_seq_4state_bmc:FAIL | - | 3 | 13631/3259 | 25.82 |  |
| `A/public/case6/r1/V23` | 3 | `gold` | `fsm_encoding_opt` | l0_lint:PROVEN,l1_seq_4state_bmc:BOUNDED_PASS,l2_sim:SIM_PASS | - | 1 | 15772/3986 | 32.56 |  |
| `A/public/case6/r1/V23` | 4 | `缺失` | `counterexample` | l0_lint:PROVEN,l1_seq_4state_bmc:FAIL | X_STATE_MISMATCH | 缺失 | 缺失 | 缺失 | - |
| `A/public/case6/r1/V23` | 4 | `缺失` | `counterexample` | l0_lint:PROVEN,l1_seq_4state_bmc:FAIL | X_STATE_MISMATCH | 缺失 | 缺失 | 缺失 | - |
| `A/public/case6/r1/V23` | 4 | `缺失` | `counterexample` | l0_lint:PROVEN,l1_seq_4state_bmc:FAIL | X_STATE_MISMATCH | 缺失 | 缺失 | 缺失 | - |
| `A/public/case6/r1/V23` | 4 | `gold` | `control_data_decouple` | l0_lint:PROVEN,l1_seq_4state_bmc:FAIL | - | 3 | 22974/6420 | 45.16 |  |
| `A/public/case6/r1/V23` | 5 | `缺失` | `counterexample` | l0_lint:PROVEN,l1_seq_4state_bmc:FAIL | X_STATE_MISMATCH | 缺失 | 缺失 | 缺失 | - |
| `A/public/case6/r1/V23` | 5 | `gold` | `carry_chain_prefix_tree` | l0_lint:PROVEN,l1_seq_4state_bmc:BOUNDED_PASS,l2_sim:SIM_PASS | - | 2 | 27696/8207 | 58.26 | max_rounds_reached(5/5) |
| `A/public/case6/r2/D` | 1 | `缺失` | `counterexample` | 缺失 | X_STATE_MISMATCH | 缺失 | 缺失 | 缺失 | - |
| `A/public/case6/r2/D` | 1 | `缺失` | `state_reg_pruning` | l0_lint:PROVEN,l1_seq_4state_bmc:BOUNDED_PASS,l2_sim:SIM_PASS | - | 缺失 | 缺失 | 10.97 | - |
| `A/public/case6/r2/D` | 2 | `缺失` | `mux_tree_restructure` | l0_lint:PROVEN,l1_seq_4state_bmc:BOUNDED_PASS,l2_sim:SIM_PASS | - | 缺失 | 缺失 | 17.53 | - |
| `A/public/case6/r2/D` | 3 | `缺失` | `counterexample` | 缺失 | X_STATE_MISMATCH | 缺失 | 缺失 | 缺失 | - |
| `A/public/case6/r2/D` | 3 | `缺失` | `fsm_encoding_opt` | l0_lint:PROVEN,l1_seq_4state_bmc:BOUNDED_PASS,l2_sim:SIM_PASS | - | 缺失 | 缺失 | 28.50 | - |
| `A/public/case6/r2/D` | 4 | `缺失` | `counterexample` | 缺失 | SEQ_NEQ | 缺失 | 缺失 | 缺失 | - |
| `A/public/case6/r2/D` | 4 | `缺失` | `resource_sharing_cse` | l0_lint:PROVEN,l1_seq_4state_bmc:BOUNDED_PASS,l2_sim:FAIL | - | 缺失 | 缺失 | 41.58 | - |
| `A/public/case6/r2/D` | 5 | `缺失` | `counterexample` | 缺失 | SYNTAX_ERROR | 缺失 | 缺失 | 缺失 | - |
| `A/public/case6/r2/D` | 5 | `缺失` | `carry_chain_prefix_tree` | l0_lint:PROVEN,l1_seq_4state_bmc:BOUNDED_PASS,l2_sim:SIM_PASS | - | 缺失 | 缺失 | 50.19 | - |
| `A/public/case6/r2/V23` | 1 | `缺失` | `counterexample` | l0_lint:PROVEN,l1_seq_4state_bmc:FAIL | X_STATE_MISMATCH | 缺失 | 缺失 | 缺失 | - |
| `A/public/case6/r2/V23` | 1 | `gold` | `state_reg_pruning` | l0_lint:PROVEN,l1_seq_4state_bmc:BOUNDED_PASS,l2_sim:SIM_PASS | - | 2 | 4076/760 | 10.66 |  |
| `A/public/case6/r2/V23` | 2 | `缺失` | `counterexample` | l0_lint:FAIL | SYNTAX_ERROR | 缺失 | 缺失 | 缺失 | - |
| `A/public/case6/r2/V23` | 2 | `缺失` | `counterexample` | l0_lint:PROVEN,l1_seq_4state_bmc:FAIL | X_STATE_MISMATCH | 缺失 | 缺失 | 缺失 | - |
| `A/public/case6/r2/V23` | 2 | `缺失` | `counterexample` | l0_lint:PROVEN,l1_seq_4state_bmc:BOUNDED_PASS,l2_sim:FAIL | SEQ_NEQ | 缺失 | 缺失 | 缺失 | - |
| `A/public/case6/r2/V23` | 2 | `gold` | `mux_tree_restructure` | l0_lint:PROVEN,l1_seq_4state_bmc:BOUNDED_PASS,l2_sim:FAIL | - | 3 | 11293/2640 | 21.18 |  |
| `A/public/case6/r2/V23` | 3 | `缺失` | `counterexample` | l0_lint:PROVEN,l1_seq_4state_bmc:FAIL | X_STATE_MISMATCH | 缺失 | 缺失 | 缺失 | - |
| `A/public/case6/r2/V23` | 3 | `缺失` | `counterexample` | l0_lint:PROVEN,l1_seq_4state_bmc:FAIL | X_STATE_MISMATCH | 缺失 | 缺失 | 缺失 | - |
| `A/public/case6/r2/V23` | 3 | `缺失` | `counterexample` | l0_lint:PROVEN,l1_seq_4state_bmc:FAIL | X_STATE_MISMATCH | 缺失 | 缺失 | 缺失 | - |
| `A/public/case6/r2/V23` | 3 | `r1_cae5f7ed` | `fsm_encoding_opt` | l0_lint:PROVEN,l1_seq_4state_bmc:FAIL | - | 3 | 18008/4194 | 31.10 | patience_exhausted(no_improve_streak=2) |
| `A/public/case7/r1/D` | 1 | `缺失` | `presum_reset` | l0_lint:PROVEN,l1a_clk2ff_bmc:BOUNDED_PASS,l1b_sby_prove_smtbmc_bitwuzla:PROVEN | - | 缺失 | 缺失 | 9.70 | - |
| `A/public/case7/r1/D` | 2 | `缺失` | `presum_trim` | l0_lint:PROVEN,l1a_clk2ff_bmc:BOUNDED_PASS,l1b_sby_prove_smtbmc_bitwuzla:PROVEN | - | 缺失 | 缺失 | 12.86 | - |
| `A/public/case7/r1/D` | 3 | `缺失` | `presum_blocks` | l0_lint:PROVEN,l1a_clk2ff_bmc:BOUNDED_PASS,l1b_sby_prove_smtbmc_bitwuzla:PROVEN | - | 缺失 | 缺失 | 16.72 | - |
| `A/public/case7/r1/D` | 4 | `缺失` | `presum_blocks_trim` | l0_lint:PROVEN,l1a_clk2ff_bmc:BOUNDED_PASS,l1b_sby_prove_smtbmc_bitwuzla:PROVEN | - | 缺失 | 缺失 | 20.31 | - |
| `A/public/case7/r1/D` | 5 | `缺失` | `state_reg_pruning` | l0_lint:PROVEN,l1a_clk2ff_bmc:BOUNDED_PASS,l1b_sby_prove_smtbmc_bitwuzla:PROVEN | - | 缺失 | 缺失 | 41.03 | - |
| `A/public/case7/r1/D` | 6 | `缺失` | `control_data_decouple` | l0_lint:PROVEN,l1a_clk2ff_bmc:BOUNDED_PASS,l1b_sby_prove_smtbmc_bitwuzla:PROVEN | - | 缺失 | 缺失 | 48.06 | - |
| `A/public/case7/r1/V23` | 1 | `gold` | `presum_reset` | l0_lint:PROVEN,l1a_clk2ff_bmc:BOUNDED_PASS,l1b_sby_prove_smtbmc_bitwuzla:PROVEN | - | 0 | 0/0 | 9.53 |  |
| `A/public/case7/r1/V23` | 2 | `gold` | `presum_trim` | l0_lint:PROVEN,l1a_clk2ff_bmc:BOUNDED_PASS,l1b_sby_prove_smtbmc_bitwuzla:PROVEN | - | 0 | 0/0 | 12.58 |  |
| `A/public/case7/r1/V23` | 3 | `gold` | `presum_blocks` | l0_lint:PROVEN,l1a_clk2ff_bmc:BOUNDED_PASS,l1b_sby_prove_smtbmc_bitwuzla:PROVEN | - | 0 | 0/0 | 16.34 |  |
| `A/public/case7/r1/V23` | 4 | `gold` | `presum_blocks_trim` | l0_lint:PROVEN,l1a_clk2ff_bmc:BOUNDED_PASS,l1b_sby_prove_smtbmc_bitwuzla:PROVEN | - | 0 | 0/0 | 19.98 |  |
| `A/public/case7/r1/V23` | 5 | `r4_9b060005` | `critical_path_polish` | l0_lint:PROVEN,l1a_clk2ff_bmc:BOUNDED_PASS,l1b_sby_prove_smtbmc_bitwuzla:PROVEN | - | 1 | 5383/2877 | 29.77 | polish_no_gain |
| `A/public/case7/r2/D` | 1 | `缺失` | `presum_reset` | l0_lint:PROVEN,l1a_clk2ff_bmc:BOUNDED_PASS,l1b_sby_prove_smtbmc_bitwuzla:PROVEN | - | 缺失 | 缺失 | 9.37 | - |
| `A/public/case7/r2/D` | 2 | `缺失` | `presum_trim` | l0_lint:PROVEN,l1a_clk2ff_bmc:BOUNDED_PASS,l1b_sby_prove_smtbmc_bitwuzla:PROVEN | - | 缺失 | 缺失 | 12.35 | - |
| `A/public/case7/r2/D` | 3 | `缺失` | `presum_blocks` | l0_lint:PROVEN,l1a_clk2ff_bmc:BOUNDED_PASS,l1b_sby_prove_smtbmc_bitwuzla:PROVEN | - | 缺失 | 缺失 | 15.99 | - |
| `A/public/case7/r2/D` | 4 | `缺失` | `presum_blocks_trim` | l0_lint:PROVEN,l1a_clk2ff_bmc:BOUNDED_PASS,l1b_sby_prove_smtbmc_bitwuzla:PROVEN | - | 缺失 | 缺失 | 19.44 | - |
| `A/public/case7/r2/D` | 5 | `缺失` | `counterexample` | 缺失 | SEQ_NEQ | 缺失 | 缺失 | 缺失 | - |
| `A/public/case7/r2/D` | 5 | `缺失` | `counterexample` | 缺失 | SEQ_NEQ | 缺失 | 缺失 | 缺失 | - |
| `A/public/case7/r2/D` | 5 | `缺失` | `state_reg_pruning` | l0_lint:PROVEN,l1a_clk2ff_bmc:FAIL | - | 缺失 | 缺失 | 40.24 | - |
| `A/public/case7/r2/D` | 6 | `缺失` | `counterexample` | 缺失 | SEQ_NEQ | 缺失 | 缺失 | 缺失 | - |
| `A/public/case7/r2/D` | 6 | `缺失` | `counterexample` | 缺失 | SEQ_NEQ | 缺失 | 缺失 | 缺失 | - |
| `A/public/case7/r2/D` | 6 | `缺失` | `counterexample` | 缺失 | SEQ_NEQ | 缺失 | 缺失 | 缺失 | - |
| `A/public/case7/r2/D` | 6 | `缺失` | `carry_select_precompute` | l0_lint:PROVEN,l1a_clk2ff_bmc:BOUNDED_PASS,l1b_sby_prove_smtbmc_bitwuzla:FAIL | - | 缺失 | 缺失 | 53.08 | - |
| `A/public/case7/r2/V23` | 1 | `gold` | `presum_reset` | l0_lint:PROVEN,l1a_clk2ff_bmc:BOUNDED_PASS,l1b_sby_prove_smtbmc_bitwuzla:PROVEN | - | 0 | 0/0 | 9.15 |  |
| `A/public/case7/r2/V23` | 2 | `gold` | `presum_trim` | l0_lint:PROVEN,l1a_clk2ff_bmc:BOUNDED_PASS,l1b_sby_prove_smtbmc_bitwuzla:PROVEN | - | 0 | 0/0 | 12.10 |  |
| `A/public/case7/r2/V23` | 3 | `gold` | `presum_blocks` | l0_lint:PROVEN,l1a_clk2ff_bmc:BOUNDED_PASS,l1b_sby_prove_smtbmc_bitwuzla:PROVEN | - | 0 | 0/0 | 15.78 |  |
| `A/public/case7/r2/V23` | 4 | `gold` | `presum_blocks_trim` | l0_lint:PROVEN,l1a_clk2ff_bmc:BOUNDED_PASS,l1b_sby_prove_smtbmc_bitwuzla:PROVEN | - | 0 | 0/0 | 19.21 |  |
| `A/public/case7/r2/V23` | 5 | `缺失` | `counterexample` | l0_lint:PROVEN,l1a_clk2ff_bmc:BOUNDED_PASS,l1b_sby_prove_smtbmc_bitwuzla:FAIL | SEQ_NEQ | 缺失 | 缺失 | 缺失 | - |
| `A/public/case7/r2/V23` | 5 | `r4_9b060005` | `critical_path_polish` | l0_lint:PROVEN,l1a_clk2ff_bmc:BOUNDED_PASS,l1b_sby_prove_smtbmc_bitwuzla:FAIL | - | 1 | 5383/3124 | 28.23 | polish_failed |
| `A/public/case8/r1/D` | 1 | `缺失` | `state_reg_pruning` | l0_lint:PROVEN,l1b_sby_prove_abc_pdr:PROVEN | - | 缺失 | 缺失 | 6.78 | - |
| `A/public/case8/r1/D` | 2 | `缺失` | `counterexample` | 缺失 | SYNTAX_ERROR | 缺失 | 缺失 | 缺失 | - |
| `A/public/case8/r1/D` | 2 | `缺失` | `counterexample` | 缺失 | SEQ_NEQ | 缺失 | 缺失 | 缺失 | - |
| `A/public/case8/r1/D` | 2 | `缺失` | `counterexample` | 缺失 | SEQ_NEQ | 缺失 | 缺失 | 缺失 | - |
| `A/public/case8/r1/D` | 2 | `缺失` | `carry_chain_prefix_tree` | l0_lint:PROVEN,l1b_sby_prove_abc_pdr:FAIL | - | 缺失 | 缺失 | 18.37 | - |
| `A/public/case8/r1/D` | 3 | `缺失` | `control_data_decouple` | l0_lint:PROVEN,l1b_sby_prove_abc_pdr:PROVEN | - | 缺失 | 缺失 | 24.09 | - |
| `A/public/case8/r1/D` | 4 | `缺失` | `carry_select_precompute` | l0_lint:PROVEN,l1b_sby_prove_abc_pdr:PROVEN | - | 缺失 | 缺失 | 30.42 | - |
| `A/public/case8/r1/D` | 5 | `缺失` | `counterexample` | 缺失 | SEQ_NEQ | 缺失 | 缺失 | 缺失 | - |
| `A/public/case8/r1/D` | 5 | `缺失` | `counterexample` | 缺失 | SEQ_NEQ | 缺失 | 缺失 | 缺失 | - |
| `A/public/case8/r1/D` | 5 | `缺失` | `counterexample` | 缺失 | SEQ_NEQ | 缺失 | 缺失 | 缺失 | - |
| `A/public/case8/r1/D` | 5 | `缺失` | `fsm_encoding_opt` | l0_lint:PROVEN,l1b_sby_prove_abc_pdr:FAIL | - | 缺失 | 缺失 | 40.73 | - |
| `A/public/case8/r1/V23` | 1 | `gold` | `state_reg_pruning` | l0_lint:PROVEN,l1b_sby_prove_abc_pdr:PROVEN | - | 1 | 2412/906 | 6.25 |  |
| `A/public/case8/r1/V23` | 2 | `gold` | `carry_chain_prefix_tree` | l0_lint:PROVEN,l1b_sby_prove_abc_pdr:PROVEN | - | 1 | 4900/3501 | 14.76 |  |
| `A/public/case8/r1/V23` | 3 | `缺失` | `counterexample` | l0_lint:PROVEN,l1b_sby_prove_abc_pdr:FAIL | SEQ_NEQ | 缺失 | 缺失 | 缺失 | - |
| `A/public/case8/r1/V23` | 3 | `缺失` | `counterexample` | l0_lint:PROVEN,l1b_sby_prove_abc_pdr:FAIL | SEQ_NEQ | 缺失 | 缺失 | 缺失 | - |
| `A/public/case8/r1/V23` | 3 | `r1_5a6d4b49` | `fsm_encoding_opt` | l0_lint:PROVEN,l1b_sby_prove_abc_pdr:PROVEN | - | 3 | 12939/5415 | 28.36 |  |
| `A/public/case8/r1/V23` | 4 | `gold` | `local_sharing` | 缺失 | - | 1 | 13863/5455 | 28.83 | patience_exhausted(no_improve_streak=3) |
| `A/public/case8/r2/D` | 1 | `缺失` | `counterexample` | 缺失 | SEQ_NEQ | 缺失 | 缺失 | 缺失 | - |
| `A/public/case8/r2/D` | 1 | `缺失` | `state_reg_pruning` | l0_lint:PROVEN,l1b_sby_prove_abc_pdr:PROVEN | - | 缺失 | 缺失 | 10.52 | - |
| `A/public/case8/r2/D` | 2 | `缺失` | `counterexample` | 缺失 | SEQ_NEQ | 缺失 | 缺失 | 缺失 | - |
| `A/public/case8/r2/D` | 2 | `缺失` | `carry_chain_prefix_tree` | l0_lint:PROVEN,l1b_sby_prove_abc_pdr:FAIL | - | 缺失 | 缺失 | 24.39 | - |
| `A/public/case8/r2/D` | 3 | `缺失` | `fsm_encoding_opt` | l0_lint:PROVEN,l1b_sby_prove_abc_pdr:PROVEN | - | 缺失 | 缺失 | 30.08 | - |
| `A/public/case8/r2/D` | 3 | `缺失` | `fsm_encoding_opt` | l0_lint:PROVEN,l1b_sby_prove_abc_pdr:PROVEN | - | 缺失 | 缺失 | 36.19 | - |
| `A/public/case8/r2/D` | 4 | `缺失` | `counterexample` | 缺失 | SEQ_NEQ | 缺失 | 缺失 | 缺失 | - |
| `A/public/case8/r2/D` | 4 | `缺失` | `carry_select_precompute` | l0_lint:PROVEN,l1b_sby_prove_abc_pdr:PROVEN | - | 缺失 | 缺失 | 44.98 | - |
| `A/public/case8/r2/V23` | 1 | `gold` | `state_reg_pruning` | l0_lint:PROVEN,l1b_sby_prove_abc_pdr:PROVEN | - | 1 | 2412/957 | 6.80 |  |
| `A/public/case8/r2/V23` | 1 | `gold` | `state_reg_pruning` | l0_lint:PROVEN,l1b_sby_prove_abc_pdr:PROVEN | - | 2 | 4984/1877 | 12.03 |  |
| `A/public/case8/r2/V23` | 2 | `gold` | `carry_chain_prefix_tree` | l0_lint:PROVEN,l1b_sby_prove_abc_pdr:PROVEN | - | 1 | 7548/3816 | 19.35 |  |
| `A/public/case8/r2/V23` | 3 | `r1_728fe0d5` | `control_data_decouple` | l0_lint:PROVEN,l1b_sby_prove_abc_pdr:PROVEN | - | 1 | 10129/4806 | 24.52 |  |
| `A/public/case8/r2/V23` | 4 | `缺失` | `counterexample` | l0_lint:PROVEN,l1b_sby_prove_abc_pdr:FAIL | SEQ_NEQ | 缺失 | 缺失 | 缺失 | - |
| `A/public/case8/r2/V23` | 4 | `缺失` | `counterexample` | l0_lint:PROVEN,l1b_sby_prove_abc_pdr:FAIL | SEQ_NEQ | 缺失 | 缺失 | 缺失 | - |
| `A/public/case8/r2/V23` | 4 | `r3_68a87f91` | `fsm_encoding_opt` | l0_lint:PROVEN,l1b_sby_prove_abc_pdr:PROVEN | - | 3 | 18669/6685 | 35.90 | patience_exhausted(no_improve_streak=2) |
| `B/blind/bypass_queue/r1/D` | 1 | `缺失` | `counterexample` | 缺失 | SEQ_NEQ | 缺失 | 缺失 | 缺失 | - |
| `B/blind/bypass_queue/r1/D` | 1 | `缺失` | `state_reg_pruning` | l0_lint:PROVEN,l1a_clk2ff_bmc:BOUNDED_PASS,l1b_sby_prove_abc_pdr:PROVEN | - | 缺失 | 缺失 | 16.12 | - |
| `B/blind/bypass_queue/r1/D` | 2 | `缺失` | `counterexample` | 缺失 | SEQ_NEQ | 缺失 | 缺失 | 缺失 | - |
| `B/blind/bypass_queue/r1/D` | 2 | `缺失` | `counterexample` | 缺失 | SEQ_NEQ | 缺失 | 缺失 | 缺失 | - |
| `B/blind/bypass_queue/r1/D` | 2 | `缺失` | `counterexample` | 缺失 | SEQ_NEQ | 缺失 | 缺失 | 缺失 | - |
| `B/blind/bypass_queue/r1/D` | 2 | `缺失` | `mux_tree_restructure` | l0_lint:PROVEN,l1a_clk2ff_bmc:BOUNDED_PASS,l1b_sby_prove_abc_pdr:FAIL | - | 缺失 | 缺失 | 29.51 | - |
| `B/blind/bypass_queue/r1/D` | 3 | `缺失` | `fsm_encoding_opt` | l0_lint:PROVEN,l1a_clk2ff_bmc:BOUNDED_PASS,l1b_sby_prove_abc_pdr:PROVEN | - | 缺失 | 缺失 | 37.51 | - |
| `B/blind/bypass_queue/r1/D` | 4 | `缺失` | `resource_sharing_cse` | l0_lint:PROVEN,l1a_clk2ff_bmc:BOUNDED_PASS,l1b_sby_prove_abc_pdr:PROVEN | - | 缺失 | 缺失 | 46.02 | - |
| `B/blind/bypass_queue/r1/D` | 5 | `缺失` | `cond_arith_refactor` | l0_lint:PROVEN,l1a_clk2ff_bmc:BOUNDED_PASS,l1b_sby_prove_abc_pdr:PROVEN | - | 缺失 | 缺失 | 54.64 | - |
| `B/blind/bypass_queue/r1/D` | 6 | `缺失` | `safe_equiv_cleanup` | l0_lint:PROVEN,l1a_clk2ff_bmc:BOUNDED_PASS,l1b_sby_prove_abc_pdr:PROVEN | - | 缺失 | 缺失 | 62.49 | - |
| `B/blind/bypass_queue/r1/V23` | 1 | `缺失` | `counterexample` | l0_lint:PROVEN,l1a_clk2ff_bmc:FAIL | SEQ_NEQ | 缺失 | 缺失 | 缺失 | - |
| `B/blind/bypass_queue/r1/V23` | 1 | `gold` | `state_reg_pruning` | l0_lint:PROVEN,l1a_clk2ff_bmc:FAIL | - | 2 | 8384/2858 | 13.79 |  |
| `B/blind/bypass_queue/r1/V23` | 2 | `gold` | `mux_tree_restructure` | l0_lint:PROVEN,l1a_clk2ff_bmc:BOUNDED_PASS,l1b_sby_prove_abc_pdr:PROVEN | - | 1 | 11908/4805 | 22.08 |  |
| `B/blind/bypass_queue/r1/V23` | 3 | `缺失` | `counterexample` | l0_lint:PROVEN,l1a_clk2ff_bmc:FAIL | SEQ_NEQ | 缺失 | 缺失 | 缺失 | - |
| `B/blind/bypass_queue/r1/V23` | 3 | `gold` | `fsm_encoding_opt` | l0_lint:PROVEN,l1a_clk2ff_bmc:BOUNDED_PASS,l1b_sby_prove_abc_pdr:PROVEN | - | 2 | 20084/7258 | 32.64 |  |
| `B/blind/bypass_queue/r1/V23` | 4 | `gold` | `resource_sharing_cse` | l0_lint:PROVEN,l1a_clk2ff_bmc:BOUNDED_PASS,l1b_sby_prove_abc_pdr:PROVEN | - | 1 | 23748/9255 | 40.72 |  |
| `B/blind/bypass_queue/r1/V23` | 5 | `r4_7ff6c7a7` | `cond_arith_refactor` | l0_lint:PROVEN,l1a_clk2ff_bmc:BOUNDED_PASS,l1b_sby_prove_abc_pdr:PROVEN | - | 1 | 27489/11231 | 49.48 |  |
| `B/blind/bypass_queue/r1/V23` | 6 | `r5_89488459` | `pareto_repair_delay` | l0_lint:PROVEN,l1a_clk2ff_bmc:BOUNDED_PASS,l1b_sby_prove_abc_pdr:PROVEN | - | 1 | 31304/13370 | 57.88 | max_rounds_reached(6/6) |
| `B/blind/opcode_mac/r1/D` | 1 | `缺失` | `state_reg_pruning` | l0_lint:PROVEN,l1a_clk2ff_bmc:BOUNDED_PASS,l1b_sby_prove_abc_pdr:PROVEN | - | 缺失 | 缺失 | 10.10 | - |
| `B/blind/opcode_mac/r1/D` | 2 | `缺失` | `mux_tree_restructure` | l0_lint:PROVEN,l1a_clk2ff_bmc:BOUNDED_PASS,l1b_sby_prove_abc_pdr:PROVEN | - | 缺失 | 缺失 | 19.63 | - |
| `B/blind/opcode_mac/r1/D` | 3 | `缺失` | `counterexample` | 缺失 | SEQ_NEQ | 缺失 | 缺失 | 缺失 | - |
| `B/blind/opcode_mac/r1/D` | 3 | `缺失` | `counterexample` | 缺失 | SEQ_NEQ | 缺失 | 缺失 | 缺失 | - |
| `B/blind/opcode_mac/r1/D` | 3 | `缺失` | `carry_chain_prefix_tree` | l0_lint:PROVEN,l1a_clk2ff_bmc:FAIL | - | 缺失 | 缺失 | 37.77 | - |
| `B/blind/opcode_mac/r1/D` | 4 | `缺失` | `carry_select_precompute` | l0_lint:PROVEN,l1a_clk2ff_bmc:BOUNDED_PASS,l1b_sby_prove_abc_pdr:PROVEN | - | 缺失 | 缺失 | 47.25 | - |
| `B/blind/opcode_mac/r1/D` | 5 | `缺失` | `resource_sharing_cse` | l0_lint:PROVEN,l1a_clk2ff_bmc:BOUNDED_PASS,l1b_sby_prove_abc_pdr:PROVEN | - | 缺失 | 缺失 | 55.71 | - |
| `B/blind/opcode_mac/r1/D` | 6 | `缺失` | `counterexample` | 缺失 | SEQ_NEQ | 缺失 | 缺失 | 缺失 | - |
| `B/blind/opcode_mac/r1/D` | 6 | `缺失` | `counterexample` | 缺失 | SEQ_NEQ | 缺失 | 缺失 | 缺失 | - |
| `B/blind/opcode_mac/r1/D` | 6 | `缺失` | `counterexample` | 缺失 | SEQ_NEQ | 缺失 | 缺失 | 缺失 | - |
| `B/blind/opcode_mac/r1/D` | 6 | `缺失` | `pareto_repair_delay` | l0_lint:PROVEN,l1a_clk2ff_bmc:FAIL | - | 缺失 | 缺失 | 68.01 | - |
| `B/blind/opcode_mac/r1/V23` | 1 | `gold` | `state_reg_pruning` | l0_lint:PROVEN,l1a_clk2ff_bmc:BOUNDED_PASS,l1b_sby_prove_abc_pdr:PROVEN | - | 1 | 3580/2341 | 10.23 |  |
| `B/blind/opcode_mac/r1/V23` | 2 | `缺失` | `counterexample` | l0_lint:PROVEN,l1a_clk2ff_bmc:FAIL | SEQ_NEQ | 缺失 | 缺失 | 缺失 | - |
| `B/blind/opcode_mac/r1/V23` | 2 | `gold` | `mux_tree_restructure` | l0_lint:PROVEN,l1a_clk2ff_bmc:FAIL | - | 2 | 12056/6297 | 20.79 |  |
| `B/blind/opcode_mac/r1/V23` | 3 | `缺失` | `counterexample` | l0_lint:PROVEN,l1a_clk2ff_bmc:FAIL | SEQ_NEQ | 缺失 | 缺失 | 缺失 | - |
| `B/blind/opcode_mac/r1/V23` | 3 | `缺失` | `counterexample` | l0_lint:PROVEN,l1a_clk2ff_bmc:FAIL | SEQ_NEQ | 缺失 | 缺失 | 缺失 | - |
| `B/blind/opcode_mac/r1/V23` | 3 | `缺失` | `counterexample` | l0_lint:PROVEN,l1a_clk2ff_bmc:FAIL | SEQ_NEQ | 缺失 | 缺失 | 缺失 | - |
| `B/blind/opcode_mac/r1/V23` | 3 | `gold` | `carry_chain_prefix_tree` | l0_lint:PROVEN,l1a_clk2ff_bmc:FAIL | - | 3 | 28250/11236 | 37.13 |  |
| `B/blind/opcode_mac/r1/V23` | 4 | `gold` | `local_sharing` | 缺失 | - | 1 | 30245/27620 | 68.24 | patience_exhausted(no_improve_streak=3) |
| `B/blind/pipeline_arithmetic/r1/D` | 1 | `缺失` | `counterexample` | 缺失 | SEQ_NEQ | 缺失 | 缺失 | 缺失 | - |
| `B/blind/pipeline_arithmetic/r1/D` | 1 | `缺失` | `counterexample` | 缺失 | SEQ_NEQ | 缺失 | 缺失 | 缺失 | - |
| `B/blind/pipeline_arithmetic/r1/D` | 1 | `缺失` | `counterexample` | 缺失 | SEQ_NEQ | 缺失 | 缺失 | 缺失 | - |
| `B/blind/pipeline_arithmetic/r1/D` | 1 | `缺失` | `carry_chain_prefix_tree` | l0_lint:PROVEN,l1a_clk2ff_bmc:BOUNDED_PASS,l1b_sby_prove_abc_pdr:FAIL | - | 缺失 | 缺失 | 21.24 | - |
| `B/blind/pipeline_arithmetic/r1/D` | 2 | `缺失` | `resource_sharing_cse` | l0_lint:PROVEN,l1a_clk2ff_bmc:BOUNDED_PASS,l1b_sby_prove_abc_pdr:PROVEN | - | 缺失 | 缺失 | 28.69 | - |
| `B/blind/pipeline_arithmetic/r1/D` | 3 | `缺失` | `counterexample` | 缺失 | SYNTAX_ERROR | 缺失 | 缺失 | 缺失 | - |
| `B/blind/pipeline_arithmetic/r1/D` | 3 | `缺失` | `counterexample` | 缺失 | SEQ_NEQ | 缺失 | 缺失 | 缺失 | - |
| `B/blind/pipeline_arithmetic/r1/D` | 3 | `缺失` | `counterexample` | 缺失 | SEQ_NEQ | 缺失 | 缺失 | 缺失 | - |
| `B/blind/pipeline_arithmetic/r1/D` | 3 | `缺失` | `carry_select_precompute` | l0_lint:PROVEN,l1a_clk2ff_bmc:BOUNDED_PASS,l1b_sby_prove_abc_pdr:FAIL | - | 缺失 | 缺失 | 42.76 | - |
| `B/blind/pipeline_arithmetic/r1/D` | 4 | `缺失` | `cond_arith_refactor` | l0_lint:PROVEN,l1a_clk2ff_bmc:BOUNDED_PASS,l1b_sby_prove_abc_pdr:PROVEN | - | 缺失 | 缺失 | 50.71 | - |
| `B/blind/pipeline_arithmetic/r1/V23` | 1 | `缺失` | `counterexample` | l0_lint:PROVEN,l1a_clk2ff_bmc:BOUNDED_PASS,l1b_sby_prove_abc_pdr:FAIL | SEQ_NEQ | 缺失 | 缺失 | 缺失 | - |
| `B/blind/pipeline_arithmetic/r1/V23` | 1 | `gold` | `carry_chain_prefix_tree` | l0_lint:PROVEN,l1a_clk2ff_bmc:BOUNDED_PASS,l1b_sby_prove_abc_pdr:PROVEN | - | 2 | 8357/2490 | 15.70 |  |
| `B/blind/pipeline_arithmetic/r1/V23` | 2 | `gold` | `resource_sharing_cse` | l0_lint:PROVEN,l1a_clk2ff_bmc:BOUNDED_PASS,l1b_sby_prove_abc_pdr:PROVEN | - | 1 | 11896/4556 | 24.67 |  |
| `B/blind/pipeline_arithmetic/r1/V23` | 3 | `缺失` | `counterexample` | l0_lint:PROVEN,l1a_clk2ff_bmc:BOUNDED_PASS,l1b_sby_prove_abc_pdr:FAIL | SEQ_NEQ | 缺失 | 缺失 | 缺失 | - |
| `B/blind/pipeline_arithmetic/r1/V23` | 3 | `r1_430cc01c` | `state_reg_pruning` | l0_lint:PROVEN,l1a_clk2ff_bmc:BOUNDED_PASS,l1b_sby_prove_abc_pdr:PROVEN | - | 2 | 20312/7099 | 36.07 |  |
| `B/blind/pipeline_arithmetic/r1/V23` | 4 | `缺失` | `counterexample` | l0_lint:PROVEN,l1a_clk2ff_bmc:BOUNDED_PASS,l1b_sby_prove_abc_pdr:FAIL | SEQ_NEQ | 缺失 | 缺失 | 缺失 | - |
| `B/blind/pipeline_arithmetic/r1/V23` | 4 | `缺失` | `counterexample` | l0_lint:PROVEN,l1a_clk2ff_bmc:BOUNDED_PASS,l1b_sby_prove_abc_pdr:FAIL | SEQ_NEQ | 缺失 | 缺失 | 缺失 | - |
| `B/blind/pipeline_arithmetic/r1/V23` | 4 | `缺失` | `counterexample` | l0_lint:PROVEN,l1a_clk2ff_bmc:BOUNDED_PASS,l1b_sby_prove_abc_pdr:FAIL | SEQ_NEQ | 缺失 | 缺失 | 缺失 | - |
| `B/blind/pipeline_arithmetic/r1/V23` | 4 | `gold` | `carry_select_precompute` | l0_lint:PROVEN,l1a_clk2ff_bmc:BOUNDED_PASS,l1b_sby_prove_abc_pdr:FAIL | - | 3 | 34087/11814 | 54.59 |  |
| `B/blind/pipeline_arithmetic/r1/V23` | 5 | `gold` | `local_sharing` | 缺失 | - | 1 | 35994/12160 | 55.87 | patience_exhausted(no_improve_streak=4) |
| `B/blind/protocol_arbiter/r1/D` | 1 | `缺失` | `counterexample` | 缺失 | X_STATE_MISMATCH | 缺失 | 缺失 | 缺失 | - |
| `B/blind/protocol_arbiter/r1/D` | 1 | `缺失` | `cmp_sub_fusion` | l0_lint:PROVEN,l1_seq_4state_bmc:FAIL | - | 缺失 | 缺失 | 13.44 | - |
| `B/blind/protocol_arbiter/r1/D` | 2 | `缺失` | `counterexample` | 缺失 | X_STATE_MISMATCH | 缺失 | 缺失 | 缺失 | - |
| `B/blind/protocol_arbiter/r1/D` | 2 | `缺失` | `counterexample` | 缺失 | X_STATE_MISMATCH | 缺失 | 缺失 | 缺失 | - |
| `B/blind/protocol_arbiter/r1/D` | 2 | `缺失` | `resource_sharing_cse` | l0_lint:PROVEN,l1_seq_4state_bmc:BOUNDED_PASS,l2_sim:SIM_PASS | - | 缺失 | 缺失 | 33.98 | - |
| `B/blind/protocol_arbiter/r1/D` | 3 | `缺失` | `cond_arith_refactor` | l0_lint:PROVEN,l1_seq_4state_bmc:BOUNDED_PASS,l2_sim:SIM_PASS | - | 缺失 | 缺失 | 48.84 | - |
| `B/blind/protocol_arbiter/r1/D` | 4 | `缺失` | `mux_tree_restructure` | l0_lint:PROVEN,l1_seq_4state_bmc:BOUNDED_PASS,l2_sim:SIM_PASS | - | 缺失 | 缺失 | 64.54 | - |
| `B/blind/protocol_arbiter/r1/V23` | 1 | `缺失` | `counterexample` | l0_lint:PROVEN,l1_seq_4state_bmc:FAIL | X_STATE_MISMATCH | 缺失 | 缺失 | 缺失 | - |
| `B/blind/protocol_arbiter/r1/V23` | 1 | `gold` | `cmp_sub_fusion` | l0_lint:PROVEN,l1_seq_4state_bmc:FAIL | - | 2 | 10691/4731 | 14.10 |  |
| `B/blind/protocol_arbiter/r1/V23` | 2 | `缺失` | `counterexample` | l0_lint:PROVEN,l1_seq_4state_bmc:FAIL | X_STATE_MISMATCH | 缺失 | 缺失 | 缺失 | - |
| `B/blind/protocol_arbiter/r1/V23` | 2 | `gold` | `cond_arith_refactor` | l0_lint:PROVEN,l1_seq_4state_bmc:BOUNDED_PASS,l2_sim:SIM_PASS | - | 2 | 21090/7578 | 33.59 |  |
| `B/blind/protocol_arbiter/r1/V23` | 3 | `gold` | `resource_sharing_cse` | l0_lint:PROVEN,l1_seq_4state_bmc:BOUNDED_PASS,l2_sim:SIM_PASS | - | 1 | 25542/10169 | 48.98 |  |
| `B/blind/protocol_arbiter/r1/V23` | 4 | `缺失` | `counterexample` | l0_lint:PROVEN,l1_seq_4state_bmc:FAIL | X_STATE_MISMATCH | 缺失 | 缺失 | 缺失 | - |
| `B/blind/protocol_arbiter/r1/V23` | 4 | `gold` | `mux_tree_restructure` | l0_lint:PROVEN,l1_seq_4state_bmc:BOUNDED_PASS,l2_sim:SIM_PASS | - | 2 | 36103/13032 | 66.89 | patience_exhausted(no_improve_streak=3) |

## 9. 账本与费用核对

- 账本存在：`True` · 熔断状态：`False`（原因：无）
- 物理请求数：总计 `357`、已结算 `357`、在途/待核 `0`
- 逐请求已结算合计：`¥5.502250`（整数微元 `5502250`）
- 在途/待核预留：`¥0.000000`（整数微元 `0`）
- 逐题 `summary.json` 估算合计：`¥5.502290`
- 账本 − 逐题估算差额：`¥-0.000040`
- 总承诺费用（已结算 + 待核预留）：`¥5.502250` / 上限 `¥10.00`
- 口径说明：以上金额均为按仓库单价（输入 ¥2/M、输出 ¥8/M）基于 `usage` 估算，服务商实际账单以控制台扣费为准。

## 10. 风险与后续动作

- 两次重复仅用于工程筛查；正式结论需结合更多重复与完整配对。
- `BOUNDED_PASS` 仅代表声明深度内有效，不可外推为无界证明。
- 若存在残缺配对或待核预留，须先排查原因与账本差额，不得跨批合并或补零。
