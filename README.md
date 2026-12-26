# EDA-RTL-Agent

基于 **LangGraph + Yosys/ABC + SBY/EQY/Icarus Verilog + DeepSeek** 的 Verilog RTL 自动优化与等价性验证 Agent。当前选定最优版本为 **`v2.5-R3`**（统一口径下全 28 题验证器 **`ERROR = 0`、`TIMEOUT = 0`**、独立四态终审 **`30/30 PASS`**，公开 8 题 **`8/8 PROVEN`**）。

[v2.5-R3 评测报告](docs/v25_r3_evaluation_report.md) · [16 题统一审计](output/v25_r3_review/audit.json) · [Peer12 时序审计](output/v25_r3_peer_seq_review/audit.json) · [完整方案报告](docs/reports/大作业最终方案报告.md) · [项目开发约定](AGENT.md) · [架构设计](docs/architecture_design.md)

## v2.5-R3 评测结果（当前选定最优版本）

### 公开 8 题面积与延时优化明细（8/8 PROVEN）

口径：Nangate45，`abc -constr`（`BUF_X1` / `load 10`）；负值表示下降（优化）。数据源：[`output/v25_r3_live/results.json`](output/v25_r3_live/results.json) 及各题 `summary.json`。

| Case | 顶层模块 | 类型 | 面积 原 → 优 (µm²) | 面积 Δ | 延时 原 → 优 (ps) | 延时 Δ | LTP 原 → 优 | `J` | Token | 耗时 (s) |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | ---: | ---: |
| `case1` | `barrel_shifter` | 组合 | 45.752 → **43.624** | -4.65% | 213.25 → **214.26** | +0.47% | 5 → 5 | 0.77817 | 13,505 | 22.23 |
| `case2` | `fp_rounding` | 组合 | 115.178 → **104.272** | -9.47% | 781.59 → **466.73** | -40.28% | 12 → 7 | 0.63180 | 0 | 13.69 |
| `case3` | `fixed_point_subtractor` | 组合 | 518.966 → **449.008** | -13.48% | 995.16 → **878.32** | -11.74% | 32 → 20 | 0.69738 | 0 | 15.72 |
| `case4` | `div_16bit` | 组合 | 840.560 → **689.738** | -17.94% | 2775.26 → **2662.54** | -4.06% | 67 → 62 | 0.69810 | 0 | 29.21 |
| `case5` | `verified_accu` | 时序 | 172.634 → **168.644** | -2.31% | 361.95 → **344.13** | -4.92% | 10 → 10 | 0.77367 | 15,226 | 31.14 |
| `case6` | `LIFObuffer` | 时序 | 256.158 → **244.720** | -4.47% | 304.14 → **214.30** | -29.54% | 6 → 6 | 0.68906 | 0 | 37.68 |
| `case7` | `verified_adder_64bit` | 时序 | 2498.804 → **2058.840** | -17.61% | 581.70 → **438.89** | -24.55% | 18 → 10 | 0.63831 | 0 | 37.06 |
| `case8` | `verified_radix2_div` | 时序 | 445.018 → **443.422** | -0.36% | 476.51 → **456.45** | -4.21% | 11 → 12 | 0.78558 | 19,357 | 29.10 |
| **合计（总量）** | **8/8 改善** | — | **4893.070 → 4202.268** | **-14.12%** | **6489.56 → 5675.62** | **-12.54%** | **161 → 132 (-18.01%)** | — | **48,088** | **215.82** |
| **均值（逐题等权）** | — | — | **611.634 → 525.284** | **-8.79%** | **811.20 → 709.45** | **-14.85%** | **-15.25%** | **0.71151** | **6,011** | **26.98** |

> 分类均值：**组合 4 题（`case1–4`）** 面积 **-11.39%**、延时 **-13.90%**（`J = 0.70136`，`13,505` Tok）；**时序 4 题（`case5–8`）** 面积 **-6.19%**、延时 **-15.80%**（`J = 0.72165`，`34,583` Tok）。`J = 0.5 × (Area / Base_Area) + 0.3 × (Delay / Base_Delay)`（Gold 恒为 `0.80000`，越低越优；未纳入 Token 与耗时）。

### 全量测试集汇总（内部 16 题 + 外部陌生时序 12 题）

固定配置：`deepseek-flash`、`reasoning_effort=none`、`use_cache=False`、`agent_variant=D`、`init_beam_k=2`、`ENABLE_PARENT_SAMPLING=0`。

| 测试集 | 改善数 | 非 Gold `PROVEN` | 平均 `J` | 总 Token | 耗时 | 估算费用 | 四态审计 | `ERR / TO` |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| 公开 8 题 (`public`) | **8/8** | 8/8 | **`0.71151`** | 48,088 | 215.8s | ¥0.1690 | `9/9 PASS` | `0 / 0` |
| 自建模拟 4 题 (`hidden_sim`)\* | **4/4** | 3/4 | **`0.71738`** | 47,107 | 241.6s | — | PASS | `0 / 0` |
| 自建盲测 4 题 (`blind`)\* | **3/4** | 3/3 | **`0.76339`** | 120,452 | 191.1s | — | PASS | `0 / 0` |
| **内部 16 题合计** | **15/16** | **14/15** | **`0.72595`** | **215,647** | `648.57s` case / `238.94s` wall | **¥0.7309** | **`22/22 PASS`** | **`0 / 0`** |
| **外部陌生时序 12 题 (`peer_seq12`)** | **9/12** | **9/9 (100%)** | **`0.78458`** | **331,130** | `500.65s` case / `163.65s` wall | **¥1.1936** | **`8/8 PASS`** | **`0 / 0`** |

> \* `hidden_sim` 与 `blind` 为自建无预置 TB 时序测试集，非课程官方 hidden case。历史迭代报告均归档在 [`docs/`](docs/) 目录下。

## 核心架构与特性

- **统一综合评估口径**：Nangate45（`pdk/NangateOpenCellLibrary_typical.lib`，`set_driving_cell BUF_X1` / `set_load 10`），`synth + dfflibmap + abc -constr + stat + ltp -noff`。
- **14 节点 LangGraph 闭环状态机**：`InitAndAnalyze` → `BaselineSynthAndDiagnose` → `PlanAndBudgetGate` → `CandidateGenerator` → `L0Lint` → `L1Formal` → `L2Simulation` → `CounterexampleExtractor` / `PatchRepair` → `CandidateSynthAndDiagnose` → `EvaluateAndUpdatePool` → `StopController` → `FinalVerifier` → `ReportGenerator`，配套自适应 patience、polish 拖累门控与工具异常遥测/中止。
- **零硬编码 RTLIL 位级算术底座**：支持恢复式比较—减法链（`shared_mux` / `shared_xor`）、同步/异步复位预求和流水线（`presum_reset` / `presum_trim` / `presum_blocks` / `presum_blocks_trim`）及可组合结构（`mux_addsub_csa2`、`mux_addsub_csa2_reset_trim`、`shared_addsub_csa2_parz`、`inc_split3` 等，含 `reset_trim` 安全过滤），配合 LLM 正交探索与严格 `SEARCH/REPLACE` 局部修复。
- **七状态分层等价性验证金字塔**：覆盖 L0 端口/参数默认值/网表红线、可达 X `has_4state_literals` 判定、L1 组合 `&fraig -y` & 四态 SAT / 时序 `clk2fflogic` BMC & `abc pdr` / `smtbmc bitwuzla` / `boolector` 调度、L2 四阶段 `xorshift32` 自动 TB 与 `__rtlo_` 隔离命名、有状态四态 `sync_reset_xz_guard`，以及 `FinalVerifier` 逐名终审回滚。

## 目录结构

```text
├── AGENT.md                  # 开发约定与工程铁律
├── benchmarks/               # 公开 8 题 Gold RTL、双轨验证套件及 peer_rtl28 对照集
├── pdk/                      # Nangate45 标准单元工艺库
├── src/                      # Agent 核心源码（workflow / optimizer / verifier / synthesis / utils）
├── scripts/                  # 评测脚本（v25_r3_eval.py / unified_eval.py / v22_matrix.py 等）
├── tests/                    # 220+ 项离线回归测试（pytest）
├── docs/                     # 架构设计、评测报告与最终方案报告
├── output/                   # 归档的关键结果摘要（JSON / Markdown / CSV / optimized.v，已忽略 .vcd/.log/网表转储）
└── outputs/                  # 历史实验对比表（CSV / XLSX）
```

## 快速复现（WSL2 `Ubuntu-24.04`）

```bash
source ~/eda-venv/bin/activate
unset VERILATOR_BIN

# 1. 全量 0-Token 离线回归测试
python -m pytest tests/

# 2. 0-Token 确定性微架构优化验证（不调用 LLM API）
python -m src.main --case case4 --structures-only --out output/repro_v25_c4
python -m src.main --case case7 --structures-only --out output/repro_v25_c7

# 3. 0-Token Mock 闭环冒烟测试
python -B -m scripts.v25_r3_eval --suite internal16 --mode mock --out output/repro_v25_mock --jobs 4
```

## 环境与隐私说明

- 使用真实 LLM 运行前请自行创建本地 `.env`（已加入 `.gitignore`，切勿提交任何 API Key），配置 `DEEPSEEK_API_KEY`、`DEEPSEEK_MODEL=deepseek-flash` 等变量。
- 第三方只读参考仓库 `references/`、大体积波形/日志/中间网表转储及本地缓存 `.cache/` 均已通过 `.gitignore` 排除。
