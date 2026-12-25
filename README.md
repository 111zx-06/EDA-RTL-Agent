# EDA-RTL-Agent

基于 **LangGraph + Yosys/ABC + SBY/EQY/Icarus Verilog + DeepSeek** 的 Verilog RTL 自动优化与等价性验证 Agent。当前工作区版本为 **v2.3+XZ**，下方保留历史评测及 v2.2 的复现说明。

## v2.3+XZ 四态验证与同预算评测

[最新交互流程图与预期](docs/rtl-workflow-v23p.html) · [结论与四态反例](docs/v23p_xz_review.md) · [完整评测报告](docs/v23p_xz_evaluation_report.md) · [逐题复算](output/v23p_xz_review/deliveries.csv) · [波形摘要](output/v23p_xz_review/controls.json)

新版将单比特控制输入的 X/Z 检查加入搜索、终审和非默认参数复验。两版各有 17 份经过优化的时序交付。统一补测发现 v2.3 有 7 份与原始 RTL 不一致，新版 17 份均未发现差异。该测试覆盖有限周期和指定输入组合。

**公开题仍未通过验收。** 新版两轮平均 J 为 0.75057 和 0.74306，均高于 0.720 的目标，Token 均在上限内。全批 28 对原始交付中，v2.3 与新版的平均 J 分别为 0.74783 和 0.74894。若将补测失败项按原始 RTL 计分，两版分别为 0.76603 和 0.74894。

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
