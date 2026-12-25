# RTL 优化 Agent v23p_step1_release（V23P vs V23）同批配对评测报告

- 运行目录：`/mnt/c/workspace/EDA/output/v23p_live_step1` · 模式：`live` · 初始并发：`jobs=4`（结束时 `active_jobs=3`，降并发事件：`1`）
- 固定配置：`deepseek-flash`、`reasoning_effort=none`、`INIT_BEAM_K=2`、`use_cache=False`、`DEEPSEEK_MAX_TOKENS=16384`、`VERILATOR_BIN=unset`
- 完成状态：`complete=True` · 任务行：`56/56` · 完整配对：`28/28` · 残缺配对：`0`
- 端到端墙钟时间：**`1007.19s`** · 离线门禁：`146`
- 账本费用：已结算 **`¥4.58624`** + 待核预留 `¥0.00000` = `¥4.58624` / 上限 `¥10.00`（`halted=False`）
- 原始证据：`manifest.json`、`results.json`、`calls.jsonl`、`pairs.csv`、逐题 `summary.json`/`report.md`/`optimized.v`

## 1. 快照完整性核查

- `V23` (`/mnt/c/workspace/EDA/output/v23_frozen_candidate`): OK (`legacy_src_digest=0ce7b0154b4f354a...`, 88 文件)
- `V23P` (`/mnt/c/workspace/EDA/output/v23p_frozen_step1_release`): OK (`legacy_src_digest=2f8db9b5e3ebbfdd...`, 90 文件)

## 2. 按套件汇总（V23P vs V23 同批配对）

### 公开 8 题 (`public`)

| 重复 | 版本 | 题数 | 优化率 | 均值 J | 中位 J | 最差 J | 面积均变% | 延时均变% | Token (入/出/总) | 累计秒 | 费用 (¥) | 补丁截断率 | 生成截断率 | 终审否决/回滚 |
| :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| 1 | V23 | 8 | 7/8 (87.5%) | 0.73473 | 0.76845 | 0.80000 | -7.40% | -9.41% | 85599/34311/119910 | 262.37 | 0.4457 | 1/8 (12.5%) | 0/26 (0.0%) | 0/0 |
| 1 | V23P | 8 | 7/8 (87.5%) | 0.74866 | 0.77618 | 0.80000 | -7.18% | -5.14% | 93787/34182/127969 | 320.25 | 0.4610 | 1/14 (7.1%) | 0/28 (0.0%) | 0/0 |
| 2 | V23 | 8 | 6/8 (75.0%) | 0.73460 | 0.76670 | 0.80000 | -7.88% | -8.66% | 99313/37291/136604 | 280.42 | 0.4970 | 1/15 (6.7%) | 0/25 (0.0%) | 0/0 |
| 2 | V23P | 8 | 5/8 (62.5%) | 0.76323 | 0.79602 | 0.80000 | -6.39% | -1.61% | 89574/34154/123728 | 286.03 | 0.4524 | 1/14 (7.1%) | 1/26 (3.8%) | 0/0 |
| 汇总 | V23 | 16 | 13/16 (81.2%) | 0.73467 | 0.76808 | 0.80000 | -7.64% | -9.04% | 184912/71602/256514 | 542.78 | 0.9426 | 2/23 (8.7%) | 0/51 (0.0%) | 0/0 |
| 汇总 | V23P | 16 | 12/16 (75.0%) | 0.75594 | 0.78166 | 0.80000 | -6.78% | -3.38% | 183361/68336/251697 | 606.29 | 0.9134 | 2/28 (7.1%) | 1/54 (1.9%) | 0/0 |

同批配对 `V23P − V23`（共 `16` 对）：均值 `+0.02127`、中位 `+0.00000`、最差 `+0.17427`、**胜/平/负 = `4/5/7`**。

### 自建模拟 4 题 (`hidden_sim`)

| 重复 | 版本 | 题数 | 优化率 | 均值 J | 中位 J | 最差 J | 面积均变% | 延时均变% | Token (入/出/总) | 累计秒 | 费用 (¥) | 补丁截断率 | 生成截断率 | 终审否决/回滚 |
| :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| 1 | V23 | 4 | 4/4 (100.0%) | 0.75021 | 0.75791 | 0.77681 | -6.96% | -5.00% | 74289/24020/98309 | 245.06 | 0.3407 | 0/11 (0.0%) | 0/17 (0.0%) | 0/0 |
| 1 | V23P | 4 | 3/4 (75.0%) | 0.75869 | 0.76159 | 0.80000 | -4.80% | -5.77% | 57221/21233/78454 | 211.50 | 0.2843 | 1/9 (11.1%) | 0/14 (0.0%) | 0/0 |
| 2 | V23 | 4 | 3/4 (75.0%) | 0.75403 | 0.75322 | 0.80000 | -7.74% | -2.43% | 68495/20642/89137 | 231.33 | 0.3021 | 0/9 (0.0%) | 0/17 (0.0%) | 0/0 |
| 2 | V23P | 4 | 4/4 (100.0%) | 0.75003 | 0.75585 | 0.77681 | -8.61% | -2.31% | 46676/16203/62879 | 236.34 | 0.2230 | 0/6 (0.0%) | 0/14 (0.0%) | 0/0 |
| 汇总 | V23 | 8 | 7/8 (87.5%) | 0.75212 | 0.75322 | 0.80000 | -7.35% | -3.71% | 142784/44662/187446 | 476.39 | 0.6429 | 0/20 (0.0%) | 0/34 (0.0%) | 0/0 |
| 汇总 | V23P | 8 | 7/8 (87.5%) | 0.75436 | 0.75585 | 0.80000 | -6.70% | -4.04% | 103897/37436/141333 | 447.83 | 0.5073 | 1/15 (6.7%) | 0/28 (0.0%) | 0/0 |

同批配对 `V23P − V23`（共 `8` 对）：均值 `+0.00224`、中位 `+0.00097`、最差 `+0.03056`、**胜/平/负 = `1/3/4`**。

### 自建盲测 4 题 (`blind`)

| 重复 | 版本 | 题数 | 优化率 | 均值 J | 中位 J | 最差 J | 面积均变% | 延时均变% | Token (入/出/总) | 累计秒 | 费用 (¥) | 补丁截断率 | 生成截断率 | 终审否决/回滚 |
| :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| 1 | V23 | 4 | 3/4 (75.0%) | 0.76114 | 0.76446 | 0.80000 | -9.72% | +3.26% | 158967/57212/216179 | 308.30 | 0.7756 | 0/14 (0.0%) | 0/22 (0.0%) | 0/0 |
| 1 | V23P | 4 | 3/4 (75.0%) | 0.75960 | 0.75713 | 0.80000 | -10.19% | +3.52% | 193034/52293/245327 | 361.75 | 0.8044 | 3/21 (14.3%) | 0/22 (0.0%) | 0/0 |
| 汇总 | V23 | 4 | 3/4 (75.0%) | 0.76114 | 0.76446 | 0.80000 | -9.72% | +3.26% | 158967/57212/216179 | 308.30 | 0.7756 | 0/14 (0.0%) | 0/22 (0.0%) | 0/0 |
| 汇总 | V23P | 4 | 3/4 (75.0%) | 0.75960 | 0.75713 | 0.80000 | -10.19% | +3.52% | 193034/52293/245327 | 361.75 | 0.8044 | 3/21 (14.3%) | 0/22 (0.0%) | 0/0 |

同批配对 `V23P − V23`（共 `4` 对）：均值 `-0.00154`、中位 `-0.00733`、最差 `+0.08434`、**胜/平/负 = `2/0/2`**。

## 3. 公开 8 题达标判定与历史 D 非同批参考

| 重复 | 版本 | 改善数 (目标 ≥7/8) | 均值 J (目标 ≤0.720) | Token (目标 ≤145,000) | 累计秒 | 达标? |
| :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| r1 | V23 | 7/8 (✓) | 0.73473 (✗) | 119910 (✓) | 262.37 | **否** |
| r1 | V23P | 7/8 (✓) | 0.74866 (✗) | 127969 (✓) | 320.25 | **否** |
| r2 | V23 | 6/8 (✗) | 0.73460 (✗) | 136604 (✓) | 280.42 | **否** |
| r2 | V23P | 5/8 (✗) | 0.76323 (✗) | 123728 (✓) | 286.03 | **否** |

### 历史 `output/v23_live_paired/` D 组（**非同批参考**）

> **说明**：以下 D 组数据取自历史归档 [output/v23_live_paired/](../output/v23_live_paired)，与本次 `V23P vs V23` 评测**非同批、非配对采样**，仅作趋势参考。

| 重复 | 版本 | 改善数 | 均值 J | 中位 J | 最差 J | 面积均变% | 延时均变% | Token (入/出/总) | 累计秒 |
| :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| r1 | D *(非同批)* | 7/8 | 0.73316 | 0.75972 | 0.80000 | -6.63% | -11.23% | 146080/53089/199169 | 350.77 |
| r2 | D *(非同批)* | 7/8 | 0.73459 | 0.77560 | 0.80000 | -7.80% | -8.81% | 158600/57346/215946 | 362.07 |

## 4. 新特性触发与拦截统计（全部任务 vs 重点 5 题）

| 范围 | 版本 | 任务数 | `pareto_repair` 触发次数 | `block_patch` 启用轮 / S/R输出 / 截断 / 失败 | `sync_reset_xz_guard` 事件 (PASS/FAIL/INC) | `bounded_4state_k10` 回退任务数 (ys文件数) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| 全部任务 | V23 | 28 | 5 | 21/0/0/1 | 0 | 5 (39) |
| 全部任务 | V23P | 28 | 8 | 20/20/1/4 | 98 (68/30/0) | 5 (39) |
| 重点 5 题 | V23 | 8 | 0 | 8/0/0/0 | 0 | 3 (23) |
| 重点 5 题 | V23P | 8 | 3 | 8/8/0/3 | 29 (23/6/0) | 3 (22) |

## 5. 重点 5 题（`case2` / `case5` / `case6` / `opcode_mac` / `protocol_arbiter`）逐轮追踪

### `case2`

| 重复/版本 | 最终 J | `ΔArea%` | `ΔDelay%` | Gold | 终审尝试/否决 | Token (入/出) | 秒 | 终止原因 |
| :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| r1/V23 | 0.62573 | -9.47% | -42.31% | False | 1/0 | 10899/4583 | 34.99 | `max_rounds_reached(4/4)` |
| r1/V23P | 0.80000 | +0.00% | +0.00% | True | 0/0 | 16551/4345 | 20.92 | `patience_exhausted(no_improve_streak=2)` |
| r2/V23 | 0.62573 | -9.47% | -42.31% | False | 1/0 | 14282/5574 | 36.32 | `max_rounds_reached(4/4)` |
| r2/V23P | 0.80000 | +0.00% | +0.00% | True | 0/0 | 19345/5383 | 23.82 | `patience_exhausted(no_improve_streak=2)` |

| 重复/版本 | 轮 | 父本 | 策略 | 检查 | 失败类 | 决策/J | 本轮调用 | 累计Token(in/out) | 秒 | 停止 |
| :---: | :---: | :--- | :--- | :--- | :--- | :--- | :---: | :---: | :---: | :--- |
| r1/V23 | 1 | `gold` | `control_data_decouple` | `l0_lint:PROVEN,l1_comb_4state:PROVEN,l2_sim:SIM_PASS` | - | PROVEN(BEST)/0.6954 | 1 | 2024/854 | 6.54 |  |
| r1/V23 | 2 | `-` | `counterexample` | `l0_lint:PROVEN,l1_comb_4state:FAIL` | X_STATE_MISMATCH | counterexample | - | - | 缺失 | - |
| r1/V23 | 2 | `gold` | `safe_equiv_cleanup` | `l0_lint:PROVEN,l1_comb_4state:PROVEN,l2_sim:SIM_PASS` | - | PROVEN(BEST)/0.6257 | 2 | 6208/1981 | 12.46 |  |
| r1/V23 | 3 | `r2_f20f4896` | `carry_chain_prefix_tree` | `l0_lint:PROVEN,l1_comb_4state:PROVEN,l2_sim:SIM_PASS` | - | PROVEN(POOL)/0.6530 | 1 | 8521/3152 | 18.04 |  |
| r1/V23 | 4 | `r2_f20f4896` | `carry_select_precompute` | `l0_lint:PROVEN,l1_comb_4state:PROVEN,l2_sim:SIM_PASS` | - | PROVEN(POOL)/0.6893 | 1 | 10899/4583 | 30.21 | max_rounds_reached(4/4) |
| r1/V23P | 1 | `-` | `counterexample` | `l0_lint:PROVEN,l1_comb_4state:FAIL` | X_STATE_MISMATCH | counterexample | - | - | 缺失 | - |
| r1/V23P | 1 | `-` | `counterexample` | `l0_lint:PROVEN,l1_comb_4state:PROVEN,l1_comb_xprop:FAIL` | X_STATE_MISMATCH | counterexample | - | - | 缺失 | - |
| r1/V23P | 1 | `-` | `counterexample` | `l0_lint:FAIL` | SYNTAX_ERROR | counterexample | - | - | 缺失 | - |
| r1/V23P | 1 | `gold` | `control_data_decouple` | `l0_lint:FAIL` | - | FAIL(SYNTAX_ERROR)/缺失 | 3 | 6169/1973 | 10.01 |  |
| r1/V23P | 2 | `-` | `counterexample` | `l0_lint:PROVEN,l1_comb_4state:FAIL` | X_STATE_MISMATCH | counterexample | - | - | 缺失 | - |
| r1/V23P | 2 | `-` | `counterexample` | `l0_lint:PROVEN,l1_comb_4state:FAIL` | X_STATE_MISMATCH | counterexample | - | - | 缺失 | - |
| r1/V23P | 2 | `gold` | `safe_equiv_cleanup` | `l0_lint:PROVEN,l1_comb_4state:FAIL` | - | FAIL(X_STATE_MISMATCH)/缺失 | 2 | 9862/2787 | 13.80 |  |
| r1/V23P | 3 | `-` | `counterexample` | `l0_lint:PROVEN,l1_comb_4state:FAIL` | X_STATE_MISMATCH | counterexample | - | - | 缺失 | - |
| r1/V23P | 3 | `-` | `counterexample` | `l0_lint:PROVEN,l1_comb_4state:PROVEN,l1_comb_xprop:FAIL` | X_STATE_MISMATCH | counterexample | - | - | 缺失 | - |
| r1/V23P | 3 | `-` | `counterexample` | `l0_lint:PROVEN,l1_comb_4state:PROVEN,l1_comb_xprop:FAIL` | X_STATE_MISMATCH | counterexample | - | - | 缺失 | - |
| r1/V23P | 3 | `gold` | `carry_select_precompute` | `l0_lint:PROVEN,l1_comb_4state:PROVEN,l1_comb_xprop:FAIL` | - | FAIL(X_STATE_MISMATCH)/缺失 | 3 | 16551/4345 | 20.92 | patience_exhausted(no_improve_streak=2) |
| r2/V23 | 1 | `gold` | `control_data_decouple` | `l0_lint:PROVEN,l1_comb_4state:PROVEN,l2_sim:SIM_PASS` | - | PROVEN(BEST)/0.7174 | 1 | 2024/1485 | 14.27 |  |
| r2/V23 | 2 | `-` | `counterexample` | `l0_lint:PROVEN,l1_comb_4state:FAIL` | X_STATE_MISMATCH | counterexample | - | - | 缺失 | - |
| r2/V23 | 2 | `gold` | `safe_equiv_cleanup` | `l0_lint:PROVEN,l1_comb_4state:PROVEN,l2_sim:SIM_PASS` | - | PROVEN(BEST)/0.6257 | 2 | 6242/2525 | 20.03 |  |
| r2/V23 | 3 | `-` | `counterexample` | `l0_lint:PROVEN,l1_comb_4state:FAIL` | X_STATE_MISMATCH | counterexample | - | - | 缺失 | - |
| r2/V23 | 3 | `-` | `counterexample` | `l0_lint:PROVEN,l1_comb_4state:FAIL` | X_STATE_MISMATCH | counterexample | - | - | 缺失 | - |
| r2/V23 | 3 | `r2_57d4c22a` | `carry_chain_prefix_tree` | `l0_lint:PROVEN,l1_comb_4state:FAIL` | - | FAIL(X_STATE_MISMATCH)/缺失 | 2 | 11370/4608 | 27.07 |  |
| r2/V23 | 4 | `r1_35e24199` | `resource_sharing_cse` | `l0_lint:PROVEN,l1_comb_4state:PROVEN,l2_sim:SIM_PASS` | - | PROVEN(POOL)/0.7818 | 1 | 14282/5574 | 31.52 | max_rounds_reached(4/4) |
| r2/V23P | 1 | `-` | `counterexample` | `l0_lint:PROVEN,l1_comb_4state:FAIL` | X_STATE_MISMATCH | counterexample | - | - | 缺失 | - |
| r2/V23P | 1 | `-` | `counterexample` | `l0_lint:PROVEN,l1_comb_4state:PROVEN,l1_comb_xprop:FAIL` | X_STATE_MISMATCH | counterexample | - | - | 缺失 | - |
| r2/V23P | 1 | `-` | `counterexample` | `l0_lint:PROVEN,l1_comb_4state:PROVEN,l1_comb_xprop:FAIL` | X_STATE_MISMATCH | counterexample | - | - | 缺失 | - |
| r2/V23P | 1 | `gold` | `control_data_decouple` | `l0_lint:PROVEN,l1_comb_4state:PROVEN,l1_comb_xprop:FAIL` | - | FAIL(X_STATE_MISMATCH)/缺失 | 3 | 5515/1265 | 8.70 |  |
| r2/V23P | 2 | `-` | `counterexample` | `l0_lint:PROVEN,l1_comb_4state:FAIL` | X_STATE_MISMATCH | counterexample | - | - | 缺失 | - |
| r2/V23P | 2 | `-` | `counterexample` | `l0_lint:PROVEN,l1_comb_4state:FAIL` | X_STATE_MISMATCH | counterexample | - | - | 缺失 | - |
| r2/V23P | 2 | `-` | `counterexample` | `l0_lint:PROVEN,l1_comb_4state:FAIL` | X_STATE_MISMATCH | counterexample | - | - | 缺失 | - |
| r2/V23P | 2 | `gold` | `safe_equiv_cleanup` | `l0_lint:PROVEN,l1_comb_4state:FAIL` | - | FAIL(X_STATE_MISMATCH)/缺失 | 3 | 12212/3405 | 16.62 |  |
| r2/V23P | 3 | `-` | `counterexample` | `l0_lint:PROVEN,l1_comb_4state:FAIL` | X_STATE_MISMATCH | counterexample | - | - | 缺失 | - |
| r2/V23P | 3 | `-` | `counterexample` | `l0_lint:FAIL` | SYNTAX_ERROR | counterexample | - | - | 缺失 | - |
| r2/V23P | 3 | `-` | `counterexample` | `l0_lint:PROVEN,l1_comb_4state:PROVEN,l1_comb_xprop:FAIL` | X_STATE_MISMATCH | counterexample | - | - | 缺失 | - |
| r2/V23P | 3 | `gold` | `carry_select_precompute` | `l0_lint:PROVEN,l1_comb_4state:PROVEN,l1_comb_xprop:FAIL` | - | FAIL(X_STATE_MISMATCH)/缺失 | 3 | 19345/5383 | 23.82 | patience_exhausted(no_improve_streak=2) |

### `case5`

| 重复/版本 | 最终 J | `ΔArea%` | `ΔDelay%` | Gold | 终审尝试/否决 | Token (入/出) | 秒 | 终止原因 |
| :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| r1/V23 | 0.79399 | -6.78% | +9.30% | False | 1/0 | 11281/3534 | 29.58 | `patience_exhausted(no_improve_streak=2)` |
| r1/V23P | 0.78516 | -0.31% | -4.43% | False | 1/0 | 11437/3638 | 28.48 | `patience_exhausted(no_improve_streak=2)` |
| r2/V23 | 0.77741 | -5.86% | +2.23% | False | 1/0 | 11555/3498 | 27.82 | `patience_exhausted(no_improve_streak=2)` |
| r2/V23P | 0.77741 | -5.86% | +2.23% | False | 1/0 | 9669/3370 | 28.77 | `max_rounds_reached(5/5)` |

| 重复/版本 | 轮 | 父本 | 策略 | 检查 | 失败类 | 决策/J | 本轮调用 | 累计Token(in/out) | 秒 | 停止 |
| :---: | :---: | :--- | :--- | :--- | :--- | :--- | :---: | :---: | :---: | :--- |
| r1/V23 | 1 | `gold` | `resource_sharing_cse` | `l0_lint:PROVEN,l1a_clk2ff_bmc:BOUNDED_PASS,l1b_sby_prove_abc_pdr:PROVEN` | - | PROVEN(BEST)/0.7949 | 1 | 2132/611 | 6.15 |  |
| r1/V23 | 2 | `gold` | `control_data_decouple` | `l0_lint:PROVEN,l1a_clk2ff_bmc:BOUNDED_PASS,l1b_sby_prove_abc_pdr:PROVEN` | - | PROVEN(DUP_PPA_RETRY)/0.8000 | 1 | 4332/1289 | 10.57 |  |
| r1/V23 | 2 | `gold` | `control_data_decouple` | `l0_lint:PROVEN,l1a_clk2ff_bmc:BOUNDED_PASS,l1b_sby_prove_abc_pdr:PROVEN` | - | PROVEN(BEST)/0.7940 | 2 | 6694/1964 | 15.06 |  |
| r1/V23 | 3 | `r1_c76112eb` | `carry_select_precompute` | `l0_lint:PROVEN,l1a_clk2ff_bmc:BOUNDED_PASS,l1b_sby_prove_abc_pdr:PROVEN` | - | PROVEN(POOL)/0.8608 | 1 | 8953/2835 | 20.06 |  |
| r1/V23 | 4 | `r1_c76112eb` | `state_reg_pruning` | `l0_lint:PROVEN,l1a_clk2ff_bmc:BOUNDED_PASS,l1b_sby_prove_abc_pdr:PROVEN` | - | PROVEN(POOL)/0.8454 | 1 | 11281/3534 | 25.81 | patience_exhausted(no_improve_streak=2) |
| r1/V23P | 1 | `gold` | `resource_sharing_cse` | `l0_lint:PROVEN,l1a_clk2ff_bmc:BOUNDED_PASS,l1b_sby_prove_abc_pdr:PROVEN,sync_reset_xz_guard:SIM_PASS` | - | PROVEN(BEST)/0.7949 | 1 | 1796/567 | 5.86 |  |
| r1/V23P | 2 | `gold` | `control_data_decouple` | `l0_lint:PROVEN,l1a_clk2ff_bmc:BOUNDED_PASS,l1b_sby_prove_abc_pdr:PROVEN,sync_reset_xz_guard:SIM_PASS` | - | PROVEN(BEST)/0.7852 | 1 | 3660/1217 | 10.88 |  |
| r1/V23P | 3 | `-` | `counterexample` | `l0_lint:PROVEN,l1a_clk2ff_bmc:FAIL` | SEQ_NEQ | counterexample | - | - | 缺失 | - |
| r1/V23P | 3 | `r2_24d3d03d` | `state_reg_pruning` | `l0_lint:PROVEN,l1a_clk2ff_bmc:BOUNDED_PASS,l1b_sby_prove_abc_pdr:PROVEN,sync_reset_xz_guard:SIM_PASS` | - | PROVEN(DUP_PPA_RETRY)/0.8000 | 2 | 7366/2424 | 17.47 |  |
| r1/V23P | 3 | `r2_24d3d03d` | `state_reg_pruning` | `l0_lint:PROVEN,l1a_clk2ff_bmc:BOUNDED_PASS,l1b_sby_prove_abc_pdr:PROVEN,sync_reset_xz_guard:SIM_PASS` | - | PROVEN(POOL)/0.8454 | 3 | 9435/3054 | 22.37 |  |
| r1/V23P | 4 | `r1_c961373b` | `fsm_encoding_opt` | `-` | - | DUPLICATE/缺失 | 1 | 11437/3638 | 24.60 | patience_exhausted(no_improve_streak=2) |
| r2/V23 | 1 | `gold` | `resource_sharing_cse` | `l0_lint:PROVEN,l1a_clk2ff_bmc:BOUNDED_PASS,l1b_sby_prove_abc_pdr:PROVEN` | - | PROVEN(BEST)/0.7774 | 1 | 2132/656 | 6.02 |  |
| r2/V23 | 2 | `gold` | `control_data_decouple` | `l0_lint:PROVEN,l1a_clk2ff_bmc:BOUNDED_PASS,l1b_sby_prove_abc_pdr:PROVEN` | - | PROVEN(DUP_PPA_RETRY)/0.7774 | 1 | 4332/1286 | 10.31 |  |
| r2/V23 | 2 | `gold` | `control_data_decouple` | `l0_lint:PROVEN,l1a_clk2ff_bmc:BOUNDED_PASS,l1b_sby_prove_abc_pdr:PROVEN` | - | PROVEN(POOL)/0.8454 | 2 | 6695/2093 | 15.52 |  |
| r2/V23 | 3 | `gold` | `state_reg_pruning` | `l0_lint:PROVEN,l1a_clk2ff_bmc:BOUNDED_PASS,l1b_sby_prove_abc_pdr:PROVEN` | - | PROVEN(DUP_PPA_RETRY)/0.8000 | 1 | 9044/2787 | 20.11 |  |
| r2/V23 | 3 | `gold` | `state_reg_pruning` | `l0_lint:PROVEN,l1a_clk2ff_bmc:BOUNDED_PASS,l1b_sby_prove_abc_pdr:PROVEN` | - | PROVEN(POOL)/0.7940 | 2 | 11555/3498 | 24.58 | patience_exhausted(no_improve_streak=2) |
| r2/V23P | 1 | `gold` | `resource_sharing_cse` | `l0_lint:PROVEN,l1a_clk2ff_bmc:BOUNDED_PASS,l1b_sby_prove_abc_pdr:PROVEN,sync_reset_xz_guard:SIM_PASS` | - | PROVEN(BEST)/0.7774 | 1 | 1796/603 | 5.75 |  |
| r2/V23P | 2 | `gold` | `control_data_decouple` | `l0_lint:PROVEN,l1a_clk2ff_bmc:BOUNDED_PASS,l1b_sby_prove_abc_pdr:PROVEN,sync_reset_xz_guard:SIM_PASS` | - | PROVEN(POOL)/0.7852 | 1 | 3660/1232 | 10.39 |  |
| r2/V23P | 3 | `r1_431b3043` | `state_reg_pruning` | `l0_lint:PROVEN,l1a_clk2ff_bmc:BOUNDED_PASS,l1b_sby_prove_abc_pdr:PROVEN,sync_reset_xz_guard:SIM_PASS` | - | PROVEN(POOL)/0.9114 | 1 | 5537/1824 | 15.07 |  |
| r2/V23P | 4 | `r2_24d3d03d` | `fsm_encoding_opt` | `l0_lint:PROVEN,l1a_clk2ff_bmc:BOUNDED_PASS,l1b_sby_prove_abc_pdr:PROVEN,sync_reset_xz_guard:SIM_PASS` | - | PROVEN(POOL)/0.7926 | 1 | 7512/2439 | 19.93 |  |
| r2/V23P | 5 | `r4_b3dac153` | `pareto_repair_delay` | `l0_lint:PROVEN,l1a_clk2ff_bmc:BOUNDED_PASS,l1b_sby_prove_abc_pdr:PROVEN,sync_reset_xz_guard:SIM_PASS` | - | PROVEN(POOL)/0.8398 | 1 | 9669/3370 | 25.18 | max_rounds_reached(5/5) |

### `case6`

| 重复/版本 | 最终 J | `ΔArea%` | `ΔDelay%` | Gold | 终审尝试/否决 | Token (入/出) | 秒 | 终止原因 |
| :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| r1/V23 | 0.80000 | +0.00% | +0.00% | True | 0/0 | 10575/3681 | 29.41 | `patience_exhausted(no_improve_streak=2)` |
| r1/V23P | 0.77419 | -2.91% | -3.76% | False | 1/0 | 9439/2569 | 86.31 | `patience_exhausted(no_improve_streak=2)` |
| r2/V23 | 0.78178 | -2.18% | -2.44% | False | 1/0 | 17245/5643 | 49.53 | `patience_exhausted(no_improve_streak=2)` |
| r2/V23P | 0.80000 | +0.00% | +0.00% | True | 0/0 | 11025/3226 | 64.77 | `patience_exhausted(no_improve_streak=2)` |

| 重复/版本 | 轮 | 父本 | 策略 | 检查 | 失败类 | 决策/J | 本轮调用 | 累计Token(in/out) | 秒 | 停止 |
| :---: | :---: | :--- | :--- | :--- | :--- | :--- | :---: | :---: | :---: | :--- |
| r1/V23 | 1 | `-` | `counterexample` | `l0_lint:PROVEN,l1_seq_4state_bmc:FAIL` | X_STATE_MISMATCH | counterexample | - | - | 缺失 | - |
| r1/V23 | 1 | `-` | `counterexample` | `l0_lint:PROVEN,l1_seq_4state_bmc:FAIL` | X_STATE_MISMATCH | counterexample | - | - | 缺失 | - |
| r1/V23 | 1 | `gold` | `state_reg_pruning` | `l0_lint:PROVEN,l1_seq_4state_bmc:BOUNDED_PASS,l2_sim:SIM_PASS` | - | BOUNDED_PASS(POOL)/0.8390 | 3 | 6137/2182 | 15.69 |  |
| r1/V23 | 2 | `gold` | `mux_tree_restructure` | `l0_lint:PROVEN,l1_seq_4state_bmc:BOUNDED_PASS,l2_sim:SIM_PASS` | - | BOUNDED_PASS(POOL)/0.8681 | 1 | 8284/3046 | 22.52 |  |
| r1/V23 | 3 | `r1_b3475035` | `fsm_encoding_opt` | `l0_lint:PROVEN,l1_seq_4state_bmc:BOUNDED_PASS,l2_sim:SIM_PASS` | - | BOUNDED_PASS(POOL)/0.8603 | 1 | 10575/3681 | 29.41 | patience_exhausted(no_improve_streak=2) |
| r1/V23P | 1 | `gold` | `state_reg_pruning` | `l0_lint:PROVEN,l1_seq_4state_bmc:BOUNDED_PASS,l1_seq_xprop:BOUNDED_PASS,l2_sim:SIM_PASS,sync_reset_xz_guard:SIM_PASS` | - | BOUNDED_PASS(BEST_T2)/0.7742 | 1 | 1740/625 | 16.14 |  |
| r1/V23P | 2 | `-` | `counterexample` | `l0_lint:PROVEN,l1_seq_4state_bmc:BOUNDED_PASS,l1_seq_xprop:BOUNDED_PASS,l2_sim:SIM_PASS,sync_reset_xz_guard:FAIL` | X_STATE_MISMATCH | counterexample | - | - | 缺失 | - |
| r1/V23P | 2 | `gold` | `mux_tree_restructure` | `l0_lint:PROVEN,l1_seq_4state_bmc:BOUNDED_PASS,l1_seq_xprop:BOUNDED_PASS,l2_sim:SIM_PASS,sync_reset_xz_guard:SIM_PASS` | - | BOUNDED_PASS(POOL)/0.7830 | 2 | 5435/1276 | 43.28 |  |
| r1/V23P | 3 | `r1_84fb2ea6` | `fsm_encoding_opt` | `l0_lint:PROVEN,l1_seq_4state_bmc:BOUNDED_PASS,l1_seq_xprop:TIMEOUT,l2_sim:SIM_PASS,sync_reset_xz_guard:SIM_PASS` | - | BOUNDED_PASS(POOL)/0.7830 | 1 | 7406/1893 | 58.72 |  |
| r1/V23P | 4 | `r3_40fbeb1e` | `resource_sharing_cse` | `l0_lint:PROVEN,l1_seq_4state_bmc:BOUNDED_PASS,l1_seq_xprop:BOUNDED_PASS,l2_sim:SIM_PASS,sync_reset_xz_guard:SIM_PASS` | - | BOUNDED_PASS(POOL)/0.7832 | 1 | 9439/2569 | 73.23 | patience_exhausted(no_improve_streak=2) |
| r2/V23 | 1 | `-` | `counterexample` | `l0_lint:PROVEN,l1_seq_4state_bmc:FAIL` | X_STATE_MISMATCH | counterexample | - | - | 缺失 | - |
| r2/V23 | 1 | `gold` | `state_reg_pruning` | `l0_lint:PROVEN,l1_seq_4state_bmc:BOUNDED_PASS,l2_sim:SIM_PASS` | - | BOUNDED_PASS(BEST_T2)/0.7818 | 2 | 4160/1444 | 12.45 |  |
| r2/V23 | 2 | `-` | `counterexample` | `l0_lint:PROVEN,l1_seq_4state_bmc:FAIL` | X_STATE_MISMATCH | counterexample | - | - | 缺失 | - |
| r2/V23 | 2 | `-` | `counterexample` | `l0_lint:PROVEN,l1_seq_4state_bmc:FAIL` | X_STATE_MISMATCH | counterexample | - | - | 缺失 | - |
| r2/V23 | 2 | `-` | `counterexample` | `l0_lint:PROVEN,l1_seq_4state_bmc:FAIL` | X_STATE_MISMATCH | counterexample | - | - | 缺失 | - |
| r2/V23 | 2 | `gold` | `mux_tree_restructure` | `l0_lint:PROVEN,l1_seq_4state_bmc:FAIL` | - | FAIL(X_STATE_MISMATCH)/缺失 | 3 | 10776/3466 | 22.91 |  |
| r2/V23 | 3 | `-` | `counterexample` | `l0_lint:PROVEN,l1_seq_4state_bmc:FAIL` | X_STATE_MISMATCH | counterexample | - | - | 缺失 | - |
| r2/V23 | 3 | `-` | `counterexample` | `l0_lint:PROVEN,l1_seq_4state_bmc:FAIL` | X_STATE_MISMATCH | counterexample | - | - | 缺失 | - |
| r2/V23 | 3 | `-` | `counterexample` | `l0_lint:PROVEN,l1_seq_4state_bmc:FAIL` | X_STATE_MISMATCH | counterexample | - | - | 缺失 | - |
| r2/V23 | 3 | `r1_5631e950` | `fsm_encoding_opt` | `l0_lint:PROVEN,l1_seq_4state_bmc:FAIL` | - | FAIL(X_STATE_MISMATCH)/缺失 | 3 | 17245/5643 | 36.02 | patience_exhausted(no_improve_streak=2) |
| r2/V23P | 1 | `gold` | `state_reg_pruning` | `l0_lint:PROVEN,l1_seq_4state_bmc:BOUNDED_PASS,l1_seq_xprop:BOUNDED_PASS,l2_sim:SIM_PASS,sync_reset_xz_guard:SIM_PASS` | - | BOUNDED_PASS(POOL)/0.8004 | 1 | 1740/613 | 15.85 |  |
| r2/V23P | 2 | `-` | `counterexample` | `l0_lint:PROVEN,l1_seq_4state_bmc:FAIL` | X_STATE_MISMATCH | counterexample | - | - | 缺失 | - |
| r2/V23P | 2 | `-` | `counterexample` | `l0_lint:PROVEN,l1_seq_4state_bmc:BOUNDED_PASS,l1_seq_xprop:BOUNDED_PASS,l2_sim:SIM_PASS,sync_reset_xz_guard:FAIL` | X_STATE_MISMATCH | counterexample | - | - | 缺失 | - |
| r2/V23P | 2 | `gold` | `mux_tree_restructure` | `l0_lint:PROVEN,l1_seq_4state_bmc:BOUNDED_PASS,l1_seq_xprop:TIMEOUT,l2_sim:SIM_PASS,sync_reset_xz_guard:SIM_PASS` | - | BOUNDED_PASS(POOL)/0.8019 | 3 | 7272/2526 | 46.84 |  |
| r2/V23P | 3 | `-` | `counterexample` | `l0_lint:PROVEN,l1_seq_4state_bmc:FAIL` | X_STATE_MISMATCH | counterexample | - | - | 缺失 | - |
| r2/V23P | 3 | `r1_714178a6` | `fsm_encoding_opt` | `l0_lint:PROVEN,l1_seq_4state_bmc:BOUNDED_PASS,l1_seq_xprop:TIMEOUT,l2_sim:SIM_PASS,sync_reset_xz_guard:SIM_PASS` | - | BOUNDED_PASS(POOL)/0.8030 | 2 | 11025/3226 | 64.76 | patience_exhausted(no_improve_streak=2) |

### `opcode_mac`

| 重复/版本 | 最终 J | `ΔArea%` | `ΔDelay%` | Gold | 终审尝试/否决 | Token (入/出) | 秒 | 终止原因 |
| :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| r1/V23 | 0.78339 | -20.05% | +27.88% | False | 1/0 | 43862/12667 | 56.34 | `patience_exhausted(no_improve_streak=3)` |
| r1/V23P | 0.76707 | -18.54% | +19.93% | False | 1/0 | 43287/16729 | 64.67 | `max_rounds_reached(6/6)` |

| 重复/版本 | 轮 | 父本 | 策略 | 检查 | 失败类 | 决策/J | 本轮调用 | 累计Token(in/out) | 秒 | 停止 |
| :---: | :---: | :--- | :--- | :--- | :--- | :--- | :---: | :---: | :---: | :--- |
| r1/V23 | 1 | `gold` | `state_reg_pruning` | `l0_lint:PROVEN,l1a_clk2ff_bmc:BOUNDED_PASS,l1b_sby_prove_abc_pdr:PROVEN` | - | PROVEN(BEST)/0.7916 | 1 | 3580/2139 | 10.21 |  |
| r1/V23 | 2 | `-` | `counterexample` | `l0_lint:PROVEN,l1a_clk2ff_bmc:FAIL` | SEQ_NEQ | counterexample | - | - | 缺失 | - |
| r1/V23 | 2 | `-` | `counterexample` | `l0_lint:PROVEN,l1a_clk2ff_bmc:FAIL` | SEQ_NEQ | counterexample | - | - | 缺失 | - |
| r1/V23 | 2 | `gold` | `mux_tree_restructure` | `l0_lint:PROVEN,l1a_clk2ff_bmc:BOUNDED_PASS,l1b_sby_prove_abc_pdr:PROVEN` | - | PROVEN(BEST)/0.7834 | 3 | 17274/4782 | 23.59 |  |
| r1/V23 | 3 | `-` | `counterexample` | `l0_lint:PROVEN,l1a_clk2ff_bmc:FAIL` | SEQ_NEQ | counterexample | - | - | 缺失 | - |
| r1/V23 | 3 | `-` | `counterexample` | `l0_lint:PROVEN,l1a_clk2ff_bmc:FAIL` | SEQ_NEQ | counterexample | - | - | 缺失 | - |
| r1/V23 | 3 | `-` | `counterexample` | `l0_lint:PROVEN,l1a_clk2ff_bmc:FAIL` | SEQ_NEQ | counterexample | - | - | 缺失 | - |
| r1/V23 | 3 | `r2_d51fafa8` | `carry_chain_prefix_tree` | `l0_lint:PROVEN,l1a_clk2ff_bmc:FAIL` | - | FAIL(SEQ_NEQ)/缺失 | 3 | 32721/8786 | 37.70 |  |
| r1/V23 | 4 | `-` | `counterexample` | `l0_lint:PROVEN,l1a_clk2ff_bmc:BOUNDED_PASS,l1b_sby_prove_abc_pdr:FAIL` | SEQ_NEQ | counterexample | - | - | 缺失 | - |
| r1/V23 | 4 | `-` | `counterexample` | `l0_lint:PROVEN,l1a_clk2ff_bmc:BOUNDED_PASS,l1b_sby_prove_abc_pdr:FAIL` | SEQ_NEQ | counterexample | - | - | 缺失 | - |
| r1/V23 | 4 | `gold` | `carry_select_precompute` | `l0_lint:PROVEN,l1a_clk2ff_bmc:BOUNDED_PASS,l1b_sby_prove_abc_pdr:FAIL` | - | FAIL(SEQ_NEQ)/缺失 | 2 | 41868/12135 | 51.34 |  |
| r1/V23 | 5 | `gold` | `local_sharing` | `-` | - | PARSE_ERROR/缺失 | 1 | 43862/12667 | 53.05 | patience_exhausted(no_improve_streak=3) |
| r1/V23P | 1 | `gold` | `reset_trim` | `l0_lint:PROVEN,l1a_clk2ff_bmc:BOUNDED_PASS,l1b_sby_prove_abc_pdr:PROVEN,sync_reset_xz_guard:SIM_PASS` | - | PROVEN(BEST)/0.7914 | 0 | 0/0 | 5.08 |  |
| r1/V23P | 2 | `gold` | `state_reg_pruning` | `l0_lint:PROVEN,l1a_clk2ff_bmc:BOUNDED_PASS,l1b_sby_prove_abc_pdr:PROVEN,sync_reset_xz_guard:SIM_PASS` | - | PROVEN(BEST)/0.7683 | 1 | 3389/1912 | 13.72 |  |
| r1/V23P | 3 | `-` | `counterexample` | `l0_lint:PROVEN,l1a_clk2ff_bmc:FAIL` | SEQ_NEQ | counterexample | - | - | 缺失 | - |
| r1/V23P | 3 | `gold` | `mux_tree_restructure` | `l0_lint:PROVEN,l1a_clk2ff_bmc:BOUNDED_PASS,l1b_sby_prove_abc_pdr:PROVEN,sync_reset_xz_guard:SIM_PASS` | - | PROVEN(BEST)/0.7671 | 2 | 11458/4413 | 25.02 |  |
| r1/V23P | 4 | `-` | `counterexample` | `l0_lint:PROVEN,l1a_clk2ff_bmc:FAIL` | SEQ_NEQ | counterexample | - | - | 缺失 | - |
| r1/V23P | 4 | `-` | `counterexample` | `l0_lint:PROVEN,l1a_clk2ff_bmc:FAIL` | SEQ_NEQ | counterexample | - | - | 缺失 | - |
| r1/V23P | 4 | `r2_c73f2e91` | `pareto_repair_delay` | `l0_lint:PROVEN,l1a_clk2ff_bmc:FAIL` | - | PATCH_TRUNCATED/缺失 | 3 | 25731/8726 | 37.73 |  |
| r1/V23P | 5 | `gold` | `local_sharing` | `-` | - | PARSE_ERROR/缺失 | 1 | 27733/9568 | 39.65 |  |
| r1/V23P | 6 | `-` | `counterexample` | `l0_lint:PROVEN,l1a_clk2ff_bmc:FAIL` | SEQ_NEQ | counterexample | - | - | 缺失 | - |
| r1/V23P | 6 | `-` | `counterexample` | `l0_lint:PROVEN,l1a_clk2ff_bmc:FAIL` | SEQ_NEQ | counterexample | - | - | 缺失 | - |
| r1/V23P | 6 | `gold` | `carry_chain_prefix_tree` | `l0_lint:PROVEN,l1a_clk2ff_bmc:FAIL` | - | PATCH_TRUNCATED/缺失 | 3 | 43287/16729 | 61.41 | max_rounds_reached(6/6) |

### `protocol_arbiter`

| 重复/版本 | 最终 J | `ΔArea%` | `ΔDelay%` | Gold | 终审尝试/否决 | Token (入/出) | 秒 | 终止原因 |
| :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| r1/V23 | 0.74552 | -11.27% | +0.63% | False | 1/0 | 52432/20573 | 132.53 | `patience_exhausted(no_improve_streak=3)` |
| r1/V23P | 0.74719 | -6.22% | -7.25% | False | 1/0 | 69500/16967 | 176.76 | `pre_call_gate: input token budget exceeded (69500+6915 > 70000)` |

| 重复/版本 | 轮 | 父本 | 策略 | 检查 | 失败类 | 决策/J | 本轮调用 | 累计Token(in/out) | 秒 | 停止 |
| :---: | :---: | :--- | :--- | :--- | :--- | :--- | :---: | :---: | :---: | :--- |
| r1/V23 | 1 | `gold` | `cmp_sub_fusion` | `l0_lint:PROVEN,l1_seq_4state_bmc:BOUNDED_PASS,l2_sim:SIM_PASS` | - | BOUNDED_PASS(POOL)/0.9279 | 1 | 4346/2584 | 16.58 |  |
| r1/V23 | 2 | `-` | `counterexample` | `l0_lint:PROVEN,l1_seq_4state_bmc:FAIL` | X_STATE_MISMATCH | counterexample | - | - | 缺失 | - |
| r1/V23 | 2 | `gold` | `cond_arith_refactor` | `l0_lint:PROVEN,l1_seq_4state_bmc:BOUNDED_PASS,l2_sim:SIM_PASS` | - | BOUNDED_PASS(BEST_T2)/0.7455 | 2 | 15165/6649 | 39.68 |  |
| r1/V23 | 3 | `-` | `counterexample` | `l0_lint:PROVEN,l1_seq_4state_bmc:FAIL` | X_STATE_MISMATCH | counterexample | - | - | 缺失 | - |
| r1/V23 | 3 | `-` | `counterexample` | `l0_lint:PROVEN,l1_seq_4state_bmc:FAIL` | X_STATE_MISMATCH | counterexample | - | - | 缺失 | - |
| r1/V23 | 3 | `r2_0279e36d` | `state_reg_pruning` | `l0_lint:PROVEN,l1_seq_4state_bmc:FAIL` | - | FAIL(X_STATE_MISMATCH)/缺失 | 2 | 26203/10653 | 51.27 |  |
| r1/V23 | 4 | `-` | `counterexample` | `l0_lint:PROVEN,l1_seq_4state_bmc:FAIL` | X_STATE_MISMATCH | counterexample | - | - | 缺失 | - |
| r1/V23 | 4 | `gold` | `resource_sharing_cse` | `l0_lint:PROVEN,l1_seq_4state_bmc:BOUNDED_PASS,l2_sim:SIM_PASS` | - | BOUNDED_PASS(DUP_PPA_RETRY)/0.8000 | 2 | 36883/14338 | 72.06 |  |
| r1/V23 | 4 | `-` | `counterexample` | `l0_lint:PROVEN,l1_seq_4state_bmc:FAIL` | X_STATE_MISMATCH | counterexample | - | - | 缺失 | - |
| r1/V23 | 4 | `gold` | `resource_sharing_cse` | `l0_lint:PROVEN,l1_seq_4state_bmc:FAIL` | - | FAIL(X_STATE_MISMATCH)/缺失 | 3 | 41580/17210 | 80.15 |  |
| r1/V23 | 5 | `-` | `counterexample` | `l0_lint:PROVEN,l1_seq_4state_bmc:FAIL` | X_STATE_MISMATCH | counterexample | - | - | 缺失 | - |
| r1/V23 | 5 | `gold` | `mux_tree_restructure` | `l0_lint:PROVEN,l1_seq_4state_bmc:BOUNDED_PASS,l2_sim:SIM_PASS` | - | BOUNDED_PASS(POOL)/0.7586 | 2 | 52432/20573 | 97.84 | patience_exhausted(no_improve_streak=3) |
| r1/V23P | 1 | `-` | `counterexample` | `l0_lint:PROVEN,l1_seq_4state_bmc:FAIL` | X_STATE_MISMATCH | counterexample | - | - | 缺失 | - |
| r1/V23P | 1 | `-` | `counterexample` | `l0_lint:PROVEN,l1_seq_4state_bmc:BOUNDED_PASS,l2_sim:SIM_PASS,sync_reset_xz_guard:FAIL` | X_STATE_MISMATCH | counterexample | - | - | 缺失 | - |
| r1/V23P | 1 | `gold` | `resource_sharing_cse` | `l0_lint:PROVEN,l1_seq_4state_bmc:BOUNDED_PASS,l2_sim:SIM_PASS,sync_reset_xz_guard:SIM_PASS` | - | BOUNDED_PASS(POOL)/0.9054 | 3 | 16063/3263 | 30.23 |  |
| r1/V23P | 2 | `-` | `counterexample` | `l0_lint:PROVEN,l1_seq_4state_bmc:FAIL` | X_STATE_MISMATCH | counterexample | - | - | 缺失 | - |
| r1/V23P | 2 | `gold` | `mux_tree_restructure` | `l0_lint:PROVEN,l1_seq_4state_bmc:BOUNDED_PASS,l2_sim:SIM_PASS,sync_reset_xz_guard:SIM_PASS` | - | BOUNDED_PASS(POOL)/0.8198 | 2 | 26298/6656 | 52.05 |  |
| r1/V23P | 3 | `-` | `counterexample` | `l0_lint:PROVEN,l1_seq_4state_bmc:FAIL` | X_STATE_MISMATCH | counterexample | - | - | 缺失 | - |
| r1/V23P | 3 | `-` | `counterexample` | `l0_lint:PROVEN,l1_seq_4state_bmc:FAIL` | X_STATE_MISMATCH | counterexample | - | - | 缺失 | - |
| r1/V23P | 3 | `r2_06fe8fcd` | `cond_arith_refactor` | `l0_lint:PROVEN,l1_seq_4state_bmc:BOUNDED_PASS,l2_sim:SIM_PASS,sync_reset_xz_guard:SIM_PASS` | - | BOUNDED_PASS(BEST_T2)/0.7689 | 3 | 43757/9739 | 76.89 |  |
| r1/V23P | 4 | `-` | `counterexample` | `l0_lint:PROVEN,l1_seq_4state_bmc:BOUNDED_PASS,l2_sim:SIM_PASS,sync_reset_xz_guard:FAIL` | SEQ_NEQ | counterexample | - | - | 缺失 | - |
| r1/V23P | 4 | `r3_950a3856` | `pareto_repair_delay` | `l0_lint:PROVEN,l1_seq_4state_bmc:BOUNDED_PASS,l2_sim:SIM_PASS,sync_reset_xz_guard:FAIL` | - | PATCH_TRUNCATED/缺失 | 3 | 60561/14348 | 102.25 |  |
| r1/V23P | 5 | `r2_06fe8fcd` | `safe_equiv_cleanup` | `l0_lint:PROVEN,l1_seq_4state_bmc:BOUNDED_PASS,l2_sim:SIM_PASS,sync_reset_xz_guard:SIM_PASS` | - | BOUNDED_PASS(BEST_T2)/0.7472 | 1 | 65029/15284 | 117.54 |  |
| r1/V23P | 6 | `-` | `counterexample` | `l0_lint:PROVEN,l1_seq_4state_bmc:BOUNDED_PASS,l2_sim:SIM_PASS,sync_reset_xz_guard:FAIL` | X_STATE_MISMATCH | counterexample | - | - | 缺失 | - |
| r1/V23P | 6 | `-` | `stop` | `-` | - | stop | - | - | 缺失 | - |

## 6. 残缺/中断配对

无残缺配对。

## 7. 全部任务逐题审计明细

| 任务 | 重算 J | 归档差 | `ΔArea%` | `ΔDelay%` | 轮数 | Token(入/出) | 秒 | 终审尝试/否决 | Gold/原因 | 终止原因 | 失败类 | RTL SHA256 |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- | :--- | :--- | :--- |
| `hidden_sim/sim_h1/r1/V23` | 0.74637 | 0.000002 | -11.28% | +0.92% | 5 | 29500/8585 | 72.58 | 1/0 | False/- | `max_rounds_reached(5/5)` | SEQ_NEQ:6 | `fa57dc59a17bd869` |
| `hidden_sim/sim_h1/r1/V23P` | 0.74637 | 0.000002 | -11.28% | +0.92% | 5 | 20701/6900 | 62.93 | 1/0 | False/- | `max_rounds_reached(5/5)` | PATCH_TRUNCATED:1,SEQ_NEQ:5 | `fa57dc59a17bd869` |
| `hidden_sim/sim_h1/r2/V23` | 0.74637 | 0.000002 | -11.28% | +0.92% | 4 | 18028/4713 | 47.06 | 1/0 | False/- | `patience_exhausted(no_improve_streak=2)` | SEQ_NEQ:5 | `fa57dc59a17bd869` |
| `hidden_sim/sim_h1/r2/V23P` | 0.74637 | 0.000002 | -11.28% | +0.92% | 5 | 14603/5183 | 54.79 | 1/0 | False/- | `max_rounds_reached(5/5)` | SEQ_NEQ:4 | `fa57dc59a17bd869` |
| `hidden_sim/sim_h2/r1/V23` | 0.77681 | 0.000004 | +0.22% | -8.10% | 3 | 14174/5608 | 27.79 | 1/0 | False/- | `patience_exhausted(no_improve_streak=2)` | SEQ_NEQ:2 | `b995e96e02549b12` |
| `hidden_sim/sim_h2/r1/V23P` | 0.77681 | 0.000004 | +0.22% | -8.10% | 4 | 15354/6613 | 35.16 | 1/0 | False/- | `patience_exhausted(no_improve_streak=2)` | SEQ_NEQ:2 | `3e99b3fce7686808` |
| `hidden_sim/sim_h2/r2/V23` | 0.80000 | 0.000000 | +0.00% | +0.00% | 3 | 11114/4223 | 20.61 | 0/0 | True/no_improvement | `patience_exhausted(no_improve_streak=2)` | SEQ_NEQ:1 | `c947291da60a3de0` |
| `hidden_sim/sim_h2/r2/V23P` | 0.77681 | 0.000004 | +0.22% | -8.10% | 4 | 12147/5722 | 32.23 | 1/0 | False/- | `patience_exhausted(no_improve_streak=2)` | - | `a14f07c859f64307` |
| `hidden_sim/sim_h3/r1/V23` | 0.76944 | 0.000004 | -8.41% | +3.84% | 3 | 15225/4626 | 112.35 | 1/0 | False/- | `patience_exhausted(no_improve_streak=2)` | X_STATE_MISMATCH:3 | `9989c59c2d8b39a6` |
| `hidden_sim/sim_h3/r1/V23P` | 0.80000 | 0.000000 | +0.00% | +0.00% | 4 | 19176/6628 | 102.52 | 0/0 | True/no_improvement | `patience_exhausted(no_improve_streak=3)` | X_STATE_MISMATCH:5 | `8d1ecebb625e778b` |
| `hidden_sim/sim_h3/r2/V23` | 0.76007 | 0.000004 | -12.42% | +7.39% | 5 | 29705/8017 | 139.31 | 1/0 | False/- | `max_rounds_reached(5/5)` | X_STATE_MISMATCH:6 | `08ac22decb2abc13` |
| `hidden_sim/sim_h3/r2/V23P` | 0.76534 | 0.000003 | -15.22% | +13.82% | 4 | 17936/4487 | 138.42 | 1/0 | False/- | `patience_exhausted(no_improve_streak=2)` | X_STATE_MISMATCH:4 | `f460320e94a7a85d` |
| `hidden_sim/sim_h4/r1/V23` | 0.70823 | 0.000004 | -8.36% | -16.65% | 5 | 15390/5201 | 32.34 | 1/0 | False/- | `max_rounds_reached(5/5)` | PARSE_ERROR:1,SEQ_NEQ:2 | `a119b890109ca23d` |
| `hidden_sim/sim_h4/r1/V23P` | 0.71160 | 0.000002 | -8.14% | -15.90% | 2 | 1990/1092 | 10.89 | 1/0 | False/- | `polish_failed` | SEQ_NEQ:1 | `8cbb39f966288871` |
| `hidden_sim/sim_h4/r2/V23` | 0.70966 | 0.000000 | -7.24% | -18.04% | 3 | 9648/3689 | 24.34 | 1/0 | False/- | `patience_exhausted(no_improve_streak=2)` | - | `1639342a306a8cb1` |
| `hidden_sim/sim_h4/r2/V23P` | 0.71160 | 0.000002 | -8.14% | -15.90% | 2 | 1990/811 | 10.89 | 1/0 | False/- | `polish_failed` | SEQ_NEQ:1 | `8cbb39f966288871` |
| `public/case1/r1/V23` | 0.77817 | 0.000005 | -4.65% | +0.47% | 4 | 8788/3243 | 21.62 | 1/0 | False/- | `max_rounds_reached(4/4)` | - | `5619f69d2f3d25fb` |
| `public/case1/r1/V23P` | 0.77817 | 0.000005 | -4.65% | +0.47% | 4 | 11522/3276 | 23.32 | 1/0 | False/- | `max_rounds_reached(4/4)` | COMB_NEQ:1 | `48e1208efc88b00a` |
| `public/case1/r2/V23` | 0.80000 | 0.000000 | +0.00% | +0.00% | 3 | 9269/2214 | 13.19 | 0/0 | True/no_improvement | `patience_exhausted(no_improve_streak=2)` | COMB_NEQ:1 | `dbfdb5cbbbd3f157` |
| `public/case1/r2/V23P` | 0.79473 | 0.000004 | -1.74% | +1.15% | 4 | 11162/4974 | 24.02 | 1/0 | False/- | `max_rounds_reached(4/4)` | - | `5638f4eb7201fa3c` |
| `public/case2/r1/V23` | 0.62573 | 0.000004 | -9.47% | -42.31% | 4 | 10899/4583 | 34.99 | 1/0 | False/- | `max_rounds_reached(4/4)` | X_STATE_MISMATCH:1 | `0b50321614e3f3ec` |
| `public/case2/r1/V23P` | 0.80000 | 0.000000 | +0.00% | +0.00% | 3 | 16551/4345 | 20.92 | 0/0 | True/no_improvement | `patience_exhausted(no_improve_streak=2)` | SYNTAX_ERROR:1,X_STATE_MISMATCH:7 | `1d42362b0d09e1fc` |
| `public/case2/r2/V23` | 0.62573 | 0.000004 | -9.47% | -42.31% | 4 | 14282/5574 | 36.32 | 1/0 | False/- | `max_rounds_reached(4/4)` | X_STATE_MISMATCH:3 | `de1510a295c253bf` |
| `public/case2/r2/V23P` | 0.80000 | 0.000000 | +0.00% | +0.00% | 3 | 19345/5383 | 23.82 | 0/0 | True/no_improvement | `patience_exhausted(no_improve_streak=2)` | SYNTAX_ERROR:1,X_STATE_MISMATCH:8 | `1d42362b0d09e1fc` |
| `public/case3/r1/V23` | 0.75874 | 0.000001 | -2.26% | -9.99% | 4 | 12580/6827 | 34.39 | 1/0 | False/- | `max_rounds_reached(4/4)` | COMB_NEQ:1,PATCH_TRUNCATED:1 | `21ba187ee0072265` |
| `public/case3/r1/V23P` | 0.72974 | 0.000001 | -13.69% | -0.61% | 4 | 10831/2969 | 27.63 | 1/0 | False/- | `max_rounds_reached(4/4)` | COMB_NEQ:2 | `08f7cc484f0c415a` |
| `public/case3/r2/V23` | 0.75598 | 0.000000 | -9.79% | +1.64% | 4 | 13053/3780 | 31.29 | 1/0 | False/- | `max_rounds_reached(4/4)` | COMB_NEQ:2 | `2c708650f92c3e71` |
| `public/case3/r2/V23P` | 0.79731 | 0.000001 | -7.94% | +12.34% | 4 | 12057/5593 | 33.38 | 1/0 | False/- | `max_rounds_reached(4/4)` | COMB_NEQ:2,PATCH_TRUNCATED:1 | `da51495d622fe71f` |
| `public/case4/r1/V23` | 0.69810 | 0.000000 | -17.94% | -4.06% | 3 | 3263/2216 | 33.60 | 1/0 | False/- | `polish_no_gain` | - | `6e945f9704a1326a` |
| `public/case4/r1/V23P` | 0.69810 | 0.000000 | -17.94% | -4.06% | 3 | 2978/1125 | 30.59 | 1/0 | False/- | `polish_no_gain` | - | `6e945f9704a1326a` |
| `public/case4/r2/V23` | 0.69810 | 0.000000 | -17.94% | -4.06% | 3 | 3263/2483 | 34.49 | 1/0 | False/- | `polish_failed` | COMB_NEQ:1 | `6e945f9704a1326a` |
| `public/case4/r2/V23P` | 0.69810 | 0.000000 | -17.94% | -4.06% | 3 | 2978/978 | 31.82 | 1/0 | False/- | `polish_no_gain` | - | `6e945f9704a1326a` |
| `public/case5/r1/V23` | 0.79399 | 0.000002 | -6.78% | +9.30% | 4 | 11281/3534 | 29.58 | 1/0 | False/- | `patience_exhausted(no_improve_streak=2)` | - | `7a909b99e4eb3f2d` |
| `public/case5/r1/V23P` | 0.78516 | 0.000005 | -0.31% | -4.43% | 4 | 11437/3638 | 28.48 | 1/0 | False/- | `patience_exhausted(no_improve_streak=2)` | SEQ_NEQ:1 | `5c8c7d96d0d6f327` |
| `public/case5/r2/V23` | 0.77741 | 0.000003 | -5.86% | +2.23% | 3 | 11555/3498 | 27.82 | 1/0 | False/- | `patience_exhausted(no_improve_streak=2)` | - | `4564bde32e881dce` |
| `public/case5/r2/V23P` | 0.77741 | 0.000003 | -5.86% | +2.23% | 5 | 9669/3370 | 28.77 | 1/0 | False/- | `max_rounds_reached(5/5)` | - | `cd23ec62d4e7e2d6` |
| `public/case6/r1/V23` | 0.80000 | 0.000000 | +0.00% | +0.00% | 3 | 10575/3681 | 29.41 | 0/0 | True/no_improvement | `patience_exhausted(no_improve_streak=2)` | X_STATE_MISMATCH:2 | `5ee34c8a8e29aa89` |
| `public/case6/r1/V23P` | 0.77419 | 0.000002 | -2.91% | -3.76% | 4 | 9439/2569 | 86.31 | 1/0 | False/- | `patience_exhausted(no_improve_streak=2)` | X_STATE_MISMATCH:1 | `0745b5b7c4e48a04` |
| `public/case6/r2/V23` | 0.78178 | 0.000002 | -2.18% | -2.44% | 3 | 17245/5643 | 49.53 | 1/0 | False/- | `patience_exhausted(no_improve_streak=2)` | X_STATE_MISMATCH:7 | `b833e2e6dd488f63` |
| `public/case6/r2/V23P` | 0.80000 | 0.000000 | +0.00% | +0.00% | 3 | 11025/3226 | 64.77 | 0/0 | True/no_improvement | `patience_exhausted(no_improve_streak=2)` | X_STATE_MISMATCH:3 | `5ee34c8a8e29aa89` |
| `public/case7/r1/V23` | 0.63784 | 0.000001 | -17.84% | -24.32% | 5 | 5383/1345 | 37.32 | 1/0 | False/- | `polish_failed` | - | `ae05e77e6f209542` |
| `public/case7/r1/V23P` | 0.63831 | 0.000004 | -17.61% | -24.55% | 5 | 5097/3032 | 46.23 | 1/0 | False/- | `polish_no_gain` | - | `6f78fa78358d0b6a` |
| `public/case7/r2/V23` | 0.63784 | 0.000001 | -17.84% | -24.32% | 5 | 5383/5081 | 47.81 | 1/0 | False/- | `polish_no_gain` | - | `ae05e77e6f209542` |
| `public/case7/r2/V23P` | 0.63831 | 0.000004 | -17.61% | -24.55% | 5 | 5097/4096 | 44.77 | 1/0 | False/- | `polish_failed` | PARSE_ERROR:1 | `6f78fa78358d0b6a` |
| `public/case8/r1/V23` | 0.78532 | 0.000004 | -0.30% | -4.40% | 4 | 22830/8882 | 41.46 | 1/0 | False/- | `patience_exhausted(no_improve_streak=2)` | SEQ_NEQ:6 | `5ca95697ecde98b0` |
| `public/case8/r1/V23P` | 0.78558 | 0.000003 | -0.36% | -4.21% | 4 | 25932/13228 | 56.77 | 1/0 | False/- | `patience_exhausted(no_improve_streak=2)` | PATCH_TRUNCATED:1,SEQ_NEQ:2,X_STATE_MISMATCH:3 | `d96cdeddc2d01dc2` |
| `public/case8/r2/V23` | 0.80000 | 0.000000 | +0.00% | +0.00% | 3 | 25263/9018 | 39.97 | 0/0 | True/no_improvement | `patience_exhausted(no_improve_streak=2)` | PATCH_TRUNCATED:1,SEQ_NEQ:6 | `d0bb171e8b6b701c` |
| `public/case8/r2/V23P` | 0.80000 | 0.000000 | +0.00% | +0.00% | 3 | 18241/6534 | 34.68 | 0/0 | True/no_improvement | `patience_exhausted(no_improve_streak=2)` | SEQ_NEQ:3,X_STATE_MISMATCH:1 | `d0bb171e8b6b701c` |
| `blind/bypass_queue/r1/V23` | 0.80000 | 0.000000 | +0.00% | +0.00% | 5 | 25861/8851 | 43.36 | 0/0 | True/no_improvement | `patience_exhausted(no_improve_streak=4)` | PARSE_ERROR:1,SEQ_NEQ:4 | `997df7d0e8924352` |
| `blind/bypass_queue/r1/V23P` | 0.72415 | 0.000003 | -16.01% | +1.40% | 6 | 29818/4925 | 54.81 | 1/0 | False/- | `max_rounds_reached(6/6)` | PARSE_ERROR:1,SEQ_NEQ:3,X_STATE_MISMATCH:2 | `83cb9a3adf850a96` |
| `blind/opcode_mac/r1/V23` | 0.78339 | 0.000000 | -20.05% | +27.88% | 5 | 43862/12667 | 56.34 | 1/0 | False/- | `patience_exhausted(no_improve_streak=3)` | PARSE_ERROR:1,SEQ_NEQ:7 | `281467739f847cba` |
| `blind/opcode_mac/r1/V23P` | 0.76707 | 0.000002 | -18.54% | +19.93% | 6 | 43287/16729 | 64.67 | 1/0 | False/- | `max_rounds_reached(6/6)` | PARSE_ERROR:1,PATCH_TRUNCATED:2,SEQ_NEQ:5 | `0d9dab51f6aada9d` |
| `blind/pipeline_arithmetic/r1/V23` | 0.71566 | 0.000003 | -7.58% | -15.48% | 6 | 36812/15121 | 76.06 | 1/0 | False/- | `max_rounds_reached(6/6)` | SEQ_NEQ:2,SYNTAX_ERROR:1 | `b283693b97848db1` |
| `blind/pipeline_arithmetic/r1/V23P` | 0.80000 | 0.000000 | +0.00% | +0.00% | 6 | 50429/13672 | 65.50 | 0/0 | True/no_improvement | `max_rounds_reached(6/6)` | SEQ_NEQ:3,SYNTAX_ERROR:1,X_STATE_MISMATCH:6 | `c47a8c5ad99bdf5c` |
| `blind/protocol_arbiter/r1/V23` | 0.74552 | 0.000003 | -11.27% | +0.63% | 5 | 52432/20573 | 132.53 | 1/0 | False/- | `patience_exhausted(no_improve_streak=3)` | X_STATE_MISMATCH:6 | `aa8a88939bcc7ffb` |
| `blind/protocol_arbiter/r1/V23P` | 0.74719 | 0.000005 | -6.22% | -7.25% | 6 | 69500/16967 | 176.76 | 1/0 | False/- | `pre_call_gate: input token budget exceeded (69500+6915 > 70000)` | PATCH_TRUNCATED:1,SEQ_NEQ:1,X_STATE_MISMATCH:6 | `271b42763d742ca4` |

## 8. 账本与费用核对

- 账本存在：`True` · 熔断：`False`（原因：无）
- 物理请求数：总计 `332`、已结算 `332`、待核 `0`
- 账本已结算：`¥4.586238`（微元 `4586238`）· 待核预留：`¥0.000000`（微元 `0`）
- 逐题 `summary.json` 估算合计：`¥4.586260` · 差额：`¥-0.000022`
- 总承诺费用：`¥4.586238` / 上限 `¥10.00`

## 9. 并发降级事件

- `183.68s`: `jobs 4 -> 3` (timeouts=2, task={'exp': 'A', 'suite': 'hidden_sim', 'case': 'sim_h1', 'repeat': 1, 'variant': 'V23'})
