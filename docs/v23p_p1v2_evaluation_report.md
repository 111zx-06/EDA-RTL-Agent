# RTL 优化 Agent v23p_p1v2_release（V23P vs V23）同批配对评测报告

- 运行目录：`/mnt/c/workspace/EDA/output/v23p_live_p1v2` · 模式：`live` · 初始并发：`jobs=4`（结束时 `active_jobs=3`，降并发事件：`1`）
- 固定配置：`deepseek-flash`、`reasoning_effort=none`、`INIT_BEAM_K=2`、`use_cache=False`、`DEEPSEEK_MAX_TOKENS=16384`、`VERILATOR_BIN=unset`
- 完成状态：`complete=True` · 任务行：`56/56` · 完整配对：`28/28` · 残缺配对：`0`
- 端到端墙钟时间：**`1090.16s`** · 离线门禁：`174`
- 账本费用：已结算 **`¥4.12728`** + 待核预留 `¥0.00000` = `¥4.12728` / 上限 `¥10.00`（`halted=False`）
- 原始证据：`manifest.json`、`results.json`、`calls.jsonl`、`pairs.csv`、逐题 `summary.json`/`report.md`/`optimized.v`

## 1. 快照完整性核查

- `V23` (`/mnt/c/workspace/EDA/output/v23_frozen_candidate`): OK (`legacy_src_digest=0ce7b0154b4f354a...`, 88 文件)
- `V23P` (`/mnt/c/workspace/EDA/output/v23p_frozen_p1v2_release`): OK (`legacy_src_digest=3b901f965ccea5f8...`, 91 文件)

## 2. 按套件汇总（V23P vs V23 同批配对）

### 公开 8 题 (`public`)

| 重复 | 版本 | 题数 | 优化率 | 均值 J | 中位 J | 最差 J | 面积均变% | 延时均变% | Token (入/出/总) | 累计秒 | 费用 (¥) | 补丁截断率 | 生成截断率 | 终审否决/回滚 |
| :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| 1 | V23 | 8 | 6/8 (75.0%) | 0.73832 | 0.77779 | 0.80000 | -7.03% | -8.85% | 72554/27394/99948 | 264.67 | 0.3643 | 0/6 (0.0%) | 0/24 (0.0%) | 0/0 |
| 1 | V23P | 8 | 8/8 (100.0%) | 0.70950 | 0.69774 | 0.78558 | -8.57% | -15.88% | 69419/23300/92719 | 330.83 | 0.3252 | 0/6 (0.0%) | 0/23 (0.0%) | 0/0 |
| 2 | V23 | 8 | 6/8 (75.0%) | 0.74554 | 0.77274 | 0.80000 | -5.67% | -8.71% | 94070/39036/133106 | 321.70 | 0.5004 | 2/9 (22.2%) | 0/27 (0.0%) | 0/0 |
| 2 | V23P | 8 | 8/8 (100.0%) | 0.71236 | 0.69774 | 0.78864 | -9.45% | -13.46% | 71384/23678/95062 | 315.62 | 0.3322 | 0/9 (0.0%) | 0/21 (0.0%) | 0/0 |
| 汇总 | V23 | 16 | 12/16 (75.0%) | 0.74193 | 0.77741 | 0.80000 | -6.35% | -8.78% | 166624/66430/233054 | 586.37 | 0.8647 | 2/15 (13.3%) | 0/51 (0.0%) | 0/0 |
| 汇总 | V23P | 16 | 16/16 (100.0%) | 0.71093 | 0.69774 | 0.78864 | -9.01% | -14.67% | 140803/46978/187781 | 646.45 | 0.6574 | 0/15 (0.0%) | 0/44 (0.0%) | 0/0 |

同批配对 `V23P − V23`（共 `16` 对）：均值 `-0.03100`、中位 `-0.00291`、最差 `+0.02058`、**胜/平/负 = `8/4/4`**。

### 自建模拟 4 题 (`hidden_sim`)

| 重复 | 版本 | 题数 | 优化率 | 均值 J | 中位 J | 最差 J | 面积均变% | 延时均变% | Token (入/出/总) | 累计秒 | 费用 (¥) | 补丁截断率 | 生成截断率 | 终审否决/回滚 |
| :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| 1 | V23 | 4 | 2/4 (50.0%) | 0.75829 | 0.76175 | 0.80000 | -5.00% | -5.56% | 84475/29039/113514 | 232.20 | 0.4013 | 0/14 (0.0%) | 0/15 (0.0%) | 0/0 |
| 1 | V23P | 4 | 4/4 (100.0%) | 0.76032 | 0.76759 | 0.79551 | -8.19% | +0.42% | 54808/18524/73332 | 258.84 | 0.2578 | 0/6 (0.0%) | 0/16 (0.0%) | 0/0 |
| 2 | V23 | 4 | 3/4 (75.0%) | 0.75884 | 0.76286 | 0.80000 | -4.24% | -6.65% | 59524/21612/81136 | 290.78 | 0.2919 | 0/7 (0.0%) | 0/16 (0.0%) | 0/0 |
| 2 | V23P | 4 | 4/4 (100.0%) | 0.75409 | 0.76159 | 0.78352 | -6.92% | -3.77% | 52312/17698/70010 | 302.24 | 0.2462 | 0/5 (0.0%) | 0/16 (0.0%) | 0/0 |
| 汇总 | V23 | 8 | 5/8 (62.5%) | 0.75857 | 0.76286 | 0.80000 | -4.62% | -6.11% | 143999/50651/194650 | 522.98 | 0.6932 | 0/21 (0.0%) | 0/31 (0.0%) | 0/0 |
| 汇总 | V23P | 8 | 8/8 (100.0%) | 0.75720 | 0.76159 | 0.79551 | -7.55% | -1.67% | 107120/36222/143342 | 561.08 | 0.5040 | 0/11 (0.0%) | 0/32 (0.0%) | 0/0 |

同批配对 `V23P − V23`（共 `8` 对）：均值 `-0.00136`、中位 `+0.00000`、最差 `+0.03461`、**胜/平/负 = `3/2/3`**。

### 自建盲测 4 题 (`blind`)

| 重复 | 版本 | 题数 | 优化率 | 均值 J | 中位 J | 最差 J | 面积均变% | 延时均变% | Token (入/出/总) | 累计秒 | 费用 (¥) | 补丁截断率 | 生成截断率 | 终审否决/回滚 |
| :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| 1 | V23 | 4 | 4/4 (100.0%) | 0.76682 | 0.76541 | 0.77833 | -9.88% | +5.41% | 129456/46347/175803 | 344.74 | 0.6297 | 1/12 (8.3%) | 0/18 (0.0%) | 0/0 |
| 1 | V23P | 4 | 3/4 (75.0%) | 0.77679 | 0.79151 | 0.80000 | -4.35% | -0.48% | 193189/48984/242173 | 418.40 | 0.7782 | 0/20 (0.0%) | 0/24 (0.0%) | 0/0 |
| 汇总 | V23 | 4 | 4/4 (100.0%) | 0.76682 | 0.76541 | 0.77833 | -9.88% | +5.41% | 129456/46347/175803 | 344.74 | 0.6297 | 1/12 (8.3%) | 0/18 (0.0%) | 0/0 |
| 汇总 | V23P | 4 | 3/4 (75.0%) | 0.77679 | 0.79151 | 0.80000 | -4.35% | -0.48% | 193189/48984/242173 | 418.40 | 0.7782 | 0/20 (0.0%) | 0/24 (0.0%) | 0/0 |

同批配对 `V23P − V23`（共 `4` 对）：均值 `+0.00997`、中位 `+0.02329`、最差 `+0.03690`、**胜/平/负 = `1/0/3`**。

## 3. 公开 8 题达标判定与历史 D 非同批参考

| 重复 | 版本 | 改善数 (目标 ≥7/8) | 均值 J (目标 ≤0.720) | Token (目标 ≤145,000) | 累计秒 | 达标? |
| :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| r1 | V23 | 6/8 (✗) | 0.73832 (✗) | 99948 (✓) | 264.67 | **否** |
| r1 | V23P | 8/8 (✓) | 0.70950 (✓) | 92719 (✓) | 330.83 | **是** |
| r2 | V23 | 6/8 (✗) | 0.74554 (✗) | 133106 (✓) | 321.70 | **否** |
| r2 | V23P | 8/8 (✓) | 0.71236 (✓) | 95062 (✓) | 315.62 | **是** |

### 历史 `output/v23_live_paired/` D 组（**非同批参考**）

> **说明**：以下 D 组数据取自历史归档 [output/v23_live_paired/](../output/v23_live_paired)，与本次 `V23P vs V23` 评测**非同批、非配对采样**，仅作趋势参考。

| 重复 | 版本 | 改善数 | 均值 J | 中位 J | 最差 J | 面积均变% | 延时均变% | Token (入/出/总) | 累计秒 |
| :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| r1 | D *(非同批)* | 7/8 | 0.73316 | 0.75972 | 0.80000 | -6.63% | -11.23% | 146080/53089/199169 | 350.77 |
| r2 | D *(非同批)* | 7/8 | 0.73459 | 0.77560 | 0.80000 | -7.80% | -8.81% | 158600/57346/215946 | 362.07 |

## 4. 新特性触发与拦截统计（全部任务 vs 重点 5 题）

| 范围 | 版本 | 任务数 | `pareto_repair` 触发次数 | `block_patch` 启用轮 / S/R输出 / 截断 / 失败 | `sync_reset_xz_guard` 事件 (PASS/FAIL/INC) | `bounded_4state_k10` 回退任务数 (ys文件数) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| 全部任务 | V23 | 28 | 1 | 22/0/0/1 | 0 | 5 (34) |
| 全部任务 | V23P | 28 | 4 | 21/21/0/1 | 87 (77/10/0) | 5 (40) |
| 重点 5 题 | V23 | 8 | 0 | 5/0/0/1 | 0 | 3 (15) |
| 重点 5 题 | V23P | 8 | 1 | 8/8/0/1 | 28 (23/5/0) | 3 (25) |

## 5. 重点 5 题（`case2` / `case5` / `case6` / `opcode_mac` / `protocol_arbiter`）逐轮追踪

### `case2`

| 重复/版本 | 最终 J | `ΔArea%` | `ΔDelay%` | Gold | 终审尝试/否决 | Token (入/出) | 秒 | 终止原因 |
| :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| r1/V23 | 0.62573 | -9.47% | -42.31% | False | 1/0 | 13147/4807 | 42.66 | `max_rounds_reached(4/4)` |
| r1/V23P | 0.63180 | -9.47% | -40.28% | False | 1/0 | 2058/837 | 18.42 | `polish_no_gain` |
| r2/V23 | 0.69889 | -0.46% | -32.93% | False | 1/0 | 17886/6910 | 56.30 | `max_rounds_reached(4/4)` |
| r2/V23P | 0.63180 | -9.47% | -40.28% | False | 1/0 | 2058/875 | 18.21 | `polish_no_gain` |

| 重复/版本 | 轮 | 父本 | 策略 | 检查 | 失败类 | 决策/J | 本轮调用 | 累计Token(in/out) | 秒 | 停止 |
| :---: | :---: | :--- | :--- | :--- | :--- | :--- | :---: | :---: | :---: | :--- |
| r1/V23 | 1 | `-` | `counterexample` | `l0_lint:PROVEN,l1_comb_4state:FAIL` | X_STATE_MISMATCH | counterexample | - | - | 缺失 | - |
| r1/V23 | 1 | `gold` | `control_data_decouple` | `l0_lint:PROVEN,l1_comb_4state:PROVEN,l2_sim:SIM_PASS` | - | PROVEN(BEST)/0.6571 | 2 | 4310/1262 | 10.44 |  |
| r1/V23 | 2 | `-` | `counterexample` | `l0_lint:PROVEN,l1_comb_4state:FAIL` | X_STATE_MISMATCH | counterexample | - | - | 缺失 | - |
| r1/V23 | 2 | `gold` | `safe_equiv_cleanup` | `l0_lint:PROVEN,l1_comb_4state:PROVEN,l2_sim:SIM_PASS` | - | PROVEN(BEST)/0.6257 | 2 | 8479/2185 | 17.14 |  |
| r1/V23 | 3 | `r2_1f5efbb3` | `carry_chain_prefix_tree` | `l0_lint:PROVEN,l1_comb_4state:PROVEN,l2_sim:SIM_PASS` | - | PROVEN(POOL)/0.7514 | 1 | 10746/3367 | 24.22 |  |
| r1/V23 | 4 | `r1_086370a2` | `carry_select_precompute` | `l0_lint:PROVEN,l1_comb_4state:PROVEN,l2_sim:SIM_PASS` | - | PROVEN(POOL)/0.7085 | 1 | 13147/4807 | 38.00 | max_rounds_reached(4/4) |
| r1/V23P | 1 | `gold` | `inc_latemux` | `l0_lint:PROVEN,l1_comb_4state:PROVEN,l1_comb_xprop:PROVEN,l2_sim:SIM_PASS` | - | PROVEN(BEST)/0.6318 | 0 | 0/0 | 4.90 |  |
| r1/V23P | 2 | `gold` | `inc_split3` | `l0_lint:PROVEN,l1_comb_4state:PROVEN,l1_comb_xprop:PROVEN,l2_sim:SIM_PASS` | - | PROVEN(POOL)/0.6725 | 0 | 0/0 | 7.06 |  |
| r1/V23P | 3 | `r1_995b2102` | `critical_path_polish` | `l0_lint:PROVEN,l1_comb_4state:PROVEN,l1_comb_xprop:PROVEN,l2_sim:SIM_PASS` | - | PROVEN(POOL)/0.6905 | 1 | 2058/837 | 12.97 | polish_no_gain |
| r2/V23 | 1 | `-` | `counterexample` | `l0_lint:PROVEN,l1_comb_4state:FAIL` | X_STATE_MISMATCH | counterexample | - | - | 缺失 | - |
| r2/V23 | 1 | `gold` | `control_data_decouple` | `l0_lint:PROVEN,l1_comb_4state:PROVEN,l2_sim:SIM_PASS` | - | PROVEN(BEST)/0.7416 | 2 | 4771/1912 | 19.43 |  |
| r2/V23 | 2 | `gold` | `safe_equiv_cleanup` | `l0_lint:PROVEN,l1_comb_4state:PROVEN,l2_sim:SIM_PASS` | - | PROVEN(BEST)/0.6989 | 1 | 6876/2794 | 25.28 |  |
| r2/V23 | 3 | `-` | `counterexample` | `l0_lint:PROVEN,l1_comb_4state:FAIL` | X_STATE_MISMATCH | counterexample | - | - | 缺失 | - |
| r2/V23 | 3 | `-` | `counterexample` | `l0_lint:PROVEN,l1_comb_4state:FAIL` | X_STATE_MISMATCH | counterexample | - | - | 缺失 | - |
| r2/V23 | 3 | `-` | `counterexample` | `l0_lint:PROVEN,l1_comb_4state:FAIL` | X_STATE_MISMATCH | counterexample | - | - | 缺失 | - |
| r2/V23 | 3 | `r2_cd25576c` | `carry_chain_prefix_tree` | `l0_lint:PROVEN,l1_comb_4state:FAIL` | - | FAIL(X_STATE_MISMATCH)/缺失 | 3 | 15532/5217 | 37.63 |  |
| r2/V23 | 4 | `r2_cd25576c` | `carry_select_precompute` | `l0_lint:PROVEN,l1_comb_4state:PROVEN,l2_sim:SIM_PASS` | - | PROVEN(POOL)/0.7097 | 1 | 17886/6910 | 51.77 | max_rounds_reached(4/4) |
| r2/V23P | 1 | `gold` | `inc_latemux` | `l0_lint:PROVEN,l1_comb_4state:PROVEN,l1_comb_xprop:PROVEN,l2_sim:SIM_PASS` | - | PROVEN(BEST)/0.6318 | 0 | 0/0 | 4.72 |  |
| r2/V23P | 2 | `gold` | `inc_split3` | `l0_lint:PROVEN,l1_comb_4state:PROVEN,l1_comb_xprop:PROVEN,l2_sim:SIM_PASS` | - | PROVEN(POOL)/0.6725 | 0 | 0/0 | 6.94 |  |
| r2/V23P | 3 | `r1_995b2102` | `critical_path_polish` | `l0_lint:PROVEN,l1_comb_4state:PROVEN,l1_comb_xprop:PROVEN,l2_sim:SIM_PASS` | - | PROVEN(POOL)/0.7328 | 1 | 2058/875 | 12.89 | polish_no_gain |

### `case5`

| 重复/版本 | 最终 J | `ΔArea%` | `ΔDelay%` | Gold | 终审尝试/否决 | Token (入/出) | 秒 | 终止原因 |
| :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| r1/V23 | 0.77741 | -5.86% | +2.23% | False | 1/0 | 6606/2088 | 21.14 | `patience_exhausted(no_improve_streak=2)` |
| r1/V23P | 0.75761 | -0.62% | -13.10% | False | 1/0 | 13720/3997 | 40.34 | `max_rounds_reached(5/5)` |
| r2/V23 | 0.77741 | -5.86% | +2.23% | False | 1/0 | 14051/5381 | 40.87 | `max_rounds_reached(5/5)` |
| r2/V23P | 0.77741 | -5.86% | +2.23% | False | 1/0 | 10052/2851 | 31.16 | `patience_exhausted(no_improve_streak=2)` |

| 重复/版本 | 轮 | 父本 | 策略 | 检查 | 失败类 | 决策/J | 本轮调用 | 累计Token(in/out) | 秒 | 停止 |
| :---: | :---: | :--- | :--- | :--- | :--- | :--- | :---: | :---: | :---: | :--- |
| r1/V23 | 1 | `gold` | `resource_sharing_cse` | `l0_lint:PROVEN,l1a_clk2ff_bmc:BOUNDED_PASS,l1b_sby_prove_abc_pdr:PROVEN` | - | PROVEN(BEST)/0.7774 | 1 | 2132/691 | 6.63 |  |
| r1/V23 | 2 | `gold` | `control_data_decouple` | `l0_lint:PROVEN,l1a_clk2ff_bmc:BOUNDED_PASS,l1b_sby_prove_abc_pdr:PROVEN` | - | PROVEN(POOL)/0.8454 | 1 | 4332/1436 | 12.56 |  |
| r1/V23 | 3 | `gold` | `state_reg_pruning` | `l0_lint:PROVEN,l1a_clk2ff_bmc:BOUNDED_PASS,l1b_sby_prove_abc_pdr:PROVEN` | - | PROVEN(POOL)/0.7949 | 1 | 6606/2088 | 17.92 | patience_exhausted(no_improve_streak=2) |
| r1/V23P | 1 | `gold` | `resource_sharing_cse` | `l0_lint:PROVEN,l1a_clk2ff_bmc:BOUNDED_PASS,l1b_sby_prove_abc_pdr:PROVEN,sync_reset_xz_guard:SIM_PASS` | - | PROVEN(POOL)/0.8454 | 1 | 1874/649 | 6.96 |  |
| r1/V23P | 2 | `gold` | `control_data_decouple` | `l0_lint:PROVEN,l1a_clk2ff_bmc:BOUNDED_PASS,l1b_sby_prove_abc_pdr:PROVEN,sync_reset_xz_guard:SIM_PASS` | - | PROVEN(BEST)/0.7949 | 1 | 3816/1195 | 11.98 |  |
| r1/V23P | 3 | `r2_a391fda2` | `state_reg_pruning` | `l0_lint:PROVEN,l1a_clk2ff_bmc:BOUNDED_PASS,l1b_sby_prove_abc_pdr:PROVEN,sync_reset_xz_guard:SIM_PASS` | - | PROVEN(BEST)/0.7737 | 1 | 5744/1679 | 16.72 |  |
| r1/V23P | 4 | `r3_a8ec2041` | `fsm_encoding_opt` | `l0_lint:PROVEN,l1a_clk2ff_bmc:BOUNDED_PASS,l1b_sby_prove_abc_pdr:PROVEN,sync_reset_xz_guard:SIM_PASS` | - | PROVEN(DUP_PPA_RETRY)/0.7737 | 1 | 7669/2190 | 21.55 |  |
| r1/V23P | 4 | `-` | `counterexample` | `l0_lint:PROVEN,l1a_clk2ff_bmc:BOUNDED_PASS,l1b_sby_prove_abc_pdr:FAIL` | SEQ_NEQ | counterexample | - | - | 缺失 | - |
| r1/V23P | 4 | `r3_a8ec2041` | `fsm_encoding_opt` | `l0_lint:PROVEN,l1a_clk2ff_bmc:BOUNDED_PASS,l1b_sby_prove_abc_pdr:PROVEN,sync_reset_xz_guard:SIM_PASS` | - | PROVEN(BEST)/0.7692 | 3 | 11642/3008 | 29.99 |  |
| r1/V23P | 5 | `r2_a391fda2` | `carry_select_precompute` | `l0_lint:PROVEN,l1a_clk2ff_bmc:BOUNDED_PASS,l1b_sby_prove_abc_pdr:PROVEN,sync_reset_xz_guard:SIM_PASS` | - | PROVEN(BEST)/0.7576 | 1 | 13720/3997 | 36.75 | max_rounds_reached(5/5) |
| r2/V23 | 1 | `gold` | `resource_sharing_cse` | `l0_lint:PROVEN,l1a_clk2ff_bmc:BOUNDED_PASS,l1b_sby_prove_abc_pdr:PROVEN` | - | PROVEN(POOL)/0.8454 | 1 | 2132/613 | 6.27 |  |
| r2/V23 | 2 | `gold` | `control_data_decouple` | `l0_lint:PROVEN,l1a_clk2ff_bmc:BOUNDED_PASS,l1b_sby_prove_abc_pdr:PROVEN` | - | PROVEN(BEST)/0.7949 | 1 | 4332/1348 | 12.23 |  |
| r2/V23 | 3 | `r2_b003e32d` | `state_reg_pruning` | `l0_lint:PROVEN,l1a_clk2ff_bmc:BOUNDED_PASS,l1b_sby_prove_abc_pdr:PROVEN` | - | PROVEN(POOL)/0.7973 | 1 | 6546/1963 | 17.78 |  |
| r2/V23 | 4 | `gold` | `fsm_encoding_opt` | `l0_lint:PROVEN,l1a_clk2ff_bmc:BOUNDED_PASS,l1b_sby_prove_abc_pdr:PROVEN` | - | PROVEN(BEST)/0.7774 | 1 | 8880/2591 | 23.10 |  |
| r2/V23 | 5 | `-` | `counterexample` | `l0_lint:PROVEN,l1a_clk2ff_bmc:BOUNDED_PASS,l1b_sby_prove_abc_pdr:FAIL` | SEQ_NEQ | counterexample | - | - | 缺失 | - |
| r2/V23 | 5 | `r4_f9d3fb97` | `cond_arith_refactor` | `l0_lint:PROVEN,l1a_clk2ff_bmc:BOUNDED_PASS,l1b_sby_prove_abc_pdr:PROVEN` | - | PROVEN(POOL)/0.8623 | 2 | 14051/5381 | 37.80 | max_rounds_reached(5/5) |
| r2/V23P | 1 | `gold` | `resource_sharing_cse` | `l0_lint:PROVEN,l1a_clk2ff_bmc:BOUNDED_PASS,l1b_sby_prove_abc_pdr:PROVEN,sync_reset_xz_guard:SIM_PASS` | - | PROVEN(DUP_PPA_RETRY)/0.8000 | 1 | 1874/548 | 6.54 |  |
| r2/V23P | 1 | `gold` | `resource_sharing_cse` | `l0_lint:PROVEN,l1a_clk2ff_bmc:BOUNDED_PASS,l1b_sby_prove_abc_pdr:PROVEN,sync_reset_xz_guard:SIM_PASS` | - | PROVEN(BEST)/0.7774 | 2 | 3907/1080 | 11.46 |  |
| r2/V23P | 2 | `gold` | `control_data_decouple` | `l0_lint:PROVEN,l1a_clk2ff_bmc:BOUNDED_PASS,l1b_sby_prove_abc_pdr:PROVEN,sync_reset_xz_guard:SIM_PASS` | - | PROVEN(DROP)/0.7774 | 1 | 5924/1669 | 16.94 |  |
| r2/V23P | 3 | `r1_0af1126b` | `state_reg_pruning` | `l0_lint:PROVEN,l1a_clk2ff_bmc:BOUNDED_PASS,l1b_sby_prove_abc_pdr:PROVEN,sync_reset_xz_guard:SIM_PASS` | - | PROVEN(POOL)/0.8454 | 1 | 7901/2200 | 22.13 |  |
| r2/V23P | 4 | `gold` | `fsm_encoding_opt` | `l0_lint:PROVEN,l1a_clk2ff_bmc:BOUNDED_PASS,l1b_sby_prove_abc_pdr:PROVEN,sync_reset_xz_guard:SIM_PASS` | - | PROVEN(DROP)/0.7774 | 1 | 10052/2851 | 27.78 | patience_exhausted(no_improve_streak=2) |

### `case6`

| 重复/版本 | 最终 J | `ΔArea%` | `ΔDelay%` | Gold | 终审尝试/否决 | Token (入/出) | 秒 | 终止原因 |
| :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| r1/V23 | 0.80000 | +0.00% | +0.00% | True | 0/0 | 13446/3690 | 30.44 | `patience_exhausted(no_improve_streak=2)` |
| r1/V23P | 0.68906 | -4.47% | -29.54% | False | 1/0 | 12367/2936 | 90.58 | `max_rounds_reached(5/5)` |
| r2/V23 | 0.80000 | +0.00% | +0.00% | True | 0/0 | 10353/4416 | 34.26 | `patience_exhausted(no_improve_streak=2)` |
| r2/V23P | 0.68906 | -4.47% | -29.54% | False | 1/0 | 14361/3252 | 87.22 | `max_rounds_reached(5/5)` |

| 重复/版本 | 轮 | 父本 | 策略 | 检查 | 失败类 | 决策/J | 本轮调用 | 累计Token(in/out) | 秒 | 停止 |
| :---: | :---: | :--- | :--- | :--- | :--- | :--- | :---: | :---: | :---: | :--- |
| r1/V23 | 1 | `gold` | `state_reg_pruning` | `l0_lint:PROVEN,l1_seq_4state_bmc:BOUNDED_PASS,l2_sim:SIM_PASS` | - | BOUNDED_PASS(POOL)/0.8790 | 2 | 4240/1446 | 12.30 |  |
| r1/V23 | 2 | `-` | `counterexample` | `l0_lint:PROVEN,l1_seq_4state_bmc:FAIL` | X_STATE_MISMATCH | counterexample | - | - | 缺失 | - |
| r1/V23 | 2 | `-` | `counterexample` | `l0_lint:PROVEN,l1_seq_4state_bmc:FAIL` | X_STATE_MISMATCH | counterexample | - | - | 缺失 | - |
| r1/V23 | 2 | `-` | `counterexample` | `l0_lint:PROVEN,l1_seq_4state_bmc:FAIL` | X_STATE_MISMATCH | counterexample | - | - | 缺失 | - |
| r1/V23 | 2 | `gold` | `mux_tree_restructure` | `l0_lint:PROVEN,l1_seq_4state_bmc:FAIL` | - | FAIL(X_STATE_MISMATCH)/缺失 | 3 | 11160/2856 | 23.18 |  |
| r1/V23 | 3 | `r1_ec5b17e1` | `resource_sharing_cse` | `l0_lint:PROVEN,l1_seq_4state_bmc:BOUNDED_PASS,l2_sim:SIM_PASS` | - | BOUNDED_PASS(POOL)/0.8995 | 1 | 13446/3690 | 30.43 | patience_exhausted(no_improve_streak=2) |
| r1/V23P | 1 | `gold` | `shift_stack_therm` | `l0_lint:PROVEN,l1_seq_4state_bmc:BOUNDED_PASS,l1_seq_xprop:BOUNDED_PASS,l2_sim:SIM_PASS,sync_reset_xz_guard:SIM_PASS` | - | BOUNDED_PASS(BEST_T2)/0.6891 | 0 | 0/0 | 12.32 |  |
| r1/V23P | 2 | `gold` | `shift_stack_sp` | `l0_lint:PROVEN,l1_seq_4state_bmc:BOUNDED_PASS,l1_seq_xprop:BOUNDED_PASS,l2_sim:SIM_PASS,sync_reset_xz_guard:SIM_PASS` | - | BOUNDED_PASS(POOL)/0.7409 | 0 | 0/0 | 23.31 |  |
| r1/V23P | 3 | `gold` | `state_reg_pruning` | `l0_lint:PROVEN,l1_seq_4state_bmc:BOUNDED_PASS,l1_seq_xprop:BOUNDED_PASS,l2_sim:SIM_PASS,sync_reset_xz_guard:SIM_PASS` | - | BOUNDED_PASS(POOL)/0.9079 | 2 | 4000/1196 | 42.29 |  |
| r1/V23P | 4 | `gold` | `mux_tree_restructure` | `-` | - | DUPLICATE/缺失 | 1 | 6037/1757 | 45.05 |  |
| r1/V23P | 5 | `-` | `counterexample` | `l0_lint:PROVEN,l1_seq_4state_bmc:BOUNDED_PASS,l1_seq_xprop:BOUNDED_PASS,l2_sim:SIM_PASS,sync_reset_xz_guard:FAIL` | X_STATE_MISMATCH | counterexample | - | - | 缺失 | - |
| r1/V23P | 5 | `-` | `counterexample` | `l0_lint:PROVEN,l1_seq_4state_bmc:BOUNDED_PASS,l1_seq_xprop:BOUNDED_PASS,l2_sim:SIM_PASS,sync_reset_xz_guard:FAIL` | X_STATE_MISMATCH | counterexample | - | - | 缺失 | - |
| r1/V23P | 5 | `r1_9c87b519` | `fsm_encoding_opt` | `l0_lint:PROVEN,l1_seq_4state_bmc:BOUNDED_PASS,l1_seq_xprop:BOUNDED_PASS,l2_sim:SIM_PASS,sync_reset_xz_guard:SIM_PASS` | - | BOUNDED_PASS(POOL)/0.8218 | 3 | 12367/2936 | 80.01 | max_rounds_reached(5/5) |
| r2/V23 | 1 | `gold` | `state_reg_pruning` | `l0_lint:PROVEN,l1_seq_4state_bmc:BOUNDED_PASS,l2_sim:SIM_PASS` | - | BOUNDED_PASS(POOL)/0.8700 | 1 | 2076/763 | 9.07 |  |
| r2/V23 | 2 | `-` | `counterexample` | `l0_lint:PROVEN,l1_seq_4state_bmc:FAIL` | X_STATE_MISMATCH | counterexample | - | - | 缺失 | - |
| r2/V23 | 2 | `-` | `counterexample` | `l0_lint:PROVEN,l1_seq_4state_bmc:FAIL` | X_STATE_MISMATCH | counterexample | - | - | 缺失 | - |
| r2/V23 | 2 | `gold` | `mux_tree_restructure` | `l0_lint:PROVEN,l1_seq_4state_bmc:FAIL` | - | PATCH_TRUNCATED/缺失 | 3 | 8105/3651 | 27.27 |  |
| r2/V23 | 3 | `r1_19c77bb8` | `resource_sharing_cse` | `l0_lint:PROVEN,l1_seq_4state_bmc:BOUNDED_PASS,l2_sim:SIM_PASS` | - | BOUNDED_PASS(POOL)/0.8170 | 1 | 10353/4416 | 34.26 | patience_exhausted(no_improve_streak=2) |
| r2/V23P | 1 | `gold` | `shift_stack_therm` | `l0_lint:PROVEN,l1_seq_4state_bmc:BOUNDED_PASS,l1_seq_xprop:BOUNDED_PASS,l2_sim:SIM_PASS,sync_reset_xz_guard:SIM_PASS` | - | BOUNDED_PASS(BEST_T2)/0.6891 | 0 | 0/0 | 11.25 |  |
| r2/V23P | 2 | `gold` | `shift_stack_sp` | `l0_lint:PROVEN,l1_seq_4state_bmc:BOUNDED_PASS,l1_seq_xprop:BOUNDED_PASS,l2_sim:SIM_PASS,sync_reset_xz_guard:SIM_PASS` | - | BOUNDED_PASS(POOL)/0.7409 | 0 | 0/0 | 21.50 |  |
| r2/V23P | 3 | `gold` | `state_reg_pruning` | `l0_lint:PROVEN,l1_seq_4state_bmc:BOUNDED_PASS,l1_seq_xprop:BOUNDED_PASS,l2_sim:SIM_PASS,sync_reset_xz_guard:SIM_PASS` | - | BOUNDED_PASS(POOL)/0.8168 | 1 | 1956/623 | 37.11 |  |
| r2/V23P | 4 | `-` | `counterexample` | `l0_lint:PROVEN,l1_seq_4state_bmc:BOUNDED_PASS,l1_seq_xprop:FAIL` | X_STATE_MISMATCH | counterexample | - | - | 缺失 | - |
| r2/V23P | 4 | `-` | `counterexample` | `l0_lint:PROVEN,l1_seq_4state_bmc:BOUNDED_PASS,l1_seq_xprop:FAIL` | X_STATE_MISMATCH | counterexample | - | - | 缺失 | - |
| r2/V23P | 4 | `-` | `counterexample` | `l0_lint:PROVEN,l1_seq_4state_bmc:BOUNDED_PASS,l1_seq_xprop:FAIL` | X_STATE_MISMATCH | counterexample | - | - | 缺失 | - |
| r2/V23P | 4 | `gold` | `mux_tree_restructure` | `l0_lint:PROVEN,l1_seq_4state_bmc:BOUNDED_PASS,l1_seq_xprop:FAIL` | - | FAIL(X_STATE_MISMATCH)/缺失 | 3 | 8023/1918 | 65.42 |  |
| r2/V23P | 5 | `-` | `counterexample` | `l0_lint:PROVEN,l1_seq_4state_bmc:FAIL` | X_STATE_MISMATCH | counterexample | - | - | 缺失 | - |
| r2/V23P | 5 | `-` | `counterexample` | `l0_lint:PROVEN,l1_seq_4state_bmc:FAIL` | X_STATE_MISMATCH | counterexample | - | - | 缺失 | - |
| r2/V23P | 5 | `-` | `counterexample` | `l0_lint:PROVEN,l1_seq_4state_bmc:FAIL` | X_STATE_MISMATCH | counterexample | - | - | 缺失 | - |
| r2/V23P | 5 | `r1_9c87b519` | `fsm_encoding_opt` | `l0_lint:PROVEN,l1_seq_4state_bmc:FAIL` | - | FAIL(X_STATE_MISMATCH)/缺失 | 3 | 14361/3252 | 77.30 | max_rounds_reached(5/5) |

### `opcode_mac`

| 重复/版本 | 最终 J | `ΔArea%` | `ΔDelay%` | Gold | 终审尝试/否决 | Token (入/出) | 秒 | 终止原因 |
| :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| r1/V23 | 0.77833 | -20.53% | +27.00% | False | 1/0 | 34708/8621 | 54.03 | `patience_exhausted(no_improve_streak=3)` |
| r1/V23P | 0.79137 | -3.58% | +3.10% | False | 1/0 | 45010/11918 | 78.46 | `max_rounds_reached(6/6)` |

| 重复/版本 | 轮 | 父本 | 策略 | 检查 | 失败类 | 决策/J | 本轮调用 | 累计Token(in/out) | 秒 | 停止 |
| :---: | :---: | :--- | :--- | :--- | :--- | :--- | :---: | :---: | :---: | :--- |
| r1/V23 | 1 | `gold` | `state_reg_pruning` | `l0_lint:PROVEN,l1a_clk2ff_bmc:BOUNDED_PASS,l1b_sby_prove_abc_pdr:PROVEN` | - | PROVEN(BEST)/0.7783 | 1 | 3580/2345 | 14.46 |  |
| r1/V23 | 2 | `-` | `counterexample` | `l0_lint:PROVEN,l1a_clk2ff_bmc:FAIL` | SEQ_NEQ | counterexample | - | - | 缺失 | - |
| r1/V23 | 2 | `-` | `counterexample` | `l0_lint:PROVEN,l1a_clk2ff_bmc:FAIL` | SEQ_NEQ | counterexample | - | - | 缺失 | - |
| r1/V23 | 2 | `-` | `counterexample` | `l0_lint:PROVEN,l1a_clk2ff_bmc:FAIL` | SEQ_NEQ | counterexample | - | - | 缺失 | - |
| r1/V23 | 2 | `gold` | `mux_tree_restructure` | `l0_lint:PROVEN,l1a_clk2ff_bmc:FAIL` | - | FAIL(SEQ_NEQ)/缺失 | 3 | 17027/4739 | 29.21 |  |
| r1/V23 | 3 | `-` | `counterexample` | `l0_lint:PROVEN,l1a_clk2ff_bmc:FAIL` | SEQ_NEQ | counterexample | - | - | 缺失 | - |
| r1/V23 | 3 | `-` | `counterexample` | `l0_lint:PROVEN,l1a_clk2ff_bmc:FAIL` | SEQ_NEQ | counterexample | - | - | 缺失 | - |
| r1/V23 | 3 | `-` | `counterexample` | `l0_lint:PROVEN,l1a_clk2ff_bmc:FAIL` | SEQ_NEQ | counterexample | - | - | 缺失 | - |
| r1/V23 | 3 | `gold` | `carry_chain_prefix_tree` | `l0_lint:PROVEN,l1a_clk2ff_bmc:FAIL` | - | FAIL(SEQ_NEQ)/缺失 | 3 | 32717/8581 | 50.34 |  |
| r1/V23 | 4 | `gold` | `local_sharing` | `-` | - | PARSE_ERROR/缺失 | 1 | 34708/8621 | 50.99 | patience_exhausted(no_improve_streak=3) |
| r1/V23P | 1 | `gold` | `reset_trim` | `l0_lint:PROVEN,l1a_clk2ff_bmc:BOUNDED_PASS,l1b_sby_prove_abc_pdr:PROVEN,sync_reset_xz_guard:SIM_PASS` | - | PROVEN(BEST)/0.7914 | 0 | 0/0 | 4.87 |  |
| r1/V23P | 2 | `-` | `counterexample` | `l0_lint:PROVEN,l1a_clk2ff_bmc:FAIL` | SEQ_NEQ | counterexample | - | - | 缺失 | - |
| r1/V23P | 2 | `-` | `counterexample` | `l0_lint:PROVEN,l1a_clk2ff_bmc:FAIL` | SEQ_NEQ | counterexample | - | - | 缺失 | - |
| r1/V23P | 2 | `-` | `counterexample` | `l0_lint:PROVEN,l1a_clk2ff_bmc:FAIL` | SEQ_NEQ | counterexample | - | - | 缺失 | - |
| r1/V23P | 2 | `gold` | `state_reg_pruning` | `l0_lint:PROVEN,l1a_clk2ff_bmc:FAIL` | - | FAIL(SEQ_NEQ)/缺失 | 3 | 13386/3073 | 22.20 |  |
| r1/V23P | 3 | `gold` | `mux_tree_restructure` | `l0_lint:PROVEN,l1a_clk2ff_bmc:BOUNDED_PASS,l1b_sby_prove_abc_pdr:PROVEN,sync_reset_xz_guard:SIM_PASS` | - | PROVEN(POOL)/0.7938 | 1 | 16924/4776 | 33.21 |  |
| r1/V23P | 4 | `-` | `counterexample` | `l0_lint:PROVEN,l1a_clk2ff_bmc:FAIL` | SEQ_NEQ | counterexample | - | - | 缺失 | - |
| r1/V23P | 4 | `-` | `counterexample` | `l0_lint:PROVEN,l1a_clk2ff_bmc:BOUNDED_PASS,l1b_sby_prove_abc_pdr:FAIL` | SEQ_NEQ | counterexample | - | - | 缺失 | - |
| r1/V23P | 4 | `-` | `counterexample` | `l0_lint:PROVEN,l1a_clk2ff_bmc:BOUNDED_PASS,l1b_sby_prove_abc_pdr:FAIL` | SEQ_NEQ | counterexample | - | - | 缺失 | - |
| r1/V23P | 4 | `r3_0b665609` | `pareto_repair_delay` | `l0_lint:PROVEN,l1a_clk2ff_bmc:BOUNDED_PASS,l1b_sby_prove_abc_pdr:FAIL` | - | FAIL(SEQ_NEQ)/缺失 | 3 | 30078/6059 | 46.47 |  |
| r1/V23P | 5 | `gold` | `local_sharing` | `-` | - | PARSE_ERROR/缺失 | 1 | 32068/6101 | 47.30 |  |
| r1/V23P | 6 | `-` | `counterexample` | `l0_lint:PROVEN,l1a_clk2ff_bmc:FAIL` | SEQ_NEQ | counterexample | - | - | 缺失 | - |
| r1/V23P | 6 | `-` | `counterexample` | `l0_lint:PROVEN,l1a_clk2ff_bmc:BOUNDED_PASS,l1b_sby_prove_abc_pdr:FAIL` | SEQ_NEQ | counterexample | - | - | 缺失 | - |
| r1/V23P | 6 | `gold` | `carry_chain_prefix_tree` | `l0_lint:PROVEN,l1a_clk2ff_bmc:BOUNDED_PASS,l1b_sby_prove_abc_pdr:FAIL` | - | FAIL(SEQ_NEQ)/缺失 | 3 | 45010/11918 | 75.15 | max_rounds_reached(6/6) |

### `protocol_arbiter`

| 重复/版本 | 最终 J | `ΔArea%` | `ΔDelay%` | Gold | 终审尝试/否决 | Token (入/出) | 秒 | 终止原因 |
| :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| r1/V23 | 0.75811 | -9.77% | +2.32% | False | 1/0 | 36522/14412 | 133.79 | `patience_exhausted(no_improve_streak=3)` |
| r1/V23P | 0.79165 | +2.19% | -6.43% | False | 1/0 | 67246/19549 | 199.66 | `pre_call_gate: input token budget exceeded (67246+3104 > 70000)` |

| 重复/版本 | 轮 | 父本 | 策略 | 检查 | 失败类 | 决策/J | 本轮调用 | 累计Token(in/out) | 秒 | 停止 |
| :---: | :---: | :--- | :--- | :--- | :--- | :--- | :---: | :---: | :---: | :--- |
| r1/V23 | 1 | `-` | `counterexample` | `l0_lint:PROVEN,l1_seq_4state_bmc:FAIL` | X_STATE_MISMATCH | counterexample | - | - | 缺失 | - |
| r1/V23 | 1 | `gold` | `cmp_sub_fusion` | `l0_lint:PROVEN,l1_seq_4state_bmc:BOUNDED_PASS,l2_sim:SIM_PASS` | - | BOUNDED_PASS(BEST_T2)/0.7581 | 2 | 10473/3658 | 30.54 |  |
| r1/V23 | 2 | `-` | `counterexample` | `l0_lint:PROVEN,l1_seq_4state_bmc:FAIL` | X_STATE_MISMATCH | counterexample | - | - | 缺失 | - |
| r1/V23 | 2 | `gold` | `cond_arith_refactor` | `l0_lint:PROVEN,l1_seq_4state_bmc:BOUNDED_PASS,l2_sim:SIM_PASS` | - | BOUNDED_PASS(POOL)/0.8927 | 2 | 21237/7207 | 53.81 |  |
| r1/V23 | 3 | `-` | `counterexample` | `l0_lint:PROVEN,l1_seq_4state_bmc:FAIL` | X_STATE_MISMATCH | counterexample | - | - | 缺失 | - |
| r1/V23 | 3 | `gold` | `resource_sharing_cse` | `l0_lint:PROVEN,l1_seq_4state_bmc:FAIL` | - | PATCH_TRUNCATED/缺失 | 2 | 31994/11832 | 74.83 |  |
| r1/V23 | 4 | `gold` | `mux_tree_restructure` | `l0_lint:PROVEN,l1_seq_4state_bmc:BOUNDED_PASS,l2_sim:SIM_PASS` | - | BOUNDED_PASS(POOL)/0.8913 | 1 | 36522/14412 | 93.97 | patience_exhausted(no_improve_streak=3) |
| r1/V23P | 1 | `-` | `counterexample` | `l0_lint:PROVEN,l1_seq_4state_bmc:FAIL` | X_STATE_MISMATCH | counterexample | - | - | 缺失 | - |
| r1/V23P | 1 | `-` | `counterexample` | `l0_lint:PROVEN,l1_seq_4state_bmc:FAIL` | X_STATE_MISMATCH | counterexample | - | - | 缺失 | - |
| r1/V23P | 1 | `-` | `counterexample` | `l0_lint:PROVEN,l1_seq_4state_bmc:BOUNDED_PASS,l2_sim:SIM_PASS,sync_reset_xz_guard:FAIL` | X_STATE_MISMATCH | counterexample | - | - | 缺失 | - |
| r1/V23P | 1 | `gold` | `resource_sharing_cse` | `l0_lint:PROVEN,l1_seq_4state_bmc:BOUNDED_PASS,l2_sim:SIM_PASS,sync_reset_xz_guard:FAIL` | - | FAIL(X_STATE_MISMATCH)/缺失 | 3 | 15671/3725 | 37.44 |  |
| r1/V23P | 2 | `-` | `counterexample` | `l0_lint:PROVEN,l1_seq_4state_bmc:BOUNDED_PASS,l2_sim:SIM_PASS,sync_reset_xz_guard:FAIL` | X_STATE_MISMATCH | counterexample | - | - | 缺失 | - |
| r1/V23P | 2 | `gold` | `mux_tree_restructure` | `l0_lint:PROVEN,l1_seq_4state_bmc:BOUNDED_PASS,l2_sim:SIM_PASS,sync_reset_xz_guard:SIM_PASS` | - | BOUNDED_PASS(DROP)/0.8000 | 3 | 30914/9106 | 83.29 |  |
| r1/V23P | 3 | `-` | `counterexample` | `l0_lint:PROVEN,l1_seq_4state_bmc:FAIL` | X_STATE_MISMATCH | counterexample | - | - | 缺失 | - |
| r1/V23P | 3 | `gold` | `cond_arith_refactor` | `l0_lint:PROVEN,l1_seq_4state_bmc:BOUNDED_PASS,l2_sim:SIM_PASS,sync_reset_xz_guard:SIM_PASS` | - | BOUNDED_PASS(BEST_T2)/0.7916 | 2 | 41168/12394 | 112.79 |  |
| r1/V23P | 4 | `-` | `counterexample` | `l0_lint:PROVEN,l1_seq_4state_bmc:FAIL` | X_STATE_MISMATCH | counterexample | - | - | 缺失 | - |
| r1/V23P | 4 | `r3_65a95b30` | `control_data_decouple` | `l0_lint:PROVEN,l1_seq_4state_bmc:FAIL` | - | PATCH_PARSE_ERROR/缺失 | 3 | 56270/17546 | 135.95 |  |
| r1/V23P | 5 | `-` | `counterexample` | `l0_lint:PROVEN,l1_seq_4state_bmc:FAIL` | X_STATE_MISMATCH | counterexample | - | - | 缺失 | - |
| r1/V23P | 5 | `gold` | `safe_equiv_cleanup` | `l0_lint:PROVEN,l1_seq_4state_bmc:BOUNDED_PASS,l2_sim:SIM_PASS,sync_reset_xz_guard:SIM_PASS` | - | BOUNDED_PASS(DUP_PPA_RETRY)/0.8000 | 2 | 67246/19549 | 160.89 |  |

## 6. 残缺/中断配对

无残缺配对。

## 7. 全部任务逐题审计明细

| 任务 | 重算 J | 归档差 | `ΔArea%` | `ΔDelay%` | 轮数 | Token(入/出) | 秒 | 终审尝试/否决 | Gold/原因 | 终止原因 | 失败类 | RTL SHA256 |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- | :--- | :--- | :--- |
| `hidden_sim/sim_h1/r1/V23` | 0.72349 | 0.000004 | -12.77% | -4.21% | 5 | 34095/12158 | 95.05 | 1/0 | False/- | `max_rounds_reached(5/5)` | SEQ_NEQ:8 | `ee823f12f7e6180d` |
| `hidden_sim/sim_h1/r1/V23P` | 0.74637 | 0.000002 | -11.28% | +0.92% | 5 | 21314/6048 | 69.01 | 1/0 | False/- | `max_rounds_reached(5/5)` | SEQ_NEQ:6 | `fa57dc59a17bd869` |
| `hidden_sim/sim_h1/r2/V23` | 0.80000 | 0.000000 | +0.00% | +0.00% | 3 | 14960/5301 | 44.96 | 0/0 | True/no_improvement | `patience_exhausted(no_improve_streak=2)` | SEQ_NEQ:3 | `8e1393dd74551ec8` |
| `hidden_sim/sim_h1/r2/V23P` | 0.74637 | 0.000002 | -11.28% | +0.92% | 5 | 21299/5503 | 64.57 | 1/0 | False/- | `max_rounds_reached(5/5)` | SEQ_NEQ:7 | `fa57dc59a17bd869` |
| `hidden_sim/sim_h2/r1/V23` | 0.80000 | 0.000000 | +0.00% | +0.00% | 3 | 11296/4487 | 27.64 | 0/0 | True/no_improvement | `patience_exhausted(no_improve_streak=2)` | SEQ_NEQ:1 | `c947291da60a3de0` |
| `hidden_sim/sim_h2/r1/V23P` | 0.79551 | 0.000001 | -1.15% | +0.43% | 5 | 15271/6714 | 47.65 | 1/0 | False/- | `max_rounds_reached(5/5)` | - | `3172644e0aef433d` |
| `hidden_sim/sim_h2/r2/V23` | 0.77681 | 0.000004 | +0.22% | -8.10% | 4 | 10909/5183 | 35.06 | 1/0 | False/- | `patience_exhausted(no_improve_streak=2)` | - | `b533395f51ce2a5b` |
| `hidden_sim/sim_h2/r2/V23P` | 0.77681 | 0.000004 | +0.22% | -8.10% | 5 | 12567/5678 | 41.70 | 1/0 | False/- | `max_rounds_reached(5/5)` | - | `c13a665d55f3fab4` |
| `hidden_sim/sim_h3/r1/V23` | 0.80000 | 0.000000 | +0.00% | +0.00% | 4 | 29556/9486 | 83.28 | 0/0 | True/no_improvement | `patience_exhausted(no_improve_streak=3)` | X_STATE_MISMATCH:9 | `8d1ecebb625e778b` |
| `hidden_sim/sim_h3/r1/V23P` | 0.78882 | 0.000003 | -12.26% | +16.70% | 5 | 16159/5029 | 129.57 | 1/0 | False/- | `max_rounds_reached(5/5)` | X_STATE_MISMATCH:3 | `26629dc9c006f5e8` |
| `hidden_sim/sim_h3/r2/V23` | 0.74891 | 0.000000 | -9.94% | -0.47% | 5 | 20808/8010 | 182.05 | 1/0 | False/- | `max_rounds_reached(5/5)` | X_STATE_MISMATCH:3 | `9ea2f0ac3957e6d1` |
| `hidden_sim/sim_h3/r2/V23P` | 0.78352 | 0.000001 | -9.38% | +10.13% | 5 | 16382/5781 | 183.47 | 1/0 | False/- | `max_rounds_reached(5/5)` | X_STATE_MISMATCH:1 | `5cf0bb40c4b8a768` |
| `hidden_sim/sim_h4/r1/V23` | 0.70966 | 0.000000 | -7.24% | -18.04% | 3 | 9528/2908 | 26.24 | 1/0 | False/- | `patience_exhausted(no_improve_streak=2)` | SEQ_NEQ:1 | `0dbbaab0705c2434` |
| `hidden_sim/sim_h4/r1/V23P` | 0.71057 | 0.000004 | -8.07% | -16.37% | 2 | 2064/733 | 12.62 | 1/0 | False/- | `polish_improved` | - | `0f3a5806fd387478` |
| `hidden_sim/sim_h4/r2/V23` | 0.70966 | 0.000000 | -7.24% | -18.04% | 4 | 12847/3118 | 28.71 | 1/0 | False/- | `patience_exhausted(no_improve_streak=3)` | PARSE_ERROR:1,SEQ_NEQ:3 | `dff959791da9ee39` |
| `hidden_sim/sim_h4/r2/V23P` | 0.70966 | 0.000000 | -7.24% | -18.04% | 2 | 2064/736 | 12.49 | 1/0 | False/- | `polish_improved` | - | `f9ea5b427abdd715` |
| `public/case1/r1/V23` | 0.77817 | 0.000005 | -4.65% | +0.47% | 4 | 11460/4157 | 31.70 | 1/0 | False/- | `max_rounds_reached(4/4)` | - | `675de81dfc7ad123` |
| `public/case1/r1/V23P` | 0.77817 | 0.000005 | -4.65% | +0.47% | 4 | 10177/3602 | 28.46 | 1/0 | False/- | `max_rounds_reached(4/4)` | COMB_NEQ:1 | `0f1769950b9a964e` |
| `public/case1/r2/V23` | 0.78398 | 0.000001 | -3.49% | +0.47% | 4 | 11779/3006 | 28.16 | 1/0 | False/- | `max_rounds_reached(4/4)` | - | `ef49d0f5ba14736c` |
| `public/case1/r2/V23P` | 0.77817 | 0.000005 | -4.65% | +0.47% | 4 | 15965/5478 | 37.28 | 1/0 | False/- | `max_rounds_reached(4/4)` | COMB_NEQ:3 | `5be21a9f31f3de20` |
| `public/case2/r1/V23` | 0.62573 | 0.000004 | -9.47% | -42.31% | 4 | 13147/4807 | 42.66 | 1/0 | False/- | `max_rounds_reached(4/4)` | X_STATE_MISMATCH:2 | `c7c538c1b705dd1c` |
| `public/case2/r1/V23P` | 0.63180 | 0.000002 | -9.47% | -40.28% | 3 | 2058/837 | 18.42 | 1/0 | False/- | `polish_no_gain` | - | `85a07ed46c633f38` |
| `public/case2/r2/V23` | 0.69889 | 0.000002 | -0.46% | -32.93% | 4 | 17886/6910 | 56.30 | 1/0 | False/- | `max_rounds_reached(4/4)` | X_STATE_MISMATCH:4 | `c9fb854930d909c0` |
| `public/case2/r2/V23P` | 0.63180 | 0.000002 | -9.47% | -40.28% | 3 | 2058/875 | 18.21 | 1/0 | False/- | `polish_no_gain` | - | `85a07ed46c633f38` |
| `public/case3/r1/V23` | 0.78932 | 0.000005 | -0.46% | -2.79% | 3 | 8306/2682 | 26.81 | 1/0 | False/- | `patience_exhausted(no_improve_streak=2)` | COMB_NEQ:2 | `0df9fba4f55c3dbe` |
| `public/case3/r1/V23P` | 0.69738 | 0.000004 | -13.48% | -11.74% | 4 | 2828/1182 | 20.11 | 1/0 | False/- | `polish_failed` | COMB_NEQ:1 | `7302f8b84299cc31` |
| `public/case3/r2/V23` | 0.80000 | 0.000000 | +0.00% | +0.00% | 3 | 9452/5156 | 30.85 | 0/0 | True/no_improvement | `patience_exhausted(no_improve_streak=2)` | COMB_NEQ:1,PATCH_TRUNCATED:1 | `ec8a083638dbd360` |
| `public/case3/r2/V23P` | 0.69738 | 0.000004 | -13.48% | -11.74% | 4 | 2828/1356 | 21.90 | 1/0 | False/- | `polish_no_gain` | - | `7302f8b84299cc31` |
| `public/case4/r1/V23` | 0.69810 | 0.000000 | -17.94% | -4.06% | 3 | 3263/2314 | 37.47 | 1/0 | False/- | `polish_no_gain` | - | `6e945f9704a1326a` |
| `public/case4/r1/V23P` | 0.69810 | 0.000000 | -17.94% | -4.06% | 3 | 3089/956 | 32.52 | 1/0 | False/- | `polish_no_gain` | - | `6e945f9704a1326a` |
| `public/case4/r2/V23` | 0.69810 | 0.000000 | -17.94% | -4.06% | 3 | 3263/2441 | 36.24 | 1/0 | False/- | `polish_failed` | COMB_NEQ:1 | `6e945f9704a1326a` |
| `public/case4/r2/V23P` | 0.69810 | 0.000000 | -17.94% | -4.06% | 3 | 3089/922 | 30.39 | 1/0 | False/- | `polish_failed` | SYNTAX_ERROR:1 | `6e945f9704a1326a` |
| `public/case5/r1/V23` | 0.77741 | 0.000003 | -5.86% | +2.23% | 3 | 6606/2088 | 21.14 | 1/0 | False/- | `patience_exhausted(no_improve_streak=2)` | - | `78c944620024d947` |
| `public/case5/r1/V23P` | 0.75761 | 0.000004 | -0.62% | -13.10% | 5 | 13720/3997 | 40.34 | 1/0 | False/- | `max_rounds_reached(5/5)` | SEQ_NEQ:1 | `1a7b517d16ff703d` |
| `public/case5/r2/V23` | 0.77741 | 0.000003 | -5.86% | +2.23% | 5 | 14051/5381 | 40.87 | 1/0 | False/- | `max_rounds_reached(5/5)` | SEQ_NEQ:1 | `368b31f3e86f0f76` |
| `public/case5/r2/V23P` | 0.77741 | 0.000003 | -5.86% | +2.23% | 4 | 10052/2851 | 31.16 | 1/0 | False/- | `patience_exhausted(no_improve_streak=2)` | - | `58f51247590ddf26` |
| `public/case6/r1/V23` | 0.80000 | 0.000000 | +0.00% | +0.00% | 3 | 13446/3690 | 30.44 | 0/0 | True/no_improvement | `patience_exhausted(no_improve_streak=2)` | X_STATE_MISMATCH:3 | `5ee34c8a8e29aa89` |
| `public/case6/r1/V23P` | 0.68906 | 0.000003 | -4.47% | -29.54% | 5 | 12367/2936 | 90.58 | 1/0 | False/- | `max_rounds_reached(5/5)` | X_STATE_MISMATCH:2 | `badb8133031197b3` |
| `public/case6/r2/V23` | 0.80000 | 0.000000 | +0.00% | +0.00% | 3 | 10353/4416 | 34.26 | 0/0 | True/no_improvement | `patience_exhausted(no_improve_streak=2)` | PATCH_TRUNCATED:1,X_STATE_MISMATCH:2 | `5ee34c8a8e29aa89` |
| `public/case6/r2/V23P` | 0.68906 | 0.000003 | -4.47% | -29.54% | 5 | 14361/3252 | 87.22 | 1/0 | False/- | `max_rounds_reached(5/5)` | X_STATE_MISMATCH:6 | `badb8133031197b3` |
| `public/case7/r1/V23` | 0.63784 | 0.000001 | -17.84% | -24.32% | 5 | 5383/3071 | 44.67 | 1/0 | False/- | `polish_failed` | SEQ_NEQ:1 | `ae05e77e6f209542` |
| `public/case7/r1/V23P` | 0.63831 | 0.000004 | -17.61% | -24.55% | 5 | 5219/2442 | 47.47 | 1/0 | False/- | `polish_no_gain` | - | `6f78fa78358d0b6a` |
| `public/case7/r2/V23` | 0.63784 | 0.000001 | -17.84% | -24.32% | 5 | 5383/1342 | 35.18 | 1/0 | False/- | `polish_failed` | - | `ae05e77e6f209542` |
| `public/case7/r2/V23P` | 0.63831 | 0.000004 | -17.61% | -24.55% | 5 | 5219/2573 | 45.28 | 1/0 | False/- | `polish_no_gain` | - | `6f78fa78358d0b6a` |
| `public/case8/r1/V23` | 0.80000 | 0.000000 | +0.00% | +0.00% | 3 | 10943/4585 | 29.77 | 0/0 | True/no_improvement | `patience_exhausted(no_improve_streak=2)` | SEQ_NEQ:2 | `d0bb171e8b6b701c` |
| `public/case8/r1/V23P` | 0.78558 | 0.000003 | -0.36% | -4.21% | 4 | 19961/7348 | 52.92 | 1/0 | False/- | `patience_exhausted(no_improve_streak=2)` | SEQ_NEQ:1,X_STATE_MISMATCH:1 | `e6ddeb432e596780` |
| `public/case8/r2/V23` | 0.76806 | 0.000001 | +0.24% | -11.04% | 5 | 21903/10384 | 59.85 | 1/0 | False/- | `max_rounds_reached(5/5)` | SEQ_NEQ:3 | `5b3831195e87606b` |
| `public/case8/r2/V23P` | 0.78864 | 0.000004 | -2.15% | -0.20% | 4 | 17812/6371 | 44.17 | 1/0 | False/- | `patience_exhausted(no_improve_streak=2)` | SEQ_NEQ:4 | `3244944ed25850b8` |
| `blind/bypass_queue/r1/V23` | 0.76773 | 0.000001 | -10.34% | +6.47% | 6 | 34589/13149 | 87.24 | 1/0 | False/- | `max_rounds_reached(6/6)` | PARSE_ERROR:1,SEQ_NEQ:5 | `39f89a0819a35cc2` |
| `blind/bypass_queue/r1/V23P` | 0.72415 | 0.000003 | -16.01% | +1.40% | 6 | 27876/5135 | 65.72 | 1/0 | False/- | `max_rounds_reached(6/6)` | SEQ_NEQ:3,X_STATE_MISMATCH:1 | `83cb9a3adf850a96` |
| `blind/opcode_mac/r1/V23` | 0.77833 | 0.000002 | -20.53% | +27.00% | 4 | 34708/8621 | 54.03 | 1/0 | False/- | `patience_exhausted(no_improve_streak=3)` | PARSE_ERROR:1,SEQ_NEQ:6 | `75292e32a6d6bb7b` |
| `blind/opcode_mac/r1/V23P` | 0.79137 | 0.000000 | -3.58% | +3.10% | 6 | 45010/11918 | 78.46 | 1/0 | False/- | `max_rounds_reached(6/6)` | PARSE_ERROR:1,SEQ_NEQ:8 | `47d2d50062c2baf8` |
| `blind/pipeline_arithmetic/r1/V23` | 0.76310 | 0.000002 | +1.10% | -14.13% | 4 | 23637/10165 | 69.68 | 1/0 | False/- | `patience_exhausted(no_improve_streak=3)` | SEQ_NEQ:3 | `6a864548203f9dcb` |
| `blind/pipeline_arithmetic/r1/V23P` | 0.80000 | 0.000000 | +0.00% | +0.00% | 6 | 53057/12382 | 74.57 | 0/0 | True/no_improvement | `max_rounds_reached(6/6)` | PARSE_ERROR:1,SEQ_NEQ:4,SYNTAX_ERROR:4,X_STATE_MISMATCH:2 | `c47a8c5ad99bdf5c` |
| `blind/protocol_arbiter/r1/V23` | 0.75811 | 0.000005 | -9.77% | +2.32% | 4 | 36522/14412 | 133.79 | 1/0 | False/- | `patience_exhausted(no_improve_streak=3)` | PATCH_TRUNCATED:1,X_STATE_MISMATCH:3 | `c0d590a1294d716f` |
| `blind/protocol_arbiter/r1/V23P` | 0.79165 | 0.000003 | +2.19% | -6.43% | 5 | 67246/19549 | 199.66 | 1/0 | False/- | `pre_call_gate: input token budget exceeded (67246+3104 > 70000)` | PATCH_PARSE_ERROR:1,X_STATE_MISMATCH:7 | `5b2e40f23b2685bb` |

## 8. 账本与费用核对

- 账本存在：`True` · 熔断：`False`（原因：无）
- 物理请求数：总计 `294`、已结算 `294`、待核 `0`
- 账本已结算：`¥4.127278`（微元 `4127278`）· 待核预留：`¥0.000000`（微元 `0`）
- 逐题 `summary.json` 估算合计：`¥4.127250` · 差额：`¥+0.000028`
- 总承诺费用：`¥4.127278` / 上限 `¥10.00`

## 9. 并发降级事件

- `282.744s`: `jobs 4 -> 3` (timeouts=2, task={'exp': 'A', 'suite': 'hidden_sim', 'case': 'sim_h1', 'repeat': 1, 'variant': 'V23P'})
