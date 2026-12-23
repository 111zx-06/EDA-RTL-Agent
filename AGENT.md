# AGENT.md — RTL 自动优化闭环 Agent 项目指南

> 本文件是本仓库的唯一权威开发约定，供人类开发者与所有 AI Coding Agent（Antigravity / Codex / Claude Code 等）共同遵守。

---

## 1. 项目目标与核心定位

构建一个**全自动大模型辅助 Verilog RTL 闭环优化 Agent 系统**（基于 **LangGraph** + **Yosys / ABC** + **SBY / EQY / Icarus Verilog**）：

```text
输入 RTL
  │
  ▼
[1] 静态分析与基线综合（确定性脚本，0 Token）
    提取端口/位宽/参数、判定组合或时序、识别时钟与复位极性、
    计算基线面积 (µm²)、逻辑深度 (ltp)、ABC Delay (ps) 与关键路径摘要
  │
  ▼
[2] LangGraph 迭代优化闭环（维护 ElitePool / Best-so-far）
    ├── 优化代码生成：DeepSeek 基于电路特征 + 关键路径摘要 + 精简历史提出 RTL 改写
    ├── L0 快筛：Verilator/iverilog 语法探针 + Yosys 端口/方向/位宽/参数签名强校验
    ├── L1 形式化验证：组合 equiv/EQY/SBY，时序短超时 SBY/EQY
    ├── L2 增强四态仿真兜底：修复 clk/rst_n 极性与复位门控的定向+随机 VCD 比对
    │     ↳ 若 FAIL：提取精简反例（SAT witness / VCD 首次差异）→ 局部修复（限次）
    ├── 综合与评估：Yosys + ABC + Nangate45 提取新面积/延时/深度与新瓶颈
    └── 收敛判定：更新 Best-so-far；达标/早停/超预算 → 输出最佳合法 RTL 与报告
  │
  ▼
输出：最终优化 RTL（可读、等价、保留接口与参数）+ Markdown/JSON 评测报告
```

---

## 2. 课程评分标准与核心工程铁律

### 评分构成（总分 100）

| 评分项 | 分值 | 说明 |
| :--- | :---: | :--- |
| 流程搭建 | 30 | 完整闭环：RTL 输入 → 等价性验证 → 性能评估 → 报告输出 |
| 公开组合电路 | 15 | `case1`–`case4` |
| 公开时序电路 | 15 | `case5`–`case8` |
| **Hidden Case** | **30** | `hidden1`–`hidden4`（全为未知时序电路，无预置 testbench） |
| 方案报告 | 10 | 设计方案合理性、高效性、完整性 |

核心优化公式：

$$S_{opt} = 0.5 \cdot S_{area} + 0.3 \cdot S_{delay} + 0.1 \cdot S_{token} + 0.1 \cdot S_{runtime}$$

$$S_i = (1 - a) \cdot S_{opt} + a \cdot 100 \quad (\text{hidden: } a > 40\%,\; \text{public: } a < 40\%)$$

### 四条工程铁律

1. **严格忠于传入的 Gold 行为**
   - 绝对禁止擅自“修复”输入 `gold` RTL 的原有逻辑缺陷、复位漏清或 `'x'` 默认分支（等价性验证以传入的 `gold` 为唯一真相）。
2. **Hidden Case 泛化优先**
   - `hidden1`–`hidden4` 均为 **91–234 行、7–21 端口**的未知时序电路且没有预置 testbench。
   - **禁止**针对公开 8 题硬编码特化规则或写死模块名；所有分析、验证与提示词策略必须对任意未见过的组合/时序 RTL 通用生效。
3. **Best-so-far / ElitePool 保底回滚**
   - 每轮通过全部验证且优于当前最优（综合面积/延时）的候选立即存档；即使后续轮次改坏、超时或 API 异常，最终也保证输出历史最优的合法版本（稳拿 Hidden Case `a > 40%` 基础分）。
4. **严格控制 Token 与耗时（占比 20% + 50 元 DeepSeek 额度）**
   - 课程额度内期望输入 `300M`、输出 **`3.1M`** Token（高峰期周一至周五 `9:00–12:00`、`14:00–18:00`）。
   - 综合报告与反例必须经确定性脚本预处理后仅保留关键指标；
   - 多轮对话采用滑动窗口压缩历史（仅保留基线指标、当前最优 RTL、上一轮改动摘要和性能/错误反馈）；
   - 大文件修复优先使用 `SEARCH/REPLACE` 局部补丁节省输出 Token；
   - 设置单用例 Token/耗时硬预算与连续无提升早停（patience）。

---

## 3. 基准测试集说明

公开测试用例已原样拷贝自 `references/opti_demo/case/case*/rtl.v`，结构化索引见 [benchmarks/manifest.json](benchmarks/manifest.json)。

| Case | 类型 | 顶层模块名 | 功能 | 行数 | 端口数 | 路径 |
| :--- | :---: | :--- | :--- | :---: | :---: | :--- |
| `case1` | 组合 | `barrel_shifter` | 桶形移位器 | 44 | 3 | `benchmarks/public/case1/rtl.v` |
| `case2` | 组合 | `fp_rounding` | 浮点舍入 | 46 | 8 | `benchmarks/public/case2/rtl.v` |
| `case3` | 组合 | `fixed_point_subtractor` | 定点减法器 | 50 | 3 | `benchmarks/public/case3/rtl.v` |
| `case4` | 组合 | `div_16bit` | 组合除法器 | 92 | 4 | `benchmarks/public/case4/rtl.v` |
| `case5` | 时序 | `verified_accu` | 4 输入累加器 | 76 | 6 | `benchmarks/public/case5/rtl.v` |
| `case6` | 时序 | `LIFObuffer` | LIFO 栈缓冲 | 51 | 7 | `benchmarks/public/case6/rtl.v` |
| `case7` | 时序 | `verified_adder_64bit` | 64 位流水线加法器 | 194 | 7 | `benchmarks/public/case7/rtl.v` |
| `case8` | 时序 | `verified_radix2_div` | 8 位除法器 | 83 | 7 | `benchmarks/public/case8/rtl.v` |

Hidden Cases（不公开，仅列出规模特征）：

| Case | 类型 | 行数 | 端口数 |
| :--- | :---: | :---: | :---: |
| `hidden1` | 时序 | 91 | 7 |
| `hidden2` | 时序 | 146 | 10 |
| `hidden3` | 时序 | 155 | 21 |
| `hidden4` | 时序 | 234 | 8 |

---

## 4. 项目目录结构与职责边界

```text
EDA/
├── AGENT.md                  # 本文件：项目目标、架构、约束与协作规范
├── .gitignore                # 忽略密钥、输出产物、波形与临时缓存
├── .env.example              # DeepSeek API 与 EDA 工具路径配置模板
├── .vscode/
│   └── settings.json         # WSL2 + eda-venv + Verilator lint + LF 配置
├── pdk/
│   └── NangateOpenCellLibrary_typical.lib   # 工艺库（固定位置，匹配 $TECHLIB）
├── benchmarks/
│   ├── manifest.json         # 公开 8 题元数据索引
│   └── public/case1..8/rtl.v # 课程基线 RTL（与 opti_demo 字节一致）
├── src/
│   ├── workflow/             # LangGraph 状态机、ElitePool、预算与收敛控制
│   ├── optimizer/            # DeepSeek 客户端、Prompt 构建、局部补丁与反思修复
│   ├── verifier/             # L0 快筛 + L1 形式化 (Yosys/SBY/EQY) + L2 增强仿真
│   ├── synthesis/            # Yosys + ABC 综合评估、关键路径与单元分布提取
│   └── utils/                # Verilog 静态解析、日志、报表与跨平台路径工具
├── scripts/                  # 批跑评测脚本、Yosys 脚本模板与工具辅助脚本
├── tests/                    # 单元测试与端到端回归测试（含故意不等价负例）
├── docs/                     # 方案设计报告与实验数据归档
└── references/               # 【只读参考】严禁直接修改
    ├── opti_demo/            # 课程官方最小闭环参考
    └── AI4Verilog/           # OpenCode + SBY/EQY + Skills 评测框架参考
```

---

## 5. 系统技术架构设计

1. **编排层（`src/workflow/`）**
   - 使用 **LangGraph** 构建显式状态机，状态仅存轻量结构化指标与最新/最优 RTL。
   - 维护 `ElitePool`（按课程加权目标 `0.5*area_ratio + 0.3*delay_ratio` 排序）与早停策略。
2. **优化层（`src/optimizer/`）**
   - 统一封装 DeepSeek OpenAI 兼容客户端（读取 `.env`），精确累计 `prompt_tokens`、`completion_tokens` 与耗时。
   - 提示词区分组合/时序、四态语义（`'x'/'z'`）、面积+延时双目标，并附带 `post-map` 瓶颈摘要。
   - 第 1 轮偏向高把握等价安全优化；后续轮次根据关键路径与上一轮结果做结构级重写；验证失败优先走 `SEARCH/REPLACE` 局部补丁修复（最多 1–2 次）。
   - **坚持可读的 RTL 级微架构优化**，不将 ABC 门级网表直接回写充当最终 RTL。
3. **分层等价性验证金字塔（`src/verifier/`）**
   - **L0 快速拦截**：`iverilog -t null` / `verilator --lint-only` 语法检查 + Yosys 提取顶层端口/方向/位宽/参数签名强校验。
   - **L1 形式化验证（优先）**：组合电路使用 Yosys `equiv` / EQY / SBY；时序电路使用带短超时（如 20–30s）的 SBY `bmc`/`prove`（自动识别复位极性；**控制/握手信号断言必须置于 valid 门控之外**）。
   - **L2 增强四态 VCD 仿真兜底**：仅在 L1 超时或不支持时触发；必须显式初始化 `clk = 0`、正确识别低有效 `rst_n` 与高有效 `rst`、复位稳定后再 `$dumpvars`、结合边界向量与固定种子随机激励。
   - **反例诊断**：提取 SAT Witness 或 VCD 首个差异时刻与输入快照（借鉴 `vcd2csv` 思路），压缩后反馈给修复节点。
4. **综合与诊断层（`src/synthesis/`）**
   - 统一以 Yosys + ABC + Nangate45 执行综合，保证 `gold` 与 `opt` 映射口径完全一致。
   - 输出并结构化保存：总面积（`µm²`）、逻辑深度（`ltp`）、ABC 静态时序延迟（`Delay ps`）、高面积单元 Top-K、关键路径 `startpoint -> [gates] -> endpoint`。

---

## 6. 本地开发环境与运行约定

- **系统环境**：WSL2 `Ubuntu-24.04`（默认用户 `lllzx`，免密 `sudo`）
- **EDA 工具链**：`/opt/oss-cad-suite`（已在 `/etc/profile.d/eda.sh` 配置，`~/.bashrc` 自动加载）
  - `Yosys 0.72+34`、`Icarus Verilog 14.0`、`Verilator 5.055`、`sby`、`eqy`
  - 求解器：`z3`、`boolector`、`bitwuzla`、`yices`
- **Python 环境**：`~/eda-venv`（Python `3.12.3`，已安装 `langgraph`、`openai`、`python-dotenv`）
- **工艺库环境变量**：`TECHLIB=/mnt/c/workspace/EDA/pdk/NangateOpenCellLibrary_typical.lib`
- **编辑器**：VS Code（已装 `ms-vscode-remote.remote-wsl`、`lramseyer.vaporview`；默认 `LF` 换行与 `verilator` lint）
- **默认 DeepSeek 模型约定**：项目后续所有实验与运行统一使用 `deepseek-flash`（`DEEPSEEK_MODEL=deepseek-flash`、`DEEPSEEK_EXPLORE_MODEL=deepseek-flash`、`DEEPSEEK_REVIEWER_MODEL=deepseek-flash`、`DEEPSEEK_REASONING_EFFORT=none`、`DEEPSEEK_EXPLORE_REASONING_EFFORT=none`），除非用户明确指定其他模型。
- **常用命令（WSL 内）**：
  ```bash
  source ~/eda-venv/bin/activate
  cd /mnt/c/workspace/EDA
  python -m pytest tests/
  ```

---

## 7. 参考模板已知坑位（严禁复现）

| 来源 | 已知缺陷 | 我们的规避措施 |
| :--- | :--- | :--- |
| `opti_demo` 预置 TB | 时序 TB 在复位前就 `$dumpvars`，无 valid 门控，易因复位 `x` 态或内部中间状态误杀合法优化 | 统一在复位稳定后启动波形采样，严格区分控制信号与有效数据门控 |
| `opti_demo` 覆盖盲区 | `case2/3` 零值分支几乎 0 覆盖；`case6` `EN` 写死且无满/空边界；`case8` 强制 `divisor \| 8'h1` 永不测偶数 | 优先形式化验证；仿真兜底注入零值、边界、使能保持与偶/奇数激励 |
| `opti_demo` `gen_auto_tb()` | 未初始化 `clk`（恒为 `x`，无时钟沿）；将所有复位都当高有效导致 `rst_n` 全程复位假 `PASS` | 自动识别 `rst_n`/`rst` 极性并强制初始化 `clk = 0`，带自检断言确保至少出现有效边沿 |
| `AI4Verilog` 验证脚本 | `bench/fixed_sub/check.sby` 误读两份 `gold.v` 永远假 `PASS`；`accu`/`adder64` `miter.sv` 把 `valid` 断言写进 `if(valid)` 漏检虚假脉冲 | 验证器上线前必须通过“金版自检 PASS + 注入故障版必 FAIL”双向测试 |
| `AI4Verilog` 基准 RTL | 4 个 RTL（`case3/4/5/6`）修改了 `opti_demo` 原逻辑 | 一律以 `benchmarks/public/case*/rtl.v`（课程 `gold`）为准 |
| 门级回写风险 | 直接将 ABC 映射网表转回扁平 Verilog 会丧失可读性且可能特化参数 | 默认坚持可读 RTL 级优化并完整保留参数头与端口签名 |

---

## 8. 开发里程碑与协作规范

### 里程碑

- **M1 — 基础设施与基线评测**：实现 `src/synthesis/` 与 `src/utils/`（静态解析 + Yosys/ABC 指标与关键路径提取），跑通 `case1`–`case8` 基线数据表。
- **M2 — 分层验证金字塔**：实现 `src/verifier/`（L0 语法/签名 + L1 形式化 + L2 修复版四态仿真 + 反例提取），并通过“同源必 PASS / 注入 Bug 必 FAIL”双向回归测试。
- **M3 — LangGraph 优化闭环**：实现 `src/optimizer/` 与 `src/workflow/`（DeepSeek 客户端、Token/耗时账本、ElitePool、`SEARCH/REPLACE` 修复与早停），在 `case1`–`case8` 上跑出完整优化报告。
- **M4 — 泛化加固与报告输出**：模拟无预置 TB 的未知时序电路测试验证器与闭环鲁棒性，整理 `docs/` 方案报告与实验对比图表。

### 协作规范

- 修改任何 EDA 相关逻辑后，必须在 **WSL `Ubuntu-24.04` + `~/eda-venv`** 中实跑验证。
- 所有脚本与文档统一使用 **UTF-8（无 BOM）+ `LF` 换行**。
- 严禁修改 `references/` 下的原始参考仓库；严禁提交 `.env`、API Key 或大体积 `.vcd`/日志产物。
- 每个新模块尽量保持职责单一、零硬编码用例名，并配套 `tests/` 回归用例。
