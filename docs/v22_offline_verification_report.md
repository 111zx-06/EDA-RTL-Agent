# RTL 自动优化 Agent v2.2 零 Token 离线验证报告

> 生成日期：2026-12-23
> 环境：WSL `Ubuntu-24.04`、`~/eda-venv`（Python 3.12.3、pytest 9.2.0）、Yosys / ABC / Icarus Verilog / SBY / EQY / Bitwuzla / Boolector
> 工艺库与指标：Nangate45（`BUF_X1` / `load 10`），`J = 0.5 * Area / Base_Area + 0.3 * Delay / Base_Delay`（Gold 基线为 `0.80000`，越低越好）
> 口径声明：本报告仅记录**阶段一（零 Token 离线验证）**实测结果。`MockLLMClient` 报告中的 `tokens` 与 `estimated_cny` 为模拟账本数值，**实际 DeepSeek API 调用次数为 0、真实费用为 ¥0.00**。离线/确定性结构结果、人工优化对照基线及后续阶段二真实 LLM 实验必须严格分开统计。

---

## 一、v2.2 架构升级与变更文件清单

本次工作在 Codex 完成前半程的基础上，补齐剩余模块、修复形式化验证超时并完成全量零 Token 回归。所有 `src/` 生产代码均已通过 `test_zero_hardcoding_in_src` 检查（零 `case1..8`、`sim_h1..4` 或公开题模块名硬编码）。

### 1.1 续做阶段关键修复与增强

| 任务域 | 修改文件 | 关键变更 |
| :--- | :--- | :--- |
| `shared_xor` 形式化超时修复（T3） | `src/optimizer/structures.py` | 向量化 `_restore_function(w, strict, xor)` 中的 `p_or`、`p_eq`、`g0`、`gt_c`、`eq_p`、`c_sub`（非严格比较省略 `eq_p`），并将 `wire [w-1:0] rtlo_nb = ~<divisor>;` 外提到各阶段调用之前（在 `endmodule` 前赋值），消除重复取反与标量循环。`case4` 终审 `sby` 由 90s 超时回退降至总耗时 `55.49s`（`sby:PASS`、`J=0.69810`）。 |
| 补丁解析错误分类隔离（T1.1） | `src/utils/schemas.py`, `src/optimizer/patcher.py`, `src/workflow/graph.py` | 在 `FailureClass` 新增 `PATCH_PARSE_ERROR` 与 `PATCH_APPLY_FAIL`；在 `patcher.py` 新增 `parse_search_replace_strict` 返回 `"NONE"` / `"NO_BLOCKS"` / `"PATCH_PARSE_ERROR"`；在 `node_patch_repair` 中遇非法补丁标记直接记录 `PATCH_PARSE_ERROR`，禁止回退到 `extract_verilog_block`。 |
| 非默认参数探测与缓存（T1.2） | `src/verifier/l0_lint.py`, `src/workflow/final_verifier.py`, `src/workflow/graph.py` | `probe_parameter_set` 中 `iverilog` 增加 `"-Wall"`；`prepare_parameter_checks` 新增 `cache: ResultCache | None = None`（键包含 `profile.rtl_hash`、`profile.top`、`cfg.agent_variant`、`"v22_p1"`，命中缓存仍写出 `coverage.json`），并由 `node_baseline_synth` 传入。 |
| 同步复位流水线泛化与窄位宽保护（T4） | `src/utils/arithmetic.py`, `src/optimizer/structures.py` | `_presum` 同时支持异步复位（`$adff`）与同步复位（`$sdff` 及 `analyze_rtl` 未跑 `opt_dff` 时生成的 `$dff` + 外层复位 `$mux`），并支持内联位宽线网切片声明（`wire [W-1:0] a1 = ...;`）；代码生成端同步复位输出 `always @({clock})`，分块加/递增逻辑包裹 `generate if (rtlo_W >= 6)` 防止缩参产生负切片。 |
| 形式化引擎调度与 Tier-2 证明升级（T5） | `src/verifier/l1_formal.py`, `src/workflow/graph.py` | `SubcheckResult.extra` 记录 `engine`、`mode`、`depth`；变体 `D` 下算术流水线（`presum` 或非四态 `ff_bit_count >= 64`）调度顺序为 `smtbmc bitwuzla prove (15s)` → `abc pdr prove` → `smtbmc boolector prove (12s)` → `smtbmc bitwuzla bmc`；非算术流水时序优先 `abc pdr prove` → `smtbmc bitwuzla prove (12s)` → `bmc`。新增 `upgrade_bounded_proof(...)`，在 `node_candidate_synth` 对高收益 `BOUNDED_PASS` 候选（`score_j < best_tier1_j - 0.015`）先尝试升级证明，并严格保留 `FAIL` 否决权。 |
| 预算救援与阈值边界（T7） | `src/workflow/budget.py` | `repair_threshold` 增加 `limit <= 0` 防护（返回 `""`）；`can_rescue` 支持在软停止且 `round_idx < max_rounds` 时，对任意未修复的 Pareto 锚点（含跨轮旧锚点）每题执行一次救援修复。 |
| 扩展离线回归测试 | `tests/test_v22_structures.py` | 新增 4 项测试（补丁错误分类与路由、同步复位可变位宽流水线、缩参窄位宽保护与 L2 仿真、`upgrade_bounded_proof` 升级与否决），并扩展 `test_safe_planning_and_rescue`（共 16 项）。 |

### 1.2 v2.2 完整变更文件列表（含 Codex 前半程与本次续做）

**新增模块 / 脚本 / 测试**：
- `src/utils/arithmetic.py`（11,212 B）：RTLIL 位级结构识别器（`_restore`、`_presum`）。
- `src/optimizer/structures.py`（11,485 B）：确定性微架构生成器（`shared_mux`、`shared_xor`、`presum_reset`、`presum_trim`、`presum_blocks`、`presum_blocks_trim`）及 `plan_messages` / `read_plan`。
- `scripts/v22_matrix.py`（9,695 B）：成对消融矩阵运行器（支持 `plan` / `mock` / `live` 与 `A/B/C/D` 变体隔离）。
- `tests/test_v22_structures.py`（18,309 B）：v2.2 专项离线回归测试（16 项）。

**修改的生产文件**：
- `src/utils/schemas.py`、`src/utils/config.py`、`src/utils/rtl_analyzer.py`、`src/utils/report_writer.py`
- `src/synthesis/bottleneck.py`、`src/synthesis/param_sweep.py`
- `src/optimizer/patcher.py`、`src/optimizer/playbook.py`、`src/optimizer/strategy.py`
- `src/verifier/l0_lint.py`、`src/verifier/l1_formal.py`、`src/verifier/l2_sim.py`、`src/verifier/pipeline.py`、`src/verifier/counterexample.py`
- `src/workflow/budget.py`、`src/workflow/final_verifier.py`、`src/workflow/graph.py`、`src/workflow/state.py`
- `src/main.py`

> 注：`benchmarks/public/`、`references/` 及 `output/v22_baseline/`（用于矩阵 `A` 组 v2.1 对照快照）均保持未修改。

---

## 二、零 Token pytest 回归结果（52/52 通过）

所有 8 个测试文件均在 WSL `~/eda-venv` 中实测通过：

| 测试文件 | 通过数 | 备注 |
| :--- | :---: | :--- |
| `tests/test_v22_structures.py` | 16 / 16 | 耗时 `28.19s`，覆盖补丁状态机/错误分类、参数探测、同步/异步流水线、窄位宽保护、证明升级与预算救援 |
| `tests/test_agent_v2_upgrades.py` | 7 / 7 | 含 `test_zero_hardcoding_in_src`（确认 `src/` 零题号与公开模块名硬编码） |
| `tests/test_m0_unified_eval.py` | 6 / 6 | 与上组及 `m1`/`m3` 合计 20/20（`99.46s`） |
| `tests/test_m1_analysis_synth.py` | 2 / 2 | 分析与综合流程回归 |
| `tests/test_m3_workflow_mock.py` | 5 / 5 | Mock 工作流闭环回归 |
| `tests/test_m2_verifier.py` | 7 / 7 | 含公开题 Gold 自检、冻结时钟/复位卡死防伪 PASS、非默认参数与四态篡改拦截 |
| `tests/test_m4_hidden_generalization.py` | 3 / 3 | 8 个注入缺陷全部拦截、4/4 模拟隐藏题 Gold 自检、未知时序题 Mock 闭环 |
| `tests/test_p0_p1_regressions.py` | 6 / 6 | 5 项在 `task-280` 一次通过；`test_p1_6_bounded_pass_resets_no_improve_streak` 在并行争抢 CPU 时触发 25s 超时（已诊断），空闲 WSL 单跑通过（`33.93s`） |
| **合计** | **52 / 52** | **0 失败** |

### 关于 `test_p1_6_bounded_pass_resets_no_improve_streak` 并行抖动诊断

- `benchmarks/public/case6/rtl.v`（`LIFObuffer`）含 `dataOut = 4'hx;`（`has_4state_literals = True`），走的是未改动的 `needs_4state_seq` 分支（`l1_seq_4state_bmc`，`steps=10`，`timeout=25s`）。
- 诊断脚本实测单跑耗时：`l0_lint PROVEN (15.298s)`、`l1_seq_4state_bmc BOUNDED_PASS (20.891s)`、`l2_sim SIM_PASS (0.395s)`，综合判定 **`BOUNDED_PASS`**（`bounded_4state_k10+sim_4state_seed_deadbeef`）。
- 与 `v22_matrix.py` 并行抢占 WSL CPU 时，`l1_seq_4state_bmc` 越过 `25s` 上限并按设计安全降级为 `SIM_PASS(POOL)`，导致未重置 `no_improve_streak`；在空闲 WSL 单独重跑后 **PASS（`33.93s`）**。

---

## 三、零 Token 确定性结构生成与 Mock 消融矩阵结果

### 3.1 `--structures-only` 专项验证（真实 API Token = 0，真实费用 = ¥0.00）

| 题目 | 输出报告 | Area (µm²) | Delay (ps) | LTP | Proxy Score `J` | 相对 Gold | 状态与证明范围 | 耗时 |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :--- | :---: |
| `case4` (`div_16bit`) | `output/v22_verify_c4/case4/report.md` | 689.738（-17.94%） | 2662.54（-4.06%） | 62（-7.46%） | **`0.69810`** | **-12.74%** | `PASS (PROVEN)` · `unified_eval(sby:PASS, yosys_extra:PASS; unified:PASS, official:PASS)` | `55.49s` |
| `case7` (`verified_adder_64bit`) | `output/v22_verify_c7/case7/report.md` | 2052.988（-17.84%） | 440.24（-24.32%） | 10（-44.44%） | **`0.63784`** | **-20.27%** | `PASS (PROVEN)` · `unified_eval(sby:PASS; unified:PASS, official:PASS) + alt[PROVEN,PROVEN]` | `91.96s` |

迭代轨迹验证：
- **`case4`**：Round 1 `shared_mux`（`J=0.7615`, `PROVEN`）→ Round 2 `shared_xor`（`J=0.6981`, `PROVEN`）。
- **`case7`**：Round 1 `presum_reset`（`J=0.7055`）→ Round 2 `presum_trim`（`J=0.6734`）→ Round 3 `presum_blocks`（`J=0.6699`）→ Round 4 `presum_blocks_trim`（`J=0.6378`）。
- **`case7` 非默认参数覆盖**：`{'DATA_WIDTH': 80, 'STG_WIDTH': 20}` 与 `{'DATA_WIDTH': 72, 'STG_WIDTH': 16}` 均为 `valid` 且终审 `PROVEN`（`2state_post_reset_unbounded+bounded_4state_k4`）；`(32, 8)` 检出反向切片、`(56, 16)` 与 `(64, 18)` 检出越界读取，均标为 `invalid`；`(64, 14)` 标为 `unverified`。

> 对比说明（仅作研究参考，不计作自主 LLM 成绩）：人工对照基线为 `case4` `J=0.69810`、`case7` `J=0.63656`；本表成绩来自 v2.2 通用确定性结构识别与代码生成器（无题号硬编码、无 LLM 参与）。

### 3.2 `scripts/v22_matrix.py --mode mock` 离线矩阵（8/8 完成，退出码 `0`）

输出文件：`output/v22_offline_mock_check/results.json`（`MockLLMClient` 模拟回显 Gold RTL，故 `B` 组无结构生成器时全部回落 Gold；`D` 组验证结构识别、终审及未知电路安全回退链路）。

| 套件 / 题目 | 变体 `B` `J` | 变体 `B` 耗时 | 变体 `D` `J` | 变体 `D` 耗时 | 变体 `D` 终审范围 |
| :--- | :---: | :---: | :---: | :---: | :--- |
| `public/case4` | `0.80000` (gold) | `1.634s` | **`0.69810`** (1/1 pass) | `65.600s` | `unified_eval(sby:PASS, yosys_extra:PASS; unified:PASS, official:PASS)` |
| `public/case7` | `0.80000` (gold) | `10.797s` | **`0.63784`** (1/1 pass) | `114.282s` | `unified_eval(sby:PASS; unified:PASS, official:PASS) + alt[PROVEN,PROVEN]` |
| `hidden_sim/sim_h1` | `0.80000` (gold) | `206.066s` | `0.80000` (gold) | `301.205s` | `gold_baseline` |
| `hidden_sim/sim_h4` | `0.80000` (gold) | `168.119s` | `0.80000` (gold) | `171.485s` | `gold_baseline` |

- `public` 组均分：变体 `B` = `0.80000`，变体 `D` = **`0.66797`**（`2/2` 通过 `FinalVerifier`，零失败）。
- `hidden_sim` 组均分：变体 `B` = `0.80000`，变体 `D` = `0.80000`（`0` 误改、`0` 异常中断）。
- 账本说明：`results.json` 中 `estimated_cny: 0.631254` 为 `MockLLMClient` 按模拟 Token 数计算的估算值，**真实 API 消耗为 0 Token / ¥0.00**。
- 性能观察：`v22_matrix.py` 默认关闭缓存（`cfg.use_cache = False`），`sim_h1` 等参数化时序电路每次需对多组非默认参数执行 Gold-vs-Gold 形式化自检，因此单任务耗时约 `168s–301s`。

---

## 四、三口径成绩严格隔离汇总

| 口径 | `case4` `J` | `case7` `J` | 真实 API 花费 | 说明 |
| :--- | :---: | :---: | :---: | :--- |
| 历史 v2.1 真实 Agent 交付基线 | `0.80000` | `0.80000` | 已发生（两题 369,773 Token） | 连续四批未取得有效优化 |
| 人工优化对照（研究参考） | `0.69810` | `0.63656` | — | 不允许直接作为 Agent 输出模板 |
| **v2.2 零 Token 确定性结构 / Mock（本报告）** | **`0.69810`** | **`0.63784`** | **¥0.00** | 阶段一离线验证通过（`PROVEN`） |
| v2.2 真实 LLM 自主消融（阶段二） | *未执行* | *未执行* | *待用户确认* | 需先确认 `.env` DeepSeek Key 与余额预算 |

---

## 五、阶段二与阶段三实测就绪清单（未执行）

### 5.1 前置检查

1. 确认 `.env` 中 `DEEPSEEK_API_KEY`、`DEEPSEEK_MODEL` 及账户余额充足。
2. 建议先以 `--mode plan` 预览任务队列，不产生任何 API 费用。
3. 执行真实实验时避免并行占用 WSL CPU，以防止 `case6` 等 4-state 有界证明接近 `25s` 阈值发生超时降级。

### 5.2 推荐执行命令（在 WSL `~/eda-venv` 中运行）

**阶段二：`case4` / `case7` 真实模型消融实验（A/B/C/D × 3 次重复 = 24 个任务）**

```bash
# 先预览计划（零费用）
python scripts/v22_matrix.py --mode plan --variants ABCD --cases case4 case7 --repeats 3 --out output/v22_live_c4_c7_plan

# 用户确认预算后执行（请按实际预算调整 --max-cost-cny）
python scripts/v22_matrix.py --mode live --variants ABCD --cases case4 case7 --repeats 3 --max-cost-cny 15.0 --out output/v22_live_c4_c7
```

- 建议可选开启 `--model-plans` 单独对照结构化微架构规划协作路径（T8）。
- 预计耗时：按单任务 1–4 分钟估算，24 任务约 30–90 分钟（视 API 响应与求解耗时而定）。

**阶段三：全量回归（公开 8 题 + 模拟隐藏 4 题）**

```bash
# 仅在阶段二通过后执行
python scripts/v22_matrix.py --mode live --variants AD --repeats 1 --max-cost-cny 20.0 --out output/v22_live_full_r1
```

### 5.3 当前已知边界与后续关注点

- `case6`（`LIFObuffer`）4-state 有界证明在单核满载下接近 `l1_formal_timeout_s = 25s`；阶段三全量回归时建议串行执行，或视需要评估是否单独调优 4-state 超时余量。
- `sim_h1` / `sim_h4` 等未命中现有算术识别器的电路仍走通用 LLM 自由改写路径，其在真实模型下的收益与稳定性需通过阶段三验证。
- 公开题整体平均 `J`（如 `case3`、`case6` 改善稳定性）尚未在阶段二/三实测。
