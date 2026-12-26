# EDA-RTL-Agent

基于 **LangGraph + Yosys/ABC + SBY/EQY/Icarus Verilog + DeepSeek** 的 Verilog RTL 自动优化与等价性验证 Agent。当前工作区版本为 **v2.5-R3**（在 **v2.4-R1 / v2.4-R2** 基础上完成有状态四态验证加固与 `__rtlo_` TB/Miter 隔离及 `reset_trim` Filter 4、可达 X `has_4state_literals` 判定与求解调度及反例分类修复、自适应 patience 与 polish 拖累门控及工具异常遥测/中止），下方保留历史评测及 v2.2 的复现说明。

## v2.5-R3 四态加固、求解调度与自适应早停（2026-12-26）

[v2.5-R3 评测报告](docs/v25_r3_evaluation_report.md) · [16 题统一审计](output/v25_r3_review/audit.json) · [Peer12 时序审计](output/v25_r3_peer_seq_review/audit.json)

- **全 28 题零工具故障**：验证器 **`ERROR = 0`、`TIMEOUT = 0`**（对比 `v2.4-R2` 合计 `3 / 29`），统一四态终审 **`30/30 PASS`、`0 FAIL`**，离线回归测试累计 **`220`** 项资产。
- **内部 16 题回归（`¥0.7309`，`238.94s` wall）**：统一口径 **`15/16`** 改善、平均 **`J = 0.72595`**（优于 `R1` `0.72813` 与 `R2` `0.73452`），总 Token **`215,647`**（较 `R1` **`-27.4%`**）；其中 `public` **`8/8 PROVEN`**、**`J = 0.71151`**、**`48,088`** Tok（较 `R1` **`-43.0%`**）；`hidden_sim` **`4/4`**、`J = 0.71738`；`blind` **`3/4`**、`J = 0.76339`（`bypass_queue` 自动拦截 `reset_trim` 泄漏后自主生成全参数 `PROVEN` 解 **`0.74382`**）。
- **外部 12 陌生时序题（`¥1.1936`，`163.65s` wall）**：统一口径 **`9/12`** 改善（较 `R2` `6/12` **`+50%`**），非 Gold 无界 **`PROVEN`** 占比 **`9/9 (100%)`**（较 `R2` `3/8`），`case-sec` 降至 **`500.65s`**（**`-50.9%`**），`probe72_05` / `transfer_15` / `probe72_12` 全部转为四态合规 `PROVEN` 交付。

## v2.4-R2 延时回收与陌生时序题冷跑（2026-12-26）

[v2.4-R2 评测报告](docs/v24_r2_evaluation_report.md) · [16 题审计](output/v24_r2_review/audit.json) · [Peer12 时序审计](output/v24_r2_peer_seq_review/audit.json) · [v2.4-R1 报告](docs/v24_r1_evaluation_report.md)

- **16 题回归（`output/v24_r2_live`，`¥0.7868`，`20/20` 独立审计零失败）**：`blind` 均值降至 **`0.75125`**（`4/4` 改善，Token **`-28.8%`**），其中 `pipeline_arithmetic` 经 `mux_addsub_csa2` 从 `0.79785 / 31,387 Tok` 降至 **`0.76203 / 11,297 Tok`**（延时从 `+14.20%` 转为 **`-11.35%`**）；`sim_h1` 实现 **0 LLM Token** 直达 **`0.64043`**；`opcode_mac` 保持 **`0.74772`**（Token **`5,783`**）。总 Token 从 `297,232` 降至 **`220,000`（`-26.0%`）**。公开题 6/8 逐位一致（`case5/8` 因单轮随机波动早停回退 Gold，`6/8`、`J=0.71660`、`69.5k` Token）。
- **12 道陌生时序题冷跑（`benchmarks/peer_rtl28`，`¥1.0784`，`7/7` `control_xz` 零失败）**：**`8/12` 优于 Gold、`0` 负收益、`0` 报错/超时**，平均 **`J = 0.77716`**、**`G = +2.855%`**（其中 `T16` 高有效 `rst` 时序 **`6/6` 全破基线**，平均 `J = 0.76002`、`G = +4.998%`），较历史 `onlineD @ 3e93790`（同 12 题 `defined_g = +1.413%`、`374,209` Tok）收益翻倍且 Token 降 **`-17.7%`**。

## v2.4-R1 单臂在线回归与工程加固（2026-12-26）

[v2.4-R1 评测报告](docs/v24_r1_evaluation_report.md) · [独立审计 JSON](output/v24_r1_review/audit.json) · [Peer28 分析报告](docs/peer_rtl28_analysis.md) · [Step 3 A/B 审计](docs/v23p_step3_ab_review.md)

**16/16 全部优于原始 RTL，全批均值刷新至 `J = 0.72339`，公开集继续通过三重验收，独立四态审计 `23/23` 零失败。** 固定 `deepseek-flash`（`reasoning_effort=none`、`use_cache=False`、`agent_variant=D`、`init_beam_k=2`、`ENABLE_PARENT_SAMPLING=0`），实际结算 **`¥1.0295 / ¥3.50`**，墙钟 **`353.78s`**，全量离线测试 **`187/187`** 通过。

| 测试集 | `v2.4-R1` 改善 | `v2.4-R1` 平均 J | `step3_ab OFF` J | `ΔJ` vs `OFF` | `v2.4-R1` Token (vs `OFF`) | 独立审计 |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| 公开 8 题 (`public`) | **8/8** | **`0.70982`** | 0.71405 | `-0.00423` | **`84,409`** (`+5.7%`) | 0 失败 |
| 自建模拟 4 题 (`hidden_sim`) | **4/4** | **`0.72058`** | 0.75285 | **`-0.03227`** | **`48,102`** (**`-42.8%`**) | 0 失败 |
| 自建盲测 4 题 (`blind`) | **4/4** | **`0.75331`** | 0.76858 | **`-0.01527`** | **`164,721`** (**`-21.9%`**) | 0 失败 |
| **合计（16 题）** | **16/16** | **`0.72339`** | 0.73738 | **`-0.01399`** | **`297,232`** (**`-20.7%`**) | **`23/23` ✓** |

- **M2 组合结构在线兑现**：`sim_h1` 经 `mux_addsub + reset_trim → critical_path_polish` 降至 **`J = 0.63843`**（仅 1 次 LLM 调用 / `3,682` Token，面积 `-22.32%`、延时 `-16.66%`）；`opcode_mac` 降至 **`0.74772`**（`22,062` Token）；`pipeline_arithmetic` 首次破基线（**`0.79785`**，`PROVEN + alt[PROVEN,PROVEN]`）。
- **验证口径与外部对照**：系统默认守住第 1 层（内部 X/四态）与第 2 层（1-bit 控制口 `control_xz` / `case2` `l1_comb_xprop`），**不对纯二值数据总线强行注 X/Z** 以避免错杀合法算术优化。在外部 28 题对照集 [`benchmarks/peer_rtl28/`](benchmarks/peer_rtl28/manifest.json) 上，0-Token 探针 `analyze_rtl` 与 `run_synthesis` **28/28** 全过；历史 `onlineD @ 3e93790` 在 0/1 二值口径下已达 `defined_g = +7.337%`（对比同行 `onlineH +2.174%`）。

## v2.3+ P1 v2 配对评测（公开题首次双轮全通过）

[总结评估](docs/v23p_p1v2_review.md) · [完整配对报告](docs/v23p_p1v2_evaluation_report.md) · [28 组配对](output/v23p_live_p1v2/pairs.csv) · [四态摘要](output/v23p_p1v2_review/controls.json)

公开集两轮首次全部通过三重验收：`8/8` 改善、**`J = 0.70950 / 0.71236`**（≤ `0.720`）、**`Token = 92,719 / 95,062`**（≤ `145,000`），独立四态与 `xprop` 复核 **`76/76` 零失败**，补丁截断率连续两批 **`0.0%`**。全批 28 对原始交付 `V23P` 平均 `J = 0.73356`（vs 冻结 `V23` `0.75024`；统一回退不合格交付后 `0.73356 vs 0.77411`）。

## v2.3+XZ 历史评测

[最新交互流程图与预期](docs/rtl-workflow-v23p.html) · [结论与四态反例](docs/v23p_xz_review.md) · [完整评测报告](docs/v23p_xz_evaluation_report.md) · [逐题复算](output/v23p_xz_review/deliveries.csv) · [波形摘要](output/v23p_xz_review/controls.json)

将单比特控制输入的 X/Z 检查加入搜索、终审和非默认参数复验后，统一补测 17 份时序交付零差异（历史 v2.3 有 7 份不一致）；该批公开两轮平均 J 为 0.75057 和 0.74306（后续已在 P1 v2 与 v2.4-R1 达标）。

## v2.3 配对评测（2026-12-24）

[评测报告](docs/v23_evaluation_report.md) · [独立复核](docs/v23_independent_review.md) · [28 组配对数据](output/v23_live_paired/pairs.csv) · [56 份交付复算表](output/v23_review/deliveries.csv)

**公开题两轮均有 8/8 优于原始 RTL，但平均 J 未达标。** 相比同批 v2.2 D，v2.3 在公开题上合计少用 **40.93%** 的 Token，累计耗时减少 **23.60%**。两轮平均 J 分别为 0.74755 和 0.73068，均高于 0.720 的目标。16 组直接比较中，v2.3 有 5 胜、5 平、6 负。

| 测试集 | 轮数 | D 优于原版 | v2.3 优于原版 | D 平均 J | v2.3 平均 J | D 总 Token | v2.3 总 Token |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| [公开 8 题](output/v23_live_paired/public) | 2 | 14/16 | 16/16 | 0.73388 | 0.73912 | 415,115 | 245,217 |
| [自建模拟 4 题](output/v23_live_paired/hidden_sim) | 2 | 5/8 | 8/8 | 0.76219 | 0.74277 | 262,292 | 175,694 |
| [自建盲测 4 题](output/v23_live_paired/blind) | 1 | 2/4 | 3/4 | 0.76814 | 0.76766 | 208,348 | 199,828 |

每题每轮等权，`J = 0.5 × 面积比 + 0.3 × 延时比`，越低越好。原始 RTL（Gold）的 J 为 0.80000。模拟集和盲测集均为自建电路。两版合计发出 357 次 `deepseek-flash` 请求，按[用量账本](output/v23_live_paired/calls.jsonl)估算费用约 ¥5.50。

**验证范围**　公开题 16 份 v2.3 交付均通过原定检查。补充[复位测试](output/v23_review/reset_probe.json)发现，首轮 `case6` 在 `Rst=X/Z` 时与原版行为不同。`sim_h3` 两轮终审仅通过仿真，补测通过了 12 步有界检查。表中保留原批次成绩。

## v2.2 源码与文档

[完整方案报告](docs/reports/大作业最终方案报告.md) · [项目开发约定](AGENT.md) · [架构设计](docs/architecture_design.md) · [独立复核](docs/v22_independent_review.md)

### 核心特性

- **统一综合评估口径**：Nangate45（`pdk/NangateOpenCellLibrary_typical.lib`，`set_driving_cell BUF_X1` / `set_load 10`），`synth + dfflibmap + abc -constr + stat + ltp -noff`。
- **14 节点 LangGraph 闭环状态机**：`InitAndAnalyze` → `BaselineSynthAndDiagnose` → `PlanAndBudgetGate` → `CandidateGenerator` → `L0Lint` → `L1Formal` → `L2Simulation` → `CounterexampleExtractor` / `PatchRepair` → `CandidateSynthAndDiagnose` → `EvaluateAndUpdatePool` → `StopController` → `FinalVerifier` → `ReportGenerator`。
- **零硬编码 RTLIL 位级算术底座**：支持恢复式比较—减法链（`shared_mux` / `shared_xor`）与同步/异步复位预求和流水线（`presum_reset` / `presum_trim` / `presum_blocks` / `presum_blocks_trim`），配合 LLM 正交探索与严格 `SEARCH/REPLACE` 局部修复。
- **七状态分层等价性验证金字塔**：不可逆 `FAIL` 优先裁决格，覆盖 L0 端口/参数默认值/网表红线、L1 组合 `&fraig -y` & 四态 SAT / 时序 `clk2fflogic` BMC & `smtbmc bitwuzla` / `abc pdr` / `boolector` 调度、L2 四阶段 `xorshift32` 自动 TB 与 5 项防假 `PASS` 活性自检，以及 `FinalVerifier` 逐名终审回滚。

### 历史实测结果（v2.2 `D` 组，`deepseek-flash`）

代理目标：`J = 0.5 × (Area / Base_Area) + 0.3 × (Delay / Base_Delay)`（Gold 基线恒为 `0.80000`，越低越优；**未纳入 Token 与耗时**，非官方课程分数）。

| 实验批次 | 测试集 | 破基线 / 合规 | 平均 `J` | 平均面积 Δ | 平均延时 Δ | 平均 LTP Δ | 总 Token | 耗时 | 估算费用 |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `v22_live_full_ad_r1` (`D`) | 公开 8 题 | **6/8** / 8/8 | **0.73321** | -7.00% (总 -12.83%) | -10.60% | -8.48% | 211,574 | 505.51s | ¥0.7406 |
| `v22_live_full_ad_r1` (`D`) | 自建模拟隐藏 4 题\* | **2/4** / 4/4 | **0.77162** | -1.76% (总 -1.14%) | -6.53% | +0.35% | 121,361 | 287.05s | ¥0.4430 |
| `v22_live_c4_c7` (`D`, `r=3`) | `case4` / `case7` | **6/6** (零方差) | **0.69810 / 0.63784** | -17.94% / -17.84% | -4.06% / -24.32% | -7.46% / -44.44% | 173,665 | 526.4s | ¥0.6378 |

> \* `sim_h1`–`sim_h4` 为自建无预置 TB 时序模拟电路（66–107 行、9–11 端口），**非课程官方 hidden case**。

## 目录结构

```text
├── AGENT.md                  # 开发约定与工程铁律
├── benchmarks/               # 公开 8 题 Gold RTL 与双轨验证套件（轨道 A 形式化 / 轨道 B 增强 TB）
├── pdk/                      # Nangate45 标准单元工艺库
├── src/                      # Agent 核心源码（workflow / optimizer / verifier / synthesis / utils）
├── scripts/                  # 统一评测脚本 unified_eval.py 与消融矩阵 v22_matrix.py
├── tests/                    # 52 项离线回归测试（pytest）
├── docs/                     # 架构设计、基线指标、评测分析与最终方案报告
├── output/                   # 归档的关键结果摘要（JSON / Markdown / CSV / optimized.v，已忽略 .vcd/.log/网表转储）
└── outputs/                  # 历史实验对比表（CSV / XLSX）
```

## v2.2 快速复现（WSL2 `Ubuntu-24.04`）

```bash
source ~/eda-venv/bin/activate
unset VERILATOR_BIN

# 1. 全量 0-Token 离线回归测试（52/52）
python -m pytest tests/

# 2. 0-Token 确定性微架构优化验证（不调用 LLM API）
python -m src.main --case case4 --structures-only --out output/repro_v22_c4
python -m src.main --case case7 --structures-only --out output/repro_v22_c7

# 3. 预览消融矩阵计划
python scripts/v22_matrix.py --mode plan --variants ABCD --cases case4 case7 --repeats 3 --out output/repro_plan
```

## 环境与隐私说明

- 使用真实 LLM 运行前请自行创建本地 `.env`（已加入 `.gitignore`，切勿提交任何 API Key），配置 `DEEPSEEK_API_KEY`、`DEEPSEEK_MODEL=deepseek-flash` 等变量。
- 第三方只读参考仓库 `references/`、大体积波形/日志/中间网表转储及本地缓存 `.cache/` 均已通过 `.gitignore` 排除。
