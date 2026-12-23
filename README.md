# EDA-RTL-Agent

基于 **LangGraph + Yosys/ABC + SBY/EQY/Icarus Verilog + DeepSeek** 的全自动 Verilog RTL 优化与等价性验证闭环 Agent（当前版本：**v2.2 / `D` 组**）。

- **完整方案报告**：[docs/reports/大作业最终方案报告.md](docs/reports/大作业最终方案报告.md)
- **项目开发约定**：[AGENT.md](AGENT.md)
- **架构设计说明**：[docs/architecture_design.md](docs/architecture_design.md)
- **独立复核报告**：[docs/v22_independent_review.md](docs/v22_independent_review.md)

## 核心特性

- **统一综合评估口径**：Nangate45（`pdk/NangateOpenCellLibrary_typical.lib`，`set_driving_cell BUF_X1` / `set_load 10`），`synth + dfflibmap + abc -constr + stat + ltp -noff`。
- **14 节点 LangGraph 闭环状态机**：`InitAndAnalyze` → `BaselineSynthAndDiagnose` → `PlanAndBudgetGate` → `CandidateGenerator` → `L0Lint` → `L1Formal` → `L2Simulation` → `CounterexampleExtractor` / `PatchRepair` → `CandidateSynthAndDiagnose` → `EvaluateAndUpdatePool` → `StopController` → `FinalVerifier` → `ReportGenerator`。
- **零硬编码 RTLIL 位级算术底座**：支持恢复式比较—减法链（`shared_mux` / `shared_xor`）与同步/异步复位预求和流水线（`presum_reset` / `presum_trim` / `presum_blocks` / `presum_blocks_trim`），配合 LLM 正交探索与严格 `SEARCH/REPLACE` 局部修复。
- **七状态分层等价性验证金字塔**：不可逆 `FAIL` 优先裁决格，覆盖 L0 端口/参数默认值/网表红线、L1 组合 `&fraig -y` & 四态 SAT / 时序 `clk2fflogic` BMC & `smtbmc bitwuzla` / `abc pdr` / `boolector` 调度、L2 四阶段 `xorshift32` 自动 TB 与 5 项防假 `PASS` 活性自检，以及 `FinalVerifier` 逐名终审回滚。

## 核心实测结果（v2.2 `D` 组，`deepseek-flash`）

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

## 快速复现（WSL2 `Ubuntu-24.04`）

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
