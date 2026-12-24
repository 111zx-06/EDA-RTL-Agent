# RTL 优化 Agent v2.3+（V23P vs V23）并行同批配对评测报告

- 运行目录：`/mnt/c/workspace/EDA/output/v23p_live_paired` · 模式：`live` · 初始并发：`jobs=4`（结束时 `active_jobs=3`，降并发事件：`1`）
- 固定配置：`deepseek-flash`、`reasoning_effort=none`、`INIT_BEAM_K=2`、`use_cache=False`、`DEEPSEEK_MAX_TOKENS=16384`、`VERILATOR_BIN=unset`
- 完成状态：`complete=True` · 任务行：`56/56` · 完整配对：`28/28` · 残缺配对：`0`
- 端到端墙钟时间：**`841.15s`** · 离线门禁：`94`
- 账本费用：已结算 **`¥4.77894`** + 待核预留 `¥0.00000` = `¥4.77894` / 上限 `¥10.00`（`halted=False`）
- 原始证据：`manifest.json`、`results.json`、`calls.jsonl`、`pairs.csv`、逐题 `summary.json`/`report.md`/`optimized.v`

## 1. 快照完整性核查

- `V23` (`/mnt/c/workspace/EDA/output/v23_frozen_candidate`): OK (`legacy_src_digest=0ce7b0154b4f354a...`, 88 文件)
- `V23P` (`/mnt/c/workspace/EDA/output/v23p_frozen_candidate`): OK (`legacy_src_digest=2fbbf7f21cf916d7...`, 89 文件)

## 2. 按套件汇总（V23P vs V23 同批配对）

### 公开 8 题 (`public`)

| 重复 | 版本 | 题数 | 优化率 | 均值 J | 中位 J | 最差 J | 面积均变% | 延时均变% | Token (入/出/总) | 累计秒 | 费用 (¥) | 补丁截断率 | 生成截断率 | 终审否决/回滚 |
| :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| 1 | V23 | 8 | 7/8 (87.5%) | 0.73831 | 0.76988 | 0.80000 | -6.52% | -9.69% | 90735/35185/125920 | 273.30 | 0.4630 | 0/9 (0.0%) | 0/27 (0.0%) | 0/0 |
| 1 | V23P | 8 | 8/8 (100.0%) | 0.73616 | 0.77779 | 0.79965 | -6.59% | -10.29% | 109695/38891/148586 | 303.42 | 0.5305 | 1/14 (7.1%) | 0/29 (0.0%) | 0/0 |
| 2 | V23 | 8 | 8/8 (100.0%) | 0.73598 | 0.77059 | 0.79486 | -6.88% | -9.88% | 105173/44340/149513 | 289.75 | 0.5651 | 3/15 (20.0%) | 0/28 (0.0%) | 0/0 |
| 2 | V23P | 8 | 8/8 (100.0%) | 0.74069 | 0.77195 | 0.79399 | -3.04% | -14.70% | 115933/43029/158962 | 301.34 | 0.5761 | 2/15 (13.3%) | 0/31 (0.0%) | 0/0 |
| 汇总 | V23 | 16 | 15/16 (93.8%) | 0.73714 | 0.76988 | 0.80000 | -6.70% | -9.78% | 195908/79525/275433 | 563.04 | 1.0280 | 3/24 (12.5%) | 0/55 (0.0%) | 0/0 |
| 汇总 | V23P | 16 | 16/16 (100.0%) | 0.73842 | 0.77779 | 0.79965 | -4.82% | -12.50% | 225628/81920/307548 | 604.76 | 1.1066 | 3/29 (10.3%) | 0/60 (0.0%) | 0/0 |

同批配对 `V23P − V23`（共 `16` 对）：均值 `+0.00128`、中位 `+0.00000`、最差 `+0.03150`、**胜/平/负 = `4/6/6`**。

### 自建模拟 4 题 (`hidden_sim`)

| 重复 | 版本 | 题数 | 优化率 | 均值 J | 中位 J | 最差 J | 面积均变% | 延时均变% | Token (入/出/总) | 累计秒 | 费用 (¥) | 补丁截断率 | 生成截断率 | 终审否决/回滚 |
| :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| 1 | V23 | 4 | 4/4 (100.0%) | 0.73623 | 0.72922 | 0.77681 | -8.56% | -6.99% | 58413/21752/80165 | 228.68 | 0.2908 | 1/6 (16.7%) | 0/16 (0.0%) | 0/0 |
| 1 | V23P | 4 | 3/4 (75.0%) | 0.75821 | 0.76159 | 0.80000 | -4.58% | -6.30% | 59185/20255/79440 | 163.00 | 0.2804 | 0/6 (0.0%) | 0/16 (0.0%) | 0/0 |
| 2 | V23 | 4 | 3/4 (75.0%) | 0.75821 | 0.76159 | 0.80000 | -4.58% | -6.30% | 58710/20510/79220 | 174.04 | 0.2815 | 0/6 (0.0%) | 0/16 (0.0%) | 0/0 |
| 2 | V23P | 4 | 3/4 (75.0%) | 0.75846 | 0.76159 | 0.80000 | -4.30% | -6.69% | 65784/22313/88097 | 181.89 | 0.3101 | 0/9 (0.0%) | 0/15 (0.0%) | 0/0 |
| 汇总 | V23 | 8 | 7/8 (87.5%) | 0.74722 | 0.74332 | 0.80000 | -6.57% | -6.65% | 117123/42262/159385 | 402.72 | 0.5723 | 1/12 (8.3%) | 0/32 (0.0%) | 0/0 |
| 汇总 | V23P | 8 | 6/8 (75.0%) | 0.75834 | 0.76159 | 0.80000 | -4.44% | -6.49% | 124969/42568/167537 | 344.89 | 0.5905 | 0/15 (0.0%) | 0/31 (0.0%) | 0/0 |

同批配对 `V23P − V23`（共 `8` 对）：均值 `+0.01112`、中位 `+0.00000`、最差 `+0.05972`、**胜/平/负 = `0/5/3`**。

### 自建盲测 4 题 (`blind`)

| 重复 | 版本 | 题数 | 优化率 | 均值 J | 中位 J | 最差 J | 面积均变% | 延时均变% | Token (入/出/总) | 累计秒 | 费用 (¥) | 补丁截断率 | 生成截断率 | 终审否决/回滚 |
| :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| 1 | V23 | 4 | 4/4 (100.0%) | 0.76476 | 0.75711 | 0.78952 | -10.30% | +5.42% | 161793/55224/217017 | 282.09 | 0.7654 | 0/16 (0.0%) | 0/20 (0.0%) | 0/0 |
| 1 | V23P | 4 | 3/4 (75.0%) | 0.77001 | 0.76450 | 0.80000 | -6.65% | +1.09% | 156220/50458/206678 | 226.78 | 0.7161 | 0/11 (0.0%) | 0/25 (0.0%) | 0/0 |
| 汇总 | V23 | 4 | 4/4 (100.0%) | 0.76476 | 0.75711 | 0.78952 | -10.30% | +5.42% | 161793/55224/217017 | 282.09 | 0.7654 | 0/16 (0.0%) | 0/20 (0.0%) | 0/0 |
| 汇总 | V23P | 4 | 3/4 (75.0%) | 0.77001 | 0.76450 | 0.80000 | -6.65% | +1.09% | 156220/50458/206678 | 226.78 | 0.7161 | 0/11 (0.0%) | 0/25 (0.0%) | 0/0 |

同批配对 `V23P − V23`（共 `4` 对）：均值 `+0.00525`、中位 `+0.00066`、最差 `+0.04446`、**胜/平/负 = `2/0/2`**。

## 3. 公开 8 题达标判定与历史 D 非同批参考

| 重复 | 版本 | 改善数 (目标 ≥7/8) | 均值 J (目标 ≤0.720) | Token (目标 ≤145,000) | 累计秒 | 达标? |
| :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| r1 | V23 | 7/8 (✓) | 0.73831 (✗) | 125920 (✓) | 273.30 | **否** |
| r1 | V23P | 8/8 (✓) | 0.73616 (✗) | 148586 (✗) | 303.42 | **否** |
| r2 | V23 | 8/8 (✓) | 0.73598 (✗) | 149513 (✗) | 289.75 | **否** |
| r2 | V23P | 8/8 (✓) | 0.74069 (✗) | 158962 (✗) | 301.34 | **否** |

### 历史 `output/v23_live_paired/` D 组（**非同批参考**）

> **说明**：以下 D 组数据取自历史归档 [output/v23_live_paired/](../output/v23_live_paired)，与本次 `V23P vs V23` 评测**非同批、非配对采样**，仅作趋势参考。

| 重复 | 版本 | 改善数 | 均值 J | 中位 J | 最差 J | 面积均变% | 延时均变% | Token (入/出/总) | 累计秒 |
| :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| r1 | D *(非同批)* | 7/8 | 0.73316 | 0.75972 | 0.80000 | -6.63% | -11.23% | 146080/53089/199169 | 350.77 |
| r2 | D *(非同批)* | 7/8 | 0.73459 | 0.77560 | 0.80000 | -7.80% | -8.81% | 158600/57346/215946 | 362.07 |

## 4. 新特性触发与拦截统计（全部任务 vs 重点 5 题）

| 范围 | 版本 | 任务数 | `pareto_repair` 触发次数 | `block_patch` 启用轮 / S/R输出 / 截断 / 失败 | `sync_reset_xz_guard` 事件 (PASS/FAIL/INC) | `bounded_4state_k10` 回退任务数 (ys文件数) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| 全部任务 | V23 | 28 | 3 | 21/0/0/0 | 0 | 5 (36) |
| 全部任务 | V23P | 28 | 7 | 25/25/0/0 | 7 (4/3/0) | 5 (37) |
| 重点 5 题 | V23 | 8 | 0 | 7/0/0/0 | 0 | 3 (24) |
| 重点 5 题 | V23P | 8 | 2 | 7/7/0/0 | 7 (4/3/0) | 3 (26) |

## 5. 重点 5 题（`case2` / `case5` / `case6` / `opcode_mac` / `protocol_arbiter`）逐轮追踪

### `case2`

| 重复/版本 | 最终 J | `ΔArea%` | `ΔDelay%` | Gold | 终审尝试/否决 | Token (入/出) | 秒 | 终止原因 |
| :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| r1/V23 | 0.65833 | -4.85% | -39.14% | False | 1/0 | 11654/4128 | 31.66 | `patience_exhausted(no_improve_streak=2)` |
| r1/V23P | 0.62573 | -9.47% | -42.31% | False | 1/0 | 11517/4949 | 34.37 | `max_rounds_reached(4/4)` |
| r2/V23 | 0.65185 | -7.62% | -36.68% | False | 1/0 | 13961/5151 | 35.44 | `max_rounds_reached(4/4)` |
| r2/V23P | 0.68335 | +9.93% | -55.43% | False | 1/0 | 21689/5621 | 35.71 | `max_rounds_reached(4/4)` |

| 重复/版本 | 轮 | 父本 | 策略 | 检查 | 失败类 | 决策/J | 本轮调用 | 累计Token(in/out) | 秒 | 停止 |
| :---: | :---: | :--- | :--- | :--- | :--- | :--- | :---: | :---: | :---: | :--- |
| r1/V23 | 1 | `-` | `counterexample` | `l0_lint:PROVEN,l1_comb_4state:FAIL` | X_STATE_MISMATCH | counterexample | - | - | 缺失 | - |
| r1/V23 | 1 | `gold` | `control_data_decouple` | `l0_lint:PROVEN,l1_comb_4state:PROVEN,l2_sim:SIM_PASS` | - | PROVEN(BEST)/0.6583 | 2 | 4340/1701 | 9.60 |  |
| r1/V23 | 2 | `-` | `counterexample` | `l0_lint:PROVEN,l1_comb_4state:FAIL` | X_STATE_MISMATCH | counterexample | - | - | 缺失 | - |
| r1/V23 | 2 | `gold` | `safe_equiv_cleanup` | `l0_lint:PROVEN,l1_comb_4state:PROVEN,l2_sim:SIM_PASS` | - | PROVEN(POOL)/0.7412 | 2 | 9169/3257 | 22.51 |  |
| r1/V23 | 3 | `r1_0f2a32d2` | `resource_sharing_cse` | `l0_lint:PROVEN,l1_comb_4state:PROVEN,l2_sim:SIM_PASS` | - | PROVEN(POOL)/0.7356 | 1 | 11654/4128 | 27.19 | patience_exhausted(no_improve_streak=2) |
| r1/V23P | 1 | `gold` | `control_data_decouple` | `l0_lint:PROVEN,l1_comb_4state:PROVEN,l2_sim:SIM_PASS` | - | PROVEN(BEST)/0.7174 | 1 | 2024/1440 | 13.34 |  |
| r1/V23P | 2 | `-` | `counterexample` | `l0_lint:PROVEN,l1_comb_4state:FAIL` | X_STATE_MISMATCH | counterexample | - | - | 缺失 | - |
| r1/V23P | 2 | `gold` | `safe_equiv_cleanup` | `l0_lint:PROVEN,l1_comb_4state:PROVEN,l2_sim:SIM_PASS` | - | PROVEN(BEST)/0.6257 | 2 | 6244/2535 | 19.24 |  |
| r1/V23P | 3 | `r2_b7c47ce5` | `carry_chain_prefix_tree` | `l0_lint:PROVEN,l1_comb_4state:PROVEN,l2_sim:SIM_PASS` | - | PROVEN(POOL)/0.7035 | 1 | 8598/4040 | 25.62 |  |
| r1/V23P | 4 | `r1_d47ecc84` | `resource_sharing_cse` | `l0_lint:PROVEN,l1_comb_4state:PROVEN,l2_sim:SIM_PASS` | - | PROVEN(POOL)/0.7818 | 1 | 11517/4949 | 30.05 | max_rounds_reached(4/4) |
| r2/V23 | 1 | `-` | `counterexample` | `l0_lint:PROVEN,l1_comb_4state:FAIL` | X_STATE_MISMATCH | counterexample | - | - | 缺失 | - |
| r2/V23 | 1 | `gold` | `control_data_decouple` | `l0_lint:PROVEN,l1_comb_4state:PROVEN,l2_sim:SIM_PASS` | - | PROVEN(BEST)/0.7644 | 2 | 4729/1893 | 14.78 |  |
| r2/V23 | 2 | `-` | `counterexample` | `l0_lint:PROVEN,l1_comb_4state:FAIL` | X_STATE_MISMATCH | counterexample | - | - | 缺失 | - |
| r2/V23 | 2 | `gold` | `safe_equiv_cleanup` | `l0_lint:PROVEN,l1_comb_4state:PROVEN,l2_sim:SIM_PASS` | - | PROVEN(POOL)/0.7663 | 2 | 8986/3034 | 20.41 |  |
| r2/V23 | 3 | `r2_2dda9306` | `carry_chain_prefix_tree` | `l0_lint:PROVEN,l1_comb_4state:PROVEN,l2_sim:SIM_PASS` | - | PROVEN(BEST)/0.6519 | 1 | 11298/4360 | 26.29 |  |
| r2/V23 | 4 | `r3_9716c8a3` | `boolean_algebra_simplify` | `l0_lint:PROVEN,l1_comb_4state:PROVEN,l2_sim:SIM_PASS` | - | PROVEN(POOL)/0.6957 | 1 | 13961/5151 | 30.39 | max_rounds_reached(4/4) |
| r2/V23P | 1 | `-` | `counterexample` | `l0_lint:PROVEN,l1_comb_4state:FAIL` | X_STATE_MISMATCH | counterexample | - | - | 缺失 | - |
| r2/V23P | 1 | `gold` | `control_data_decouple` | `l0_lint:PROVEN,l1_comb_4state:PROVEN,l2_sim:SIM_PASS` | - | PROVEN(BEST)/0.7144 | 2 | 4503/1402 | 13.62 |  |
| r2/V23P | 2 | `-` | `counterexample` | `l0_lint:PROVEN,l1_comb_4state:FAIL` | X_STATE_MISMATCH | counterexample | - | - | 缺失 | - |
| r2/V23P | 2 | `-` | `counterexample` | `l0_lint:PROVEN,l1_comb_4state:FAIL` | X_STATE_MISMATCH | counterexample | - | - | 缺失 | - |
| r2/V23P | 2 | `-` | `counterexample` | `l0_lint:PROVEN,l1_comb_4state:FAIL` | X_STATE_MISMATCH | counterexample | - | - | 缺失 | - |
| r2/V23P | 2 | `gold` | `safe_equiv_cleanup` | `l0_lint:PROVEN,l1_comb_4state:FAIL` | - | FAIL(X_STATE_MISMATCH)/缺失 | 3 | 10853/2510 | 19.03 |  |
| r2/V23P | 3 | `-` | `counterexample` | `l0_lint:PROVEN,l1_comb_4state:FAIL` | X_STATE_MISMATCH | counterexample | - | - | 缺失 | - |
| r2/V23P | 3 | `-` | `counterexample` | `l0_lint:PROVEN,l1_comb_4state:FAIL` | X_STATE_MISMATCH | counterexample | - | - | 缺失 | - |
| r2/V23P | 3 | `-` | `counterexample` | `l0_lint:PROVEN,l1_comb_4state:FAIL` | X_STATE_MISMATCH | counterexample | - | - | 缺失 | - |
| r2/V23P | 3 | `r1_ccda46f3` | `carry_chain_prefix_tree` | `l0_lint:PROVEN,l1_comb_4state:FAIL` | - | FAIL(X_STATE_MISMATCH)/缺失 | 3 | 18975/4526 | 26.52 |  |
| r2/V23P | 4 | `r1_ccda46f3` | `carry_select_precompute` | `l0_lint:PROVEN,l1_comb_4state:PROVEN,l2_sim:SIM_PASS` | - | PROVEN(BEST)/0.6834 | 1 | 21689/5621 | 31.63 | max_rounds_reached(4/4) |

### `case5`

| 重复/版本 | 最终 J | `ΔArea%` | `ΔDelay%` | Gold | 终审尝试/否决 | Token (入/出) | 秒 | 终止原因 |
| :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| r1/V23 | 0.77741 | -5.86% | +2.23% | False | 1/0 | 11356/3517 | 27.74 | `patience_exhausted(no_improve_streak=2)` |
| r1/V23P | 0.77741 | -5.86% | +2.23% | False | 1/0 | 11288/3434 | 24.17 | `patience_exhausted(no_improve_streak=2)` |
| r2/V23 | 0.79486 | +2.16% | -5.31% | False | 1/0 | 16196/3981 | 29.30 | `patience_exhausted(no_improve_streak=2)` |
| r2/V23P | 0.79399 | -6.78% | +9.30% | False | 1/0 | 11408/3419 | 25.71 | `patience_exhausted(no_improve_streak=2)` |

| 重复/版本 | 轮 | 父本 | 策略 | 检查 | 失败类 | 决策/J | 本轮调用 | 累计Token(in/out) | 秒 | 停止 |
| :---: | :---: | :--- | :--- | :--- | :--- | :--- | :---: | :---: | :---: | :--- |
| r1/V23 | 1 | `gold` | `resource_sharing_cse` | `l0_lint:PROVEN,l1a_clk2ff_bmc:BOUNDED_PASS,l1b_sby_prove_abc_pdr:PROVEN` | - | PROVEN(POOL)/0.8454 | 1 | 2132/690 | 5.81 |  |
| r1/V23 | 2 | `gold` | `control_data_decouple` | `l0_lint:PROVEN,l1a_clk2ff_bmc:BOUNDED_PASS,l1b_sby_prove_abc_pdr:PROVEN` | - | PROVEN(DUP_PPA_RETRY)/0.8454 | 1 | 4332/1422 | 10.45 |  |
| r1/V23 | 2 | `gold` | `control_data_decouple` | `l0_lint:PROVEN,l1a_clk2ff_bmc:BOUNDED_PASS,l1b_sby_prove_abc_pdr:PROVEN` | - | PROVEN(BEST)/0.7774 | 2 | 6695/2040 | 14.68 |  |
| r1/V23 | 3 | `r2_ae5dd043` | `state_reg_pruning` | `l0_lint:PROVEN,l1a_clk2ff_bmc:BOUNDED_PASS,l1b_sby_prove_abc_pdr:PROVEN` | - | PROVEN(POOL)/0.9083 | 1 | 8948/2647 | 19.38 |  |
| r1/V23 | 4 | `gold` | `fsm_encoding_opt` | `l0_lint:PROVEN,l1a_clk2ff_bmc:BOUNDED_PASS,l1b_sby_prove_abc_pdr:PROVEN` | - | PROVEN(POOL)/0.7981 | 1 | 11356/3517 | 24.70 | patience_exhausted(no_improve_streak=2) |
| r1/V23P | 1 | `gold` | `resource_sharing_cse` | `l0_lint:PROVEN,l1a_clk2ff_bmc:BOUNDED_PASS,l1b_sby_prove_abc_pdr:PROVEN` | - | PROVEN(BEST)/0.7774 | 1 | 2132/675 | 5.25 |  |
| r1/V23P | 2 | `gold` | `control_data_decouple` | `l0_lint:PROVEN,l1a_clk2ff_bmc:BOUNDED_PASS,l1b_sby_prove_abc_pdr:PROVEN` | - | PROVEN(POOL)/0.8454 | 1 | 4332/1401 | 9.77 |  |
| r1/V23P | 3 | `r1_60e59329` | `state_reg_pruning` | `l0_lint:PROVEN,l1a_clk2ff_bmc:BOUNDED_PASS,l1b_sby_prove_abc_pdr:PROVEN` | - | PROVEN(POOL)/0.8186 | 1 | 6536/2061 | 14.04 |  |
| r1/V23P | 4 | `gold` | `fsm_encoding_opt` | `l0_lint:PROVEN,l1a_clk2ff_bmc:BOUNDED_PASS,l1b_sby_prove_abc_pdr:PROVEN` | - | PROVEN(DROP)/0.8000 | 2 | 11288/3434 | 21.05 | patience_exhausted(no_improve_streak=2) |
| r2/V23 | 1 | `gold` | `resource_sharing_cse` | `l0_lint:PROVEN,l1a_clk2ff_bmc:BOUNDED_PASS,l1b_sby_prove_abc_pdr:PROVEN` | - | PROVEN(POOL)/0.8454 | 1 | 2132/629 | 5.17 |  |
| r2/V23 | 2 | `-` | `counterexample` | `l0_lint:PROVEN,l1a_clk2ff_bmc:FAIL` | SEQ_NEQ | counterexample | - | - | 缺失 | - |
| r2/V23 | 2 | `gold` | `control_data_decouple` | `l0_lint:PROVEN,l1a_clk2ff_bmc:BOUNDED_PASS,l1b_sby_prove_abc_pdr:PROVEN` | - | PROVEN(DUP_PPA_RETRY)/0.8454 | 2 | 6446/1540 | 11.05 |  |
| r2/V23 | 2 | `gold` | `control_data_decouple` | `l0_lint:PROVEN,l1a_clk2ff_bmc:BOUNDED_PASS,l1b_sby_prove_abc_pdr:PROVEN` | - | PROVEN(BEST)/0.7949 | 3 | 8809/2138 | 15.13 |  |
| r2/V23 | 3 | `r2_59e1baf2` | `state_reg_pruning` | `l0_lint:PROVEN,l1a_clk2ff_bmc:BOUNDED_PASS,l1b_sby_prove_abc_pdr:PROVEN` | - | PROVEN(DUP_PPA_RETRY)/0.8454 | 1 | 11085/2787 | 19.41 |  |
| r2/V23 | 3 | `-` | `counterexample` | `l0_lint:PROVEN,l1a_clk2ff_bmc:BOUNDED_PASS,l1b_sby_prove_abc_pdr:FAIL` | SEQ_NEQ | counterexample | - | - | 缺失 | - |
| r2/V23 | 3 | `-` | `counterexample` | `l0_lint:PROVEN,l1a_clk2ff_bmc:BOUNDED_PASS,l1b_sby_prove_abc_pdr:FAIL` | SEQ_NEQ | counterexample | - | - | 缺失 | - |
| r2/V23 | 3 | `r2_59e1baf2` | `state_reg_pruning` | `l0_lint:PROVEN,l1a_clk2ff_bmc:BOUNDED_PASS,l1b_sby_prove_abc_pdr:FAIL` | - | FAIL(SEQ_NEQ)/缺失 | 3 | 15542/3943 | 25.78 |  |
| r2/V23 | 4 | `gold` | `local_sharing` | `-` | - | PARSE_ERROR/缺失 | 1 | 16196/3981 | 26.43 | patience_exhausted(no_improve_streak=2) |
| r2/V23P | 1 | `gold` | `resource_sharing_cse` | `l0_lint:PROVEN,l1a_clk2ff_bmc:BOUNDED_PASS,l1b_sby_prove_abc_pdr:PROVEN` | - | PROVEN(BEST)/0.7940 | 1 | 2132/645 | 5.37 |  |
| r2/V23P | 2 | `gold` | `control_data_decouple` | `l0_lint:PROVEN,l1a_clk2ff_bmc:BOUNDED_PASS,l1b_sby_prove_abc_pdr:PROVEN` | - | PROVEN(DUP_PPA_RETRY)/0.8000 | 1 | 4331/1349 | 9.83 |  |
| r2/V23P | 2 | `gold` | `control_data_decouple` | `l0_lint:PROVEN,l1a_clk2ff_bmc:BOUNDED_PASS,l1b_sby_prove_abc_pdr:PROVEN` | - | PROVEN(POOL)/0.7949 | 2 | 6692/1903 | 13.67 |  |
| r2/V23P | 3 | `r1_87b7eb65` | `pareto_repair_delay` | `l0_lint:PROVEN,l1a_clk2ff_bmc:BOUNDED_PASS,l1b_sby_prove_abc_pdr:PROVEN` | - | PROVEN(POOL)/0.8091 | 1 | 9091/2782 | 18.52 |  |
| r2/V23P | 4 | `r2_adacdca1` | `state_reg_pruning` | `l0_lint:PROVEN,l1a_clk2ff_bmc:BOUNDED_PASS,l1b_sby_prove_abc_pdr:PROVEN` | - | PROVEN(POOL)/0.8454 | 1 | 11408/3419 | 22.79 | patience_exhausted(no_improve_streak=2) |

### `case6`

| 重复/版本 | 最终 J | `ΔArea%` | `ΔDelay%` | Gold | 终审尝试/否决 | Token (入/出) | 秒 | 终止原因 |
| :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| r1/V23 | 0.79503 | -1.14% | +0.25% | False | 1/0 | 15940/6209 | 56.90 | `max_rounds_reached(5/5)` |
| r1/V23P | 0.79965 | +7.06% | -11.89% | False | 1/0 | 20097/5092 | 61.75 | `patience_exhausted(no_improve_streak=2)` |
| r2/V23 | 0.78306 | -0.62% | -4.61% | False | 1/0 | 15224/5918 | 42.46 | `patience_exhausted(no_improve_streak=2)` |
| r2/V23P | 0.78178 | -2.18% | -2.44% | False | 1/0 | 21975/9658 | 63.44 | `max_rounds_reached(5/5)` |

| 重复/版本 | 轮 | 父本 | 策略 | 检查 | 失败类 | 决策/J | 本轮调用 | 累计Token(in/out) | 秒 | 停止 |
| :---: | :---: | :--- | :--- | :--- | :--- | :--- | :---: | :---: | :---: | :--- |
| r1/V23 | 1 | `gold` | `state_reg_pruning` | `l0_lint:PROVEN,l1_seq_4state_bmc:BOUNDED_PASS,l2_sim:SIM_PASS` | - | BOUNDED_PASS(POOL)/0.8175 | 1 | 2076/675 | 8.75 |  |
| r1/V23 | 2 | `gold` | `mux_tree_restructure` | `l0_lint:PROVEN,l1_seq_4state_bmc:BOUNDED_PASS,l2_sim:SIM_PASS` | - | BOUNDED_PASS(BEST_T2)/0.7950 | 1 | 4223/1494 | 15.59 |  |
| r1/V23 | 3 | `-` | `counterexample` | `l0_lint:PROVEN,l1_seq_4state_bmc:FAIL` | X_STATE_MISMATCH | counterexample | - | - | 缺失 | - |
| r1/V23 | 3 | `-` | `counterexample` | `l0_lint:PROVEN,l1_seq_4state_bmc:FAIL` | X_STATE_MISMATCH | counterexample | - | - | 缺失 | - |
| r1/V23 | 3 | `gold` | `control_data_decouple` | `l0_lint:PROVEN,l1_seq_4state_bmc:BOUNDED_PASS,l2_sim:SIM_PASS` | - | BOUNDED_PASS(POOL)/0.8411 | 3 | 10841/4283 | 32.91 |  |
| r1/V23 | 4 | `-` | `counterexample` | `l0_lint:PROVEN,l1_seq_4state_bmc:BOUNDED_PASS,l2_sim:FAIL` | SEQ_NEQ | counterexample | - | - | 缺失 | - |
| r1/V23 | 4 | `-` | `counterexample` | `l0_lint:PROVEN,l1_seq_4state_bmc:BOUNDED_PASS,l2_sim:FAIL` | SEQ_NEQ | counterexample | - | - | 缺失 | - |
| r1/V23 | 4 | `gold` | `fsm_encoding_opt` | `l0_lint:PROVEN,l1_seq_4state_bmc:BOUNDED_PASS,l2_sim:FAIL` | - | FAIL(SEQ_NEQ)/缺失 | 2 | 15362/6099 | 43.85 |  |
| r1/V23 | 5 | `gold` | `local_sharing` | `-` | - | PARSE_ERROR/缺失 | 1 | 15940/6209 | 44.74 | max_rounds_reached(5/5) |
| r1/V23P | 1 | `-` | `counterexample` | `l0_lint:PROVEN,l1_seq_4state_bmc:BOUNDED_PASS,l2_sim:SIM_PASS,sync_reset_xz_guard:FAIL` | X_STATE_MISMATCH | counterexample | - | - | 缺失 | - |
| r1/V23P | 1 | `gold` | `state_reg_pruning` | `l0_lint:PROVEN,l1_seq_4state_bmc:BOUNDED_PASS,l2_sim:SIM_PASS,sync_reset_xz_guard:SIM_PASS` | - | BOUNDED_PASS(POOL)/0.8873 | 2 | 4192/937 | 13.45 |  |
| r1/V23P | 2 | `-` | `counterexample` | `l0_lint:PROVEN,l1_seq_4state_bmc:BOUNDED_PASS,l2_sim:SIM_PASS,sync_reset_xz_guard:FAIL` | X_STATE_MISMATCH | counterexample | - | - | 缺失 | - |
| r1/V23P | 2 | `gold` | `mux_tree_restructure` | `l0_lint:PROVEN,l1_seq_4state_bmc:BOUNDED_PASS,l2_sim:SIM_PASS,sync_reset_xz_guard:SIM_PASS` | - | BOUNDED_PASS(BEST_T2)/0.7996 | 2 | 8567/1765 | 24.89 |  |
| r1/V23P | 3 | `-` | `counterexample` | `l0_lint:PROVEN,l1_seq_4state_bmc:FAIL` | X_STATE_MISMATCH | counterexample | - | - | 缺失 | - |
| r1/V23P | 3 | `-` | `counterexample` | `l0_lint:PROVEN,l1_seq_4state_bmc:FAIL` | X_STATE_MISMATCH | counterexample | - | - | 缺失 | - |
| r1/V23P | 3 | `gold` | `control_data_decouple` | `l0_lint:PROVEN,l1_seq_4state_bmc:FAIL` | - | FAIL(X_STATE_MISMATCH)/缺失 | 2 | 13230/3494 | 34.04 |  |
| r1/V23P | 4 | `-` | `counterexample` | `l0_lint:PROVEN,l1_seq_4state_bmc:FAIL` | X_STATE_MISMATCH | counterexample | - | - | 缺失 | - |
| r1/V23P | 4 | `-` | `counterexample` | `l0_lint:PROVEN,l1_seq_4state_bmc:BOUNDED_PASS,l2_sim:SIM_PASS,sync_reset_xz_guard:FAIL` | X_STATE_MISMATCH | counterexample | - | - | 缺失 | - |
| r1/V23P | 4 | `gold` | `fsm_encoding_opt` | `l0_lint:PROVEN,l1_seq_4state_bmc:BOUNDED_PASS,l2_sim:SIM_PASS,sync_reset_xz_guard:SIM_PASS` | - | BOUNDED_PASS(POOL)/0.8502 | 3 | 20097/5092 | 49.80 | patience_exhausted(no_improve_streak=2) |
| r2/V23 | 1 | `gold` | `state_reg_pruning` | `l0_lint:PROVEN,l1_seq_4state_bmc:BOUNDED_PASS,l2_sim:SIM_PASS` | - | BOUNDED_PASS(BEST_T2)/0.7831 | 1 | 2076/703 | 8.31 |  |
| r2/V23 | 2 | `-` | `counterexample` | `l0_lint:PROVEN,l1_seq_4state_bmc:FAIL` | X_STATE_MISMATCH | counterexample | - | - | 缺失 | - |
| r2/V23 | 2 | `-` | `counterexample` | `l0_lint:PROVEN,l1_seq_4state_bmc:FAIL` | X_STATE_MISMATCH | counterexample | - | - | 缺失 | - |
| r2/V23 | 2 | `gold` | `mux_tree_restructure` | `l0_lint:PROVEN,l1_seq_4state_bmc:FAIL` | - | PATCH_TRUNCATED/缺失 | 3 | 8871/4053 | 19.44 |  |
| r2/V23 | 3 | `-` | `counterexample` | `l0_lint:PROVEN,l1_seq_4state_bmc:FAIL` | X_STATE_MISMATCH | counterexample | - | - | 缺失 | - |
| r2/V23 | 3 | `-` | `counterexample` | `l0_lint:PROVEN,l1_seq_4state_bmc:FAIL` | X_STATE_MISMATCH | counterexample | - | - | 缺失 | - |
| r2/V23 | 3 | `-` | `counterexample` | `l0_lint:PROVEN,l1_seq_4state_bmc:FAIL` | X_STATE_MISMATCH | counterexample | - | - | 缺失 | - |
| r2/V23 | 3 | `r1_19343249` | `fsm_encoding_opt` | `l0_lint:PROVEN,l1_seq_4state_bmc:FAIL` | - | FAIL(X_STATE_MISMATCH)/缺失 | 3 | 15224/5918 | 30.51 | patience_exhausted(no_improve_streak=2) |
| r2/V23P | 1 | `-` | `counterexample` | `l0_lint:PROVEN,l1_seq_4state_bmc:BOUNDED_PASS,l2_sim:FAIL` | SEQ_NEQ | counterexample | - | - | 缺失 | - |
| r2/V23P | 1 | `-` | `counterexample` | `l0_lint:PROVEN,l1_seq_4state_bmc:BOUNDED_PASS,l2_sim:FAIL` | SEQ_NEQ | counterexample | - | - | 缺失 | - |
| r2/V23P | 1 | `gold` | `state_reg_pruning` | `l0_lint:PROVEN,l1_seq_4state_bmc:BOUNDED_PASS,l2_sim:FAIL` | - | FAIL(SEQ_NEQ)/缺失 | 2 | 4231/1450 | 12.87 |  |
| r2/V23P | 2 | `-` | `counterexample` | `l0_lint:PROVEN,l1_seq_4state_bmc:FAIL` | X_STATE_MISMATCH | counterexample | - | - | 缺失 | - |
| r2/V23P | 2 | `gold` | `mux_tree_restructure` | `l0_lint:PROVEN,l1_seq_4state_bmc:FAIL` | - | PATCH_TRUNCATED/缺失 | 2 | 8446/4254 | 21.51 |  |
| r2/V23P | 3 | `gold` | `fsm_encoding_opt` | `l0_lint:PROVEN,l1_seq_4state_bmc:BOUNDED_PASS,l2_sim:SIM_PASS,sync_reset_xz_guard:SIM_PASS` | - | BOUNDED_PASS(BEST_T2)/0.7818 | 1 | 10584/4992 | 29.11 |  |
| r2/V23P | 4 | `-` | `counterexample` | `l0_lint:PROVEN,l1_seq_4state_bmc:FAIL` | X_STATE_MISMATCH | counterexample | - | - | 缺失 | - |
| r2/V23P | 4 | `r3_83b90b2b` | `carry_chain_prefix_tree` | `l0_lint:PROVEN,l1_seq_4state_bmc:FAIL` | - | PATCH_TRUNCATED/缺失 | 2 | 15317/8114 | 38.63 |  |
| r2/V23P | 5 | `-` | `counterexample` | `l0_lint:PROVEN,l1_seq_4state_bmc:FAIL` | X_STATE_MISMATCH | counterexample | - | - | 缺失 | - |
| r2/V23P | 5 | `-` | `counterexample` | `l0_lint:PROVEN,l1_seq_4state_bmc:FAIL` | X_STATE_MISMATCH | counterexample | - | - | 缺失 | - |
| r2/V23P | 5 | `-` | `counterexample` | `l0_lint:PROVEN,l1_seq_4state_bmc:FAIL` | X_STATE_MISMATCH | counterexample | - | - | 缺失 | - |
| r2/V23P | 5 | `r3_83b90b2b` | `cond_arith_refactor` | `l0_lint:PROVEN,l1_seq_4state_bmc:FAIL` | - | FAIL(X_STATE_MISMATCH)/缺失 | 3 | 21975/9658 | 49.15 | max_rounds_reached(5/5) |

### `opcode_mac`

| 重复/版本 | 最终 J | `ΔArea%` | `ΔDelay%` | Gold | 终审尝试/否决 | Token (入/出) | 秒 | 终止原因 |
| :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| r1/V23 | 0.78952 | -22.35% | +33.77% | False | 1/0 | 30545/14867 | 49.58 | `patience_exhausted(no_improve_streak=3)` |
| r1/V23P | 0.76473 | -18.37% | +18.87% | False | 1/0 | 46499/15169 | 61.49 | `max_rounds_reached(6/6)` |

| 重复/版本 | 轮 | 父本 | 策略 | 检查 | 失败类 | 决策/J | 本轮调用 | 累计Token(in/out) | 秒 | 停止 |
| :---: | :---: | :--- | :--- | :--- | :--- | :--- | :---: | :---: | :---: | :--- |
| r1/V23 | 1 | `-` | `counterexample` | `l0_lint:PROVEN,l1a_clk2ff_bmc:FAIL` | SEQ_NEQ | counterexample | - | - | 缺失 | - |
| r1/V23 | 1 | `gold` | `state_reg_pruning` | `l0_lint:PROVEN,l1a_clk2ff_bmc:BOUNDED_PASS,l1b_sby_prove_abc_pdr:PROVEN` | - | PROVEN(BEST)/0.7895 | 2 | 8636/2816 | 12.87 |  |
| r1/V23 | 2 | `gold` | `mux_tree_restructure` | `l0_lint:PROVEN,l1a_clk2ff_bmc:BOUNDED_PASS,l1b_sby_prove_abc_pdr:PROVEN` | - | PROVEN(POOL)/0.7945 | 1 | 12281/5001 | 21.34 |  |
| r1/V23 | 3 | `-` | `counterexample` | `l0_lint:PROVEN,l1a_clk2ff_bmc:FAIL` | SEQ_NEQ | counterexample | - | - | 缺失 | - |
| r1/V23 | 3 | `-` | `counterexample` | `l0_lint:PROVEN,l1a_clk2ff_bmc:FAIL` | SEQ_NEQ | counterexample | - | - | 缺失 | - |
| r1/V23 | 3 | `-` | `counterexample` | `l0_lint:PROVEN,l1a_clk2ff_bmc:FAIL` | SEQ_NEQ | counterexample | - | - | 缺失 | - |
| r1/V23 | 3 | `gold` | `carry_chain_prefix_tree` | `l0_lint:PROVEN,l1a_clk2ff_bmc:FAIL` | - | FAIL(SEQ_NEQ)/缺失 | 3 | 28550/9507 | 36.19 |  |
| r1/V23 | 4 | `gold` | `local_sharing` | `-` | - | PARSE_ERROR/缺失 | 1 | 30545/14867 | 46.84 | patience_exhausted(no_improve_streak=3) |
| r1/V23P | 1 | `gold` | `state_reg_pruning` | `l0_lint:PROVEN,l1a_clk2ff_bmc:BOUNDED_PASS,l1b_sby_prove_abc_pdr:PROVEN` | - | PROVEN(BEST)/0.7912 | 1 | 3580/2034 | 8.89 |  |
| r1/V23P | 2 | `-` | `counterexample` | `l0_lint:PROVEN,l1a_clk2ff_bmc:BOUNDED_PASS,l1b_sby_prove_abc_pdr:FAIL` | SEQ_NEQ | counterexample | - | - | 缺失 | - |
| r1/V23P | 2 | `gold` | `mux_tree_restructure` | `l0_lint:PROVEN,l1a_clk2ff_bmc:BOUNDED_PASS,l1b_sby_prove_abc_pdr:PROVEN` | - | PROVEN(POOL)/0.8031 | 2 | 12279/3984 | 19.37 |  |
| r1/V23P | 3 | `r1_78eb6f84` | `pareto_repair_delay` | `l0_lint:PROVEN,l1a_clk2ff_bmc:BOUNDED_PASS,l1b_sby_prove_abc_pdr:PROVEN` | - | PROVEN(BEST)/0.7647 | 1 | 16163/5204 | 26.57 |  |
| r1/V23P | 4 | `-` | `counterexample` | `l0_lint:PROVEN,l1a_clk2ff_bmc:FAIL` | SEQ_NEQ | counterexample | - | - | 缺失 | - |
| r1/V23P | 4 | `-` | `counterexample` | `l0_lint:PROVEN,l1a_clk2ff_bmc:FAIL` | SEQ_NEQ | counterexample | - | - | 缺失 | - |
| r1/V23P | 4 | `-` | `counterexample` | `l0_lint:PROVEN,l1a_clk2ff_bmc:FAIL` | SEQ_NEQ | counterexample | - | - | 缺失 | - |
| r1/V23P | 4 | `r3_cbea53ee` | `carry_chain_prefix_tree` | `l0_lint:PROVEN,l1a_clk2ff_bmc:FAIL` | - | FAIL(SEQ_NEQ)/缺失 | 3 | 31114/8395 | 38.77 |  |
| r1/V23P | 5 | `gold` | `local_sharing` | `-` | - | PARSE_ERROR/缺失 | 1 | 33108/8927 | 40.15 |  |
| r1/V23P | 6 | `-` | `counterexample` | `l0_lint:PROVEN,l1a_clk2ff_bmc:FAIL` | SEQ_NEQ | counterexample | - | - | 缺失 | - |
| r1/V23P | 6 | `gold` | `carry_select_precompute` | `l0_lint:PROVEN,l1a_clk2ff_bmc:BOUNDED_PASS,l1b_sby_prove_abc_pdr:PROVEN` | - | PROVEN(POOL)/0.7824 | 3 | 46499/15169 | 58.94 | max_rounds_reached(6/6) |

### `protocol_arbiter`

| 重复/版本 | 最终 J | `ΔArea%` | `ΔDelay%` | Gold | 终审尝试/否决 | Token (入/出) | 秒 | 终止原因 |
| :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| r1/V23 | 0.75554 | -11.75% | +4.76% | False | 1/0 | 57893/17524 | 115.21 | `max_rounds_reached(6/6)` |
| r1/V23P | 0.80000 | +0.00% | +0.00% | True | 0/0 | 53149/13285 | 54.06 | `patience_exhausted(no_improve_streak=3)` |

| 重复/版本 | 轮 | 父本 | 策略 | 检查 | 失败类 | 决策/J | 本轮调用 | 累计Token(in/out) | 秒 | 停止 |
| :---: | :---: | :--- | :--- | :--- | :--- | :--- | :---: | :---: | :---: | :--- |
| r1/V23 | 1 | `gold` | `cmp_sub_fusion` | `l0_lint:PROVEN,l1_seq_4state_bmc:BOUNDED_PASS,l2_sim:SIM_PASS` | - | BOUNDED_PASS(POOL)/0.9022 | 1 | 4346/2638 | 16.96 |  |
| r1/V23 | 2 | `-` | `counterexample` | `l0_lint:PROVEN,l1_seq_4state_bmc:FAIL` | X_STATE_MISMATCH | counterexample | - | - | 缺失 | - |
| r1/V23 | 2 | `gold` | `cond_arith_refactor` | `l0_lint:PROVEN,l1_seq_4state_bmc:BOUNDED_PASS,l2_sim:SIM_PASS` | - | BOUNDED_PASS(POOL)/0.9174 | 2 | 15106/5592 | 34.62 |  |
| r1/V23 | 3 | `-` | `counterexample` | `l0_lint:PROVEN,l1_seq_4state_bmc:FAIL` | X_STATE_MISMATCH | counterexample | - | - | 缺失 | - |
| r1/V23 | 3 | `-` | `counterexample` | `l0_lint:PROVEN,l1_seq_4state_bmc:FAIL` | X_STATE_MISMATCH | counterexample | - | - | 缺失 | - |
| r1/V23 | 3 | `-` | `counterexample` | `l0_lint:PROVEN,l1_seq_4state_bmc:FAIL` | X_STATE_MISMATCH | counterexample | - | - | 缺失 | - |
| r1/V23 | 3 | `gold` | `resource_sharing_cse` | `l0_lint:PROVEN,l1_seq_4state_bmc:FAIL` | - | FAIL(X_STATE_MISMATCH)/缺失 | 3 | 32248/9063 | 47.60 |  |
| r1/V23 | 4 | `gold` | `mux_tree_restructure` | `l0_lint:PROVEN,l1_seq_4state_bmc:BOUNDED_PASS,l2_sim:SIM_PASS` | - | BOUNDED_PASS(BEST_T2)/0.7555 | 1 | 36782/11903 | 62.49 |  |
| r1/V23 | 5 | `r4_ba654efb` | `state_reg_pruning` | `l0_lint:PROVEN,l1_seq_4state_bmc:BOUNDED_PASS,l2_sim:SIM_PASS` | - | BOUNDED_PASS(POOL)/0.7746 | 1 | 41402/14289 | 76.57 |  |
| r1/V23 | 6 | `-` | `counterexample` | `l0_lint:PROVEN,l1_seq_4state_bmc:FAIL` | X_STATE_MISMATCH | counterexample | - | - | 缺失 | - |
| r1/V23 | 6 | `-` | `counterexample` | `l0_lint:PROVEN,l1_seq_4state_bmc:FAIL` | X_STATE_MISMATCH | counterexample | - | - | 缺失 | - |
| r1/V23 | 6 | `-` | `counterexample` | `l0_lint:PROVEN,l1_seq_4state_bmc:FAIL` | X_STATE_MISMATCH | counterexample | - | - | 缺失 | - |
| r1/V23 | 6 | `gold` | `safe_equiv_cleanup` | `l0_lint:PROVEN,l1_seq_4state_bmc:FAIL` | - | FAIL(X_STATE_MISMATCH)/缺失 | 3 | 57893/17524 | 88.22 | max_rounds_reached(6/6) |
| r1/V23P | 1 | `-` | `counterexample` | `l0_lint:PROVEN,l1_seq_4state_bmc:FAIL` | X_STATE_MISMATCH | counterexample | - | - | 缺失 | - |
| r1/V23P | 1 | `-` | `counterexample` | `l0_lint:PROVEN,l1_seq_4state_bmc:FAIL` | X_STATE_MISMATCH | counterexample | - | - | 缺失 | - |
| r1/V23P | 1 | `-` | `counterexample` | `l0_lint:PROVEN,l1_seq_4state_bmc:FAIL` | X_STATE_MISMATCH | counterexample | - | - | 缺失 | - |
| r1/V23P | 1 | `gold` | `resource_sharing_cse` | `l0_lint:PROVEN,l1_seq_4state_bmc:FAIL` | - | FAIL(X_STATE_MISMATCH)/缺失 | 3 | 16732/3282 | 13.96 |  |
| r1/V23P | 2 | `gold` | `mux_tree_restructure` | `l0_lint:PROVEN,l1_seq_4state_bmc:BOUNDED_PASS,l2_sim:SIM_PASS` | - | BOUNDED_PASS(POOL)/0.9547 | 2 | 25635/6922 | 32.01 |  |
| r1/V23P | 3 | `-` | `counterexample` | `l0_lint:PROVEN,l1_seq_4state_bmc:FAIL` | X_STATE_MISMATCH | counterexample | - | - | 缺失 | - |
| r1/V23P | 3 | `-` | `counterexample` | `l0_lint:PROVEN,l1_seq_4state_bmc:FAIL` | X_STATE_MISMATCH | counterexample | - | - | 缺失 | - |
| r1/V23P | 3 | `-` | `counterexample` | `l0_lint:PROVEN,l1_seq_4state_bmc:FAIL` | X_STATE_MISMATCH | counterexample | - | - | 缺失 | - |
| r1/V23P | 3 | `r2_88e8ceae` | `cond_arith_refactor` | `l0_lint:PROVEN,l1_seq_4state_bmc:FAIL` | - | FAIL(X_STATE_MISMATCH)/缺失 | 3 | 42664/9982 | 44.19 |  |
| r1/V23P | 4 | `-` | `counterexample` | `l0_lint:PROVEN,l1_seq_4state_bmc:FAIL` | X_STATE_MISMATCH | counterexample | - | - | 缺失 | - |
| r1/V23P | 4 | `-` | `counterexample` | `l0_lint:PROVEN,l1_seq_4state_bmc:FAIL` | X_STATE_MISMATCH | counterexample | - | - | 缺失 | - |
| r1/V23P | 4 | `gold` | `safe_equiv_cleanup` | `l0_lint:PROVEN,l1_seq_4state_bmc:FAIL` | - | FAIL(X_STATE_MISMATCH)/缺失 | 2 | 53149/13285 | 54.06 | patience_exhausted(no_improve_streak=3) |

## 6. 残缺/中断配对

无残缺配对。

## 7. 全部任务逐题审计明细

| 任务 | 重算 J | 归档差 | `ΔArea%` | `ΔDelay%` | 轮数 | Token(入/出) | 秒 | 终审尝试/否决 | Gold/原因 | 终止原因 | 失败类 | RTL SHA256 |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- | :--- | :--- | :--- |
| `hidden_sim/sim_h1/r1/V23` | 0.71816 | 0.000000 | -13.84% | -4.21% | 3 | 13428/4002 | 45.58 | 1/0 | False/- | `patience_exhausted(no_improve_streak=2)` | SEQ_NEQ:3 | `972b84550cdbb9ee` |
| `hidden_sim/sim_h1/r1/V23P` | 0.74637 | 0.000002 | -11.28% | +0.92% | 5 | 25842/7838 | 59.27 | 1/0 | False/- | `max_rounds_reached(5/5)` | SEQ_NEQ:7 | `fa57dc59a17bd869` |
| `hidden_sim/sim_h1/r2/V23` | 0.74637 | 0.000002 | -11.28% | +0.92% | 4 | 22975/6843 | 50.53 | 1/0 | False/- | `patience_exhausted(no_improve_streak=2)` | SEQ_NEQ:6 | `fa57dc59a17bd869` |
| `hidden_sim/sim_h1/r2/V23P` | 0.74637 | 0.000002 | -11.28% | +0.92% | 4 | 23534/6199 | 52.71 | 1/0 | False/- | `patience_exhausted(no_improve_streak=2)` | SEQ_NEQ:5 | `fa57dc59a17bd869` |
| `hidden_sim/sim_h2/r1/V23` | 0.77681 | 0.000004 | +0.22% | -8.10% | 4 | 14273/5506 | 28.43 | 1/0 | False/- | `patience_exhausted(no_improve_streak=2)` | SEQ_NEQ:1 | `6ab0126207ab3c78` |
| `hidden_sim/sim_h2/r1/V23P` | 0.77681 | 0.000004 | +0.22% | -8.10% | 4 | 10988/5210 | 25.54 | 1/0 | False/- | `patience_exhausted(no_improve_streak=2)` | - | `7e3fc656f2df38f3` |
| `hidden_sim/sim_h2/r2/V23` | 0.77681 | 0.000004 | +0.22% | -8.10% | 4 | 13867/6684 | 30.89 | 1/0 | False/- | `patience_exhausted(no_improve_streak=2)` | - | `fa9e78470eed5ca1` |
| `hidden_sim/sim_h2/r2/V23P` | 0.77681 | 0.000004 | +0.22% | -8.10% | 4 | 14099/6035 | 28.63 | 1/0 | False/- | `patience_exhausted(no_improve_streak=2)` | SEQ_NEQ:1 | `b4bc30ebd4a72f0e` |
| `hidden_sim/sim_h3/r1/V23` | 0.74028 | 0.000002 | -13.38% | +2.40% | 5 | 21202/9153 | 132.67 | 1/0 | False/- | `max_rounds_reached(5/5)` | PATCH_TRUNCATED:1,X_STATE_MISMATCH:2 | `6ca552bd1cf2aca9` |
| `hidden_sim/sim_h3/r1/V23P` | 0.80000 | 0.000000 | +0.00% | +0.00% | 3 | 12834/3423 | 53.84 | 0/0 | True/no_improvement | `patience_exhausted(no_improve_streak=2)` | X_STATE_MISMATCH:3 | `8d1ecebb625e778b` |
| `hidden_sim/sim_h3/r2/V23` | 0.80000 | 0.000000 | +0.00% | +0.00% | 4 | 14831/4178 | 75.36 | 0/0 | True/no_improvement | `patience_exhausted(no_improve_streak=3)` | X_STATE_MISMATCH:2 | `8d1ecebb625e778b` |
| `hidden_sim/sim_h3/r2/V23P` | 0.80000 | 0.000000 | +0.00% | +0.00% | 3 | 16009/5550 | 73.87 | 0/0 | True/no_improvement | `patience_exhausted(no_improve_streak=2)` | SEQ_NEQ:1,X_STATE_MISMATCH:3 | `8d1ecebb625e778b` |
| `hidden_sim/sim_h4/r1/V23` | 0.70966 | 0.000000 | -7.24% | -18.04% | 3 | 9510/3091 | 22.00 | 1/0 | False/- | `patience_exhausted(no_improve_streak=2)` | SEQ_NEQ:1 | `8038ae46cfd88f89` |
| `hidden_sim/sim_h4/r1/V23P` | 0.70966 | 0.000000 | -7.24% | -18.04% | 4 | 9521/3784 | 24.35 | 1/0 | False/- | `patience_exhausted(no_improve_streak=2)` | - | `3e110ad46852508c` |
| `hidden_sim/sim_h4/r2/V23` | 0.70966 | 0.000000 | -7.24% | -18.04% | 3 | 7037/2805 | 17.26 | 1/0 | False/- | `patience_exhausted(no_improve_streak=2)` | - | `8b707a8ffdf8774a` |
| `hidden_sim/sim_h4/r2/V23P` | 0.71068 | 0.000002 | -6.12% | -19.57% | 4 | 12142/4529 | 26.68 | 1/0 | False/- | `patience_exhausted(no_improve_streak=2)` | SEQ_NEQ:1 | `a18ad4a87e76d364` |
| `public/case1/r1/V23` | 0.77601 | 0.000001 | -5.81% | +1.69% | 3 | 10129/2905 | 19.75 | 1/0 | False/- | `patience_exhausted(no_improve_streak=2)` | - | `e19cd2ed5c0c6556` |
| `public/case1/r1/V23P` | 0.77817 | 0.000005 | -4.65% | +0.47% | 4 | 15722/4184 | 25.99 | 1/0 | False/- | `max_rounds_reached(4/4)` | COMB_NEQ:3 | `d3e7dde17b5eb374` |
| `public/case1/r2/V23` | 0.77817 | 0.000005 | -4.65% | +0.47% | 4 | 9252/3184 | 19.95 | 1/0 | False/- | `max_rounds_reached(4/4)` | - | `59cc7a15b0437b62` |
| `public/case1/r2/V23P` | 0.77817 | 0.000005 | -4.65% | +0.47% | 4 | 16196/6055 | 32.90 | 1/0 | False/- | `max_rounds_reached(4/4)` | COMB_NEQ:1 | `0e18b5c45031104c` |
| `public/case2/r1/V23` | 0.65833 | 0.000002 | -4.85% | -39.14% | 3 | 11654/4128 | 31.66 | 1/0 | False/- | `patience_exhausted(no_improve_streak=2)` | X_STATE_MISMATCH:2 | `b94f4ba4c5228851` |
| `public/case2/r1/V23P` | 0.62573 | 0.000004 | -9.47% | -42.31% | 4 | 11517/4949 | 34.37 | 1/0 | False/- | `max_rounds_reached(4/4)` | X_STATE_MISMATCH:1 | `0a22ab9458743599` |
| `public/case2/r2/V23` | 0.65185 | 0.000001 | -7.62% | -36.68% | 4 | 13961/5151 | 35.44 | 1/0 | False/- | `max_rounds_reached(4/4)` | X_STATE_MISMATCH:2 | `6cca2350de7cc7ef` |
| `public/case2/r2/V23P` | 0.68335 | 0.000000 | +9.93% | -55.43% | 4 | 21689/5621 | 35.71 | 1/0 | False/- | `max_rounds_reached(4/4)` | X_STATE_MISMATCH:7 | `c2ad23bb7265f281` |
| `public/case3/r1/V23` | 0.80000 | 0.000000 | +0.00% | +0.00% | 3 | 16213/3970 | 22.45 | 0/0 | True/no_improvement | `patience_exhausted(no_improve_streak=2)` | COMB_NEQ:6 | `ec8a083638dbd360` |
| `public/case3/r1/V23P` | 0.79010 | 0.000004 | -2.56% | +0.97% | 4 | 11021/3178 | 28.20 | 1/0 | False/- | `max_rounds_reached(4/4)` | COMB_NEQ:1 | `807847c882fbb675` |
| `public/case3/r2/V23` | 0.78092 | 0.000000 | -5.33% | +2.52% | 4 | 13247/3951 | 28.93 | 1/0 | False/- | `max_rounds_reached(4/4)` | COMB_NEQ:3,X_STATE_MISMATCH:1 | `9ddcd3079f3f524d` |
| `public/case3/r2/V23P` | 0.78660 | 0.000001 | +14.30% | -28.30% | 4 | 17858/5127 | 34.81 | 1/0 | False/- | `max_rounds_reached(4/4)` | COMB_NEQ:3,SYNTAX_ERROR:1 | `3e0ace3102c8da76` |
| `public/case4/r1/V23` | 0.69810 | 0.000000 | -17.94% | -4.06% | 3 | 3263/2343 | 34.81 | 1/0 | False/- | `polish_no_gain` | - | `6e945f9704a1326a` |
| `public/case4/r1/V23P` | 0.69810 | 0.000000 | -17.94% | -4.06% | 3 | 3314/1259 | 31.82 | 1/0 | False/- | `polish_no_gain` | - | `6e945f9704a1326a` |
| `public/case4/r2/V23` | 0.69810 | 0.000000 | -17.94% | -4.06% | 3 | 3263/3463 | 35.08 | 1/0 | False/- | `polish_no_gain` | - | `6e945f9704a1326a` |
| `public/case4/r2/V23P` | 0.69810 | 0.000000 | -17.94% | -4.06% | 3 | 3314/1978 | 32.42 | 1/0 | False/- | `polish_no_gain` | - | `6e945f9704a1326a` |
| `public/case5/r1/V23` | 0.77741 | 0.000003 | -5.86% | +2.23% | 4 | 11356/3517 | 27.74 | 1/0 | False/- | `patience_exhausted(no_improve_streak=2)` | - | `4d13b9fcb965ab90` |
| `public/case5/r1/V23P` | 0.77741 | 0.000003 | -5.86% | +2.23% | 4 | 11288/3434 | 24.17 | 1/0 | False/- | `patience_exhausted(no_improve_streak=2)` | - | `ceef72b08954b243` |
| `public/case5/r2/V23` | 0.79486 | 0.000004 | +2.16% | -5.31% | 4 | 16196/3981 | 29.30 | 1/0 | False/- | `patience_exhausted(no_improve_streak=2)` | PARSE_ERROR:1,SEQ_NEQ:3 | `b2e72620414fff7c` |
| `public/case5/r2/V23P` | 0.79399 | 0.000002 | -6.78% | +9.30% | 4 | 11408/3419 | 25.71 | 1/0 | False/- | `patience_exhausted(no_improve_streak=2)` | - | `ee9f65a877ea9068` |
| `public/case6/r1/V23` | 0.79503 | 0.000002 | -1.14% | +0.25% | 5 | 15940/6209 | 56.90 | 1/0 | False/- | `max_rounds_reached(5/5)` | PARSE_ERROR:1,SEQ_NEQ:2,X_STATE_MISMATCH:2 | `3c72da1e218c50c9` |
| `public/case6/r1/V23P` | 0.79965 | 0.000002 | +7.06% | -11.89% | 4 | 20097/5092 | 61.75 | 1/0 | False/- | `patience_exhausted(no_improve_streak=2)` | X_STATE_MISMATCH:6 | `9edcd4f2d74d68d7` |
| `public/case6/r2/V23` | 0.78306 | 0.000004 | -0.62% | -4.61% | 3 | 15224/5918 | 42.46 | 1/0 | False/- | `patience_exhausted(no_improve_streak=2)` | PATCH_TRUNCATED:1,X_STATE_MISMATCH:5 | `da7211d9c2fc271d` |
| `public/case6/r2/V23P` | 0.78178 | 0.000002 | -2.18% | -2.44% | 5 | 21975/9658 | 63.44 | 1/0 | False/- | `max_rounds_reached(5/5)` | PATCH_TRUNCATED:2,SEQ_NEQ:2,X_STATE_MISMATCH:5 | `1717ba8feaad4875` |
| `public/case7/r1/V23` | 0.63784 | 0.000001 | -17.84% | -24.32% | 5 | 5383/2788 | 38.41 | 1/0 | False/- | `polish_failed` | SEQ_NEQ:1 | `ae05e77e6f209542` |
| `public/case7/r1/V23P` | 0.63784 | 0.000001 | -17.84% | -24.32% | 5 | 5434/3277 | 42.48 | 1/0 | False/- | `polish_no_gain` | - | `ae05e77e6f209542` |
| `public/case7/r2/V23` | 0.63784 | 0.000001 | -17.84% | -24.32% | 5 | 5383/5676 | 43.81 | 1/0 | False/- | `polish_no_gain` | - | `ae05e77e6f209542` |
| `public/case7/r2/V23P` | 0.63784 | 0.000001 | -17.84% | -24.32% | 5 | 5434/2814 | 38.30 | 1/0 | False/- | `polish_no_gain` | - | `ae05e77e6f209542` |
| `public/case8/r1/V23` | 0.76374 | 0.000002 | +1.26% | -14.18% | 5 | 16797/9325 | 41.58 | 1/0 | False/- | `max_rounds_reached(5/5)` | - | `8037182a26862010` |
| `public/case8/r1/V23P` | 0.78225 | 0.000003 | -1.49% | -3.43% | 5 | 31302/13518 | 54.64 | 1/0 | False/- | `max_rounds_reached(5/5)` | PATCH_TRUNCATED:1,SEQ_NEQ:2,SYNTAX_ERROR:3 | `02597e1d4a7e4d74` |
| `public/case8/r2/V23` | 0.76301 | 0.000003 | -3.17% | -7.05% | 5 | 28647/13016 | 54.78 | 1/0 | False/- | `max_rounds_reached(5/5)` | PATCH_TRUNCATED:2,SEQ_NEQ:5 | `80cade6baf407638` |
| `public/case8/r2/V23P` | 0.76573 | 0.000000 | +0.84% | -12.82% | 5 | 18059/8357 | 38.05 | 1/0 | False/- | `max_rounds_reached(5/5)` | SYNTAX_ERROR:1 | `e16dc7d639936e90` |
| `blind/bypass_queue/r1/V23` | 0.75531 | 0.000000 | -8.31% | -1.05% | 6 | 48937/12387 | 67.06 | 1/0 | False/- | `max_rounds_reached(6/6)` | PARSE_ERROR:1,SEQ_NEQ:7,SYNTAX_ERROR:1 | `85e2637dc7c61688` |
| `blind/bypass_queue/r1/V23P` | 0.76426 | 0.000001 | -9.64% | +4.16% | 6 | 22282/9906 | 55.19 | 1/0 | False/- | `max_rounds_reached(6/6)` | - | `f5ce295401d7e979` |
| `blind/opcode_mac/r1/V23` | 0.78952 | 0.000000 | -22.35% | +33.77% | 4 | 30545/14867 | 49.58 | 1/0 | False/- | `patience_exhausted(no_improve_streak=3)` | PARSE_ERROR:1,SEQ_NEQ:4 | `8ef9bac448d6ace2` |
| `blind/opcode_mac/r1/V23P` | 0.76473 | 0.000001 | -18.37% | +18.87% | 6 | 46499/15169 | 61.49 | 1/0 | False/- | `max_rounds_reached(6/6)` | PARSE_ERROR:1,SEQ_NEQ:5 | `5a64c4467d29fe72` |
| `blind/pipeline_arithmetic/r1/V23` | 0.75868 | 0.000001 | +1.22% | -15.80% | 4 | 24418/10446 | 50.24 | 1/0 | False/- | `patience_exhausted(no_improve_streak=3)` | SEQ_NEQ:2 | `cee3c7a1a3c1f4d4` |
| `blind/pipeline_arithmetic/r1/V23P` | 0.75104 | 0.000004 | +1.41% | -18.67% | 6 | 34290/12098 | 56.03 | 1/0 | False/- | `max_rounds_reached(6/6)` | PARSE_ERROR:1,SEQ_NEQ:3 | `80308b84e9e263e1` |
| `blind/protocol_arbiter/r1/V23` | 0.75554 | 0.000001 | -11.75% | +4.76% | 6 | 57893/17524 | 115.21 | 1/0 | False/- | `max_rounds_reached(6/6)` | X_STATE_MISMATCH:7 | `9fc2cf9635c31e20` |
| `blind/protocol_arbiter/r1/V23P` | 0.80000 | 0.000000 | +0.00% | +0.00% | 4 | 53149/13285 | 54.06 | 0/0 | True/no_improvement | `patience_exhausted(no_improve_streak=3)` | X_STATE_MISMATCH:8 | `21ebab450a1e0a4d` |

## 8. 账本与费用核对

- 账本存在：`True` · 熔断：`False`（原因：无）
- 物理请求数：总计 `330`、已结算 `330`、待核 `0`
- 账本已结算：`¥4.778938`（微元 `4778938`）· 待核预留：`¥0.000000`（微元 `0`）
- 逐题 `summary.json` 估算合计：`¥4.778940` · 差额：`¥-0.000002`
- 总承诺费用：`¥4.778938` / 上限 `¥10.00`

## 9. 并发降级事件

- `212.922s`: `jobs 4 -> 3` (timeouts=2, task={'exp': 'A', 'suite': 'hidden_sim', 'case': 'sim_h1', 'repeat': 1, 'variant': 'V23P'})
