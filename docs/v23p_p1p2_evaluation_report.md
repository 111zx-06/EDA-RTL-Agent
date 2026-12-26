# RTL 优化 Agent v23p_p1p2_release（V23P vs V23）同批配对评测报告

- 运行目录：`/mnt/c/workspace/EDA/output/v23p_live_p1p2` · 模式：`live` · 初始并发：`jobs=4`（结束时 `active_jobs=3`，降并发事件：`1`）
- 固定配置：`deepseek-flash`、`reasoning_effort=none`、`INIT_BEAM_K=2`、`use_cache=False`、`DEEPSEEK_MAX_TOKENS=16384`、`VERILATOR_BIN=unset`
- 完成状态：`complete=True` · 任务行：`56/56` · 完整配对：`28/28` · 残缺配对：`0`
- 端到端墙钟时间：**`804.62s`** · 离线门禁：`173`
- 账本费用：已结算 **`¥4.15226`** + 待核预留 `¥0.00000` = `¥4.15226` / 上限 `¥10.00`（`halted=False`）
- 原始证据：`manifest.json`、`results.json`、`calls.jsonl`、`pairs.csv`、逐题 `summary.json`/`report.md`/`optimized.v`

## 1. 快照完整性核查

- `V23` (`/mnt/c/workspace/EDA/output/v23_frozen_candidate`): OK (`legacy_src_digest=0ce7b0154b4f354a...`, 88 文件)
- `V23P` (`/mnt/c/workspace/EDA/output/v23p_frozen_p1p2_release`): OK (`legacy_src_digest=919aaf0a3a37d6f9...`, 91 文件)

## 2. 按套件汇总（V23P vs V23 同批配对）

### 公开 8 题 (`public`)

| 重复 | 版本 | 题数 | 优化率 | 均值 J | 中位 J | 最差 J | 面积均变% | 延时均变% | Token (入/出/总) | 累计秒 | 费用 (¥) | 补丁截断率 | 生成截断率 | 终审否决/回滚 |
| :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| 1 | V23 | 8 | 6/8 (75.0%) | 0.74065 | 0.77108 | 0.80000 | -6.06% | -9.68% | 107682/35698/143380 | 280.73 | 0.5009 | 0/17 (0.0%) | 0/27 (0.0%) | 0/0 |
| 1 | V23P | 8 | 7/8 (87.5%) | 0.73266 | 0.74384 | 0.80000 | -8.13% | -8.90% | 81338/26067/107405 | 296.95 | 0.3712 | 0/12 (0.0%) | 0/23 (0.0%) | 0/0 |
| 2 | V23 | 8 | 7/8 (87.5%) | 0.74100 | 0.77959 | 0.80000 | -6.97% | -8.05% | 88724/30957/119681 | 251.74 | 0.4251 | 0/11 (0.0%) | 0/24 (0.0%) | 0/0 |
| 2 | V23P | 8 | 8/8 (100.0%) | 0.73313 | 0.75196 | 0.79473 | -7.89% | -9.13% | 70423/24664/95087 | 316.44 | 0.3382 | 0/7 (0.0%) | 0/24 (0.0%) | 0/0 |
| 汇总 | V23 | 16 | 13/16 (81.2%) | 0.74082 | 0.77523 | 0.80000 | -6.51% | -8.87% | 196406/66655/263061 | 532.47 | 0.9261 | 0/28 (0.0%) | 0/51 (0.0%) | 0/0 |
| 汇总 | V23P | 16 | 15/16 (93.8%) | 0.73289 | 0.74384 | 0.80000 | -8.01% | -9.02% | 151761/50731/202492 | 613.39 | 0.7094 | 0/19 (0.0%) | 0/47 (0.0%) | 0/0 |

同批配对 `V23P − V23`（共 `16` 对）：均值 `-0.00793`、中位 `+0.00000`、最差 `+0.02695`、**胜/平/负 = `7/2/7`**。

### 自建模拟 4 题 (`hidden_sim`)

| 重复 | 版本 | 题数 | 优化率 | 均值 J | 中位 J | 最差 J | 面积均变% | 延时均变% | Token (入/出/总) | 累计秒 | 费用 (¥) | 补丁截断率 | 生成截断率 | 终审否决/回滚 |
| :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| 1 | V23 | 4 | 3/4 (75.0%) | 0.76771 | 0.78059 | 0.80000 | -4.46% | -3.33% | 53676/21739/75415 | 198.69 | 0.2813 | 1/5 (20.0%) | 0/16 (0.0%) | 0/0 |
| 1 | V23P | 4 | 4/4 (100.0%) | 0.74218 | 0.74016 | 0.77681 | -8.25% | -5.53% | 54995/18313/73308 | 284.03 | 0.2565 | 0/7 (0.0%) | 0/15 (0.0%) | 0/0 |
| 2 | V23 | 4 | 4/4 (100.0%) | 0.75747 | 0.76082 | 0.79856 | -7.47% | -1.72% | 67945/29153/97098 | 250.73 | 0.3691 | 3/8 (37.5%) | 0/17 (0.0%) | 0/0 |
| 2 | V23P | 4 | 3/4 (75.0%) | 0.75456 | 0.75331 | 0.80000 | -4.85% | -7.07% | 38434/14504/52938 | 147.29 | 0.1929 | 0/4 (0.0%) | 0/12 (0.0%) | 0/0 |
| 汇总 | V23 | 8 | 7/8 (87.5%) | 0.76259 | 0.77604 | 0.80000 | -5.97% | -2.53% | 121621/50892/172513 | 449.42 | 0.6504 | 4/13 (30.8%) | 0/33 (0.0%) | 0/0 |
| 汇总 | V23P | 8 | 7/8 (87.5%) | 0.74837 | 0.74016 | 0.80000 | -6.55% | -6.30% | 93429/32817/126246 | 431.32 | 0.4494 | 0/11 (0.0%) | 0/27 (0.0%) | 0/0 |

同批配对 `V23P − V23`（共 `8` 对）：均值 `-0.01422`、中位 `-0.00827`、最差 `+0.02472`、**胜/平/负 = `4/1/3`**。

### 自建盲测 4 题 (`blind`)

| 重复 | 版本 | 题数 | 优化率 | 均值 J | 中位 J | 最差 J | 面积均变% | 延时均变% | Token (入/出/总) | 累计秒 | 费用 (¥) | 补丁截断率 | 生成截断率 | 终审否决/回滚 |
| :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| 1 | V23 | 4 | 3/4 (75.0%) | 0.76320 | 0.77549 | 0.80000 | -9.44% | +3.47% | 143318/47289/190607 | 263.75 | 0.6649 | 0/13 (0.0%) | 0/20 (0.0%) | 2/0 |
| 1 | V23P | 4 | 4/4 (100.0%) | 0.75380 | 0.75748 | 0.78143 | -7.48% | -2.93% | 187461/47150/234611 | 350.23 | 0.7521 | 0/19 (0.0%) | 0/22 (0.0%) | 0/0 |
| 汇总 | V23 | 4 | 3/4 (75.0%) | 0.76320 | 0.77549 | 0.80000 | -9.44% | +3.47% | 143318/47289/190607 | 263.75 | 0.6649 | 0/13 (0.0%) | 0/20 (0.0%) | 2/0 |
| 汇总 | V23P | 4 | 4/4 (100.0%) | 0.75380 | 0.75748 | 0.78143 | -7.48% | -2.93% | 187461/47150/234611 | 350.23 | 0.7521 | 0/19 (0.0%) | 0/22 (0.0%) | 0/0 |

同批配对 `V23P − V23`（共 `4` 对）：均值 `-0.00940`、中位 `-0.03248`、最差 `+0.07962`、**胜/平/负 = `3/0/1`**。

## 3. 公开 8 题达标判定与历史 D 非同批参考

| 重复 | 版本 | 改善数 (目标 ≥7/8) | 均值 J (目标 ≤0.720) | Token (目标 ≤145,000) | 累计秒 | 达标? |
| :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| r1 | V23 | 6/8 (✗) | 0.74065 (✗) | 143380 (✓) | 280.73 | **否** |
| r1 | V23P | 7/8 (✓) | 0.73266 (✗) | 107405 (✓) | 296.95 | **否** |
| r2 | V23 | 7/8 (✓) | 0.74100 (✗) | 119681 (✓) | 251.74 | **否** |
| r2 | V23P | 8/8 (✓) | 0.73313 (✗) | 95087 (✓) | 316.44 | **否** |

### 历史 `output/v23_live_paired/` D 组（**非同批参考**）

> **说明**：以下 D 组数据取自历史归档 [output/v23_live_paired/](../output/v23_live_paired)，与本次 `V23P vs V23` 评测**非同批、非配对采样**，仅作趋势参考。

| 重复 | 版本 | 改善数 | 均值 J | 中位 J | 最差 J | 面积均变% | 延时均变% | Token (入/出/总) | 累计秒 |
| :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| r1 | D *(非同批)* | 7/8 | 0.73316 | 0.75972 | 0.80000 | -6.63% | -11.23% | 146080/53089/199169 | 350.77 |
| r2 | D *(非同批)* | 7/8 | 0.73459 | 0.77560 | 0.80000 | -7.80% | -8.81% | 158600/57346/215946 | 362.07 |

## 4. 新特性触发与拦截统计（全部任务 vs 重点 5 题）

| 范围 | 版本 | 任务数 | `pareto_repair` 触发次数 | `block_patch` 启用轮 / S/R输出 / 截断 / 失败 | `sync_reset_xz_guard` 事件 (PASS/FAIL/INC) | `bounded_4state_k10` 回退任务数 (ys文件数) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| 全部任务 | V23 | 28 | 1 | 19/0/0/0 | 0 | 5 (29) |
| 全部任务 | V23P | 28 | 4 | 23/23/0/2 | 87 (71/16/0) | 5 (40) |
| 重点 5 题 | V23 | 8 | 0 | 5/0/0/0 | 0 | 3 (18) |
| 重点 5 题 | V23P | 8 | 2 | 10/10/0/1 | 25 (24/1/0) | 3 (26) |

## 5. 重点 5 题（`case2` / `case5` / `case6` / `opcode_mac` / `protocol_arbiter`）逐轮追踪

### `case2`

| 重复/版本 | 最终 J | `ΔArea%` | `ΔDelay%` | Gold | 终审尝试/否决 | Token (入/出) | 秒 | 终止原因 |
| :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| r1/V23 | 0.66312 | -2.08% | -42.16% | False | 1/0 | 18507/6036 | 37.03 | `max_rounds_reached(4/4)` |
| r1/V23P | 0.66645 | -7.85% | -31.43% | False | 1/0 | 2392/1109 | 16.91 | `polish_no_gain` |
| r2/V23 | 0.64993 | -8.55% | -35.78% | False | 1/0 | 18764/6268 | 37.46 | `max_rounds_reached(4/4)` |
| r2/V23P | 0.66645 | -7.85% | -31.43% | False | 1/0 | 2392/1118 | 17.71 | `polish_no_gain` |

| 重复/版本 | 轮 | 父本 | 策略 | 检查 | 失败类 | 决策/J | 本轮调用 | 累计Token(in/out) | 秒 | 停止 |
| :---: | :---: | :--- | :--- | :--- | :--- | :--- | :---: | :---: | :---: | :--- |
| r1/V23 | 1 | `-` | `counterexample` | `l0_lint:PROVEN,l1_comb_4state:FAIL` | X_STATE_MISMATCH | counterexample | - | - | 缺失 | - |
| r1/V23 | 1 | `gold` | `control_data_decouple` | `l0_lint:PROVEN,l1_comb_4state:PROVEN,l2_sim:SIM_PASS` | - | PROVEN(BEST)/0.6939 | 2 | 4155/995 | 7.12 |  |
| r1/V23 | 2 | `-` | `counterexample` | `l0_lint:PROVEN,l1_comb_4state:FAIL` | X_STATE_MISMATCH | counterexample | - | - | 缺失 | - |
| r1/V23 | 2 | `gold` | `safe_equiv_cleanup` | `l0_lint:PROVEN,l1_comb_4state:PROVEN,l2_sim:SIM_PASS` | - | PROVEN(BEST)/0.6631 | 2 | 8436/2057 | 12.65 |  |
| r1/V23 | 3 | `-` | `counterexample` | `l0_lint:PROVEN,l1_comb_4state:FAIL` | X_STATE_MISMATCH | counterexample | - | - | 缺失 | - |
| r1/V23 | 3 | `-` | `counterexample` | `l0_lint:PROVEN,l1_comb_4state:FAIL` | X_STATE_MISMATCH | counterexample | - | - | 缺失 | - |
| r1/V23 | 3 | `-` | `counterexample` | `l0_lint:PROVEN,l1_comb_4state:FAIL` | X_STATE_MISMATCH | counterexample | - | - | 缺失 | - |
| r1/V23 | 3 | `r2_22f40254` | `carry_chain_prefix_tree` | `l0_lint:PROVEN,l1_comb_4state:FAIL` | - | FAIL(X_STATE_MISMATCH)/缺失 | 3 | 16076/4570 | 21.20 |  |
| r1/V23 | 4 | `r1_6bf3b9d8` | `carry_select_precompute` | `l0_lint:PROVEN,l1_comb_4state:PROVEN,l2_sim:SIM_PASS` | - | PROVEN(POOL)/0.6951 | 1 | 18507/6036 | 32.72 | max_rounds_reached(4/4) |
| r1/V23P | 1 | `gold` | `inc_split3` | `l0_lint:PROVEN,l1_comb_4state:PROVEN,l1_comb_xprop:PROVEN,l2_sim:SIM_PASS` | - | PROVEN(BEST)/0.6664 | 0 | 0/0 | 4.54 |  |
| r1/V23P | 2 | `gold` | `inc_latemux` | `l0_lint:PROVEN,l1_comb_4state:PROVEN,l1_comb_xprop:PROVEN,l2_sim:SIM_PASS` | - | PROVEN(POOL)/0.6939 | 0 | 0/0 | 6.62 |  |
| r1/V23P | 3 | `r1_7c8b3bb7` | `critical_path_polish` | `l0_lint:PROVEN,l1_comb_4state:PROVEN,l1_comb_xprop:PROVEN,l2_sim:SIM_PASS` | - | PROVEN(POOL)/0.7177 | 1 | 2392/1109 | 11.59 | polish_no_gain |
| r2/V23 | 1 | `-` | `counterexample` | `l0_lint:PROVEN,l1_comb_4state:FAIL` | X_STATE_MISMATCH | counterexample | - | - | 缺失 | - |
| r2/V23 | 1 | `gold` | `control_data_decouple` | `l0_lint:PROVEN,l1_comb_4state:PROVEN,l2_sim:SIM_PASS` | - | PROVEN(BEST)/0.7042 | 2 | 4223/1074 | 8.45 |  |
| r2/V23 | 2 | `-` | `counterexample` | `l0_lint:PROVEN,l1_comb_4state:FAIL` | X_STATE_MISMATCH | counterexample | - | - | 缺失 | - |
| r2/V23 | 2 | `gold` | `safe_equiv_cleanup` | `l0_lint:PROVEN,l1_comb_4state:PROVEN,l2_sim:SIM_PASS` | - | PROVEN(BEST)/0.6499 | 2 | 8579/2264 | 16.98 |  |
| r2/V23 | 3 | `r2_54568344` | `mux_tree_restructure` | `l0_lint:PROVEN,l1_comb_4state:PROVEN,l2_sim:SIM_PASS` | - | PROVEN(POOL)/0.7147 | 1 | 10989/3613 | 22.47 |  |
| r2/V23 | 4 | `-` | `counterexample` | `l0_lint:PROVEN,l1_comb_4state:FAIL` | X_STATE_MISMATCH | counterexample | - | - | 缺失 | - |
| r2/V23 | 4 | `-` | `counterexample` | `l0_lint:PROVEN,l1_comb_4state:FAIL` | X_STATE_MISMATCH | counterexample | - | - | 缺失 | - |
| r2/V23 | 4 | `r1_c4e0d027` | `carry_chain_prefix_tree` | `l0_lint:PROVEN,l1_comb_4state:PROVEN,l2_sim:SIM_PASS` | - | PROVEN(POOL)/0.7741 | 3 | 18764/6268 | 32.64 | max_rounds_reached(4/4) |
| r2/V23P | 1 | `gold` | `inc_split3` | `l0_lint:PROVEN,l1_comb_4state:PROVEN,l1_comb_xprop:PROVEN,l2_sim:SIM_PASS` | - | PROVEN(BEST)/0.6664 | 0 | 0/0 | 4.91 |  |
| r2/V23P | 2 | `gold` | `inc_latemux` | `l0_lint:PROVEN,l1_comb_4state:PROVEN,l1_comb_xprop:PROVEN,l2_sim:SIM_PASS` | - | PROVEN(POOL)/0.6939 | 0 | 0/0 | 7.21 |  |
| r2/V23P | 3 | `r1_7c8b3bb7` | `critical_path_polish` | `l0_lint:PROVEN,l1_comb_4state:PROVEN,l1_comb_xprop:PROVEN,l2_sim:SIM_PASS` | - | PROVEN(DROP)/0.6664 | 1 | 2392/1118 | 12.24 | polish_no_gain |

### `case5`

| 重复/版本 | 最终 J | `ΔArea%` | `ΔDelay%` | Gold | 终审尝试/否决 | Token (入/出) | 秒 | 终止原因 |
| :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| r1/V23 | 0.77305 | -4.62% | -1.28% | False | 1/0 | 21774/6594 | 47.33 | `max_rounds_reached(5/5)` |
| r1/V23P | 0.80000 | +0.00% | +0.00% | True | 0/0 | 8012/2417 | 18.53 | `patience_exhausted(no_improve_streak=2)` |
| r2/V23 | 0.77741 | -5.86% | +2.23% | False | 1/0 | 6606/2034 | 18.14 | `patience_exhausted(no_improve_streak=2)` |
| r2/V23P | 0.77367 | -2.31% | -4.92% | False | 1/0 | 10085/3135 | 29.50 | `patience_exhausted(no_improve_streak=2)` |

| 重复/版本 | 轮 | 父本 | 策略 | 检查 | 失败类 | 决策/J | 本轮调用 | 累计Token(in/out) | 秒 | 停止 |
| :---: | :---: | :--- | :--- | :--- | :--- | :--- | :---: | :---: | :---: | :--- |
| r1/V23 | 1 | `gold` | `resource_sharing_cse` | `l0_lint:PROVEN,l1a_clk2ff_bmc:BOUNDED_PASS,l1b_sby_prove_abc_pdr:PROVEN` | - | PROVEN(POOL)/0.8454 | 1 | 2132/676 | 5.33 |  |
| r1/V23 | 2 | `gold` | `control_data_decouple` | `l0_lint:PROVEN,l1a_clk2ff_bmc:BOUNDED_PASS,l1b_sby_prove_abc_pdr:PROVEN` | - | PROVEN(BEST)/0.7942 | 1 | 4332/1444 | 10.04 |  |
| r1/V23 | 3 | `r2_bb0322a8` | `state_reg_pruning` | `l0_lint:PROVEN,l1a_clk2ff_bmc:BOUNDED_PASS,l1b_sby_prove_abc_pdr:PROVEN` | - | PROVEN(DUP_PPA_RETRY)/0.8454 | 1 | 6651/2134 | 15.83 |  |
| r1/V23 | 3 | `-` | `counterexample` | `l0_lint:PROVEN,l1a_clk2ff_bmc:BOUNDED_PASS,l1b_sby_prove_abc_pdr:FAIL` | SEQ_NEQ | counterexample | - | - | 缺失 | - |
| r1/V23 | 3 | `r2_bb0322a8` | `state_reg_pruning` | `l0_lint:PROVEN,l1a_clk2ff_bmc:BOUNDED_PASS,l1b_sby_prove_abc_pdr:PROVEN` | - | PROVEN(BEST)/0.7731 | 3 | 11255/3321 | 24.62 |  |
| r1/V23 | 4 | `-` | `counterexample` | `l0_lint:PROVEN,l1a_clk2ff_bmc:BOUNDED_PASS,l1b_sby_prove_abc_pdr:FAIL` | SEQ_NEQ | counterexample | - | - | 缺失 | - |
| r1/V23 | 4 | `r3_7d515a5a` | `fsm_encoding_opt` | `l0_lint:PROVEN,l1a_clk2ff_bmc:BOUNDED_PASS,l1b_sby_prove_abc_pdr:PROVEN` | - | PROVEN(POOL)/0.7949 | 2 | 15994/4367 | 31.58 |  |
| r1/V23 | 5 | `-` | `counterexample` | `l0_lint:PROVEN,l1a_clk2ff_bmc:BOUNDED_PASS,l1b_sby_prove_abc_pdr:FAIL` | SEQ_NEQ | counterexample | - | - | 缺失 | - |
| r1/V23 | 5 | `r4_f8b435b9` | `carry_chain_prefix_tree` | `l0_lint:PROVEN,l1a_clk2ff_bmc:BOUNDED_PASS,l1b_sby_prove_abc_pdr:PROVEN` | - | PROVEN(POOL)/1.0620 | 2 | 21774/6594 | 44.42 | max_rounds_reached(5/5) |
| r1/V23P | 1 | `gold` | `resource_sharing_cse` | `l0_lint:PROVEN,l1a_clk2ff_bmc:BOUNDED_PASS,l1b_sby_prove_abc_pdr:PROVEN,sync_reset_xz_guard:SIM_PASS` | - | PROVEN(DUP_PPA_RETRY)/0.8000 | 1 | 1874/710 | 5.60 |  |
| r1/V23P | 1 | `gold` | `resource_sharing_cse` | `l0_lint:PROVEN,l1a_clk2ff_bmc:BOUNDED_PASS,l1b_sby_prove_abc_pdr:PROVEN,sync_reset_xz_guard:SIM_PASS` | - | PROVEN(POOL)/0.9083 | 2 | 3907/1323 | 10.20 |  |
| r1/V23P | 2 | `gold` | `control_data_decouple` | `l0_lint:PROVEN,l1a_clk2ff_bmc:BOUNDED_PASS,l1b_sby_prove_abc_pdr:PROVEN,sync_reset_xz_guard:SIM_PASS` | - | PROVEN(DROP)/0.8000 | 1 | 5923/1869 | 14.24 |  |
| r1/V23P | 3 | `gold` | `state_reg_pruning` | `l0_lint:PROVEN,l1a_clk2ff_bmc:BOUNDED_PASS,l1b_sby_prove_abc_pdr:PROVEN,sync_reset_xz_guard:SIM_PASS` | - | PROVEN(DROP)/0.8000 | 1 | 8012/2417 | 18.52 | patience_exhausted(no_improve_streak=2) |
| r2/V23 | 1 | `gold` | `resource_sharing_cse` | `l0_lint:PROVEN,l1a_clk2ff_bmc:BOUNDED_PASS,l1b_sby_prove_abc_pdr:PROVEN` | - | PROVEN(BEST)/0.7774 | 1 | 2132/608 | 5.66 |  |
| r2/V23 | 2 | `gold` | `control_data_decouple` | `l0_lint:PROVEN,l1a_clk2ff_bmc:BOUNDED_PASS,l1b_sby_prove_abc_pdr:PROVEN` | - | PROVEN(POOL)/0.8454 | 1 | 4332/1369 | 10.58 |  |
| r2/V23 | 3 | `gold` | `state_reg_pruning` | `l0_lint:PROVEN,l1a_clk2ff_bmc:BOUNDED_PASS,l1b_sby_prove_abc_pdr:PROVEN` | - | PROVEN(POOL)/0.7949 | 1 | 6606/2034 | 15.04 | patience_exhausted(no_improve_streak=2) |
| r2/V23P | 1 | `gold` | `resource_sharing_cse` | `l0_lint:PROVEN,l1a_clk2ff_bmc:BOUNDED_PASS,l1b_sby_prove_abc_pdr:PROVEN,sync_reset_xz_guard:SIM_PASS` | - | PROVEN(DUP_PPA_RETRY)/0.8000 | 1 | 1874/593 | 5.51 |  |
| r2/V23P | 1 | `gold` | `resource_sharing_cse` | `l0_lint:PROVEN,l1a_clk2ff_bmc:BOUNDED_PASS,l1b_sby_prove_abc_pdr:PROVEN,sync_reset_xz_guard:SIM_PASS` | - | PROVEN(POOL)/0.8199 | 2 | 3907/1188 | 10.13 |  |
| r2/V23P | 2 | `gold` | `control_data_decouple` | `l0_lint:PROVEN,l1a_clk2ff_bmc:BOUNDED_PASS,l1b_sby_prove_abc_pdr:PROVEN,sync_reset_xz_guard:SIM_PASS` | - | PROVEN(BEST)/0.7737 | 1 | 5923/1823 | 14.74 |  |
| r2/V23P | 3 | `r2_af4ada20` | `state_reg_pruning` | `l0_lint:PROVEN,l1a_clk2ff_bmc:BOUNDED_PASS,l1b_sby_prove_abc_pdr:PROVEN,sync_reset_xz_guard:SIM_PASS` | - | PROVEN(POOL)/0.8454 | 1 | 7974/2495 | 21.04 |  |
| r2/V23P | 4 | `r2_af4ada20` | `fsm_encoding_opt` | `l0_lint:PROVEN,l1a_clk2ff_bmc:BOUNDED_PASS,l1b_sby_prove_abc_pdr:PROVEN,sync_reset_xz_guard:SIM_PASS` | - | PROVEN(POOL)/0.8536 | 1 | 10085/3135 | 25.84 | patience_exhausted(no_improve_streak=2) |

### `case6`

| 重复/版本 | 最终 J | `ΔArea%` | `ΔDelay%` | Gold | 终审尝试/否决 | Token (入/出) | 秒 | 终止原因 |
| :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| r1/V23 | 0.80000 | +0.00% | +0.00% | True | 0/0 | 15250/4665 | 31.57 | `patience_exhausted(no_improve_streak=2)` |
| r1/V23P | 0.79253 | +0.52% | -3.36% | False | 1/0 | 19357/5498 | 102.36 | `patience_exhausted(no_improve_streak=2)` |
| r2/V23 | 0.80000 | +0.00% | +0.00% | True | 0/0 | 6432/2418 | 21.27 | `patience_exhausted(no_improve_streak=2)` |
| r2/V23P | 0.77791 | -1.14% | -5.46% | False | 1/0 | 15562/4581 | 111.99 | `max_rounds_reached(5/5)` |

| 重复/版本 | 轮 | 父本 | 策略 | 检查 | 失败类 | 决策/J | 本轮调用 | 累计Token(in/out) | 秒 | 停止 |
| :---: | :---: | :--- | :--- | :--- | :--- | :--- | :---: | :---: | :---: | :--- |
| r1/V23 | 1 | `gold` | `state_reg_pruning` | `l0_lint:PROVEN,l1_seq_4state_bmc:BOUNDED_PASS,l2_sim:SIM_PASS` | - | BOUNDED_PASS(POOL)/0.8875 | 1 | 2076/624 | 8.18 |  |
| r1/V23 | 2 | `-` | `counterexample` | `l0_lint:PROVEN,l1_seq_4state_bmc:FAIL` | X_STATE_MISMATCH | counterexample | - | - | 缺失 | - |
| r1/V23 | 2 | `-` | `counterexample` | `l0_lint:PROVEN,l1_seq_4state_bmc:FAIL` | X_STATE_MISMATCH | counterexample | - | - | 缺失 | - |
| r1/V23 | 2 | `-` | `counterexample` | `l0_lint:PROVEN,l1_seq_4state_bmc:FAIL` | X_STATE_MISMATCH | counterexample | - | - | 缺失 | - |
| r1/V23 | 2 | `gold` | `mux_tree_restructure` | `l0_lint:PROVEN,l1_seq_4state_bmc:FAIL` | - | FAIL(X_STATE_MISMATCH)/缺失 | 3 | 8522/2710 | 20.88 |  |
| r1/V23 | 3 | `-` | `counterexample` | `l0_lint:PROVEN,l1_seq_4state_bmc:FAIL` | X_STATE_MISMATCH | counterexample | - | - | 缺失 | - |
| r1/V23 | 3 | `-` | `counterexample` | `l0_lint:PROVEN,l1_seq_4state_bmc:FAIL` | X_STATE_MISMATCH | counterexample | - | - | 缺失 | - |
| r1/V23 | 3 | `-` | `counterexample` | `l0_lint:PROVEN,l1_seq_4state_bmc:FAIL` | X_STATE_MISMATCH | counterexample | - | - | 缺失 | - |
| r1/V23 | 3 | `gold` | `fsm_encoding_opt` | `l0_lint:PROVEN,l1_seq_4state_bmc:FAIL` | - | FAIL(X_STATE_MISMATCH)/缺失 | 3 | 15250/4665 | 31.57 | patience_exhausted(no_improve_streak=2) |
| r1/V23P | 1 | `-` | `counterexample` | `l0_lint:PROVEN,l1_seq_4state_bmc:FAIL` | X_STATE_MISMATCH | counterexample | - | - | 缺失 | - |
| r1/V23P | 1 | `gold` | `state_reg_pruning` | `l0_lint:PROVEN,l1_seq_4state_bmc:BOUNDED_PASS,l1_seq_xprop:BOUNDED_PASS,l2_sim:SIM_PASS,sync_reset_xz_guard:SIM_PASS` | - | BOUNDED_PASS(DROP)/0.8000 | 3 | 5403/1739 | 20.27 |  |
| r1/V23P | 2 | `-` | `counterexample` | `l0_lint:PROVEN,l1_seq_4state_bmc:BOUNDED_PASS,l1_seq_xprop:BOUNDED_PASS,l2_sim:FAIL` | SEQ_NEQ | counterexample | - | - | 缺失 | - |
| r1/V23P | 2 | `-` | `counterexample` | `l0_lint:PROVEN,l1_seq_4state_bmc:BOUNDED_PASS,l1_seq_xprop:BOUNDED_PASS,l2_sim:SIM_PASS,sync_reset_xz_guard:FAIL` | X_STATE_MISMATCH | counterexample | - | - | 缺失 | - |
| r1/V23P | 2 | `gold` | `mux_tree_restructure` | `l0_lint:PROVEN,l1_seq_4state_bmc:BOUNDED_PASS,l1_seq_xprop:BOUNDED_PASS,l2_sim:SIM_PASS,sync_reset_xz_guard:SIM_PASS` | - | BOUNDED_PASS(BEST_T2)/0.7925 | 3 | 11269/3317 | 56.98 |  |
| r1/V23P | 3 | `-` | `counterexample` | `l0_lint:PROVEN,l1_seq_4state_bmc:FAIL` | X_STATE_MISMATCH | counterexample | - | - | 缺失 | - |
| r1/V23P | 3 | `-` | `counterexample` | `l0_lint:PROVEN,l1_seq_4state_bmc:BOUNDED_PASS,l1_seq_xprop:BOUNDED_PASS,l2_sim:FAIL` | SEQ_NEQ | counterexample | - | - | 缺失 | - |
| r1/V23P | 3 | `-` | `counterexample` | `l0_lint:PROVEN,l1_seq_4state_bmc:BOUNDED_PASS,l1_seq_xprop:BOUNDED_PASS,l2_sim:FAIL` | SEQ_NEQ | counterexample | - | - | 缺失 | - |
| r1/V23P | 3 | `r2_07dc8146` | `fsm_encoding_opt` | `l0_lint:PROVEN,l1_seq_4state_bmc:BOUNDED_PASS,l1_seq_xprop:BOUNDED_PASS,l2_sim:FAIL` | - | FAIL(SEQ_NEQ)/缺失 | 3 | 17223/4944 | 86.08 |  |
| r1/V23P | 4 | `gold` | `carry_chain_prefix_tree` | `-` | - | DUPLICATE/缺失 | 1 | 19357/5498 | 88.22 | patience_exhausted(no_improve_streak=2) |
| r2/V23 | 1 | `gold` | `state_reg_pruning` | `l0_lint:PROVEN,l1_seq_4state_bmc:BOUNDED_PASS,l2_sim:SIM_PASS` | - | BOUNDED_PASS(POOL)/0.8362 | 1 | 2076/896 | 8.24 |  |
| r2/V23 | 2 | `gold` | `mux_tree_restructure` | `l0_lint:PROVEN,l1_seq_4state_bmc:BOUNDED_PASS,l2_sim:SIM_PASS` | - | BOUNDED_PASS(POOL)/0.8409 | 1 | 4221/1531 | 14.71 |  |
| r2/V23 | 3 | `gold` | `fsm_encoding_opt` | `l0_lint:PROVEN,l1_seq_4state_bmc:BOUNDED_PASS,l2_sim:SIM_PASS` | - | BOUNDED_PASS(POOL)/0.8515 | 1 | 6432/2418 | 21.27 | patience_exhausted(no_improve_streak=2) |
| r2/V23P | 1 | `gold` | `state_reg_pruning` | `l0_lint:PROVEN,l1_seq_4state_bmc:BOUNDED_PASS,l1_seq_xprop:BOUNDED_PASS,l2_sim:SIM_PASS,sync_reset_xz_guard:SIM_PASS` | - | BOUNDED_PASS(POOL)/0.8189 | 1 | 1814/556 | 15.81 |  |
| r2/V23P | 2 | `-` | `counterexample` | `l0_lint:PROVEN,l1_seq_4state_bmc:BOUNDED_PASS,l1_seq_xprop:FAIL` | X_STATE_MISMATCH | counterexample | - | - | 缺失 | - |
| r2/V23P | 2 | `-` | `counterexample` | `l0_lint:FAIL` | SYNTAX_ERROR | counterexample | - | - | 缺失 | - |
| r2/V23P | 2 | `-` | `counterexample` | `l0_lint:PROVEN,l1_seq_4state_bmc:BOUNDED_PASS,l1_seq_xprop:FAIL` | X_STATE_MISMATCH | counterexample | - | - | 缺失 | - |
| r2/V23P | 2 | `gold` | `mux_tree_restructure` | `l0_lint:PROVEN,l1_seq_4state_bmc:BOUNDED_PASS,l1_seq_xprop:FAIL` | - | FAIL(X_STATE_MISMATCH)/缺失 | 3 | 7467/1929 | 35.73 |  |
| r2/V23P | 3 | `gold` | `fsm_encoding_opt` | `l0_lint:PROVEN,l1_seq_4state_bmc:BOUNDED_PASS,l1_seq_xprop:BOUNDED_PASS,l2_sim:SIM_PASS,sync_reset_xz_guard:SIM_PASS` | - | BOUNDED_PASS(BEST_T2)/0.7779 | 1 | 9431/2498 | 50.02 |  |
| r2/V23P | 4 | `-` | `counterexample` | `l0_lint:PROVEN,l1_seq_4state_bmc:BOUNDED_PASS,l1_seq_xprop:BOUNDED_PASS,l2_sim:FAIL` | SEQ_NEQ | counterexample | - | - | 缺失 | - |
| r2/V23P | 4 | `r3_986c2bea` | `carry_chain_prefix_tree` | `l0_lint:PROVEN,l1_seq_4state_bmc:BOUNDED_PASS,l1_seq_xprop:TIMEOUT,l2_sim:SIM_PASS,sync_reset_xz_guard:SIM_PASS` | - | BOUNDED_PASS(DROP)/0.8000 | 2 | 13406/3882 | 79.95 |  |
| r2/V23P | 5 | `r3_986c2bea` | `cond_arith_refactor` | `l0_lint:PROVEN,l1_seq_4state_bmc:BOUNDED_PASS,l1_seq_xprop:BOUNDED_PASS,l2_sim:SIM_PASS,sync_reset_xz_guard:SIM_PASS` | - | BOUNDED_PASS(POOL)/0.8404 | 1 | 15562/4581 | 94.65 | max_rounds_reached(5/5) |

### `opcode_mac`

| 重复/版本 | 最终 J | `ΔArea%` | `ΔDelay%` | Gold | 终审尝试/否决 | Token (入/出) | 秒 | 终止原因 |
| :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| r1/V23 | 0.77992 | -22.27% | +30.42% | False | 1/0 | 25608/8164 | 36.29 | `patience_exhausted(no_improve_streak=3)` |
| r1/V23P | 0.75741 | -14.08% | +9.27% | False | 1/0 | 38983/12143 | 59.23 | `max_rounds_reached(6/6)` |

| 重复/版本 | 轮 | 父本 | 策略 | 检查 | 失败类 | 决策/J | 本轮调用 | 累计Token(in/out) | 秒 | 停止 |
| :---: | :---: | :--- | :--- | :--- | :--- | :--- | :---: | :---: | :---: | :--- |
| r1/V23 | 1 | `gold` | `state_reg_pruning` | `l0_lint:PROVEN,l1a_clk2ff_bmc:BOUNDED_PASS,l1b_sby_prove_abc_pdr:PROVEN` | - | PROVEN(BEST)/0.7799 | 1 | 3580/2009 | 9.34 |  |
| r1/V23 | 2 | `gold` | `mux_tree_restructure` | `l0_lint:PROVEN,l1a_clk2ff_bmc:BOUNDED_PASS,l1b_sby_prove_abc_pdr:PROVEN` | - | PROVEN(POOL)/0.8197 | 1 | 7225/4127 | 17.47 |  |
| r1/V23 | 3 | `-` | `counterexample` | `l0_lint:PROVEN,l1a_clk2ff_bmc:FAIL` | SEQ_NEQ | counterexample | - | - | 缺失 | - |
| r1/V23 | 3 | `-` | `counterexample` | `l0_lint:PROVEN,l1a_clk2ff_bmc:FAIL` | SEQ_NEQ | counterexample | - | - | 缺失 | - |
| r1/V23 | 3 | `-` | `counterexample` | `l0_lint:PROVEN,l1a_clk2ff_bmc:FAIL` | SEQ_NEQ | counterexample | - | - | 缺失 | - |
| r1/V23 | 3 | `gold` | `carry_chain_prefix_tree` | `l0_lint:PROVEN,l1a_clk2ff_bmc:FAIL` | - | FAIL(SEQ_NEQ)/缺失 | 3 | 23617/8124 | 32.83 |  |
| r1/V23 | 4 | `gold` | `local_sharing` | `-` | - | PARSE_ERROR/缺失 | 1 | 25608/8164 | 33.46 | patience_exhausted(no_improve_streak=3) |
| r1/V23P | 1 | `gold` | `reset_trim` | `l0_lint:PROVEN,l1a_clk2ff_bmc:BOUNDED_PASS,l1b_sby_prove_abc_pdr:PROVEN,sync_reset_xz_guard:SIM_PASS` | - | PROVEN(BEST)/0.7914 | 0 | 0/0 | 4.45 |  |
| r1/V23P | 2 | `-` | `counterexample` | `l0_lint:PROVEN,l1a_clk2ff_bmc:FAIL` | SEQ_NEQ | counterexample | - | - | 缺失 | - |
| r1/V23P | 2 | `gold` | `state_reg_pruning` | `l0_lint:PROVEN,l1a_clk2ff_bmc:BOUNDED_PASS,l1b_sby_prove_abc_pdr:PROVEN,sync_reset_xz_guard:SIM_PASS` | - | PROVEN(POOL)/0.8048 | 2 | 8410/3969 | 18.37 |  |
| r1/V23P | 3 | `-` | `counterexample` | `l0_lint:PROVEN,l1a_clk2ff_bmc:FAIL` | SEQ_NEQ | counterexample | - | - | 缺失 | - |
| r1/V23P | 3 | `gold` | `mux_tree_restructure` | `l0_lint:PROVEN,l1a_clk2ff_bmc:BOUNDED_PASS,l1b_sby_prove_abc_pdr:PROVEN,sync_reset_xz_guard:SIM_PASS` | - | PROVEN(BEST)/0.7861 | 2 | 16663/6273 | 29.19 |  |
| r1/V23P | 4 | `r3_7a771080` | `pareto_repair_delay` | `l0_lint:PROVEN,l1a_clk2ff_bmc:BOUNDED_PASS,l1b_sby_prove_abc_pdr:PROVEN,sync_reset_xz_guard:SIM_PASS` | - | PROVEN(BEST)/0.7574 | 1 | 20497/7078 | 35.15 |  |
| r1/V23P | 5 | `-` | `counterexample` | `l0_lint:PROVEN,l1a_clk2ff_bmc:FAIL` | SEQ_NEQ | counterexample | - | - | 缺失 | - |
| r1/V23P | 5 | `r4_8357afad` | `carry_chain_prefix_tree` | `l0_lint:PROVEN,l1a_clk2ff_bmc:BOUNDED_PASS,l1b_sby_prove_abc_pdr:PROVEN,sync_reset_xz_guard:SIM_PASS` | - | PROVEN(POOL)/0.7759 | 2 | 29578/8838 | 44.49 |  |
| r1/V23P | 6 | `r5_ef4fd62f` | `pareto_repair_delay` | `l0_lint:PROVEN,l1a_clk2ff_bmc:BOUNDED_PASS,l1b_sby_prove_abc_pdr:PROVEN,sync_reset_xz_guard:SIM_PASS` | - | PROVEN(POOL)/0.7947 | 2 | 38983/12143 | 55.97 | max_rounds_reached(6/6) |

### `protocol_arbiter`

| 重复/版本 | 最终 J | `ΔArea%` | `ΔDelay%` | Gold | 终审尝试/否决 | Token (入/出) | 秒 | 终止原因 |
| :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| r1/V23 | 0.80000 | +0.00% | +0.00% | True | 0/0 | 42437/12734 | 82.72 | `patience_exhausted(no_improve_streak=3)` |
| r1/V23P | 0.75755 | -4.23% | -7.09% | False | 1/0 | 68278/14637 | 139.89 | `pre_call_gate: input token budget exceeded (68278+3214 > 70000)` |

| 重复/版本 | 轮 | 父本 | 策略 | 检查 | 失败类 | 决策/J | 本轮调用 | 累计Token(in/out) | 秒 | 停止 |
| :---: | :---: | :--- | :--- | :--- | :--- | :--- | :---: | :---: | :---: | :--- |
| r1/V23 | 1 | `gold` | `cmp_sub_fusion` | `l0_lint:PROVEN,l1_seq_4state_bmc:BOUNDED_PASS,l2_sim:SIM_PASS` | - | BOUNDED_PASS(POOL)/0.8877 | 1 | 4346/2496 | 17.79 |  |
| r1/V23 | 2 | `-` | `counterexample` | `l0_lint:PROVEN,l1_seq_4state_bmc:FAIL` | X_STATE_MISMATCH | counterexample | - | - | 缺失 | - |
| r1/V23 | 2 | `-` | `counterexample` | `l0_lint:PROVEN,l1_seq_4state_bmc:FAIL` | X_STATE_MISMATCH | counterexample | - | - | 缺失 | - |
| r1/V23 | 2 | `gold` | `cond_arith_refactor` | `l0_lint:PROVEN,l1_seq_4state_bmc:BOUNDED_PASS,l2_sim:SIM_PASS` | - | BOUNDED_PASS(POOL)/0.8839 | 3 | 21177/7117 | 42.20 |  |
| r1/V23 | 3 | `-` | `counterexample` | `l0_lint:PROVEN,l1_seq_4state_bmc:FAIL` | X_STATE_MISMATCH | counterexample | - | - | 缺失 | - |
| r1/V23 | 3 | `-` | `counterexample` | `l0_lint:PROVEN,l1_seq_4state_bmc:FAIL` | X_STATE_MISMATCH | counterexample | - | - | 缺失 | - |
| r1/V23 | 3 | `r2_64ef60ee` | `resource_sharing_cse` | `l0_lint:PROVEN,l1_seq_4state_bmc:BOUNDED_PASS,l2_sim:SIM_PASS` | - | BOUNDED_PASS(POOL)/0.8723 | 3 | 37864/10061 | 66.66 |  |
| r1/V23 | 4 | `gold` | `mux_tree_restructure` | `l0_lint:PROVEN,l1_seq_4state_bmc:BOUNDED_PASS,l2_sim:SIM_PASS` | - | BOUNDED_PASS(POOL)/0.8950 | 1 | 42437/12734 | 82.72 | patience_exhausted(no_improve_streak=3) |
| r1/V23P | 1 | `-` | `counterexample` | `l0_lint:PROVEN,l1_seq_4state_bmc:FAIL` | X_STATE_MISMATCH | counterexample | - | - | 缺失 | - |
| r1/V23P | 1 | `-` | `counterexample` | `l0_lint:PROVEN,l1_seq_4state_bmc:FAIL` | X_STATE_MISMATCH | counterexample | - | - | 缺失 | - |
| r1/V23P | 1 | `-` | `counterexample` | `l0_lint:PROVEN,l1_seq_4state_bmc:FAIL` | X_STATE_MISMATCH | counterexample | - | - | 缺失 | - |
| r1/V23P | 1 | `gold` | `resource_sharing_cse` | `l0_lint:PROVEN,l1_seq_4state_bmc:FAIL` | - | FAIL(X_STATE_MISMATCH)/缺失 | 3 | 15548/3729 | 13.81 |  |
| r1/V23P | 2 | `-` | `counterexample` | `l0_lint:PROVEN,l1_seq_4state_bmc:FAIL` | X_STATE_MISMATCH | counterexample | - | - | 缺失 | - |
| r1/V23P | 2 | `-` | `counterexample` | `l0_lint:PROVEN,l1_seq_4state_bmc:FAIL` | X_STATE_MISMATCH | counterexample | - | - | 缺失 | - |
| r1/V23P | 2 | `gold` | `mux_tree_restructure` | `l0_lint:PROVEN,l1_seq_4state_bmc:FAIL` | - | PATCH_APPLY_FAIL/缺失 | 3 | 31863/7168 | 24.85 |  |
| r1/V23P | 3 | `-` | `counterexample` | `l0_lint:PROVEN,l1_seq_4state_bmc:FAIL` | X_STATE_MISMATCH | counterexample | - | - | 缺失 | - |
| r1/V23P | 3 | `-` | `counterexample` | `l0_lint:FAIL` | SYNTAX_ERROR | counterexample | - | - | 缺失 | - |
| r1/V23P | 3 | `-` | `counterexample` | `l0_lint:PROVEN,l1_seq_4state_bmc:FAIL` | X_STATE_MISMATCH | counterexample | - | - | 缺失 | - |
| r1/V23P | 3 | `gold` | `cond_arith_refactor` | `l0_lint:PROVEN,l1_seq_4state_bmc:FAIL` | - | FAIL(X_STATE_MISMATCH)/缺失 | 3 | 48457/10011 | 35.53 |  |
| r1/V23P | 4 | `gold` | `safe_equiv_cleanup` | `l0_lint:PROVEN,l1_seq_4state_bmc:BOUNDED_PASS,l2_sim:SIM_PASS,sync_reset_xz_guard:SIM_PASS` | - | BOUNDED_PASS(BEST_T2)/0.7878 | 1 | 52779/10790 | 49.42 |  |
| r1/V23P | 5 | `r4_0d857751` | `control_data_decouple` | `l0_lint:PROVEN,l1_seq_4state_bmc:BOUNDED_PASS,l2_sim:SIM_PASS,sync_reset_xz_guard:SIM_PASS` | - | BOUNDED_PASS(BEST_T2)/0.7575 | 1 | 57237/11912 | 67.29 |  |
| r1/V23P | 6 | `-` | `counterexample` | `l0_lint:PROVEN,l1_seq_4state_bmc:FAIL` | X_STATE_MISMATCH | counterexample | - | - | 缺失 | - |
| r1/V23P | 6 | `r5_c61af6ae` | `state_reg_pruning` | `l0_lint:PROVEN,l1_seq_4state_bmc:BOUNDED_PASS,l2_sim:SIM_PASS,sync_reset_xz_guard:SIM_PASS` | - | BOUNDED_PASS(DUP_PPA_RETRY)/0.8000 | 2 | 68278/14637 | 89.10 |  |

## 6. 残缺/中断配对

无残缺配对。

## 7. 全部任务逐题审计明细

| 任务 | 重算 J | 归档差 | `ΔArea%` | `ΔDelay%` | 轮数 | Token(入/出) | 秒 | 终审尝试/否决 | Gold/原因 | 终止原因 | 失败类 | RTL SHA256 |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- | :--- | :--- | :--- |
| `hidden_sim/sim_h1/r1/V23` | 0.80000 | 0.000000 | +0.00% | +0.00% | 3 | 13410/4967 | 27.17 | 0/0 | True/no_improvement | `patience_exhausted(no_improve_streak=2)` | PARSE_ERROR:1,SEQ_NEQ:4 | `8e1393dd74551ec8` |
| `hidden_sim/sim_h1/r1/V23P` | 0.74637 | 0.000002 | -11.28% | +0.92% | 5 | 21628/5764 | 63.93 | 1/0 | False/- | `max_rounds_reached(5/5)` | SEQ_NEQ:5 | `fa57dc59a17bd869` |
| `hidden_sim/sim_h1/r2/V23` | 0.74637 | 0.000002 | -11.28% | +0.92% | 5 | 26051/13305 | 73.22 | 1/0 | False/- | `max_rounds_reached(5/5)` | PATCH_TRUNCATED:3,SEQ_NEQ:5 | `fa57dc59a17bd869` |
| `hidden_sim/sim_h1/r2/V23P` | 0.72982 | 0.000003 | -11.47% | -4.28% | 5 | 15240/5706 | 55.82 | 1/0 | False/- | `max_rounds_reached(5/5)` | SEQ_NEQ:3 | `c778bff80371ec50` |
| `hidden_sim/sim_h2/r1/V23` | 0.77681 | 0.000004 | +0.22% | -8.10% | 3 | 17057/7173 | 35.15 | 1/0 | False/- | `patience_exhausted(no_improve_streak=2)` | SEQ_NEQ:1 | `3a8a7586da14d08f` |
| `hidden_sim/sim_h2/r1/V23P` | 0.77681 | 0.000004 | +0.22% | -8.10% | 4 | 12686/5686 | 33.48 | 1/0 | False/- | `patience_exhausted(no_improve_streak=2)` | - | `98828bcea7dc3009` |
| `hidden_sim/sim_h2/r2/V23` | 0.79856 | 0.000001 | -0.55% | +0.44% | 3 | 11105/5353 | 29.42 | 1/0 | False/- | `patience_exhausted(no_improve_streak=2)` | - | `0f22b3ac7dd14d62` |
| `hidden_sim/sim_h2/r2/V23P` | 0.77681 | 0.000004 | +0.22% | -8.10% | 4 | 9926/5026 | 26.77 | 1/0 | False/- | `patience_exhausted(no_improve_streak=2)` | - | `d803c037a4efd159` |
| `hidden_sim/sim_h3/r1/V23` | 0.78438 | 0.000001 | -10.82% | +12.82% | 3 | 10353/5428 | 104.09 | 1/0 | False/- | `patience_exhausted(no_improve_streak=2)` | PATCH_TRUNCATED:1,X_STATE_MISMATCH:1 | `8ed0be81e3659ce8` |
| `hidden_sim/sim_h3/r1/V23P` | 0.73396 | 0.000004 | -13.78% | +0.96% | 5 | 18617/5959 | 175.14 | 1/0 | False/- | `max_rounds_reached(5/5)` | X_STATE_MISMATCH:4 | `cd30a34373f15c5d` |
| `hidden_sim/sim_h3/r2/V23` | 0.77528 | 0.000004 | -10.82% | +9.79% | 4 | 21196/6820 | 122.10 | 1/0 | False/- | `patience_exhausted(no_improve_streak=2)` | X_STATE_MISMATCH:5 | `f38fd20165ef42a1` |
| `hidden_sim/sim_h3/r2/V23P` | 0.80000 | 0.000000 | +0.00% | +0.00% | 3 | 11204/3055 | 51.95 | 0/0 | True/no_improvement | `patience_exhausted(no_improve_streak=2)` | X_STATE_MISMATCH:3 | `8d1ecebb625e778b` |
| `hidden_sim/sim_h4/r1/V23` | 0.70966 | 0.000000 | -7.24% | -18.04% | 4 | 12856/4171 | 32.28 | 1/0 | False/- | `patience_exhausted(no_improve_streak=3)` | PARSE_ERROR:1,SEQ_NEQ:2 | `b20c6cd2d994319e` |
| `hidden_sim/sim_h4/r1/V23P` | 0.71160 | 0.000002 | -8.14% | -15.90% | 2 | 2064/904 | 11.48 | 1/0 | False/- | `polish_no_gain` | - | `8cbb39f966288871` |
| `hidden_sim/sim_h4/r2/V23` | 0.70966 | 0.000000 | -7.24% | -18.04% | 3 | 9593/3675 | 25.99 | 1/0 | False/- | `patience_exhausted(no_improve_streak=2)` | - | `7fa40d27dbf6a36b` |
| `hidden_sim/sim_h4/r2/V23P` | 0.71160 | 0.000002 | -8.14% | -15.90% | 2 | 2064/717 | 12.75 | 1/0 | False/- | `polish_no_gain` | - | `8cbb39f966288871` |
| `public/case1/r1/V23` | 0.80000 | 0.000000 | +0.00% | +0.00% | 3 | 7437/2315 | 12.95 | 0/0 | True/no_improvement | `patience_exhausted(no_improve_streak=2)` | - | `dbfdb5cbbbd3f157` |
| `public/case1/r1/V23P` | 0.77817 | 0.000005 | -4.65% | +0.47% | 4 | 16399/5469 | 27.49 | 1/0 | False/- | `max_rounds_reached(4/4)` | COMB_NEQ:2,SYNTAX_ERROR:1 | `7ea742138fc0ca6f` |
| `public/case1/r2/V23` | 0.78176 | 0.000001 | -4.07% | +0.70% | 3 | 15566/5346 | 30.28 | 1/0 | False/- | `patience_exhausted(no_improve_streak=2)` | COMB_NEQ:2 | `c8cf5ecf3cc2f6aa` |
| `public/case1/r2/V23P` | 0.79473 | 0.000004 | -1.74% | +1.15% | 4 | 11278/4931 | 24.09 | 1/0 | False/- | `max_rounds_reached(4/4)` | - | `cddde177606d4b8f` |
| `public/case2/r1/V23` | 0.66312 | 0.000001 | -2.08% | -42.16% | 4 | 18507/6036 | 37.03 | 1/0 | False/- | `max_rounds_reached(4/4)` | X_STATE_MISMATCH:5 | `0af84d07e4ca4c2e` |
| `public/case2/r1/V23P` | 0.66645 | 0.000000 | -7.85% | -31.43% | 3 | 2392/1109 | 16.91 | 1/0 | False/- | `polish_no_gain` | - | `2ac18f918af594a0` |
| `public/case2/r2/V23` | 0.64993 | 0.000002 | -8.55% | -35.78% | 4 | 18764/6268 | 37.46 | 1/0 | False/- | `max_rounds_reached(4/4)` | X_STATE_MISMATCH:4 | `fbac83117fa91199` |
| `public/case2/r2/V23P` | 0.66645 | 0.000000 | -7.85% | -31.43% | 3 | 2392/1118 | 17.71 | 1/0 | False/- | `polish_no_gain` | - | `2ac18f918af594a0` |
| `public/case3/r1/V23` | 0.76912 | 0.000004 | -7.07% | +1.49% | 4 | 20135/4808 | 34.08 | 1/0 | False/- | `max_rounds_reached(4/4)` | COMB_NEQ:7 | `0a2208a8c3b492cb` |
| `public/case3/r1/V23P` | 0.73025 | 0.000003 | -14.20% | +0.41% | 4 | 5832/1203 | 20.44 | 1/0 | False/- | `max_rounds_reached(4/4)` | COMB_NEQ:1 | `e103201f9466badb` |
| `public/case3/r2/V23` | 0.79906 | 0.000002 | -2.56% | +3.96% | 3 | 12576/2650 | 24.47 | 1/0 | False/- | `patience_exhausted(no_improve_streak=2)` | COMB_NEQ:4 | `e7abc3ed45fa9e2e` |
| `public/case3/r2/V23P` | 0.73025 | 0.000003 | -14.20% | +0.41% | 4 | 5801/1615 | 21.30 | 1/0 | False/- | `max_rounds_reached(4/4)` | COMB_NEQ:2 | `e103201f9466badb` |
| `public/case4/r1/V23` | 0.69810 | 0.000000 | -17.94% | -4.06% | 3 | 3263/1935 | 30.44 | 1/0 | False/- | `polish_failed` | - | `6e945f9704a1326a` |
| `public/case4/r1/V23P` | 0.69810 | 0.000000 | -17.94% | -4.06% | 3 | 3089/1126 | 29.07 | 1/0 | False/- | `polish_failed` | COMB_NEQ:1 | `6e945f9704a1326a` |
| `public/case4/r2/V23` | 0.69810 | 0.000000 | -17.94% | -4.06% | 3 | 3263/2057 | 33.83 | 1/0 | False/- | `polish_no_gain` | - | `6e945f9704a1326a` |
| `public/case4/r2/V23P` | 0.69810 | 0.000000 | -17.94% | -4.06% | 3 | 3089/1005 | 32.06 | 1/0 | False/- | `polish_no_gain` | - | `6e945f9704a1326a` |
| `public/case5/r1/V23` | 0.77305 | 0.000000 | -4.62% | -1.28% | 5 | 21774/6594 | 47.33 | 1/0 | False/- | `max_rounds_reached(5/5)` | SEQ_NEQ:3 | `2da80e27f96cfd42` |
| `public/case5/r1/V23P` | 0.80000 | 0.000000 | +0.00% | +0.00% | 3 | 8012/2417 | 18.53 | 0/0 | True/no_improvement | `patience_exhausted(no_improve_streak=2)` | - | `67067237d33fa001` |
| `public/case5/r2/V23` | 0.77741 | 0.000003 | -5.86% | +2.23% | 3 | 6606/2034 | 18.14 | 1/0 | False/- | `patience_exhausted(no_improve_streak=2)` | - | `74cd4f5f7b55dec8` |
| `public/case5/r2/V23P` | 0.77367 | 0.000004 | -2.31% | -4.92% | 4 | 10085/3135 | 29.50 | 1/0 | False/- | `patience_exhausted(no_improve_streak=2)` | - | `6b29fe12886d0233` |
| `public/case6/r1/V23` | 0.80000 | 0.000000 | +0.00% | +0.00% | 3 | 15250/4665 | 31.57 | 0/0 | True/no_improvement | `patience_exhausted(no_improve_streak=2)` | X_STATE_MISMATCH:6 | `5ee34c8a8e29aa89` |
| `public/case6/r1/V23P` | 0.79253 | 0.000005 | +0.52% | -3.36% | 4 | 19357/5498 | 102.36 | 1/0 | False/- | `patience_exhausted(no_improve_streak=2)` | SEQ_NEQ:3,X_STATE_MISMATCH:3 | `2c5c455ffaf33d35` |
| `public/case6/r2/V23` | 0.80000 | 0.000000 | +0.00% | +0.00% | 3 | 6432/2418 | 21.27 | 0/0 | True/no_improvement | `patience_exhausted(no_improve_streak=2)` | - | `5ee34c8a8e29aa89` |
| `public/case6/r2/V23P` | 0.77791 | 0.000005 | -1.14% | -5.46% | 5 | 15562/4581 | 111.99 | 1/0 | False/- | `max_rounds_reached(5/5)` | SEQ_NEQ:1,SYNTAX_ERROR:1,X_STATE_MISMATCH:2 | `b83f1be57e521cc5` |
| `public/case7/r1/V23` | 0.63784 | 0.000001 | -17.84% | -24.32% | 5 | 5383/2818 | 44.58 | 1/0 | False/- | `polish_no_gain` | - | `ae05e77e6f209542` |
| `public/case7/r1/V23P` | 0.63831 | 0.000004 | -17.61% | -24.55% | 5 | 5219/1918 | 41.78 | 1/0 | False/- | `polish_no_gain` | - | `6f78fa78358d0b6a` |
| `public/case7/r2/V23` | 0.63784 | 0.000001 | -17.84% | -24.32% | 5 | 5383/2875 | 43.11 | 1/0 | False/- | `polish_no_gain` | - | `ae05e77e6f209542` |
| `public/case7/r2/V23P` | 0.63831 | 0.000004 | -17.61% | -24.55% | 5 | 5219/1906 | 45.85 | 1/0 | False/- | `polish_no_gain` | - | `6f78fa78358d0b6a` |
| `public/case8/r1/V23` | 0.78394 | 0.000004 | +1.08% | -7.15% | 4 | 15933/6527 | 42.75 | 1/0 | False/- | `patience_exhausted(no_improve_streak=2)` | SEQ_NEQ:2 | `ce2078d5b6fad00c` |
| `public/case8/r1/V23P` | 0.75744 | 0.000001 | -3.29% | -8.71% | 4 | 21038/7327 | 40.37 | 1/0 | False/- | `patience_exhausted(no_improve_streak=2)` | SEQ_NEQ:5,X_STATE_MISMATCH:1 | `938c1c5339ef1918` |
| `public/case8/r2/V23` | 0.78394 | 0.000004 | +1.08% | -7.15% | 4 | 20134/7309 | 43.19 | 1/0 | False/- | `patience_exhausted(no_improve_streak=2)` | SEQ_NEQ:5 | `902f7561989927e4` |
| `public/case8/r2/V23P` | 0.78558 | 0.000003 | -0.36% | -4.21% | 4 | 16997/6373 | 33.94 | 1/0 | False/- | `patience_exhausted(no_improve_streak=2)` | PARSE_ERROR:1,SEQ_NEQ:4,X_STATE_MISMATCH:1 | `d96cdeddc2d01dc2` |
| `blind/bypass_queue/r1/V23` | 0.77105 | 0.000000 | -6.28% | +0.81% | 6 | 33621/11668 | 54.48 | 1/0 | False/- | `max_rounds_reached(6/6)` | PARSE_ERROR:1,PATCH_APPLY_FAIL:1,SEQ_NEQ:4 | `1b57ab9cd350755c` |
| `blind/bypass_queue/r1/V23P` | 0.71880 | 0.000004 | -13.84% | -3.99% | 6 | 33039/9026 | 67.49 | 1/0 | False/- | `max_rounds_reached(6/6)` | SEQ_NEQ:2,X_STATE_MISMATCH:4 | `2f105c6abdaffcce` |
| `blind/opcode_mac/r1/V23` | 0.77992 | 0.000004 | -22.27% | +30.42% | 4 | 25608/8164 | 36.29 | 1/0 | False/- | `patience_exhausted(no_improve_streak=3)` | PARSE_ERROR:1,SEQ_NEQ:3 | `8e58b252a81b3654` |
| `blind/opcode_mac/r1/V23P` | 0.75741 | 0.000002 | -14.08% | +9.27% | 6 | 38983/12143 | 59.23 | 1/0 | False/- | `max_rounds_reached(6/6)` | SEQ_NEQ:3 | `29064d2555953b8b` |
| `blind/pipeline_arithmetic/r1/V23` | 0.70181 | 0.000003 | -9.23% | -17.35% | 6 | 41652/14723 | 90.25 | 3/2 | False/- | `max_rounds_reached(6/6)` | SEQ_NEQ:3,SYNTAX_ERROR:1 | `acfe7caa6c2bd235` |
| `blind/pipeline_arithmetic/r1/V23P` | 0.78143 | 0.000001 | +2.24% | -9.92% | 6 | 47161/11344 | 83.63 | 1/0 | False/- | `max_rounds_reached(6/6)` | PARSE_ERROR:1,SEQ_NEQ:4,X_STATE_MISMATCH:3 | `62684e7c89ebec17` |
| `blind/protocol_arbiter/r1/V23` | 0.80000 | 0.000000 | +0.00% | +0.00% | 4 | 42437/12734 | 82.72 | 0/0 | True/no_improvement | `patience_exhausted(no_improve_streak=3)` | X_STATE_MISMATCH:4 | `21ebab450a1e0a4d` |
| `blind/protocol_arbiter/r1/V23P` | 0.75755 | 0.000001 | -4.23% | -7.09% | 6 | 68278/14637 | 139.89 | 1/0 | False/- | `pre_call_gate: input token budget exceeded (68278+3214 > 70000)` | PATCH_APPLY_FAIL:1,SYNTAX_ERROR:1,X_STATE_MISMATCH:8 | `2f866db84ad2ee19` |

## 8. 账本与费用核对

- 账本存在：`True` · 熔断：`False`（原因：无）
- 物理请求数：总计 `303`、已结算 `303`、待核 `0`
- 账本已结算：`¥4.152264`（微元 `4152264`）· 待核预留：`¥0.000000`（微元 `0`）
- 逐题 `summary.json` 估算合计：`¥4.152280` · 差额：`¥-0.000016`
- 总承诺费用：`¥4.152264` / 上限 `¥10.00`

## 9. 并发降级事件

- `426.946s`: `jobs 4 -> 3` (timeouts=2, task={'exp': 'A', 'suite': 'public', 'case': 'case6', 'repeat': 2, 'variant': 'V23P'})
