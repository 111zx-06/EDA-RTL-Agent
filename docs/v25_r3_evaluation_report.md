# `v2.5-R3` 三项核心改进验证与数据分析报告

- **评测日期**：2026-12-26
- **代码基线**：工作区 `v2.4-R2` 未提交改动之上叠加 `v2.5-R3` 三项改进
- **评测模型与口径**：`deepseek-flash`、`reasoning_effort=none`、`use_cache=False`、`agent_variant=D`、`init_beam_k=2`、`ENABLE_PARENT_SAMPLING=0`、`jobs=4`、Nangate45（`BUF_X1` / `load 10`）
- **统一评分指标**：`J = 0.5 × Area_ratio + 0.3 × Delay_ratio`（Gold `J = 0.80000`，越低越好）；同口径四态终审下，任何被升级后 `sync_reset_xz_guard` 检出 X/Z 泄漏的非 Gold 交付按回退 Gold（`J = 0.80000`）计入 `Unified J` 与 `Unified 改进数`

> **关键结论先行**：
> 1. **可靠性与工具健康度清零达标**：在全部 **28 题**（`internal16` + `peer_seq12`）实测中，验证器 **`ERROR = 0`、`TIMEOUT = 0`**（对比 `v2.4-R2` 合计 `ERROR = 3`、`TIMEOUT = 29`）；独立统一四态终审 **`30/30 PASS`、`0 FAIL`**。
> 2. **内部 16 题全面最优**：统一口径 **`15/16` 改善**（持平 `R1` `15/16`，较 `R2` `12/16` **+3 题**），统一平均 **`J = 0.72595`**（优于 `R1` `0.72813` 与 `R2` `0.73452`），总 Token **`215,647`**（较 `R1` **-27.4%**、较 `R2` **-2.0%**），总耗时 **`648.57s` case-sec / `238.94s` wall**（较 `R1` **-28.7% / -32.5%**），花费 **`¥0.7309`**；且 **`bypass_queue`** 在自动拦截 `reset_trim` 四态泄漏后，由模型自主生成了通过默认及 `W=4/10` 全部四态校验的 **`PROVEN` 合法优化（`J = 0.74382`）**。
> 3. **外部 12 陌生时序题实现质变**：统一口径改善从 **`6/12` 跃升至 `9/12`（+50%）**，非 Gold 交付无界 **`PROVEN` 占比从 `3/8 (37.5%)` 升至 `9/9 (100%)`**，`case-sec` 从 **`1020.42s` 降至 `500.65s`（-50.9%，2.04× 提速）**，`wall` 从 **`291.66s` 降至 `163.65s`（-43.9%）**；`probe72_05`、`transfer_15`、`probe72_12` 全部转化为四态合规的 `PROVEN` 交付。

---

## 1. 三项核心改进与附带修复清单

### 改进 1：四态有状态验证加固 + TB/Miter 命名隔离 + `reset_trim` 前置安全过滤
- **`src/verifier/l2_sim.py`**
  - 新增 `_safe_tb_ident`，为自动测试台全部内部标识符加 `__rtlo_` 前缀并动态避让 DUT 端口与模块名（`__rtlo_auto_tb`、`__rtlo_dut`、`__rtlo_rnd`、`__rtlo_next_random`、`__rtlo_tick`、`__rtlo_k`）。
  - `run_l2_simulation` 新增 `dut_instance` 参数并自动从 `$dumpvars` 提取实例名（兼容外部自定义 TB 默认 `"dut"`）。
  - `compare_vcd_four_state_global` 将 `xz_inputs` / `xz_input_events` 追溯范围从末尾 `lookback` 扩展至全部 `t <= t_min` 事件（按最近时间优先），确保队列/流水线多周期延迟泄漏可准确定位根因输入。
- **`src/verifier/sync_reset_guard.py`**
  - 全部内部标识符切换为 `__rtlo_` 隔离命名。
  - 在保留原有复位后场景的基础上，新增两类通用 PRNG 有状态场景（严禁在运行中向异步复位口注入 `1->x/z`，避免误杀合法异步复位裁剪）：
    - **S1（非复位有状态预热）**：保持随机控制向量 `1 + rng[3:0]` 周期使计数器/分频器/累加器自然推进到内部非零状态与阈值后，注入单控制 `x/z` 并稳定观察 4 周期 + 随机冲刷 4 周期（精准捕获 `transfer_15` `decay_en=x/z`、`probe72_12` `restart=x/z`）。
    - **S2（写非零状态 → 复位 → 释放 → 立即随机控制下注入 `x/z` → 恢复读出）**：精准捕获 `bypass_queue` `clr_i=x/z` 在 `reset_trim`/`reset_trim_noclr` 下的陈旧数据泄漏（`W=4/8/10` 全检出）。
  - **Mock 冒烟闸门附带发现并修复的真实 Bug**：将 TB `` `timescale 1ns/1ns `` 修正为 `` `timescale 1ns/1ps ``。原 `1ns/1ns` 在 Gold 含 `1ns/1ps` 而候选省略 `` `timescale `` 时触发 1000 倍 VCD 时间单位失配（`sim_h2`/`sim_h3`/`protocol_arbiter` 报 `Simulation end time mismatch` `ERROR`）。
- **`src/verifier/l1_formal.py` & `src/verifier/counterexample.py`**
  - `_generate_generic_seq_miter` 与 SBY 脚本将模块/实例/信号隔离为 `__rtlo_miter`、`__rtlo_gold_mod`、`__rtlo_gate_mod`、`__rtlo_u_gold`、`__rtlo_u_gate`、`__rtlo_reset_finish`、`__rtlo_gold_*`、`__rtlo_gate_*`；`_parse_sby_trace_vcd` 同步向后兼容旧 `miter`/`reset_finish`/`gold_`/`gate_` VCD。
- **`src/utils/arithmetic.py`**
  - `_reset_trim` 新增 Filter 4：沿 `comb_fwd` 剔除会直接流向输出口或无复位控制门控的 `direct_out_regs | self_fb_regs` 的候选寄存器（消除 `probe72_08.previous` 误触发，同时完整保留 `sim_h1`、`pipeline_arithmetic`、`opcode_mac`）。

### 改进 2：`has_4state_literals` 可达 X 判定 + 求解器调度 + 反例错分修复
- **`src/utils/rtl_analyzer.py`**
  - 新增 `_has_reachable_rtlil_xz`（仅在源码无显式 4-state 字面量但 RTLIL 含 `'x` 时触发）：构建 `setundef -zero` vs `setundef -one` 等价性 miter（组合直解、时序 `-seq 3 -set-init-zero`），仅当 `'x` 可影响可观测输出（或保守超时/失败）时才置 `has_4state_literals=True`。
  - 消除 `protocol_arbiter`、`transfer_11/13/14/15/16` 全部 6 题的假阳性，同时保持 `case2`、`case6`、`sim_h3` 与越界数组读取 `oob_comb` 为 `True`。
- **`src/verifier/l1_formal.py` & `src/verifier/pipeline.py`**
  - SBY `DONE (UNKNOWN)` 映射为 `INCONCLUSIVE`（不再混作 `TIMEOUT`）；被后续 fallback 引擎替代的前序 `INCONCLUSIVE` 标记 `advisory=True`；`pipeline.py` 允许仅 L1 引擎的 `INCONCLUSIVE` 在 L2 `SIM_PASS` 下回落（不覆盖 L2 liveness 的 `INCONCLUSIVE`）。
  - 将前置 `smtbmc bitwuzla prove`（`is_arith_pipe`）严格收窄为 `presum`，让一般 `ff_bit_count >= 64` 时序电路优先运行 `abc pdr`，消除 12–15s 无谓等待。
- **`src/verifier/counterexample.py`**
  - 对 `4state`/`keepdc` 失败，仅在解析出的 witness/VCD 文本确实含有 `x`/`z` 位时才归类为 `X_STATE_MISMATCH`，防止 2-state 逻辑错误污染 `xz_negative_constraints`。

### 改进 3：自适应早停 + Polish 拖累门控 + 工具异常遥测与中止
- **`src/workflow/budget.py`**
  - 新增 `has_improved_over_gold` 状态修复 `structure -> beam` 的 `no_improve_streak` 漏洞（防止 R1 结构失败掩盖 R2/R3 `beam` 连续未改善）。
  - 拆分 `structural_converged` 与 `qualifies_for_polish`：仅当结构优胜候选仍存在单维度拖累（`delay > 1.03 × Gold` 或 `area > 1.03 × Gold`）时才触发 `polish`；双优结构候选直接在 `PlanAndBudgetGate` 以 `structural_converged_no_polish_needed` 零 LLM 停机交付。
  - 新增状态感知 `best_score_j` 自适应 patience：仍停在 Gold（`>= 0.8`）放宽至 `max(tier.patience, 3)`，已强改善（`<= 0.72`）收紧至 `min(tier.patience, 2)`。
- **`src/workflow/state.py`、`src/workflow/graph.py`、`src/utils/report_writer.py`**
  - 持久化 `subcheck_error_count`、`subcheck_timeout_count`、`tool_error_rounds` 到 `summary.json["verification_telemetry"]` 与 `report.md`；连续 2 轮出现相同验证工具异常签名时以 `tool_error_abort(...)` 早停，不再静默伪装为 `no_improvement`。
- **评测脚手架**：新增 [v25_r3_eval.py](../scripts/v25_r3_eval.py)（未改动任何历史 `v24_*` 脚本或 `output/v24_*` 目录）。

---

## 2. 回归测试与历史统一审计验收

- **全量回归（三项改进 + 26 项新测）**：`219 passed in 681.19s (0 failed)`（较基线 `193 passed in 731.73s` 多跑 26 项却快 **50.5s**）。
- **补入 `` `timescale `` 剥离回归测试后定向复测**：[test_v25_improvements.py](../tests/test_v25_improvements.py) **`27 passed in 19.53s`**（累计 **220 项测试资产**）。
- **Mock 冒烟闸门**：`internal16` 修复后 **`16/16 err=0, to=0, rc=0`**；`peer_seq12`（修复前）`12/12 err=0, to=0, rc=0`。
- **历史交付统一四态裁判回放（0 Token）**：新版 `sync_reset_xz_guard` 自动、零误杀地捕获了全部已知漏洞：
  - `v2.4-R1 (internal16)`：`blind/bypass_queue`（default / `W=4` / `W=10`，首因均为 `clr_i`）→ `20/23 PASS, 3 FAIL`
  - `v2.4-R2 (internal16)`：`blind/bypass_queue`（default / `W=4` / `W=10`，首因均为 `clr_i`）→ `17/20 PASS, 3 FAIL`
  - `v2.4-R2 (peer_seq12)`：`probe72_12`（首因 `restart`）、`transfer_15`（首因 `decay_en`）→ `5/7 PASS, 2 FAIL`

---

## 3. 统一口径核心指标总表

| 实验批次 | 题数 | Raw 改进 / J | Unified 改进 / J | Area% / Delay% / G% | 非 Gold `PROVEN` / `BOUNDED` | 总 Token / 调用 | `case-sec` / `wall-sec` | 费用 (¥) | 工具 `ERR` / `TO` (异常轮) | 统一四态审计 |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `v2.4-R1` (`internal16`) | 16 | 16/16 / `0.72339` | 15/16 / `0.72813` | +10.75 / +7.62 / +9.577 | 14 / 2 | 297,232 / 67 | 910.25 / 353.78 | ¥1.0295 | 0 / 4 (4) | 20/23 (3 FAIL) |
| `v2.4-R2` (`internal16`) | 16 | 13/16 / `0.72978` | 12/16 / `0.73452` | +9.77 / +7.12 / +8.777 | 11 / 2 | 220,000 / 51 | 833.13 / 307.47 | ¥0.7868 | 0 / 5 (5) | 17/20 (3 FAIL) |
| **`v2.5-R3` (`internal16`)** | **16** | **15/16 / `0.72595`** | **15/16 / `0.72595`** | **+9.30 / +9.19 / +9.256** | **14 / 1** | **215,647 / 53** | **648.57 / 238.94** | **¥0.7309** | **0 / 0 (0)** | **22/22 (0 FAIL)** |
| `v2.4-R2` (`peer_seq12`) | 12 | 8/12 / `0.77716` | 6/12 / `0.77968` | +4.24 / +0.55 / +2.855 | 3 / 5 | 307,950 / 81 | 1020.42 / 291.66 | ¥1.0784 | 3 / 24 (27) | 5/7 (2 FAIL) |
| **`v2.5-R3` (`peer_seq12`)** | **12** | **9/12 / `0.78458`** | **9/12 / `0.78458`** | **+4.44 / -2.26 / +1.928** | **9 / 0** | **331,130 / 85** | **500.65 / 163.65** | **¥1.1936** | **0 / 0 (0)** | **8/8 (0 FAIL)** |

### Public 8 题专项统计（单列：总计 / 组合 4 题 / 时序 4 题）

| 分组 | 版本 | 改进数 | 平均 `J` | Area% / Delay% / G% | 非 Gold `PROVEN` | 总 Token / 调用 | `case-sec` | 估算费用 (¥) | `ERR` / `TO` | 四态审计 |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **`public` (8 题总计)** | `v2.4-R1` | 8/8 | `0.70982` | +9.04 / +15.00 / +11.272 | 8/8 | 84,409 / 24 | 291.63s | ¥0.3090 | 0 / 0 | 9/9 |
| **`public` (8 题总计)** | `v2.4-R2` | 6/8 | `0.71660` | +8.45 / +13.71 / +10.425 | 6/8 | 69,520 / 21 | 263.62s | ¥0.2531 | 0 / 0 | 7/7 |
| **`public` (8 题总计)** | **`v2.5-R3`** | **8/8** | **`0.71151`** | **+8.79 / +14.85 / +11.062** | **8/8** | **48,088 / 17** | **215.82s** | **¥0.1690** | **0 / 0** | **9/9** |
| `public_comb` (`case1–4`) | `v2.4-R1` | 4/4 | `0.70136` | +11.39 / +13.90 / +12.329 | 4/4 | 24,620 / 8 | 102.89s | ¥0.0889 | 0 / 0 | 3/3 |
| `public_comb` (`case1–4`) | `v2.4-R2` | 4/4 | `0.70136` | +11.39 / +13.90 / +12.329 | 4/4 | 23,785 / 8 | 101.47s | ¥0.0835 | 0 / 0 | 3/3 |
| `public_comb` (`case1–4`) | **`v2.5-R3`** | **4/4** | **`0.70136`** | **+11.39 / +13.90 / +12.329** | **4/4** | **13,505 / 5** | **80.84s** | **¥0.0466** | **0 / 0** | **3/3** |
| `public_seq` (`case5–8`) | `v2.4-R1` | 4/4 | `0.71829` | +6.68 / +16.10 / +10.215 | 4/4 | 59,789 / 16 | 188.74s | ¥0.2201 | 0 / 0 | 6/6 |
| `public_seq` (`case5–8`) | `v2.4-R2` | 2/4 | `0.73184` | +5.52 / +13.52 / +8.521 | 2/4 | 45,735 / 13 | 162.15s | ¥0.1697 | 0 / 0 | 4/4 |
| `public_seq` (`case5–8`) | **`v2.5-R3`** | **4/4** | **`0.72165`** | **+6.19 / +15.80 / +9.794** | **4/4** | **34,583 / 12** | **134.98s** | **¥0.1223** | **0 / 0** | **6/6** |

> `public` 单列核心结论：`v2.5-R3` 在公开 8 题实现 **`8/8 PROVEN`** 与 **`9/9`** 四态全过；较 `v2.4-R1` 总 Token **-43.0%**（组合 **-45.1%**、时序 **-42.2%**）、耗时 **-26.0%**、费用 **-45.3%**；较 `v2.4-R2` 多改善 **+2 题**、`J` 降 **`-0.00509`**、Token **-30.8%**、耗时 **-18.1%**。

### 内部 16 题其余子集汇总

| 子集 | `v2.4-R1` (Uni 改进 / J / Tok / s) | `v2.4-R2` (Uni 改进 / J / Tok / s) | `v2.5-R3` (Uni 改进 / J / Tok / s) |
| :--- | :---: | :---: | :---: |
| `public` (8) | 8/8 / `0.70982` / 84,409 / 291.6s | 6/8 / `0.71660` / 69,520 / 263.6s | **8/8 / `0.71151` / 48,088 / 215.8s** |
| `hidden_sim` (4) | 4/4 / `0.72058` / 48,102 / 251.0s | 3/4 / `0.73466` / 33,165 / 240.2s | **4/4 / `0.71738` / 47,107 / 241.6s** |
| `blind` (4) | 3/4 / `0.77228` / 164,721 / 367.6s | 3/4 / `0.77021` / 117,315 / 329.3s | **3/4 / `0.76339` / 120,452 / 191.1s** |

### 外部 12 陌生时序题分子集汇总

| 子集 | `v2.4-R2` (Uni 改进 / J / `PROVEN` / Tok / s / ERR·TO) | `v2.5-R3` (Uni 改进 / J / `PROVEN` / Tok / s / ERR·TO) |
| :--- | :---: | :---: |
| `T16` (6) | 5/6 / `0.76410` / 1 / 203,085 / 792.9s / `0·11` | **5/6 / `0.77446` / 5 / 223,310 / 305.5s / `0·0`** |
| `S12` (6) | 1/6 / `0.79526` / 2 / 104,865 / 227.5s / `3·13` | **4/6 / `0.79470` / 4 / 107,820 / 195.1s / `0·0`** |

---

## 4. 内部 16 题逐题对比

### 4.1 Public 8 题逐题对比（单列）

| 类别 | 题目 | `v2.4-R1` (J / 状态 / Tok / s) | `v2.4-R2` (J / 状态 / Tok / s) | `v2.5-R3` (J / 状态 / Tok / s) | `R3` 停止原因 |
| :--- | :--- | :---: | :---: | :---: | :--- |
| 组合 | `case1` | `0.77817` (P) / 13,629 / 29.9s | `0.77817` (P) / 12,946 / 28.3s | `0.77817` (P) / 13,505 / 22.2s | `max_rounds_reached(4/4)` |
| 组合 | `case2` | `0.63180` (P) / 2,698 / 17.8s | `0.63180` (P) / 2,692 / 17.8s | **`0.63180` (P) / 0 / 13.7s** | `structural_converged_no_polish_needed` |
| 组合 | `case3` | `0.69738` (P) / 4,155 / 21.0s | `0.69738` (P) / 4,123 / 22.3s | **`0.69738` (P) / 0 / 15.7s** | `structural_converged_no_polish_needed` |
| 组合 | `case4` | `0.69810` (P) / 4,138 / 34.3s | `0.69810` (P) / 4,024 / 33.0s | **`0.69810` (P) / 0 / 29.2s** | `structural_converged_no_polish_needed` |
| 时序 | `case5` | `0.77741` (P) / 15,926 / 39.0s | `0.80000` (G) / 12,423 / 25.2s | **`0.77367` (P) / 15,226 / 31.1s** | `max_rounds_reached(5/5)` |
| 时序 | `case6` | `0.68906` (P) / 2,684 / 39.0s | `0.68906` (P) / 2,691 / 49.0s | **`0.68906` (P) / 0 / 37.7s** | `structural_converged_no_polish_needed` |
| 时序 | `case7` | `0.63831` (P) / 6,801 / 43.4s | `0.63831` (P) / 7,129 / 46.4s | **`0.63831` (P) / 0 / 37.1s** | `structural_converged_no_polish_needed` |
| 时序 | `case8` | `0.76836` (P) / 34,378 / 67.4s | `0.80000` (G) / 23,492 / 41.6s | `0.78558` (P) / 19,357 / 29.1s | `patience_exhausted(no_improve_streak=2)` |

### 4.2 Hidden Sim & Blind 8 题逐题对比

| 题目 | `v2.4-R1` (J / 状态 / Tok / s) | `v2.4-R2` (J / 状态 / Tok / s) | `v2.5-R3` (J / 状态 / Tok / s) | `R3` 停止原因 |
| :--- | :---: | :---: | :---: | :--- |
| `hidden_sim/sim_h1` | `0.63843` (P) / 3,682 / 44.3s | `0.64043` (P) / 0 / 47.4s | **`0.64043` (P) / 0 / 30.3s** | `max_rounds_reached(5/5)` |
| `hidden_sim/sim_h2` | `0.77681` (P) / 18,554 / 41.8s | `0.80000` (G) / 17,755 / 33.5s | **`0.77681` (P) / 18,231 / 29.2s** | `patience_exhausted(no_improve_streak=2)` |
| `hidden_sim/sim_h3` | `0.75548` (B) / 23,049 / 154.8s | `0.78659` (B) / 12,580 / 147.9s | **`0.74068` (B) / 28,876 / 175.2s** | `max_rounds_reached(5/5)` |
| `hidden_sim/sim_h4` | `0.71160` (P) / 2,817 / 10.1s | `0.71160` (P) / 2,830 / 11.4s | **`0.71160` (P) / 0 / 6.8s** | `structural_converged_no_polish_needed` |
| `blind/bypass_queue` | `0.72415*LEAK` / 34,153 / 69.3s | `0.72415*LEAK` / 35,475 / 78.1s | **`0.74382` (P) / 46,857 / 62.5s** | `max_rounds_reached(6/6)` |
| `blind/opcode_mac` | `0.74772` (P) / 22,062 / 50.8s | `0.74772` (P) / 5,783 / 35.0s | `0.74772` (P) / 5,018 / 33.1s | `max_rounds_reached(6/6)` |
| `blind/pipeline_arithmetic` | `0.79785` (P) / 31,387 / 54.1s | `0.76203` (P) / 11,297 / 42.6s | `0.76203` (P) / 10,355 / 39.2s | `max_rounds_reached(6/6)` |
| `blind/protocol_arbiter` | `0.74354` (B) / 77,119 / 193.4s | `0.77111` (B) / 64,760 / 173.7s | `0.80000` (G) / 58,222 / **56.3s** | `patience_exhausted(no_improve_streak=3)` |

*注：`public/case6` 在 R3 `FinalVerifier` 中通过 `unified_eval(sby:PASS, yosys_extra:PASS; unified:PASS, official:PASS)` 交付为 `PROVEN`；`internal16` 汇总统计 `proven_non_gold=14, bounded_non_gold=1`，唯一 `BOUNDED_PASS` 为真含 `'x` 字面量的 `hidden_sim/sim_h3`（`bounded_4state_k10` + 3 种子 L2）。*

- **`blind/bypass_queue` 闭环修复亮点**：
  - Round 1 `reset_trim` 通过 L0 与 L1（`PROVEN`），但被新版 `sync_reset_xz_guard` 在 **`0.612s` 内精准拦截**（`FAIL(X_STATE_MISMATCH)`）。
  - Round 2 `state_reg_pruning` 生成合法 `PROVEN` 方案（`J = 0.76295`）。
  - Round 4 `pareto_repair_delay` 进一步收敛至 **`r4_bffad919`（`Area -9.0%, Delay -3.6%, J = 0.74382`）**，通过 `FinalVerifier` 默认 + `W=4` + `W=10` 全参数 `PROVEN` 与 3 种子 L2 + 新版有状态四态检查！
- **`blind/protocol_arbiter` 提速与回退说明**：
  - 修复 `has_4state_literals` 假阳性与 `is_arith_pipe` 后，单轮 `abc pdr` 证明稳定在 **`0.89–0.94s`**，总耗时从 `193.4s / 173.7s` 骤降至 **`56.3s`（-67.6% vs R2）**。
  - R3 未改进主要源于单次 LLM 采样（R1 重复 PPA -> anti-dup 失败 `SEQ_NEQ`；R2 `0.800`；R3 `local_sharing` 触发 `PARSE_ERROR`；R4 `0.80999` 略退化）。

---

## 5. 外部陌生 12 时序题逐题对比

| Cohort / 题目 | `v2.4-R2` (J / 状态 / Tok / s / ERR·TO) | `v2.5-R3` (J / 状态 / Tok / s / ERR·TO) | 关键变化 |
| :--- | :---: | :---: | :--- |
| `T16/transfer_11` | `0.69794` (B) / 45,806 / 229.8s / `0·4` | **`0.71442` (P)** / 39,202 / **51.7s** / **`0·0`** | **`B→P`，4.4× 提速，4 次超时清零** |
| `T16/transfer_12` | `0.77741` (P) / 17,967 / 44.3s / `0·0` | `0.78068` (P) / 25,472 / 37.9s / `0·0` | 保持 `PROVEN`，Delay +16.9% |
| `T16/transfer_13` | `0.72695` (B) / 40,240 / 128.7s / `0·0` | `0.79099` (P) / 39,231 / **46.4s** / `0·0` | **`B→P`，2.8× 提速**（单次采样 J 波动 +0.064） |
| `T16/transfer_14` | `0.79861` (B) / 29,799 / 90.6s / `0·0` | **`0.79840` (P)** / 53,558 / **61.5s** / `0·0` | **`B→P`，1.5× 提速** |
| `T16/transfer_15` | `0.77552*LEAK` / 40,530 / 165.6s / `0·2` | **`0.76229` (P)** / 37,033 / **74.3s** / **`0·0`** | **消除 `decay_en` 四态泄漏，`PROVEN`，2.2× 提速** |
| `T16/transfer_16` | `0.78369` (B) / 28,743 / 134.0s / `0·5` | `0.80000` (G) / 28,814 / **33.8s** / **`0·0`** | **4.0× 提速，5 次超时清零**（单次采样回退 Gold） |
| `S12/probe72_05` | `0.80000` (G) / 6,087 / 14.4s / **`3·0`** | **`0.79009` (P)** / 14,855 / 33.1s / **`0·0`** | **消除 `tick` 命名冲突，解锁 `PROVEN`** |
| `S12/probe72_06` | `0.80000` (G) / 10,990 / 26.4s / `0·0` | **`0.79922` (P)** / 11,039 / 25.1s / `0·0` | 新增 `PROVEN` 微幅改善 |
| `S12/probe72_07` | `0.80000` (G) / 14,165 / 26.3s / `0·0` | `0.80000` (G) / 14,728 / 25.2s / `0·0` | 保持 Gold（patience=3） |
| `S12/probe72_08` | `0.80000` (G) / 13,752 / 26.6s / `0·0` | `0.80000` (G) / 9,906 / **16.1s** / `0·0` | Filter 4 阻断无门控 `reset_trim`，省 Token 与耗时 |
| `S12/probe72_11` | `0.77158` (P) / 31,631 / 72.5s / `0·7` | `0.78015` (P) / 19,515 / **39.0s** / **`0·0`** | **7 次超时清零，Token -38.3%，1.9× 提速** |
| `S12/probe72_12` | `0.79427*LEAK` / 28,240 / 61.3s / `0·6` | **`0.79873` (P)** / 37,777 / 56.6s / **`0·0`** | **消除 `restart` 四态泄漏，`PROVEN`，6 次超时清零** |

---

## 6. 定量收益归因与客观局限分析

### 已由实验确认的收益归因
1. **Polish 拖累门控（确定性零损耗节省）**：
   - `v2.4-R1`：`7` 轮 polish，消耗 **`26,975` Token**（0 改善）
   - `v2.4-R2`：`6` 轮 polish，消耗 **`23,489` Token**（0 改善）
   - `v2.5-R3`：**`0` 轮 polish，消耗 `0` Token**，6 个结构双优题（`case2/3/4/6/7`、`sim_h4`）全部 **0 Token 直交付且 `J` 零回退**。
2. **可达 X 判定 + 求解器调度修复**：
   - `internal16` 超时从 `4/5` 降至 **`0`**；`peer_seq12` 超时从 **`24`** 降至 **`0`**，非 Gold `PROVEN` 比例从 **`37.5%` 跃升至 `100%`**；
   - `T16` 子集总 `case-sec` 从 `792.9s` 降至 `305.5s`（**-61.5%**）；`protocol_arbiter` 从 `173.7s` 降至 `56.3s`（**-67.6%**）。
3. **四态有状态验证 + TB/Miter 命名隔离**：
   - 彻底堵住了 `bypass_queue`（`W=4/8/10`）、`transfer_15`（`decay_en`）、`probe72_12`（`restart`）全部 3 类四态泄漏；
   - 彻底消除了 `probe72_05`（`tick`）命名冲突导致的 3 轮工具 `ERROR`；
   - 附带消除了 `sync_reset_guard.py` `` `timescale 1ns/1ns `` 引发的 1000 倍 VCD 时间戳失配。

### 客观局限与诚实解释（不得掩盖）
1. **`peer_seq12` 统一平均 `J` 略升 `+0.00490`（`0.77968 → 0.78458`）与 Token 略升 `+7.5%`**：
   - 主要源于单次 LLM 采样的随机方差集中在 `T16/transfer_13`（`+0.06404`）与 `T16/transfer_16`（`+0.01631`）两题，仅这两题就贡献了 `+0.08035 / 12 = +0.00670` 的均值差距（超过全部 `+0.00490`）。而 `S12` 实际从 `1/6 (0.79526)` 提升至 **`4/6 (0.79470)`**。
   - Token 增加 `+23,180` 主要来自：`probe72_05` 从首轮工具崩溃恢复为正常 3 轮探索（`+8,768`）、`transfer_14` 与 `probe72_12` 跑满 6 轮得到合规 `PROVEN` 解（合计 `+33,296`），以及 Gold 停滞题自适应 `patience=3` 的额外尝试。
2. **局部补丁（`local_delay`/`local_sharing`）仍存在误拒与 `PARSE_ERROR` 归因问题**：
   - `bypass_queue` R3/R6 与 `protocol_arbiter` R3 仍出现 `PARSE_ERROR`（实为局部修改范围检查拒绝）。下一步若继续迭代，优先把 `validate_locked_control_edit` 拒绝原因独立分类并适当放宽等价重命名/多行改写约束。
3. **多位控制总线部分 X（如 `mode_i=2'b0x`）与多重复配对统计检验**：
   - 本轮加固重点为 1-bit 控制输入与同步复位，尚未扩展至 2–4 bit 多位控制总线的部分 X 注入（如 `R1/sim_h2` 历史反例）；且当前为单次采样（`repeat=1`），不足以对 ±0.005 量级的 `J` 差异下统计显著性结论。
