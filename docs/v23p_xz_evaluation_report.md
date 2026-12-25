# RTL 优化 Agent v2.3+XZ（V23P vs V23）同批配对评测报告

- 运行目录：`/mnt/c/workspace/EDA/output/v23p_live_xz` · 模式：`live` · 初始并发：`jobs=4`（结束时 `active_jobs=3`，降并发事件：`1`）
- 固定配置：`deepseek-flash`、`reasoning_effort=none`、`INIT_BEAM_K=2`、`use_cache=False`、`DEEPSEEK_MAX_TOKENS=16384`、`VERILATOR_BIN=unset`
- 完成状态：`complete=True` · 任务行：`56/56` · 完整配对：`28/28` · 残缺配对：`0`
- 端到端墙钟时间：**`1042.67s`** · 离线门禁：`106`
- 账本费用：已结算 **`¥4.77913`** + 待核预留 `¥0.00000` = `¥4.77913` / 上限 `¥10.00`（`halted=False`）
- 原始证据：`manifest.json`、`results.json`、`calls.jsonl`、`pairs.csv`、逐题 `summary.json`/`report.md`/`optimized.v`

## 1. 快照完整性核查

- `V23` (`/mnt/c/workspace/EDA/output/v23_frozen_candidate`): OK (`legacy_src_digest=0ce7b0154b4f354a...`, 88 文件)
- `V23P` (`/mnt/c/workspace/EDA/output/v23p_frozen_xz_release`): OK (`legacy_src_digest=b69ae65b80349e61...`, 89 文件)

## 2. 按套件汇总（V23P vs V23 同批配对）

### 公开 8 题 (`public`)

| 重复 | 版本 | 题数 | 优化率 | 均值 J | 中位 J | 最差 J | 面积均变% | 延时均变% | Token (入/出/总) | 累计秒 | 费用 (¥) | 补丁截断率 | 生成截断率 | 终审否决/回滚 |
| :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| 1 | V23 | 8 | 7/8 (87.5%) | 0.74256 | 0.77429 | 0.80000 | -5.73% | -9.60% | 103266/35478/138744 | 310.40 | 0.4904 | 2/12 (16.7%) | 0/29 (0.0%) | 0/0 |
| 1 | V23P | 8 | 5/8 (62.5%) | 0.75057 | 0.78381 | 0.80000 | -5.20% | -7.82% | 95721/36809/132530 | 323.50 | 0.4859 | 1/17 (5.9%) | 1/28 (3.6%) | 1/1 |
| 2 | V23 | 8 | 7/8 (87.5%) | 0.74270 | 0.78327 | 0.80000 | -5.57% | -9.82% | 97456/33705/131161 | 293.87 | 0.4646 | 0/13 (0.0%) | 0/26 (0.0%) | 0/0 |
| 2 | V23P | 8 | 7/8 (87.5%) | 0.74306 | 0.77521 | 0.80000 | -5.07% | -10.52% | 93274/34944/128218 | 317.30 | 0.4661 | 0/14 (0.0%) | 0/30 (0.0%) | 1/0 |
| 汇总 | V23 | 16 | 14/16 (87.5%) | 0.74263 | 0.77887 | 0.80000 | -5.65% | -9.71% | 200722/69183/269905 | 604.27 | 0.9549 | 2/25 (8.0%) | 0/55 (0.0%) | 0/0 |
| 汇总 | V23P | 16 | 12/16 (75.0%) | 0.74682 | 0.77741 | 0.80000 | -5.13% | -9.17% | 188995/71753/260748 | 640.79 | 0.9520 | 1/31 (3.2%) | 1/58 (1.7%) | 2/1 |

同批配对 `V23P − V23`（共 `16` 对）：均值 `+0.00419`、中位 `+0.00000`、最差 `+0.03679`、**胜/平/负 = `5/4/7`**。

### 自建模拟 4 题 (`hidden_sim`)

| 重复 | 版本 | 题数 | 优化率 | 均值 J | 中位 J | 最差 J | 面积均变% | 延时均变% | Token (入/出/总) | 累计秒 | 费用 (¥) | 补丁截断率 | 生成截断率 | 终审否决/回滚 |
| :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| 1 | V23 | 4 | 3/4 (75.0%) | 0.75803 | 0.76124 | 0.80000 | -5.36% | -5.06% | 55397/19719/75116 | 187.07 | 0.2685 | 0/5 (0.0%) | 0/15 (0.0%) | 0/0 |
| 1 | V23P | 4 | 4/4 (100.0%) | 0.74412 | 0.74404 | 0.77681 | -5.94% | -8.72% | 71208/25549/96757 | 333.75 | 0.3468 | 1/9 (11.1%) | 0/21 (0.0%) | 0/0 |
| 2 | V23 | 4 | 4/4 (100.0%) | 0.75014 | 0.75823 | 0.77446 | -6.88% | -5.16% | 65935/22633/88568 | 260.66 | 0.3129 | 0/7 (0.0%) | 0/17 (0.0%) | 0/0 |
| 2 | V23P | 4 | 4/4 (100.0%) | 0.72997 | 0.72654 | 0.77681 | -7.38% | -11.04% | 72914/27773/100687 | 292.95 | 0.3680 | 0/9 (0.0%) | 0/20 (0.0%) | 0/0 |
| 汇总 | V23 | 8 | 7/8 (87.5%) | 0.75409 | 0.75823 | 0.80000 | -6.12% | -5.11% | 121332/42352/163684 | 447.73 | 0.5815 | 0/12 (0.0%) | 0/32 (0.0%) | 0/0 |
| 汇总 | V23P | 8 | 8/8 (100.0%) | 0.73704 | 0.73591 | 0.77681 | -6.66% | -9.88% | 144122/53322/197444 | 626.70 | 0.7148 | 1/18 (5.6%) | 0/41 (0.0%) | 0/0 |

同批配对 `V23P − V23`（共 `8` 对）：均值 `-0.01704`、中位 `-0.01422`、最差 `+0.00235`、**胜/平/负 = `5/0/3`**。

### 自建盲测 4 题 (`blind`)

| 重复 | 版本 | 题数 | 优化率 | 均值 J | 中位 J | 最差 J | 面积均变% | 延时均变% | Token (入/出/总) | 累计秒 | 费用 (¥) | 补丁截断率 | 生成截断率 | 终审否决/回滚 |
| :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| 1 | V23 | 4 | 4/4 (100.0%) | 0.75609 | 0.75596 | 0.78324 | -11.13% | +3.92% | 145644/57380/203024 | 337.49 | 0.7503 | 1/11 (9.1%) | 0/23 (0.0%) | 0/0 |
| 1 | V23P | 4 | 3/4 (75.0%) | 0.78121 | 0.79020 | 0.80000 | -10.29% | +10.89% | 196328/54115/250443 | 340.67 | 0.8256 | 1/23 (4.3%) | 0/22 (0.0%) | 0/0 |
| 汇总 | V23 | 4 | 4/4 (100.0%) | 0.75609 | 0.75596 | 0.78324 | -11.13% | +3.92% | 145644/57380/203024 | 337.49 | 0.7503 | 1/11 (9.1%) | 0/23 (0.0%) | 0/0 |
| 汇总 | V23P | 4 | 3/4 (75.0%) | 0.78121 | 0.79020 | 0.80000 | -10.29% | +10.89% | 196328/54115/250443 | 340.67 | 0.8256 | 1/23 (4.3%) | 0/22 (0.0%) | 0/0 |

同批配对 `V23P − V23`（共 `4` 对）：均值 `+0.02513`、中位 `+0.01871`、最差 `+0.07081`、**胜/平/负 = `1/0/3`**。

## 3. 公开 8 题达标判定与历史 D 非同批参考

| 重复 | 版本 | 改善数 (目标 ≥7/8) | 均值 J (目标 ≤0.720) | Token (目标 ≤145,000) | 累计秒 | 达标? |
| :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| r1 | V23 | 7/8 (✓) | 0.74256 (✗) | 138744 (✓) | 310.40 | **否** |
| r1 | V23P | 5/8 (✗) | 0.75057 (✗) | 132530 (✓) | 323.50 | **否** |
| r2 | V23 | 7/8 (✓) | 0.74270 (✗) | 131161 (✓) | 293.87 | **否** |
| r2 | V23P | 7/8 (✓) | 0.74306 (✗) | 128218 (✓) | 317.30 | **否** |

### 历史 `output/v23_live_paired/` D 组（**非同批参考**）

> **说明**：以下 D 组数据取自历史归档 [output/v23_live_paired/](../output/v23_live_paired)，与本次 `V23P vs V23` 评测**非同批、非配对采样**，仅作趋势参考。

| 重复 | 版本 | 改善数 | 均值 J | 中位 J | 最差 J | 面积均变% | 延时均变% | Token (入/出/总) | 累计秒 |
| :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| r1 | D *(非同批)* | 7/8 | 0.73316 | 0.75972 | 0.80000 | -6.63% | -11.23% | 146080/53089/199169 | 350.77 |
| r2 | D *(非同批)* | 7/8 | 0.73459 | 0.77560 | 0.80000 | -7.80% | -8.81% | 158600/57346/215946 | 362.07 |

## 4. 新特性触发与拦截统计（全部任务 vs 重点 5 题）

| 范围 | 版本 | 任务数 | `pareto_repair` 触发次数 | `block_patch` 启用轮 / S/R输出 / 截断 / 失败 | `sync_reset_xz_guard` 事件 (PASS/FAIL/INC) | `bounded_4state_k10` 回退任务数 (ys文件数) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| 全部任务 | V23 | 28 | 2 | 23/0/0/1 | 0 | 5 (25) |
| 全部任务 | V23P | 28 | 10 | 21/21/1/2 | 100 (73/27/0) | 5 (44) |
| 重点 5 题 | V23 | 8 | 0 | 7/0/0/1 | 0 | 3 (17) |
| 重点 5 题 | V23P | 8 | 4 | 6/6/0/1 | 26 (18/8/0) | 3 (28) |

## 5. 重点 5 题（`case2` / `case5` / `case6` / `opcode_mac` / `protocol_arbiter`）逐轮追踪

### `case2`

| 重复/版本 | 最终 J | `ΔArea%` | `ΔDelay%` | Gold | 终审尝试/否决 | Token (入/出) | 秒 | 终止原因 |
| :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| r1/V23 | 0.66722 | +2.77% | -48.88% | False | 1/0 | 19100/7565 | 42.84 | `max_rounds_reached(4/4)` |
| r1/V23P | 0.70052 | +0.46% | -33.93% | False | 1/0 | 17356/4861 | 40.57 | `max_rounds_reached(4/4)` |
| r2/V23 | 0.65713 | +0.46% | -48.39% | False | 1/0 | 8488/3354 | 30.86 | `patience_exhausted(no_improve_streak=2)` |
| r2/V23P | 0.69392 | +9.47% | -51.14% | False | 2/1 | 15217/5003 | 46.20 | `max_rounds_reached(4/4)` |

| 重复/版本 | 轮 | 父本 | 策略 | 检查 | 失败类 | 决策/J | 本轮调用 | 累计Token(in/out) | 秒 | 停止 |
| :---: | :---: | :--- | :--- | :--- | :--- | :--- | :---: | :---: | :---: | :--- |
| r1/V23 | 1 | `-` | `counterexample` | `l0_lint:PROVEN,l1_comb_4state:FAIL` | X_STATE_MISMATCH | counterexample | - | - | 缺失 | - |
| r1/V23 | 1 | `gold` | `control_data_decouple` | `l0_lint:PROVEN,l1_comb_4state:PROVEN,l2_sim:SIM_PASS` | - | PROVEN(BEST)/0.7074 | 2 | 4235/1015 | 11.02 |  |
| r1/V23 | 2 | `-` | `counterexample` | `l0_lint:PROVEN,l1_comb_4state:FAIL` | X_STATE_MISMATCH | counterexample | - | - | 缺失 | - |
| r1/V23 | 2 | `gold` | `safe_equiv_cleanup` | `l0_lint:PROVEN,l1_comb_4state:PROVEN,l2_sim:SIM_PASS` | - | PROVEN(BEST)/0.6672 | 2 | 8521/2272 | 20.30 |  |
| r1/V23 | 3 | `r2_7c8c6825` | `carry_chain_prefix_tree` | `l0_lint:PROVEN,l1_comb_4state:PROVEN,l2_sim:SIM_PASS` | - | PROVEN(POOL)/0.7912 | 1 | 10821/3656 | 25.86 |  |
| r1/V23 | 4 | `-` | `counterexample` | `l0_lint:FAIL` | SYNTAX_ERROR | counterexample | - | - | 缺失 | - |
| r1/V23 | 4 | `-` | `counterexample` | `l0_lint:PROVEN,l1_comb_4state:FAIL` | X_STATE_MISMATCH | counterexample | - | - | 缺失 | - |
| r1/V23 | 4 | `r1_f1fb9e3b` | `carry_select_precompute` | `l0_lint:PROVEN,l1_comb_4state:FAIL` | - | PATCH_TRUNCATED/缺失 | 3 | 19100/7565 | 37.71 | max_rounds_reached(4/4) |
| r1/V23P | 1 | `-` | `counterexample` | `l0_lint:PROVEN,l1_comb_4state:FAIL` | X_STATE_MISMATCH | counterexample | - | - | 缺失 | - |
| r1/V23P | 1 | `gold` | `control_data_decouple` | `l0_lint:PROVEN,l1_comb_4state:PROVEN,l2_sim:SIM_PASS` | - | PROVEN(BEST)/0.7663 | 2 | 3443/1009 | 8.63 |  |
| r1/V23P | 2 | `-` | `counterexample` | `l0_lint:PROVEN,l1_comb_4state:FAIL` | X_STATE_MISMATCH | counterexample | - | - | 缺失 | - |
| r1/V23P | 2 | `gold` | `safe_equiv_cleanup` | `l0_lint:PROVEN,l1_comb_4state:PROVEN,l2_sim:SIM_PASS` | - | PROVEN(POOL)/0.7756 | 2 | 7036/1867 | 14.49 |  |
| r1/V23P | 3 | `-` | `counterexample` | `l0_lint:PROVEN,l1_comb_4state:FAIL` | X_STATE_MISMATCH | counterexample | - | - | 缺失 | - |
| r1/V23P | 3 | `-` | `counterexample` | `l0_lint:PROVEN,l1_comb_4state:FAIL` | X_STATE_MISMATCH | counterexample | - | - | 缺失 | - |
| r1/V23P | 3 | `-` | `counterexample` | `l0_lint:PROVEN,l1_comb_4state:FAIL` | X_STATE_MISMATCH | counterexample | - | - | 缺失 | - |
| r1/V23P | 3 | `r1_32237f95` | `pareto_repair_area` | `l0_lint:PROVEN,l1_comb_4state:FAIL` | - | FAIL(X_STATE_MISMATCH)/缺失 | 3 | 13216/3262 | 21.79 |  |
| r1/V23P | 4 | `-` | `counterexample` | `l0_lint:PROVEN,l1_comb_4state:FAIL` | X_STATE_MISMATCH | counterexample | - | - | 缺失 | - |
| r1/V23P | 4 | `gold` | `carry_select_precompute` | `l0_lint:PROVEN,l1_comb_4state:PROVEN,l2_sim:SIM_PASS` | - | PROVEN(BEST)/0.7005 | 2 | 17356/4861 | 35.47 | max_rounds_reached(4/4) |
| r2/V23 | 1 | `gold` | `control_data_decouple` | `l0_lint:PROVEN,l1_comb_4state:PROVEN,l2_sim:SIM_PASS` | - | PROVEN(BEST)/0.6571 | 1 | 2024/882 | 6.99 |  |
| r2/V23 | 2 | `-` | `counterexample` | `l0_lint:PROVEN,l1_comb_4state:FAIL` | X_STATE_MISMATCH | counterexample | - | - | 缺失 | - |
| r2/V23 | 2 | `gold` | `safe_equiv_cleanup` | `l0_lint:PROVEN,l1_comb_4state:PROVEN,l2_sim:SIM_PASS` | - | PROVEN(POOL)/0.7663 | 2 | 6225/1973 | 13.47 |  |
| r2/V23 | 3 | `r2_0d85d029` | `carry_chain_prefix_tree` | `l0_lint:PROVEN,l1_comb_4state:PROVEN,l2_sim:SIM_PASS` | - | PROVEN(POOL)/0.7147 | 1 | 8488/3354 | 25.81 | patience_exhausted(no_improve_streak=2) |
| r2/V23P | 1 | `-` | `counterexample` | `l0_lint:PROVEN,l1_comb_4state:FAIL` | X_STATE_MISMATCH | counterexample | - | - | 缺失 | - |
| r2/V23P | 1 | `gold` | `control_data_decouple` | `l0_lint:PROVEN,l1_comb_4state:PROVEN,l2_sim:SIM_PASS` | - | PROVEN(BEST)/0.6939 | 2 | 3406/902 | 9.17 |  |
| r2/V23P | 2 | `-` | `counterexample` | `l0_lint:PROVEN,l1_comb_4state:FAIL` | X_STATE_MISMATCH | counterexample | - | - | 缺失 | - |
| r2/V23P | 2 | `gold` | `safe_equiv_cleanup` | `l0_lint:PROVEN,l1_comb_4state:PROVEN,l2_sim:SIM_PASS` | - | PROVEN(DUP_PPA_RETRY)/0.6939 | 2 | 6971/1848 | 15.19 |  |
| r2/V23P | 2 | `-` | `counterexample` | `l0_lint:PROVEN,l1_comb_4state:FAIL` | X_STATE_MISMATCH | counterexample | - | - | 缺失 | - |
| r2/V23P | 2 | `gold` | `safe_equiv_cleanup` | `l0_lint:PROVEN,l1_comb_4state:FAIL` | - | FAIL(X_STATE_MISMATCH)/缺失 | 3 | 8906/2524 | 18.29 |  |
| r2/V23P | 3 | `r1_87eb1a5d` | `pareto_repair_area` | `l0_lint:PROVEN,l1_comb_4state:PROVEN,l2_sim:SIM_PASS` | - | PROVEN(POOL)/0.7831 | 1 | 11012/3433 | 23.25 |  |
| r2/V23P | 4 | `-` | `counterexample` | `l0_lint:PROVEN,l1_comb_4state:FAIL` | X_STATE_MISMATCH | counterexample | - | - | 缺失 | - |
| r2/V23P | 4 | `gold` | `carry_select_precompute` | `l0_lint:PROVEN,l1_comb_4state:PROVEN,l2_sim:SIM_PASS` | - | PROVEN(BEST)/0.6921 | 2 | 15217/5003 | 36.94 | max_rounds_reached(4/4) |

### `case5`

| 重复/版本 | 最终 J | `ΔArea%` | `ΔDelay%` | Gold | 终审尝试/否决 | Token (入/出) | 秒 | 终止原因 |
| :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| r1/V23 | 0.79486 | +2.16% | -5.31% | False | 1/0 | 23235/6273 | 52.51 | `max_rounds_reached(5/5)` |
| r1/V23P | 0.77741 | -5.86% | +2.23% | False | 1/0 | 11582/3168 | 30.35 | `patience_exhausted(no_improve_streak=2)` |
| r2/V23 | 0.78696 | -3.85% | +2.07% | False | 1/0 | 15865/4452 | 40.70 | `max_rounds_reached(5/5)` |
| r2/V23P | 0.77741 | -5.86% | +2.23% | False | 1/0 | 9694/3234 | 29.38 | `patience_exhausted(no_improve_streak=2)` |

| 重复/版本 | 轮 | 父本 | 策略 | 检查 | 失败类 | 决策/J | 本轮调用 | 累计Token(in/out) | 秒 | 停止 |
| :---: | :---: | :--- | :--- | :--- | :--- | :--- | :---: | :---: | :---: | :--- |
| r1/V23 | 1 | `gold` | `resource_sharing_cse` | `l0_lint:PROVEN,l1a_clk2ff_bmc:BOUNDED_PASS,l1b_sby_prove_abc_pdr:PROVEN` | - | PROVEN(POOL)/0.8454 | 1 | 2132/683 | 7.53 |  |
| r1/V23 | 2 | `gold` | `control_data_decouple` | `l0_lint:PROVEN,l1a_clk2ff_bmc:BOUNDED_PASS,l1b_sby_prove_abc_pdr:PROVEN` | - | PROVEN(DUP_PPA_RETRY)/0.8454 | 1 | 4332/1322 | 11.77 |  |
| r1/V23 | 2 | `-` | `counterexample` | `l0_lint:PROVEN,l1a_clk2ff_bmc:FAIL` | SEQ_NEQ | counterexample | - | - | 缺失 | - |
| r1/V23 | 2 | `gold` | `control_data_decouple` | `l0_lint:PROVEN,l1a_clk2ff_bmc:BOUNDED_PASS,l1b_sby_prove_abc_pdr:PROVEN` | - | PROVEN(POOL)/0.8181 | 3 | 8805/2291 | 19.17 |  |
| r1/V23 | 3 | `gold` | `state_reg_pruning` | `l0_lint:PROVEN,l1a_clk2ff_bmc:BOUNDED_PASS,l1b_sby_prove_abc_pdr:PROVEN` | - | PROVEN(DUP_PPA_RETRY)/0.8000 | 1 | 11154/2850 | 23.30 |  |
| r1/V23 | 3 | `gold` | `state_reg_pruning` | `l0_lint:PROVEN,l1a_clk2ff_bmc:BOUNDED_PASS,l1b_sby_prove_abc_pdr:PROVEN` | - | PROVEN(BEST)/0.7949 | 2 | 13665/3518 | 28.19 |  |
| r1/V23 | 4 | `r3_8ed58a73` | `fsm_encoding_opt` | `l0_lint:PROVEN,l1a_clk2ff_bmc:BOUNDED_PASS,l1b_sby_prove_abc_pdr:PROVEN` | - | PROVEN(DUP_PPA_RETRY)/0.8454 | 1 | 16051/4355 | 33.30 |  |
| r1/V23 | 4 | `r3_8ed58a73` | `fsm_encoding_opt` | `l0_lint:PROVEN,l1a_clk2ff_bmc:BOUNDED_PASS,l1b_sby_prove_abc_pdr:PROVEN` | - | PROVEN(POOL)/0.8279 | 2 | 18527/5199 | 41.24 |  |
| r1/V23 | 5 | `-` | `counterexample` | `l0_lint:PROVEN,l1a_clk2ff_bmc:BOUNDED_PASS,l1b_sby_prove_abc_pdr:FAIL` | SEQ_NEQ | counterexample | - | - | 缺失 | - |
| r1/V23 | 5 | `gold` | `carry_chain_prefix_tree` | `l0_lint:PROVEN,l1a_clk2ff_bmc:BOUNDED_PASS,l1b_sby_prove_abc_pdr:PROVEN` | - | PROVEN(POOL)/0.8608 | 2 | 23235/6273 | 48.96 | max_rounds_reached(5/5) |
| r1/V23P | 1 | `gold` | `resource_sharing_cse` | `l0_lint:PROVEN,l1a_clk2ff_bmc:BOUNDED_PASS,l1b_sby_prove_abc_pdr:PROVEN,sync_reset_xz_guard:SIM_PASS` | - | PROVEN(BEST)/0.7774 | 1 | 1796/579 | 6.15 |  |
| r1/V23P | 2 | `gold` | `control_data_decouple` | `l0_lint:PROVEN,l1a_clk2ff_bmc:BOUNDED_PASS,l1b_sby_prove_abc_pdr:PROVEN,sync_reset_xz_guard:SIM_PASS` | - | PROVEN(POOL)/0.9083 | 1 | 3660/1223 | 11.07 |  |
| r1/V23P | 3 | `-` | `counterexample` | `l0_lint:FAIL` | SYNTAX_ERROR | counterexample | - | - | 缺失 | - |
| r1/V23P | 3 | `r1_431b3043` | `state_reg_pruning` | `l0_lint:PROVEN,l1a_clk2ff_bmc:BOUNDED_PASS,l1b_sby_prove_abc_pdr:PROVEN,sync_reset_xz_guard:SIM_PASS` | - | PROVEN(DROP)/0.7774 | 2 | 7423/1915 | 16.82 |  |
| r1/V23P | 4 | `gold` | `fsm_encoding_opt` | `l0_lint:PROVEN,l1a_clk2ff_bmc:BOUNDED_PASS,l1b_sby_prove_abc_pdr:PROVEN,sync_reset_xz_guard:SIM_PASS` | - | PROVEN(DUP_PPA_RETRY)/0.7774 | 1 | 9420/2491 | 21.42 |  |
| r1/V23P | 4 | `gold` | `fsm_encoding_opt` | `l0_lint:PROVEN,l1a_clk2ff_bmc:BOUNDED_PASS,l1b_sby_prove_abc_pdr:PROVEN,sync_reset_xz_guard:SIM_PASS` | - | PROVEN(POOL)/0.7870 | 2 | 11582/3168 | 26.57 | patience_exhausted(no_improve_streak=2) |
| r2/V23 | 1 | `gold` | `resource_sharing_cse` | `l0_lint:PROVEN,l1a_clk2ff_bmc:BOUNDED_PASS,l1b_sby_prove_abc_pdr:PROVEN` | - | PROVEN(BEST)/0.7949 | 1 | 2132/663 | 7.61 |  |
| r2/V23 | 2 | `gold` | `control_data_decouple` | `l0_lint:PROVEN,l1a_clk2ff_bmc:BOUNDED_PASS,l1b_sby_prove_abc_pdr:PROVEN` | - | PROVEN(DUP_PPA_RETRY)/0.8000 | 1 | 4332/1332 | 12.58 |  |
| r2/V23 | 2 | `-` | `counterexample` | `l0_lint:PROVEN,l1a_clk2ff_bmc:FAIL` | SEQ_NEQ | counterexample | - | - | 缺失 | - |
| r2/V23 | 2 | `gold` | `control_data_decouple` | `l0_lint:PROVEN,l1a_clk2ff_bmc:BOUNDED_PASS,l1b_sby_prove_abc_pdr:PROVEN` | - | PROVEN(POOL)/0.8454 | 3 | 8791/2222 | 19.40 |  |
| r2/V23 | 3 | `gold` | `state_reg_pruning` | `l0_lint:PROVEN,l1a_clk2ff_bmc:BOUNDED_PASS,l1b_sby_prove_abc_pdr:PROVEN` | - | PROVEN(BEST)/0.7870 | 1 | 11139/2906 | 24.59 |  |
| r2/V23 | 4 | `r3_1764799d` | `fsm_encoding_opt` | `l0_lint:PROVEN,l1a_clk2ff_bmc:BOUNDED_PASS,l1b_sby_prove_abc_pdr:PROVEN` | - | PROVEN(POOL)/0.8212 | 1 | 13499/3583 | 29.49 |  |
| r2/V23 | 5 | `r1_586a6596` | `carry_chain_prefix_tree` | `l0_lint:PROVEN,l1a_clk2ff_bmc:BOUNDED_PASS,l1b_sby_prove_abc_pdr:PROVEN` | - | PROVEN(POOL)/0.8853 | 1 | 15865/4452 | 37.37 | max_rounds_reached(5/5) |
| r2/V23P | 1 | `gold` | `resource_sharing_cse` | `l0_lint:PROVEN,l1a_clk2ff_bmc:BOUNDED_PASS,l1b_sby_prove_abc_pdr:PROVEN,sync_reset_xz_guard:SIM_PASS` | - | PROVEN(DUP_PPA_RETRY)/0.8000 | 1 | 1796/771 | 6.38 |  |
| r2/V23P | 1 | `gold` | `resource_sharing_cse` | `l0_lint:PROVEN,l1a_clk2ff_bmc:BOUNDED_PASS,l1b_sby_prove_abc_pdr:PROVEN,sync_reset_xz_guard:SIM_PASS` | - | PROVEN(BEST)/0.7774 | 2 | 3751/1347 | 11.00 |  |
| r2/V23P | 2 | `gold` | `control_data_decouple` | `l0_lint:PROVEN,l1a_clk2ff_bmc:BOUNDED_PASS,l1b_sby_prove_abc_pdr:PROVEN,sync_reset_xz_guard:SIM_PASS` | - | PROVEN(POOL)/0.8454 | 1 | 5689/2001 | 15.90 |  |
| r2/V23P | 3 | `r1_78a6afab` | `state_reg_pruning` | `l0_lint:PROVEN,l1a_clk2ff_bmc:BOUNDED_PASS,l1b_sby_prove_abc_pdr:PROVEN,sync_reset_xz_guard:SIM_PASS` | - | PROVEN(POOL)/0.9114 | 1 | 7624/2623 | 20.63 |  |
| r2/V23P | 4 | `gold` | `fsm_encoding_opt` | `l0_lint:PROVEN,l1a_clk2ff_bmc:BOUNDED_PASS,l1b_sby_prove_abc_pdr:PROVEN,sync_reset_xz_guard:SIM_PASS` | - | PROVEN(DROP)/0.8000 | 1 | 9694/3234 | 25.59 | patience_exhausted(no_improve_streak=2) |

### `case6`

| 重复/版本 | 最终 J | `ΔArea%` | `ΔDelay%` | Gold | 终审尝试/否决 | Token (入/出) | 秒 | 终止原因 |
| :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| r1/V23 | 0.79385 | -0.52% | -1.18% | False | 1/0 | 11125/5532 | 45.71 | `patience_exhausted(no_improve_streak=2)` |
| r1/V23P | 0.79022 | -0.62% | -2.22% | False | 1/0 | 18242/5788 | 70.27 | `max_rounds_reached(5/5)` |
| r2/V23 | 0.80000 | +0.00% | +0.00% | True | 0/0 | 8660/2761 | 29.05 | `patience_exhausted(no_improve_streak=2)` |
| r2/V23P | 0.80000 | +0.00% | +0.00% | True | 0/0 | 12557/4104 | 29.71 | `patience_exhausted(no_improve_streak=2)` |

| 重复/版本 | 轮 | 父本 | 策略 | 检查 | 失败类 | 决策/J | 本轮调用 | 累计Token(in/out) | 秒 | 停止 |
| :---: | :---: | :--- | :--- | :--- | :--- | :--- | :---: | :---: | :---: | :--- |
| r1/V23 | 1 | `gold` | `state_reg_pruning` | `l0_lint:PROVEN,l1_seq_4state_bmc:BOUNDED_PASS,l2_sim:SIM_PASS` | - | BOUNDED_PASS(POOL)/0.8706 | 1 | 2076/766 | 9.38 |  |
| r1/V23 | 2 | `gold` | `mux_tree_restructure` | `l0_lint:PROVEN,l1_seq_4state_bmc:BOUNDED_PASS,l2_sim:SIM_PASS` | - | BOUNDED_PASS(BEST_T2)/0.7938 | 1 | 4223/1509 | 15.59 |  |
| r1/V23 | 3 | `-` | `counterexample` | `l0_lint:PROVEN,l1_seq_4state_bmc:FAIL` | X_STATE_MISMATCH | counterexample | - | - | 缺失 | - |
| r1/V23 | 3 | `r2_f75f3f2b` | `fsm_encoding_opt` | `l0_lint:PROVEN,l1_seq_4state_bmc:FAIL` | - | PATCH_TRUNCATED/缺失 | 2 | 8735/4373 | 27.29 |  |
| r1/V23 | 4 | `r2_f75f3f2b` | `carry_chain_prefix_tree` | `l0_lint:PROVEN,l1_seq_4state_bmc:BOUNDED_PASS,l2_sim:SIM_PASS` | - | BOUNDED_PASS(POOL)/0.8071 | 1 | 11125/5532 | 35.18 | patience_exhausted(no_improve_streak=2) |
| r1/V23P | 1 | `-` | `counterexample` | `l0_lint:PROVEN,l1_seq_4state_bmc:FAIL` | X_STATE_MISMATCH | counterexample | - | - | 缺失 | - |
| r1/V23P | 1 | `gold` | `state_reg_pruning` | `l0_lint:PROVEN,l1_seq_4state_bmc:BOUNDED_PASS,l2_sim:SIM_PASS,sync_reset_xz_guard:SIM_PASS` | - | BOUNDED_PASS(POOL)/0.8030 | 2 | 3367/858 | 11.27 |  |
| r1/V23P | 2 | `-` | `counterexample` | `l0_lint:PROVEN,l1_seq_4state_bmc:FAIL` | X_STATE_MISMATCH | counterexample | - | - | 缺失 | - |
| r1/V23P | 2 | `-` | `counterexample` | `l0_lint:PROVEN,l1_seq_4state_bmc:FAIL` | X_STATE_MISMATCH | counterexample | - | - | 缺失 | - |
| r1/V23P | 2 | `gold` | `mux_tree_restructure` | `l0_lint:PROVEN,l1_seq_4state_bmc:BOUNDED_PASS,l2_sim:SIM_PASS,sync_reset_xz_guard:SIM_PASS` | - | BOUNDED_PASS(POOL)/0.8256 | 3 | 8896/3262 | 29.67 |  |
| r1/V23P | 3 | `r1_84c054a9` | `fsm_encoding_opt` | `l0_lint:PROVEN,l1_seq_4state_bmc:BOUNDED_PASS,l2_sim:SIM_PASS,sync_reset_xz_guard:SIM_PASS` | - | BOUNDED_PASS(BEST_T2)/0.7902 | 1 | 10771/3855 | 36.90 |  |
| r1/V23P | 4 | `-` | `counterexample` | `l0_lint:PROVEN,l1_seq_4state_bmc:FAIL` | X_STATE_MISMATCH | counterexample | - | - | 缺失 | - |
| r1/V23P | 4 | `-` | `counterexample` | `l0_lint:PROVEN,l1_seq_4state_bmc:FAIL` | X_STATE_MISMATCH | counterexample | - | - | 缺失 | - |
| r1/V23P | 4 | `-` | `counterexample` | `l0_lint:PROVEN,l1_seq_4state_bmc:FAIL` | X_STATE_MISMATCH | counterexample | - | - | 缺失 | - |
| r1/V23P | 4 | `r3_75511fcf` | `resource_sharing_cse` | `l0_lint:PROVEN,l1_seq_4state_bmc:FAIL` | - | FAIL(X_STATE_MISMATCH)/缺失 | 3 | 16226/5068 | 47.52 |  |
| r1/V23P | 5 | `r1_84c054a9` | `cond_arith_refactor` | `l0_lint:PROVEN,l1_seq_4state_bmc:BOUNDED_PASS,l2_sim:SIM_PASS,sync_reset_xz_guard:SIM_PASS` | - | BOUNDED_PASS(POOL)/0.8321 | 1 | 18242/5788 | 55.45 | max_rounds_reached(5/5) |
| r2/V23 | 1 | `-` | `counterexample` | `l0_lint:PROVEN,l1_seq_4state_bmc:FAIL` | X_STATE_MISMATCH | counterexample | - | - | 缺失 | - |
| r2/V23 | 1 | `gold` | `state_reg_pruning` | `l0_lint:PROVEN,l1_seq_4state_bmc:BOUNDED_PASS,l2_sim:SIM_PASS` | - | BOUNDED_PASS(POOL)/0.8551 | 2 | 4211/1379 | 15.12 |  |
| r2/V23 | 2 | `gold` | `mux_tree_restructure` | `l0_lint:PROVEN,l1_seq_4state_bmc:BOUNDED_PASS,l2_sim:SIM_PASS` | - | BOUNDED_PASS(POOL)/0.8367 | 1 | 6351/1997 | 22.23 |  |
| r2/V23 | 3 | `r1_4887fa23` | `fsm_encoding_opt` | `l0_lint:PROVEN,l1_seq_4state_bmc:BOUNDED_PASS,l2_sim:SIM_PASS` | - | BOUNDED_PASS(POOL)/0.8402 | 1 | 8660/2761 | 29.05 | patience_exhausted(no_improve_streak=2) |
| r2/V23P | 1 | `-` | `counterexample` | `l0_lint:PROVEN,l1_seq_4state_bmc:FAIL` | X_STATE_MISMATCH | counterexample | - | - | 缺失 | - |
| r2/V23P | 1 | `-` | `counterexample` | `l0_lint:PROVEN,l1_seq_4state_bmc:FAIL` | X_STATE_MISMATCH | counterexample | - | - | 缺失 | - |
| r2/V23P | 1 | `gold` | `state_reg_pruning` | `l0_lint:PROVEN,l1_seq_4state_bmc:FAIL` | - | FAIL(X_STATE_MISMATCH)/缺失 | 3 | 5232/1724 | 10.45 |  |
| r2/V23P | 2 | `-` | `counterexample` | `l0_lint:PROVEN,l1_seq_4state_bmc:FAIL` | X_STATE_MISMATCH | counterexample | - | - | 缺失 | - |
| r2/V23P | 2 | `-` | `counterexample` | `l0_lint:PROVEN,l1_seq_4state_bmc:FAIL` | X_STATE_MISMATCH | counterexample | - | - | 缺失 | - |
| r2/V23P | 2 | `gold` | `mux_tree_restructure` | `l0_lint:PROVEN,l1_seq_4state_bmc:FAIL` | - | FAIL(X_STATE_MISMATCH)/缺失 | 2 | 9014/3490 | 18.46 |  |
| r2/V23P | 3 | `-` | `counterexample` | `l0_lint:PROVEN,l1_seq_4state_bmc:BOUNDED_PASS,l2_sim:SIM_PASS,sync_reset_xz_guard:FAIL` | X_STATE_MISMATCH | counterexample | - | - | 缺失 | - |
| r2/V23P | 3 | `-` | `counterexample` | `l0_lint:PROVEN,l1_seq_4state_bmc:BOUNDED_PASS,l2_sim:SIM_PASS,sync_reset_xz_guard:FAIL` | X_STATE_MISMATCH | counterexample | - | - | 缺失 | - |
| r2/V23P | 3 | `gold` | `fsm_encoding_opt` | `l0_lint:PROVEN,l1_seq_4state_bmc:BOUNDED_PASS,l2_sim:SIM_PASS,sync_reset_xz_guard:FAIL` | - | FAIL(X_STATE_MISMATCH)/缺失 | 2 | 12557/4104 | 29.71 | patience_exhausted(no_improve_streak=2) |

### `opcode_mac`

| 重复/版本 | 最终 J | `ΔArea%` | `ΔDelay%` | Gold | 终审尝试/否决 | Token (入/出) | 秒 | 终止原因 |
| :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| r1/V23 | 0.78324 | -20.62% | +28.78% | False | 1/0 | 29622/12444 | 44.90 | `patience_exhausted(no_improve_streak=3)` |
| r1/V23P | 0.79019 | -20.05% | +30.15% | False | 1/0 | 31059/16714 | 61.40 | `patience_exhausted(no_improve_streak=3)` |

| 重复/版本 | 轮 | 父本 | 策略 | 检查 | 失败类 | 决策/J | 本轮调用 | 累计Token(in/out) | 秒 | 停止 |
| :---: | :---: | :--- | :--- | :--- | :--- | :--- | :---: | :---: | :---: | :--- |
| r1/V23 | 1 | `gold` | `state_reg_pruning` | `l0_lint:PROVEN,l1a_clk2ff_bmc:BOUNDED_PASS,l1b_sby_prove_abc_pdr:PROVEN` | - | PROVEN(BEST)/0.7832 | 1 | 3580/2765 | 11.97 |  |
| r1/V23 | 2 | `-` | `counterexample` | `l0_lint:PROVEN,l1a_clk2ff_bmc:FAIL` | SEQ_NEQ | counterexample | - | - | 缺失 | - |
| r1/V23 | 2 | `-` | `counterexample` | `l0_lint:PROVEN,l1a_clk2ff_bmc:FAIL` | SEQ_NEQ | counterexample | - | - | 缺失 | - |
| r1/V23 | 2 | `-` | `counterexample` | `l0_lint:PROVEN,l1a_clk2ff_bmc:FAIL` | SEQ_NEQ | counterexample | - | - | 缺失 | - |
| r1/V23 | 2 | `gold` | `mux_tree_restructure` | `l0_lint:PROVEN,l1a_clk2ff_bmc:FAIL` | - | FAIL(SEQ_NEQ)/缺失 | 3 | 16940/5740 | 24.59 |  |
| r1/V23 | 3 | `gold` | `local_sharing` | `-` | - | PARSE_ERROR/缺失 | 1 | 18942/6360 | 26.17 |  |
| r1/V23 | 4 | `-` | `counterexample` | `l0_lint:PROVEN,l1a_clk2ff_bmc:FAIL` | SEQ_NEQ | counterexample | - | - | 缺失 | - |
| r1/V23 | 4 | `gold` | `carry_chain_prefix_tree` | `l0_lint:PROVEN,l1a_clk2ff_bmc:FAIL` | - | PATCH_TRUNCATED/缺失 | 2 | 29622/12444 | 41.50 | patience_exhausted(no_improve_streak=3) |
| r1/V23P | 1 | `gold` | `state_reg_pruning` | `l0_lint:PROVEN,l1a_clk2ff_bmc:BOUNDED_PASS,l1b_sby_prove_abc_pdr:PROVEN,sync_reset_xz_guard:SIM_PASS` | - | PROVEN(BEST)/0.7902 | 1 | 3244/1893 | 10.17 |  |
| r1/V23P | 2 | `-` | `counterexample` | `l0_lint:PROVEN,l1a_clk2ff_bmc:FAIL` | SEQ_NEQ | counterexample | - | - | 缺失 | - |
| r1/V23P | 2 | `gold` | `mux_tree_restructure` | `l0_lint:PROVEN,l1a_clk2ff_bmc:FAIL` | - | PATCH_TRUNCATED/缺失 | 2 | 11336/6861 | 26.95 |  |
| r1/V23P | 3 | `r1_f8f3b9bf` | `pareto_repair_delay` | `l0_lint:PROVEN,l1a_clk2ff_bmc:BOUNDED_PASS,l1b_sby_prove_abc_pdr:PROVEN,sync_reset_xz_guard:SIM_PASS` | - | PROVEN(POOL)/0.8225 | 1 | 14727/8103 | 34.19 |  |
| r1/V23P | 4 | `-` | `counterexample` | `l0_lint:PROVEN,l1a_clk2ff_bmc:FAIL` | SEQ_NEQ | counterexample | - | - | 缺失 | - |
| r1/V23P | 4 | `-` | `counterexample` | `l0_lint:PROVEN,l1a_clk2ff_bmc:FAIL` | SEQ_NEQ | counterexample | - | - | 缺失 | - |
| r1/V23P | 4 | `-` | `counterexample` | `l0_lint:PROVEN,l1a_clk2ff_bmc:FAIL` | SEQ_NEQ | counterexample | - | - | 缺失 | - |
| r1/V23P | 4 | `gold` | `carry_chain_prefix_tree` | `l0_lint:PROVEN,l1a_clk2ff_bmc:FAIL` | - | FAIL(SEQ_NEQ)/缺失 | 3 | 29064/11057 | 46.52 |  |
| r1/V23P | 5 | `gold` | `local_sharing` | `-` | - | PARSE_ERROR/缺失 | 1 | 31059/16714 | 57.89 | patience_exhausted(no_improve_streak=3) |

### `protocol_arbiter`

| 重复/版本 | 最终 J | `ΔArea%` | `ΔDelay%` | Gold | 终审尝试/否决 | Token (入/出) | 秒 | 终止原因 |
| :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| r1/V23 | 0.75973 | -4.44% | -6.02% | False | 1/0 | 44061/16197 | 136.03 | `max_rounds_reached(6/6)` |
| r1/V23P | 0.79020 | -9.63% | +12.78% | False | 1/0 | 67728/15484 | 150.53 | `pre_call_gate: input token budget exceeded (67728+6252 > 70000)` |

| 重复/版本 | 轮 | 父本 | 策略 | 检查 | 失败类 | 决策/J | 本轮调用 | 累计Token(in/out) | 秒 | 停止 |
| :---: | :---: | :--- | :--- | :--- | :--- | :--- | :---: | :---: | :---: | :--- |
| r1/V23 | 1 | `gold` | `cmp_sub_fusion` | `l0_lint:PROVEN,l1_seq_4state_bmc:BOUNDED_PASS,l2_sim:SIM_PASS` | - | BOUNDED_PASS(POOL)/0.9032 | 1 | 4346/2462 | 16.79 |  |
| r1/V23 | 2 | `-` | `counterexample` | `l0_lint:PROVEN,l1_seq_4state_bmc:FAIL` | X_STATE_MISMATCH | counterexample | - | - | 缺失 | - |
| r1/V23 | 2 | `-` | `counterexample` | `l0_lint:PROVEN,l1_seq_4state_bmc:FAIL` | X_STATE_MISMATCH | counterexample | - | - | 缺失 | - |
| r1/V23 | 2 | `-` | `counterexample` | `l0_lint:PROVEN,l1_seq_4state_bmc:FAIL` | X_STATE_MISMATCH | counterexample | - | - | 缺失 | - |
| r1/V23 | 2 | `gold` | `cond_arith_refactor` | `l0_lint:PROVEN,l1_seq_4state_bmc:FAIL` | - | FAIL(X_STATE_MISMATCH)/缺失 | 3 | 21199/6104 | 31.95 |  |
| r1/V23 | 3 | `r1_4d30c74e` | `state_reg_pruning` | `l0_lint:PROVEN,l1_seq_4state_bmc:BOUNDED_PASS,l2_sim:SIM_PASS` | - | BOUNDED_PASS(BEST_T2)/0.7597 | 1 | 25305/8315 | 46.03 |  |
| r1/V23 | 4 | `r3_c6752ca7` | `fsm_encoding_opt` | `l0_lint:PROVEN,l1_seq_4state_bmc:BOUNDED_PASS,l2_sim:SIM_PASS` | - | BOUNDED_PASS(POOL)/0.9095 | 1 | 29240/10799 | 67.09 |  |
| r1/V23 | 5 | `r3_c6752ca7` | `resource_sharing_cse` | `l0_lint:PROVEN,l1_seq_4state_bmc:BOUNDED_PASS,l2_sim:SIM_PASS` | - | BOUNDED_PASS(POOL)/0.8017 | 1 | 33255/13301 | 82.91 |  |
| r1/V23 | 6 | `-` | `counterexample` | `l0_lint:PROVEN,l1_seq_4state_bmc:FAIL` | X_STATE_MISMATCH | counterexample | - | - | 缺失 | - |
| r1/V23 | 6 | `gold` | `mux_tree_restructure` | `l0_lint:PROVEN,l1_seq_4state_bmc:BOUNDED_PASS,l2_sim:SIM_PASS` | - | BOUNDED_PASS(POOL)/0.9056 | 2 | 44061/16197 | 100.41 | max_rounds_reached(6/6) |
| r1/V23P | 1 | `-` | `counterexample` | `l0_lint:PROVEN,l1_seq_4state_bmc:FAIL` | X_STATE_MISMATCH | counterexample | - | - | 缺失 | - |
| r1/V23P | 1 | `-` | `counterexample` | `l0_lint:PROVEN,l1_seq_4state_bmc:FAIL` | X_STATE_MISMATCH | counterexample | - | - | 缺失 | - |
| r1/V23P | 1 | `-` | `counterexample` | `l0_lint:PROVEN,l1_seq_4state_bmc:FAIL` | X_STATE_MISMATCH | counterexample | - | - | 缺失 | - |
| r1/V23P | 1 | `gold` | `resource_sharing_cse` | `l0_lint:PROVEN,l1_seq_4state_bmc:FAIL` | - | FAIL(X_STATE_MISMATCH)/缺失 | 3 | 15700/4364 | 15.64 |  |
| r1/V23P | 2 | `-` | `counterexample` | `l0_lint:PROVEN,l1_seq_4state_bmc:BOUNDED_PASS,l2_sim:SIM_PASS,sync_reset_xz_guard:FAIL` | X_STATE_MISMATCH | counterexample | - | - | 缺失 | - |
| r1/V23P | 2 | `-` | `counterexample` | `l0_lint:PROVEN,l1_seq_4state_bmc:BOUNDED_PASS,l2_sim:SIM_PASS,sync_reset_xz_guard:FAIL` | X_STATE_MISMATCH | counterexample | - | - | 缺失 | - |
| r1/V23P | 2 | `gold` | `mux_tree_restructure` | `l0_lint:PROVEN,l1_seq_4state_bmc:BOUNDED_PASS,l2_sim:SIM_PASS,sync_reset_xz_guard:SIM_PASS` | - | BOUNDED_PASS(POOL)/0.8926 | 3 | 32576/6928 | 49.95 |  |
| r1/V23P | 3 | `r2_2630e237` | `state_reg_pruning` | `l0_lint:PROVEN,l1_seq_4state_bmc:BOUNDED_PASS,l2_sim:SIM_PASS,sync_reset_xz_guard:SIM_PASS` | - | BOUNDED_PASS(BEST_T2)/0.7902 | 2 | 40727/11311 | 75.66 |  |
| r1/V23P | 4 | `-` | `counterexample` | `l0_lint:PROVEN,l1_seq_4state_bmc:BOUNDED_PASS,l2_sim:SIM_PASS,sync_reset_xz_guard:FAIL` | X_STATE_MISMATCH | counterexample | - | - | 缺失 | - |
| r1/V23P | 4 | `-` | `counterexample` | `l0_lint:PROVEN,l1_seq_4state_bmc:FAIL` | X_STATE_MISMATCH | counterexample | - | - | 缺失 | - |
| r1/V23P | 4 | `-` | `counterexample` | `l0_lint:PROVEN,l1_seq_4state_bmc:BOUNDED_PASS,l2_sim:SIM_PASS,sync_reset_xz_guard:FAIL` | X_STATE_MISMATCH | counterexample | - | - | 缺失 | - |
| r1/V23P | 4 | `r3_280da8ec` | `pareto_repair_delay` | `l0_lint:PROVEN,l1_seq_4state_bmc:BOUNDED_PASS,l2_sim:SIM_PASS,sync_reset_xz_guard:FAIL` | - | FAIL(X_STATE_MISMATCH)/缺失 | 3 | 57356/13823 | 102.70 |  |
| r1/V23P | 5 | `-` | `counterexample` | `l0_lint:PROVEN,l1_seq_4state_bmc:FAIL` | X_STATE_MISMATCH | counterexample | - | - | 缺失 | - |
| r1/V23P | 5 | `-` | `counterexample` | `l0_lint:PROVEN,l1_seq_4state_bmc:FAIL` | X_STATE_MISMATCH | counterexample | - | - | 缺失 | - |
| r1/V23P | 5 | `-` | `stop` | `-` | - | stop | - | - | 缺失 | - |

## 6. 残缺/中断配对

无残缺配对。

## 7. 全部任务逐题审计明细

| 任务 | 重算 J | 归档差 | `ΔArea%` | `ΔDelay%` | 轮数 | Token(入/出) | 秒 | 终审尝试/否决 | Gold/原因 | 终止原因 | 失败类 | RTL SHA256 |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- | :--- | :--- | :--- |
| `hidden_sim/sim_h1/r1/V23` | 0.74637 | 0.000002 | -11.28% | +0.92% | 4 | 19552/5916 | 52.06 | 1/0 | False/- | `patience_exhausted(no_improve_streak=2)` | SEQ_NEQ:6 | `fa57dc59a17bd869` |
| `hidden_sim/sim_h1/r1/V23P` | 0.73761 | 0.000001 | -11.33% | -1.91% | 5 | 23265/8105 | 87.75 | 1/0 | False/- | `max_rounds_reached(5/5)` | PATCH_TRUNCATED:1,SEQ_NEQ:4 | `7f658108165475a0` |
| `hidden_sim/sim_h1/r2/V23` | 0.74637 | 0.000002 | -11.28% | +0.92% | 4 | 23098/6291 | 54.34 | 1/0 | False/- | `patience_exhausted(no_improve_streak=2)` | SEQ_NEQ:7 | `fa57dc59a17bd869` |
| `hidden_sim/sim_h1/r2/V23P` | 0.71887 | 0.000004 | -5.52% | -17.84% | 5 | 29888/11274 | 95.97 | 1/0 | False/- | `max_rounds_reached(5/5)` | SEQ_NEQ:6,SYNTAX_ERROR:1 | `eb512da51175a936` |
| `hidden_sim/sim_h2/r1/V23` | 0.77611 | 0.000000 | -2.91% | -3.11% | 5 | 21456/8095 | 46.86 | 1/0 | False/- | `max_rounds_reached(5/5)` | SEQ_NEQ:3 | `0e70deab5ba2770b` |
| `hidden_sim/sim_h2/r1/V23P` | 0.77681 | 0.000004 | +0.22% | -8.10% | 5 | 14820/6859 | 43.92 | 1/0 | False/- | `max_rounds_reached(5/5)` | - | `8420863ee17d7b5d` |
| `hidden_sim/sim_h2/r2/V23` | 0.77446 | 0.000005 | -0.33% | -7.97% | 5 | 20510/8507 | 56.16 | 1/0 | False/- | `max_rounds_reached(5/5)` | SEQ_NEQ:1 | `d5b93a0f6918aece` |
| `hidden_sim/sim_h2/r2/V23P` | 0.77681 | 0.000004 | +0.22% | -8.10% | 4 | 14929/7053 | 33.91 | 1/0 | False/- | `patience_exhausted(no_improve_streak=2)` | SEQ_NEQ:2 | `437480e172568b38` |
| `hidden_sim/sim_h3/r1/V23` | 0.80000 | 0.000000 | +0.00% | +0.00% | 3 | 7375/2979 | 66.02 | 0/0 | True/no_improvement | `patience_exhausted(no_improve_streak=2)` | - | `8d1ecebb625e778b` |
| `hidden_sim/sim_h3/r1/V23P` | 0.75047 | 0.000005 | -4.89% | -8.36% | 5 | 18192/5870 | 157.42 | 1/0 | False/- | `max_rounds_reached(5/5)` | X_STATE_MISMATCH:4 | `640132bfac10d224` |
| `hidden_sim/sim_h3/r2/V23` | 0.77009 | 0.000002 | -8.65% | +4.45% | 4 | 12867/4979 | 128.48 | 1/0 | False/- | `patience_exhausted(no_improve_streak=2)` | X_STATE_MISMATCH:1 | `574453ee02dfa1a7` |
| `hidden_sim/sim_h3/r2/V23P` | 0.73421 | 0.000001 | -12.66% | -0.83% | 5 | 17902/5841 | 135.19 | 1/0 | False/- | `max_rounds_reached(5/5)` | X_STATE_MISMATCH:2 | `eac3ccbef1da9f4e` |
| `hidden_sim/sim_h4/r1/V23` | 0.70966 | 0.000000 | -7.24% | -18.04% | 3 | 7014/2729 | 22.13 | 1/0 | False/- | `patience_exhausted(no_improve_streak=2)` | - | `387302f01f235563` |
| `hidden_sim/sim_h4/r1/V23P` | 0.71159 | 0.000004 | -7.77% | -16.53% | 5 | 14931/4715 | 44.66 | 1/0 | False/- | `max_rounds_reached(5/5)` | SEQ_NEQ:3 | `f4af30ff9e5c32e4` |
| `hidden_sim/sim_h4/r2/V23` | 0.70966 | 0.000000 | -7.24% | -18.04% | 3 | 9460/2856 | 21.68 | 1/0 | False/- | `patience_exhausted(no_improve_streak=2)` | SEQ_NEQ:1 | `b20c6cd2d994319e` |
| `hidden_sim/sim_h4/r2/V23P` | 0.68998 | 0.000003 | -11.58% | -17.38% | 4 | 10195/3605 | 27.88 | 1/0 | False/- | `patience_exhausted(no_improve_streak=2)` | SEQ_NEQ:1 | `748207fbf285182b` |
| `public/case1/r1/V23` | 0.77817 | 0.000005 | -4.65% | +0.47% | 4 | 11679/3611 | 31.09 | 1/0 | False/- | `max_rounds_reached(4/4)` | - | `5bf664e0372f8656` |
| `public/case1/r1/V23P` | 0.80000 | 0.000000 | +0.00% | +0.00% | 4 | 11223/6097 | 32.77 | 1/1 | True/quarantined | `max_rounds_reached(4/4)` | - | `dbfdb5cbbbd3f157` |
| `public/case1/r2/V23` | 0.79048 | 0.000002 | -2.33% | +0.70% | 3 | 7437/2686 | 20.63 | 1/0 | False/- | `patience_exhausted(no_improve_streak=2)` | - | `4ffbe1b70920896c` |
| `public/case1/r2/V23P` | 0.77817 | 0.000005 | -4.65% | +0.47% | 4 | 9895/3776 | 26.32 | 1/0 | False/- | `max_rounds_reached(4/4)` | - | `de57568f838b535c` |
| `public/case2/r1/V23` | 0.66722 | 0.000003 | +2.77% | -48.88% | 4 | 19100/7565 | 42.84 | 1/0 | False/- | `max_rounds_reached(4/4)` | PATCH_TRUNCATED:1,SYNTAX_ERROR:1,X_STATE_MISMATCH:3 | `c5808d57de7cafb3` |
| `public/case2/r1/V23P` | 0.70052 | 0.000003 | +0.46% | -33.93% | 4 | 17356/4861 | 40.57 | 1/0 | False/- | `max_rounds_reached(4/4)` | X_STATE_MISMATCH:6 | `834c11062e226a2d` |
| `public/case2/r2/V23` | 0.65713 | 0.000002 | +0.46% | -48.39% | 3 | 8488/3354 | 30.86 | 1/0 | False/- | `patience_exhausted(no_improve_streak=2)` | X_STATE_MISMATCH:1 | `8a645bda8d30c46f` |
| `public/case2/r2/V23P` | 0.69392 | 0.000002 | +9.47% | -51.14% | 4 | 15217/5003 | 46.20 | 2/1 | False/- | `max_rounds_reached(4/4)` | X_STATE_MISMATCH:4 | `355050fc2ffaf851` |
| `public/case3/r1/V23` | 0.77041 | 0.000000 | -9.79% | +6.45% | 3 | 6400/2250 | 23.72 | 1/0 | False/- | `patience_exhausted(no_improve_streak=2)` | - | `ed602fd9b3d2f889` |
| `public/case3/r1/V23P` | 0.80000 | 0.000000 | +0.00% | +0.00% | 3 | 12417/5993 | 31.92 | 0/0 | True/no_improvement | `patience_exhausted(no_improve_streak=2)` | COMB_NEQ:1,PATCH_TRUNCATED:1,SYNTAX_ERROR:2 | `ec8a083638dbd360` |
| `public/case3/r2/V23` | 0.79153 | 0.000005 | -4.97% | +5.46% | 4 | 22586/4977 | 37.25 | 1/0 | False/- | `max_rounds_reached(4/4)` | COMB_NEQ:9 | `e60ff615ebaf83c2` |
| `public/case3/r2/V23P` | 0.77301 | 0.000004 | -3.64% | -2.93% | 4 | 14376/3779 | 32.97 | 1/0 | False/- | `max_rounds_reached(4/4)` | COMB_NEQ:5 | `f96a4d06bb8e9927` |
| `public/case4/r1/V23` | 0.69810 | 0.000000 | -17.94% | -4.06% | 3 | 3263/2165 | 39.11 | 1/0 | False/- | `polish_no_gain` | - | `6e945f9704a1326a` |
| `public/case4/r1/V23P` | 0.69810 | 0.000000 | -17.94% | -4.06% | 3 | 2978/1119 | 35.27 | 1/0 | False/- | `polish_no_gain` | - | `6e945f9704a1326a` |
| `public/case4/r2/V23` | 0.69810 | 0.000000 | -17.94% | -4.06% | 3 | 3263/2103 | 38.18 | 1/0 | False/- | `polish_failed` | COMB_NEQ:1 | `6e945f9704a1326a` |
| `public/case4/r2/V23P` | 0.69810 | 0.000000 | -17.94% | -4.06% | 3 | 2978/1274 | 35.37 | 1/0 | False/- | `polish_no_gain` | - | `6e945f9704a1326a` |
| `public/case5/r1/V23` | 0.79486 | 0.000004 | +2.16% | -5.31% | 5 | 23235/6273 | 52.51 | 1/0 | False/- | `max_rounds_reached(5/5)` | SEQ_NEQ:2 | `ec2195674151f539` |
| `public/case5/r1/V23P` | 0.77741 | 0.000003 | -5.86% | +2.23% | 4 | 11582/3168 | 30.35 | 1/0 | False/- | `patience_exhausted(no_improve_streak=2)` | SYNTAX_ERROR:1 | `78e56550f7fffcc8` |
| `public/case5/r2/V23` | 0.78696 | 0.000004 | -3.85% | +2.07% | 5 | 15865/4452 | 40.70 | 1/0 | False/- | `max_rounds_reached(5/5)` | SEQ_NEQ:1 | `8c64421089e5857e` |
| `public/case5/r2/V23P` | 0.77741 | 0.000003 | -5.86% | +2.23% | 4 | 9694/3234 | 29.38 | 1/0 | False/- | `patience_exhausted(no_improve_streak=2)` | - | `da18290c22aea0e5` |
| `public/case6/r1/V23` | 0.79385 | 0.000003 | -0.52% | -1.18% | 4 | 11125/5532 | 45.71 | 1/0 | False/- | `patience_exhausted(no_improve_streak=2)` | PATCH_TRUNCATED:1,X_STATE_MISMATCH:1 | `f4595118d5a04c34` |
| `public/case6/r1/V23P` | 0.79022 | 0.000003 | -0.62% | -2.22% | 5 | 18242/5788 | 70.27 | 1/0 | False/- | `max_rounds_reached(5/5)` | X_STATE_MISMATCH:6 | `a60070bc091a9fc5` |
| `public/case6/r2/V23` | 0.80000 | 0.000000 | +0.00% | +0.00% | 3 | 8660/2761 | 29.05 | 0/0 | True/no_improvement | `patience_exhausted(no_improve_streak=2)` | X_STATE_MISMATCH:1 | `5ee34c8a8e29aa89` |
| `public/case6/r2/V23P` | 0.80000 | 0.000000 | +0.00% | +0.00% | 3 | 12557/4104 | 29.71 | 0/0 | True/no_improvement | `patience_exhausted(no_improve_streak=2)` | X_STATE_MISMATCH:6 | `5ee34c8a8e29aa89` |
| `public/case7/r1/V23` | 0.63784 | 0.000001 | -17.84% | -24.32% | 5 | 5383/1380 | 40.59 | 1/0 | False/- | `polish_failed` | - | `ae05e77e6f209542` |
| `public/case7/r1/V23P` | 0.63831 | 0.000004 | -17.61% | -24.55% | 5 | 5097/4096 | 44.62 | 1/0 | False/- | `polish_failed` | PARSE_ERROR:1 | `6f78fa78358d0b6a` |
| `public/case7/r2/V23` | 0.63784 | 0.000001 | -17.84% | -24.32% | 5 | 5383/2941 | 41.28 | 1/0 | False/- | `polish_failed` | SEQ_NEQ:1 | `ae05e77e6f209542` |
| `public/case7/r2/V23P` | 0.63831 | 0.000004 | -17.61% | -24.55% | 5 | 5097/2853 | 45.20 | 1/0 | False/- | `polish_no_gain` | - | `6f78fa78358d0b6a` |
| `public/case8/r1/V23` | 0.80000 | 0.000000 | +0.00% | +0.00% | 3 | 23081/6702 | 34.83 | 0/0 | True/no_improvement | `patience_exhausted(no_improve_streak=2)` | SEQ_NEQ:8 | `d0bb171e8b6b701c` |
| `public/case8/r1/V23P` | 0.80000 | 0.000000 | +0.00% | +0.00% | 3 | 16826/5687 | 37.73 | 0/0 | True/no_improvement | `patience_exhausted(no_improve_streak=2)` | SEQ_NEQ:2,X_STATE_MISMATCH:1 | `d0bb171e8b6b701c` |
| `public/case8/r2/V23` | 0.77958 | 0.000003 | +1.91% | -10.00% | 3 | 25774/10431 | 55.92 | 1/0 | False/- | `patience_exhausted(no_improve_streak=2)` | SEQ_NEQ:5 | `5095f3ca55b9cbf4` |
| `public/case8/r2/V23P` | 0.78558 | 0.000003 | -0.36% | -4.21% | 4 | 23460/10921 | 72.15 | 1/0 | False/- | `patience_exhausted(no_improve_streak=2)` | SEQ_NEQ:3,X_STATE_MISMATCH:2 | `87864f6ae82d9744` |
| `blind/bypass_queue/r1/V23` | 0.75220 | 0.000005 | -11.08% | +2.52% | 6 | 30827/11981 | 73.59 | 1/0 | False/- | `max_rounds_reached(6/6)` | SEQ_NEQ:2 | `59d05c53aa2ff2fd` |
| `blind/bypass_queue/r1/V23P` | 0.74446 | 0.000000 | -11.49% | +0.64% | 6 | 58334/9678 | 77.14 | 1/0 | False/- | `max_rounds_reached(6/6)` | SEQ_NEQ:6,X_STATE_MISMATCH:3 | `3c86c8dd9bd7e8b7` |
| `blind/opcode_mac/r1/V23` | 0.78324 | 0.000003 | -20.62% | +28.78% | 4 | 29622/12444 | 44.90 | 1/0 | False/- | `patience_exhausted(no_improve_streak=3)` | PARSE_ERROR:1,PATCH_TRUNCATED:1,SEQ_NEQ:4 | `59e88dfc3e315349` |
| `blind/opcode_mac/r1/V23P` | 0.79019 | 0.000004 | -20.05% | +30.15% | 5 | 31059/16714 | 61.40 | 1/0 | False/- | `patience_exhausted(no_improve_streak=3)` | PARSE_ERROR:1,PATCH_TRUNCATED:1,SEQ_NEQ:4 | `c8ba59cd66e1ef41` |
| `blind/pipeline_arithmetic/r1/V23` | 0.72919 | 0.000004 | -8.40% | -9.60% | 6 | 41134/16758 | 82.97 | 1/0 | False/- | `max_rounds_reached(6/6)` | SEQ_NEQ:4 | `0626325f9a6a709c` |
| `blind/pipeline_arithmetic/r1/V23P` | 0.80000 | 0.000000 | +0.00% | +0.00% | 4 | 39207/12239 | 51.60 | 0/0 | True/no_improvement | `patience_exhausted(no_improve_streak=3)` | SEQ_NEQ:1,SYNTAX_ERROR:2,X_STATE_MISMATCH:6 | `c47a8c5ad99bdf5c` |
| `blind/protocol_arbiter/r1/V23` | 0.75973 | 0.000001 | -4.44% | -6.02% | 6 | 44061/16197 | 136.03 | 1/0 | False/- | `max_rounds_reached(6/6)` | X_STATE_MISMATCH:4 | `d8d8e0ecc4f28077` |
| `blind/protocol_arbiter/r1/V23P` | 0.79020 | 0.000002 | -9.63% | +12.78% | 5 | 67728/15484 | 150.53 | 1/0 | False/- | `pre_call_gate: input token budget exceeded (67728+6252 > 70000)` | X_STATE_MISMATCH:10 | `5524042ef2828df1` |

## 8. 账本与费用核对

- 账本存在：`True` · 熔断：`False`（原因：无）
- 物理请求数：总计 `351`、已结算 `351`、待核 `0`
- 账本已结算：`¥4.779126`（微元 `4779126`）· 待核预留：`¥0.000000`（微元 `0`）
- 逐题 `summary.json` 估算合计：`¥4.779160` · 差额：`¥-0.000034`
- 总承诺费用：`¥4.779126` / 上限 `¥10.00`

## 9. 并发降级事件

- `287.894s`: `jobs 4 -> 3` (timeouts=2, task={'exp': 'A', 'suite': 'hidden_sim', 'case': 'sim_h1', 'repeat': 1, 'variant': 'V23P'})
