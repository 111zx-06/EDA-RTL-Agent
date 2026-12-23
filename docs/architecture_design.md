# RTL 自动优化闭环 Agent 架构设计说明书

> **文档状态**：Architecture v2.0（已完成全仓库深度审查，可直接指导后续编码）  
> **适用范围**：`C:\workspace\EDA`（WSL2 `Ubuntu-24.04` + `/opt/oss-cad-suite` + `~/eda-venv`）  
> **约束遵循**：严格遵守 [AGENT.md](../AGENT.md)；不修改 `benchmarks/public/` Gold RTL 与 `references/` 参考仓库；不将门级网表回写充当 RTL；不虚构实验数据；零公开题硬编码。

---

## 1. 架构审查总结与参考仓库技术取舍

### 1.1 课程目标与刚性工程约束

课程优化目标公式：

$$S_{opt} = 0.5 \cdot S_{area} + 0.3 \cdot S_{delay} + 0.1 \cdot S_{token} + 0.1 \cdot S_{runtime}$$

$$S_i = (1 - a) \cdot S_{opt} + a \cdot 100 \quad (\text{hidden: } a > 40\%,\; \text{public: } a < 40\%)$$

关键边界约束：
- **Hidden Case 权重与形态**：占总成绩 30 分，全部为未知时序电路（91–234 行、7–21 端口），**无预置 Testbench**，且功能等价保底权重 `a > 40%`。
- **API 预算与时延**：50 元 DeepSeek API 额度（期望输入 `300M`、输出 `3.1M` Token），输出 Token 成本敏感，高峰期（工作日 9:00–12:00、14:00–18:00）需防限流与超时。
- **四条工程铁律**：忠于传入 Gold 原始行为；对任意未知时序 RTL 泛化；`ElitePool` 历史最优保底回滚；严控 Token/耗时并保持可读 RTL 改写。

### 1.2 原方案问题审计总表

通过只读审查 `AGENT.md`、`docs/rtl_agent_workflow.html`、`scripts/unified_eval.py`、`benchmarks/unified/` 及 `output/` 实测日志，定位出以下问题：

| 编号 | 风险等级 | 定位 | 原方案问题 | 修改原因 | 改进方案 | 预期收益 |
| :--- | :---: | :--- | :--- | :--- | :--- | :--- |
| A1 | **P0** | `scripts/unified_eval.py` L551–L556 | 子检查聚合将 `ERROR`/`TIMEOUT` 置于 `FAIL` 之前 | 若一个子检查已捕获确凿反例 `FAIL`，另一子检查超时或异常会将其掩盖 | 建立不可逆裁决格：`FAIL` 拥有绝对最高优先级；细化 `L0/L1/L2` 非反例异常与反例分离 | 杜绝已发现不等价候选被误放行或误判 |
| A2 | **P0** | `scripts/unified_eval.py` L505, L534, L403, L457 | `FAIL`/`TIMEOUT`/`ERROR` 混淆（非反例崩塌标 `FAIL`，仿真/综合 `TimeoutExpired` 标 `ERROR`） | 上游修复节点无法区分“需要改代码”与“需要换验证引擎/查环境” | 严格解析 SBY (`DONE (PASS`/`DONE (FAIL`) 与 Yosys SAT (`SUCCESS!`/`FAIL!`)，单独捕获 `TimeoutExpired` | 降低无效 LLM 修复调用，精准分流重试与降级 |
| A3 | **P0** | `scripts/unified_eval.py` L301–L345 | VCD 比较器仅查 `any(ch in "01" for ch in gval)`，无活性自检 | 时钟恒定不跳变、复位始终有效且输出保持常 `0` 时仍会假 `PASS` | 引入 5 项强制活性断言（时钟沿数、复位施加与释放、释放后有效周期、输入翻转覆盖、输出已知活性），任一不满足判 `INCONCLUSIVE` | 彻底封堵自动仿真的典型假 `PASS` 漏洞 |
| A4 | **P0** | `scripts/unified_eval.py` L712–L722, L736 | 静态审计失败仍参与综合打分；失败后进程仍无条件 `return 0` | 外部脚本或终审若仅看退出码，会把违规/失败候选误当成功 | 静态红线拦截后标记 `DISQUALIFIED` 阻断评分；引入结构化 `FinalVerdict` 与非零退出码映射 | 防止网表回写、接口篡改候选混入交付物 |
| A5 | **P0** | 原 `docs/rtl_agent_workflow.html` | L1 形式化证明通过与 L2 仿真通过混合送入综合，缺少 7 状态区分与终审失败回滚 | 有限仿真可能漏检深层 Bug，且缺少独立终审失败后的自动回退链 | 升级为 7 状态体系（`PROVEN`/`BOUNDED_PASS`/`SIM_PASS`/`FAIL`/`TIMEOUT`/`ERROR`/`INCONCLUSIVE`），信任分层隔离，增加 `FinalVerifier` 逐名终审失败回滚至 Gold 闭环 | 明确区分证明强度，保障 Hidden Case 交付可靠性 |
| A6 | **P1** | `scripts/unified_eval.py` L312–L340 | 按 `out_ports` 遍历顺序遇首个不匹配即返回，快照截断 5 个输入 | 无法定位全局最早差异时间，且可能丢失触发根因的关键输入信号 | 遍历全部输出取全局 `t_min`，收集该时刻全部差异端口，提取 `[t_min-2T..t_min+T]` 全量 I/O 快照 | 显著提高反例驱动修复的一次命中率 |
| A7 | **P1** | `scripts/unified_eval.py` L85–L87 | `extract_module_interface` 只比对参数名，不比对参数默认值与完整 `signed` 语义 | 候选若偷偷将 `parameter DAT_WIDTH = 24` 改为 `8`，现有审计无法拦截 | 源码 AST + Yosys RTLIL JSON 双重校验参数名+默认值、端口顺序/方向/展开位宽与 `signed` 属性 | 堵住参数默认值篡改与隐式符号变更漏洞 |
| A8 | **P1** | `scripts/unified_eval.py` L461–L561, L640, L653 | 未实际执行 `manifest.json` 中的 `eqy`；`--tb-mode` 单选未同时运行 unified 与 official TB；强依赖预置 TB | 终审能力未完全利用现有资产，且无法直接评测无预置 TB 的未知电路 | 升级支持 `--eqy`、`--tb-mode both`、`--auto-tb` 无预置 TB 模式 | 统一公开题双轨终审与未知题压力测试入口 |
| A9 | **P1** | 原工作流 `ElitePool` | 单点 Best-so-far 贪心迭代，无父候选多样性与探索/利用切换 | 易在某次小幅局部改进后陷入平台期或只偏面积/只偏延时 | 升级为轻量级多锚点 Pareto Pool（`Gold` / `Best-Score` / `Best-Area` / `Best-Delay` / `Pareto Front` / `Pending`） | 低 Token 成本下改善 Area-Delay 权衡与跳出局部最优 |
| A10 | **P1** | 原 `docs/rtl_agent_workflow.html` L334 | 宣称“已完成：9/9 负例拦死”，但仓内 `tests/` 仅含 `.gitkeep` | 缺少可复现脚本和运行日志，不符合可验证工程标准 | 诚实修正文档状态，将负例回归列为 M0-Fix / M2 强制补齐的永久 `pytest` 套件 | 确保报告与答辩数据 100% 可复验 |
| A11 | **P1** | 原工作流预算控制 | 仅在每轮结束后 `StopController` 判定预算 | 单轮内模型调用与长超时验证可能已经烧穿预算才被发现 | 增加 `PlanAndBudgetGate` 前置闸门，在每次 LLM 调用和耗时 EDA 操作前预估并校验剩余预算 | 严格守住 50 元 DeepSeek 额度与 `S_token`/`S_runtime` 得分 |
| A12 | **P2** | 原 `docs/rtl_agent_workflow.html` | 依赖外网 `tailwindcss.min.js` 且缺少 `:root` CSS 变量定义；缺少 M0 筛选、子视图、缩放与数据结构说明 | 脱离宿主环境或离线答辩时样式失效、大图不易阅读 | 彻底移除外部 CDN，内置完整 `:root` 亮/暗双主题变量，增加 3 大视图、M0–M4 筛选、缩放与结构化参考 Tab | 支持完全离线独立展示与课程答辩 |

### 1.3 三份参考仓库（`references/`，只读）技术借鉴与红线禁用边界

| 参考仓库 | 可借鉴技术方案 | 已知缺陷与禁用红线 |
| :--- | :--- | :--- |
| `opti_demo` | 双版本分开编译（`gold.vvp` / `cand.vvp`）+ VCD 波形比对框架；`__VCD__`/`__SEED__` 模板占位符设计 | **禁用** `gen_auto_tb()`（未初始化 `clk` 导致恒 `x`、所有复位当高有效导致 `rst_n` 恒复位假 `PASS`、LCG 低位奇偶锁定）；**禁用**复位前即 `$dumpvars` 及零值/偶数盲区预置 TB |
| `AI4Verilog` | 纯可读 RTL 改写原则；`abc -liberty -constr`（`BUF_X1` / `load 10`）测真实 `Delay (ps)`；`vcd2csv` 波形表格压缩反例思路；Landlock 只读保护 Gold 理念 | **严禁**篡改 Gold RTL 与降维换题（`div16→div8`）；**严禁** `check.sby` 读两份 gold 假 `PASS`；**严禁**把控制/握手断言放进 `if(valid)` 门控内；**严禁**擅加 `assume(divisor!=0)` / `assume($stable(sign))`；**严禁**使用未安装的 `suprove` |
| `EDA-RTL-Optimization-Agent` | 四态污点隔离与 `dead-X` 可达性证明；纯二值 `&fraig -y` 组合加速；4-step `clk2fflogic` BMC + `async2sync` 分阶段时序验证；RTLIL 结构机会挖掘（`structure_analyzer.py`）；post-map JSON DFF `D/Q` 反标关键路径寄存器名；精简 SAT Witness 格式化 | **严禁**把 Yosys/ABC 扁平门级/AIG 网表回写充当优化 RTL；**严禁**默认关闭参数 wrapper 造成参数定宽硬化；**严禁**针对公开 8 题编写专用正则规则（`compact_msb_pointer_array` 等） |

### 1.4 项目当前实现状态诚实盘点

| 模块/结论 | 当前真实状态 | 仓内证据 / 缺失说明 |
| :--- | :--- | :--- |
| 公开 8 题基线双轨自检（8/8 PASS） | **已实现且已实测** | [output/unified_baseline_dual/report.md](../output/unified_baseline_dual/report.md)、`summary.json` |
| `case2` 人工优化验证（Area -5.31%, LTP -41.67%, Delay -52.88%） | **已实测（仅默认参数）** | [output/manual_opt_case2/eval_unified/report.md](../output/manual_opt_case2/eval_unified/report.md)、`eval_official_tb/report.md`；非默认参数未自动化回归 |
| 轨道 A 形式化套件（22 份 `.sby`/`.eqy`/`.ys` + `miter.sv`） | **已存在，部分已实测** | `benchmarks/unified/formal/`；其中 `eqy` 尚未被 `unified_eval.py` 调用 |
| 轨道 B 增强四态 TB（8 份） | **已存在且已实测** | `benchmarks/unified/tb/`；需与 `official_tb` 并行评测 |
| `scripts/unified_eval.py` | **已实现但存在 8 项缺陷待修** | 详见 1.2 节 A1–A4、A6–A8 |
| “9/9 负例拦死” | **缺仓内可复现证据** | `tests/` 仅含 `.gitkeep`，无对应脚本或运行日志，需在 M0-Fix/M2 重建永久 `pytest` 回归 |
| `src/utils/`、`src/synthesis/`、`src/verifier/`、`src/optimizer/`、`src/workflow/` | **待开发** | 目录下目前仅含空 `__init__.py` |
| 多锚点 Pareto Pool、终审失败回滚、Mock/真实闭环、Hidden 压测 | **规划中** | 本架构文档定义设计，按 [development_roadmap.md](development_roadmap.md) M1–M4 推进 |

---

## 2. 分层等价性验证体系（L0 / L1 / L2 + 7 状态机）

### 2.1 七种验证状态与证明范围定义

废除原有二元 `PASS/FAIL` 合并模型，定义强类型枚举 `VerificationStatus` 及附加范围标签 `ProofScope`：

```python
class VerificationStatus(str, Enum):
    PROVEN       = "PROVEN"        # 明确的模型和约束下完成无界数学等价证明
    BOUNDED_PASS = "BOUNDED_PASS"  # 有限深度 K（如 seq=12/bmc=18）内未发现反例
    SIM_PASS     = "SIM_PASS"      # 增强四态仿真向量全部通过，且 5 项防假 PASS 自检全过
    FAIL         = "FAIL"          # 发现明确的不等价反例（或 L0 接口/红线违规）
    TIMEOUT      = "TIMEOUT"       # 验证器触达时间上限，未得出证明或反例
    ERROR        = "ERROR"         # 工具缺失、进程崩溃、脚本异常或环境故障
    INCONCLUSIVE = "INCONCLUSIVE"  # 信号识别置信度不足、活性自检未过或模型不完整，无法可靠判定
```

`ProofScope` 需如实标注：
- `full_4state_unbounded`（Yosys `-keepdc` SAT 无界证明，含 `'x'/'z'`）
- `2state_unbounded_xfree`（先通过 `dead-X` 可达性证明，再完成二态无界证明）
- `2state_post_reset_unbounded`（SBY `mode prove` 在明确复位假设下的无界证明）
- `bounded_4state_k<N>` / `bounded_2state_k<N>`（仅证明前 `N` 拍无反例）
- `sim_4state_seed_<hex>`（有限向量仿真覆盖）
- 参数覆盖维度：`default_param_only` / `multi_param_verified`

### 2.2 状态路由、入池资格、重验策略与最终交付条件

| 验证状态 | 后续路由 | `ElitePool` 入池资格 | 信任层级 | 重验策略 | 最终交付条件 |
| :--- | :--- | :--- | :---: | :--- | :--- |
| `PROVEN` | 直接进入 `CandidateSynthAndDiagnose` | 允许进入正式主池（`Best-*` / `Pareto`） | **Tier 1** | 若仅 `default_param_only`，终审补跑非默认参数 | 可直接交付；公开题还须过 `unified_eval --formal --eqy --tb-mode both` |
| `BOUNDED_PASS` | 强制进入 `L2Simulation` 补强；L2 通过后方可综合 | 仅允许进入 `Pending` / **Tier 2** 隔离区，禁止覆盖 Tier 1 最优 | **Tier 2** | `FinalVerifier` 尝试加长超时无界证明或更大深度 `K` | 仅当 `FinalVerifier` 升级为 `PROVEN` 或通过加深 `BOUNDED_PASS + 增强 L2` 且无更高层级更优解时允许交付，报告须如实标注“有界验证” |
| `SIM_PASS` | 进入 `CandidateSynthAndDiagnose`（标注低信任） | 仅允许进入 `Pending` / **Tier 3**，禁止覆盖 Tier 1/2 | **Tier 3** | `FinalVerifier` 必须尝试 L1 补证 + 多随机种子长仿真 + 非默认参数 | 禁止表述为“完整等价证明”；仅在无更高层级更优解且终审复验全部 `SIM_PASS`、活性自检全过时交付，否则回退 |
| `FAIL` | 强制进入 `CounterexampleExtractor`（禁止跳过进综合） | **绝对禁止入池**；哈希写入 `rejected_hashes` | 无 | 修复后必须从 `L0Lint` 全链路重验（限 `max_repairs=2`） | **绝不可交付**；若在终审阶段触发，立即从池移除并回滚下一名 |
| `TIMEOUT` | L1 超时 → 自动降级 `L2Simulation`；L2 超时 → `StopController` 记账并丢弃或降规模重试 | **禁止入池** | 无 | 终审可给予 2× 预算重试一次或切换引擎（`bitwuzla` ↔ `abc pdr` ↔ `boolector`） | 不得作为等价通过交付；回退池中次优合法解或 Gold |
| `ERROR` | 区分环境缺失 vs 候选语法引发的工具崩溃；候选引发则送 `CounterexampleExtractor`，环境异常则熔断重试一次或跳过 | **禁止入池** | 无 | 检查工具路径、临时目录与脚本语法；非反例错误绝不盲目送 LLM 改逻辑 | 不得交付；若全部候选无法终审则回退 Gold |
| `INCONCLUSIVE` | 不进综合，记录具体原因（如 `clk_edges=0` 或未知时钟）→ 尝试 L1 `clk2fflogic` 或切换验证配置 | **禁止入池** | 无 | 人工审计/配置修正后才可提升 | 不得交付；安全回退 Gold 或已认证候选 |

### 2.3 L0：静态语法、接口、参数、`signed` 属性与红线检查 (`src/verifier/l0_lint.py`)

执行顺序（毫秒级，0 Token）：
1. **语法与编译探针**：`iverilog -g2012 -t null <cand.v>`；若环境可用，叠加 `verilator --lint-only -Wno-fatal` 捕获位宽截断、隐式线网与锁存器告警。
2. **Yosys 展开与合法性检查**：`read_verilog -sv <cand.v>; hierarchy -check -top <top>; proc; check -assert`，拦截多驱动、未声明模块与明显组合环。
3. **接口签名强校验（源码 + Yosys JSON 双重对齐）**：
   - 顶层模块名一致；
   - 端口顺序、端口方向（`input`/`output`/`inout`）一致；
   - 端口位宽一致（同时对比默认展开位宽与参数化符号表达式，如 `[DATA_WIDTH-1:0]`）；
   - **`signed` 属性一致**（提取 ANSI / Non-ANSI 声明中的 `signed` 关键字并结合 Yosys 端口/算术单元 `A_SIGNED`/`B_SIGNED` 核查，防无意丢符号）；
   - **参数名与默认值强校验**（解析 `parameter` 列表与模块体内 `parameter` 声明，要求名称、顺序、默认值归一化后完全匹配，防止将 `DAT_WIDTH=24` 暗改为 `8`）。
4. **工程红线与网表回写拦截**：
   - 拦截 Yosys 内部单元（`$_AND_`、`$_MUX_`、`$_DFF_` 等）、高密度匿名线（`_\d+_` 密度 ≥ 0.25 且数量 ≥ 20）、bit-blasted 连续赋值（≥ 10 条 `assign _\d+_ =`）以及映射包装模块名（`__*mapped` / `eda_opt_*`）；
   - 检测参数化模块是否被定宽硬化（保留 `parameter` 头但逻辑体内用常量写死默认位宽且缺少通用表达式）。
5. **非默认参数可展开性探针**：先在 **Gold RTL** 上尝试合法替代参数集合（例如仅对位宽类参数做 `+8` / `-8` / 缩减测试，自动剔除 Gold 自身无法合法综合的参数，如硬编码了 `:16`/`:32`/`:48` 切片的模块），再验证候选是否同样可展开并通过后续检查。

### 2.4 L1：通用组合与时序形式化验证 (`src/verifier/l1_formal.py`)

所有脚本**由模板根据 M1 `RTLProfile` 动态生成**，零逐题手写 `miter.sv`，统一使用：

```text
read_verilog -sv gold.v -> [chparam] -> hierarchy -check -top <top> -> proc; flatten; opt_clean -> rename <top> gold -> design -stash gold_design
read_verilog -sv gate.v -> [chparam] -> hierarchy -check -top <top> -> proc; flatten; opt_clean -> rename <top> gate -> design -stash gate_design
```

防止 `gold` 与 `gate` 内部同名子模块（如 `mux2X1`）产生命名冲突。

- **组合电路路由**：
  1. 解析展开后 RTLIL JSON 检测 `'x'`/`'z'` 常量、未驱动位、`casex`/`casez`。
  2. **含四态特征**：优先尝试 `dead-X` 可达性污点监控器（借鉴 `EDA-RTL-Optimization-Agent`）；若双方均证出输出永不可达 `'x'/'z'`，则转入二态 `&fraig -y` + SAT（标注 `2state_unbounded_xfree`）。否则走 **Yosys 原生 `-keepdc` 四态 `miter -equiv -flatten` + `sat -verify -set-def-inputs -prove trigger 0 -show-ports`**（**严禁 `-ignore_gold_x`**）。
  3. **纯二态特征**：走 `techmap; opt -fast; abc -script "+&get -n; &fraig -y; &put"; opt_expr; opt_merge; opt_clean; sat -verify`（短超时 20s）；若未完成则切换 SBY `smtbmc bitwuzla` 或可选 EQY (`strategy sat`)。
- **时序电路路由**：
  1. **L1a（通用短 BMC）**：使用 Yosys `clk2fflogic` + `opt_expr -keepdc` + `sat -verify -seq 4 -set-def-inputs -set-init-undef -prove trigger 0`（短超时 8–10s）。该阶段无需依赖复位名猜测，可快速捕获异步/同步复位极性错位、时钟边沿反相与未复位寄存器首拍差异。
  2. **L1b（无界 SBY `mode prove`）**：仅当 M1 高置信度识别出时钟与复位极性时，自动生成通用 `miter.sv`：
     - 仅在 `initial` 对复位端口施加有效电平假设；
     - 用 `reset_finish` 移位寄存标记复位释放后周期；
     - **铁律：所有输出（含 `valid`/`ready`/`EMPTY`/`FULL` 等控制/握手信号）断言一律置于任何 `if (gold_valid)` 门控之外**；
     - **铁律：严禁自动生成 `assume(divisor != 0)`、`assume($stable(sign))` 等缩域假设**；
     - 引擎依次尝试 `abc pdr`（支持 `initial assume`）→ `smtbmc bitwuzla` / `boolector`（超时 20–30s）。
  3. **含四态 `'x'/'z'` 或未复位寄存器的时序电路**：由于 SBY 二态 SMT/PDR 求解器无法忠实表达 `1'bx` 语义，即使 SBY 在二态有效子域下通过，**仍必须叠加 Yosys 原生 `memory_map; opt_dff -keepdc; opt_expr -keepdc; sat -verify -seq K -set-def-inputs -set-init-undef`**（如 `K=12`）。该结果最高仅标 `BOUNDED_PASS (bounded_4state_k12)`，不可虚标为 `PROVEN`。
  4. **EQY 适用边界与定位**：EQY 按同名寄存器/节点分区验证，对局部组合重映射速度快；但面对跨级流水重定时、FSM 重编码或寄存器合并时易出现分区失败。因此 EQY 定位为**可选加速与 `FinalVerifier` 交叉复核手段**，不作为单一强制门禁。

### 2.5 多子任务冲突裁决格（Conflict Resolution Lattice）

当一个候选在验证流水线中产生多个子结果 `{r_1, r_2, ..., r_m}`（例如 `sby` + `yosys_4state` + `eqy` + `l2_sim`）时，严格按以下**不可逆严重度格**聚合：

1. **第一优先级（绝对否决）**：若存在任意 `r_i == FAIL`（确凿反例或 L0 红线违规）→ 聚合结果必为 **`FAIL`**。**即使其他所有子检查为 `PROVEN`、`SIM_PASS`、`TIMEOUT` 或 `ERROR`，也绝对禁止覆盖 `FAIL`**。
2. **第二优先级（无法判定/故障）**：无 `FAIL` 时，若存在 `ERROR` → 聚合为 `ERROR`；否则若存在 `INCONCLUSIVE` → 聚合为 `INCONCLUSIVE`。
3. **第三优先级（未完备）**：无 `FAIL`/`ERROR`/`INCONCLUSIVE` 时，若存在 `TIMEOUT` 且没有任何无界 `PROVEN` 覆盖同一语义范围 → 聚合为 `TIMEOUT`（若 L2 兜底通过，可降级记为 `SIM_PASS`，同时保留 `formal_status=TIMEOUT` 元数据，绝不丢弃超时事实）。
4. **第四优先级（分层通过）**：
   - 所有必需语义子域均获无界证明（含四态设计已通过 `-keepdc` 无界证明或 `dead-X` 排除）→ **`PROVEN`**；
   - 至少一个子域仅有有限深度证明，且无更高层级反例 → **`BOUNDED_PASS`**；
   - 仅仿真全部通过且活性自检全过 → **`SIM_PASS`**。

> **关键修复**：同时显式区分“形式化反例 `FAIL`”与“工具异常 `ERROR`”。
> - SBY 只有输出包含 `DONE (FAIL` 且存在 witness/trace 时判 `FAIL`；若 `rc != 0` 但含 `ERROR:`、`Segmentation fault`、缺少求解器或语法错，一律判 `ERROR`。
> - Yosys SAT 只有输出包含 `FAIL!` 且无 `Reached maximum number of time steps` 时判 `FAIL`；超时进程抛 `TimeoutExpired` 一律判 `TIMEOUT`。

### 2.6 统一反例与差异提取器 (`src/verifier/counterexample.py`)

输出统一 ≤15 行的 `CounterexampleSummary` 结构化对象，严禁向 LLM 倾倒完整 VCD 或数百行 SMT 日志：

| 来源 | 提取方式 | 核心字段 |
| :--- | :--- | :--- |
| L0 编译/审计 | 正则抽取首个错误行号、冲突端口、差异参数默认值或违规网表特征 | `error_kind`, `line_no`, `port_diff`, `param_diff`, `redline_flags` |
| L1 Yosys SAT | 解析最后一段 `Time/Signal Name` 表格定位 `trigger=1` 的最小步数 `fail_step`；组合电路回查 `pair.il` 输出端口精确四态差异 | `fail_step`, `inputs_at_fail`, `gold_vs_cand_outputs`, `diverged_state` |
| L1 SBY Trace | 解析 `engine_0/trace.vcd`（复用 `vcd2csv` 思路按时钟沿采样），定位 `assert` 触发拍及前一拍 | `trace_cycles`, `assert_cycle`, `pre_cycle_snapshot`, `fail_cycle_snapshot` |
| L2 VCD 仿真 | 全局最小差异时刻 `t_min` 的全部差异输出 + `[t_min-2T..t_min+T]` 多周期全 I/O 四态表格 | `first_diff_time`, `diff_ports`, `window_table` |

---

## 3. 通用自动四态仿真与防假 PASS 机制 (`src/verifier/l2_sim.py`)

### 3.1 现有假 PASS 根因复盘

1. `opti_demo/equiv_agent.py` `gen_auto_tb()`：未初始化 `clk = 0`（`clk` 恒为 `x`，时序电路从不触发）；把所有复位名视为高有效（`rst_n` 全程有效导致输出锁死常 `0`）；使用 LCG 在偶数步采低位造成奇偶锁定。
2. `scripts/unified_eval.py` `compare_vcd_four_state()`：
   - 活性检查仅 `any(ch in "01" for ch in gval)`：只要复位期间输出了 `0`，即使时钟不跳变、复位永不释放、输入从不变化，依然返回 `PASS`；
   - 按 `out_ports` 列表顺序遍历遇错即 `return`：若 `port_a` 在 `t=500` 出错、`port_b` 在 `t=120` 出错，返回的是 `t=500` 而非全局最早 `t=120`；
   - 输入快照仅取 `t` 时刻前 5 个非时钟端口，时序电路往往缺失上一拍触发输入。

### 3.2 时钟、复位、使能与极性自动识别（零硬编码）

采用“**RTLIL 结构真源优先 + 保守命名回退 + 置信度分级**”策略：

1. **一级真源（`HIGH` 置信度）**：对 Gold 执行 `read_verilog -sv; [chparam]; hierarchy -top <top>; proc; flatten; opt_clean; write_json`，扫描全部时序单元（`$dff`/`$dffe`/`$adff`/`$adffe`/`$sdff`/`$sdffe`/`$aldff`/`$dffsr`/`$dlatch`）：
   - **时钟信号**：追溯 `CLK` 引脚至顶层输入端口，统计驱动触发器数量与 `CLK_POLARITY`（`1`=上升沿、`0`=下降沿）；
   - **异步复位**：追溯 `ARST` 引脚至顶层输入，直接读取 `ARST_POLARITY`（`1`=高有效、`0`=低有效）；
   - **同步复位**：追溯 `SRST` 引脚至顶层输入，直接读取 `SRST_POLARITY`；
   - **门控同步复位探测**：若同步复位写在普通 `$mux` 内（例如被 `EN` 使能门控），分析 `D` 端靠近 `$dff` 的两级 `$mux` 选择端——若某输入控制信号能将多个寄存器统一拉回常量（如 `SP=4, dataOut=0, mem=0`），则标记为 `sync_gated_reset`，并同时记录门控使能极性（初始化期间置有效态）。
2. **二级回退（`MEDIUM` / `LOW` 置信度）**：仅当 RTLIL 因黑盒/特殊写法无法确定引脚溯源时，才匹配通用时钟/复位前缀模式，并在 `RTLProfile.signal_confidence` 降级标注，绝不硬编码任何公开题端口名（如不写死 `Rst`/`EN`/`RW`）。

### 3.3 防假 PASS 五项强制活性自检断言

仿真结束后，在比较输出前或比较同时，必须从 VCD `dut` 作用域提取统计特征并校验 5 项硬断言。**任一项不满足，直接返回 `INCONCLUSIVE`（禁止返回 `SIM_PASS`）**：

| 检查项 | 时序电路阈值（可配置） | 纯组合电路行为 | 拦截的假 PASS 场景 |
| :--- | :--- | :--- | :--- |
| 1. 时钟有效沿数量 | `clk_edges >= min_edges`（默认 `>= 100`，区分 `posedge`/`negedge`） | N/A | `clk` 恒为 `x`/`0`/`1`、时钟频率与采样错配 |
| 2. 复位施加与释放 | 若存在复位：确认至少观测到 `>= 2` 个有效复位沿且随后跳变为无效电平并保持 | N/A | `rst_n` 极性反相导致全程复位、复位从未释放 |
| 3. 复位释放后有效运行周期 | `post_reset_cycles >= min_active_cycles`（默认 `>= 200`） | `stimulus_steps >= 200` | 仿真在复位刚结束即 `$finish` |
| 4. 输入激励覆盖度 | 全部非时钟/非复位输入端口须至少发生 1 次 `0↔1` 翻转（宽信号记录位翻转覆盖率 `>= 60%`） | 同左 | 某关键使能/模式输入恒定为 0（如未测分支或 `EN=0`） |
| 5. 输出活性与已知态 | 每个输出端口至少出现已知 `0/1` 位，且至少有 1 个输出在复位释放后发生过值变化（若全常值输出，需交叉核对 Gold RTL 是否真为常量） | 全输出无全 `x`/`z` 锁死且出现多组已知值 | 输出恒 `x`、恒复位默认 `0` 掩盖功能错误 |

### 3.4 四阶段通用自动激励生成策略

Generated TB 统一使用固定半周期 `T/2 = 5ps`（主时钟周期 `T = 10ps`），**所有输入驱动严格在非有效时钟沿（或建立时间前 `#1`）更新**，复位稳定前可记录初始化轨迹但区分 `reset_phase` 与 `active_phase`：

1. **阶段 1 — 确定性初始化与复位释放**：显式赋 `clk = 0`（下降沿敏感则初始 `1`）；所有异步/同步复位赋有效电平、同步门控使能赋有效电平、其余输入赋 `0`；维持 4 个完整时钟周期后释放复位，先运行 2 个空拍验证初态。
2. **阶段 2 — 定向边界激励**：对每个非时钟/非复位输入端口，自动构造覆盖矩阵：
   - 全 `0`、全 `1`、最高位为 1 其余为 0（有符号最小负值 `100...0`）、符号位 0 其余 1（最大正值 `011...1`）；
   - 单比特游走（`1 << i`，位宽较大时采样关键位 LSB/中位/MSB）；
   - 交替位型（`0x55...`、`0xAA...`）；
   - 显式**偶数与奇数**值（尤其覆盖除法/取模/移位端口最低位）；
   - 控制类 1 位端口独立翻转（含使能关断保持多拍、握手 `valid/ready` 单拍脉冲、连续高电平、反压长停顿）。
3. **阶段 3 — 运行期复位重触发**：在阶段 2 产生非零内部状态后：
   - 若为**异步复位**：在时钟保持无效电平的半周期窗口内施加短复位脉冲（如 `#1; rst=active; #2; rst=inactive; #1;`），精准区分异步复位与同步复位误改；
   - 若为**同步复位**：施加 1–2 个完整时钟周期的有效复位再释放；
   - 对含门控复位信号，额外测试“使能关断时施加复位”以忠实比对门控语义。
4. **阶段 4 — 可复现随机压力激励**：采用固定种子（默认 `0xDEADBEEF`，终审增加第二、第三种子）的 **`xorshift32`**：
   - 位宽 > 32 时多次迭代拼接，绝不使用 LCG 取低位；
   - 允许以低概率（如 1%–2%）触发复位脉冲，其余周期随机驱动数据与控制输入（默认 600–1200 拍，终审加倍）。

### 3.5 全局最早差异定位与多周期上下文快照

修复 `compare_vcd_four_state` 的两项核心算法缺陷：
1. **全局最早差异定位**：
   - 对全部输出端口 `p in out_ports`，独立扫描对齐时间轴找到该端口首个 `gval != cval`（四态字符级严格比较，区分 `0`/`1`/`x`/`z`）的时刻 `t_p`（无差异记为 `None`）；
   - 取全局最早时刻 `t_min = min(t_p for p if t_p is not None)`；
   - 一次性收集 `t_min` 时刻**所有**发生差异的输出端口列表 `diff_ports`。
2. **多周期上下文窗口**：
   - 时序电路提取 `[t_min - 2T, t_min - T, t_min, t_min + T]` 四个采样时刻（按识别到的有效时钟沿对齐）的**全部输入与差异输出**四态快照，格式化为类 `vcd2csv` 紧凑表格；
   - 组合电路提取 `t_min` 及前一跳变时刻的全部输入/输出快照。

### 3.6 边界电路降级策略

- **无时钟（纯组合）**：跳过时钟与复位自检，执行定向边界 + `xorshift32` 随机激励（每步推进 `#10` 稳定后采样），并在 L1 优先完成无界证明。
- **无复位（带初值或未复位寄存器）**：跳过复位释放断言；若存在 `initial` 或声明初值则保留，若为未复位寄存器则提示 L2 只能覆盖双版本同初态 `x` 传播，强制叠加 L1 `clk2fflogic -set-init-undef`。
- **多时钟**：为检测到的 `N` 个时钟分配**互质半周期**（如 `#5`、`#7`、`#11`），避免相位锁定漏检跨时钟域交互；活性检查分别统计每个时钟的有效沿数。
- **无法可靠识别时钟/复位**：**禁止盲目猜极性生成假 TB**。直接标注 `signal_confidence=LOW`，L2 返回 `INCONCLUSIVE`，优先依赖无需信号识别的 L1 `clk2fflogic` 短 BMC 验证，并若候选无法取得可靠等价证据则在终审阶段安全回退 Gold。

---

## 4. 参数化与四态语义保护规范

### 4.1 十一类关键语义边界分析与保护规则

| 语义场景 | 常见误改风险 | 自动化检测方法 | 保护策略与验证要求 |
| :--- | :--- | :--- | :--- |
| 1. `parameter` 非默认值 | 优化时用默认字面量写死位宽/常量 | 源码解析 `parameter` 列表 + 默认值；非默认 `chparam` 探针 | L0 强校验参数名与默认值；终审对 Gold 支持的替代参数集重跑 L0/L1/L2 |
| 2. 参数化端口位宽 | 截断表达式或展开 `[23:0]` 替换 `[DAT_WIDTH-1:0]` | 对比符号位宽表达式与 Yosys 展开位宽 | Prompt 强制要求保留参数化端口与 `localparam` 推导 |
| 3. `signed`/`unsigned` 运算 | 误删 `signed`、混用有/无符号比较导致扩展规则改变 | 源码关键字 + RTLIL `A_SIGNED`/`B_SIGNED` | L0 核对端口 `signed` 属性；L1 完整涵盖负值/溢出边界 |
| 4. `X/Z` 传播 | 把 `default: y = 1'bx;` 擅改成 `1'b0` 或 `1'b1` | 扫描 RTLIL `'x'/'z'` 常量及未驱动位 | 严禁 `-ignore_gold_x`；优先 Yosys `-keepdc` SAT 与四态 VCD |
| 5. 未初始化寄存器 | 假设上电值为 `0` 引入不可达优化 | RTLIL 检出无 `init` 属性且无复位的 FF | 使用 `-set-init-undef` 进行有界检查与 `x` 传播仿真 |
| 6. 未复位寄存器 | 擅自在复位分支补写 `FULL = 0;` | 对比 Gold 各 FF 的 `ARST`/`SRST` 属性集合 | Prompt 显式列出未复位寄存器黑名单；L1a `clk2fflogic` + L1 `-keepdc` 拦截 |
| 7. `casex`/`casez` | 改写时将 `?`/`z` 误作普通比特或重排重叠优先级 | AST/正则扫描 `casex`/`casez` 与 `full_case`/`parallel_case` | 提示词标红保护；若含 `'x'` 必须经 `-keepdc` 与四态仿真验证 |
| 8. 除零行为 | 擅自加 `assume(B != 0)` 或改动除零返回 `0`/饱和值 | 扫描 `/`、`%` 或除法结构并检查无假设 miter | **严禁缩域假设**；L2 定向激励强制注入除数 `0` |
| 9. 同步与异步复位 | 将 `always @(posedge clk or negedge rst_n)` 改为同步复位（或反之） | RTLIL `$adff` vs `$sdff` 类型比对 | L1a `clk2fflogic` + L2 异步半周期短复位脉冲直接拦截 |
| 10. `valid`/`ready` 握手 | 产生虚假脉冲、把断言放进 `if(valid)` 门控漏检 | L1/L2 对全部输出端口无条件全周期逐位断言 | 禁止门控断言；L2 定向覆盖反压停顿、背靠背脉冲与空泡 |
| 11. Gold 原始逻辑缺陷 | 模型“好心修复”Gold 的奇怪条件（如定点减法同号相减/异号相加） | 等价性始终以传入 Gold 为唯一真相 | System Prompt 强约束：“Gold 的任何异常行为均为规范本身，改动即判 FAIL” |

### 4.2 验证工具能力与证明边界矩阵

| 验证手段 | 四态 `'x'/'z'` 忠实度 | 无界证明能力 | 大型算术/乘法 | 异步复位/多时钟 | 可获得的最高状态 |
| :--- | :---: | :---: | :---: | :---: | :--- |
| Yosys `miter -equiv` + `-keepdc` + `sat` | **高（原生保留 `'x'`）** | 组合无界；时序有界 (`-seq K`) | 较慢（需位级展开） | 需配合 `clk2fflogic` | 组合 `PROVEN` / 时序 `BOUNDED_PASS` |
| Yosys `&fraig -y` + `sat` | 低（仅二态，需先过 `dead-X`） | 组合无界 | **强（结构等价加速）** | 仅限纯组合 | `PROVEN`（标 `2state_unbounded_xfree`） |
| SBY `smtbmc bitwuzla`/`boolector` | 低（二态抽象） | 组合/k-induction 支持 | 中-强（字级 SMT） | 单时钟为主 | `PROVEN`（仅二态子域）/ `BOUNDED_PASS` |
| SBY `abc pdr` | 低（二态抽象） | **强（时序无界 PDR）** | 弱-中 | 需 `initial assume` 复位 | `PROVEN`（标 `2state_post_reset_unbounded`） |
| EQY (`strategy sat`) | 低-中（取决于策略） | 分区局部证明 | 中 | 适合结构保留改写 | `PROVEN`（局部未改名结构） |
| Icarus Verilog 4-state VCD | **高（完整 IEEE 1364 四态）** | 无（有限激励） | **极强（毫秒-秒级）** | **高（支持异步短脉冲/多钟）** | `SIM_PASS` |

> **关键结论**：并非所有电路都能在课程预算内获得完整无界四态 `PROVEN`。含 `'x'` 传播的时序电路（如未复位状态/非有效拍输出 `4'hx`）在现有开源工具链下，标准可靠路径是“**二态 SBY PDR 无界证明有定义子域 + Yosys `-keepdc` 有界序列 SAT + 增强四态 VCD 仿真**”，报告中必须如实区分 `PROVEN` 与 `BOUNDED_PASS + SIM_PASS`，严禁夸大证明强度。

### 4.3 `SemanticGuardrails` 自动注入机制

M1 `RTLAnalyzer` 确定性生成结构化护栏字典，并在每次 Prompt 中以紧凑清单呈现（约 40–80 Tokens）：

```json
{
  "preserve_interface": "top=..., params=[name=default,...], signed_ports=[...]",
  "detected_4state_sites": ["line 35: 1'bx literal"],
  "unreset_registers": ["FULL", "stack_mem"],
  "reset_style": {"signal": "rst_n", "active": "low", "sync": false},
  "forbidden_actions": [
    "Do NOT fix original Gold quirks or add missing resets",
    "Do NOT replace RTL with mapped gate-level netlist",
    "Do NOT hardcode parameter default widths"
  ]
}
```

---

## 5. 多候选搜索与信任隔离 `ElitePool` (`src/workflow/elite_pool.py`)

### 5.1 搜索策略权衡结论

针对 50 元 DeepSeek 额度、`S_token + S_runtime` 占 20%、每题合理迭代上限 3–6 轮的现实约束：
- **不采用**完整 NSGA-II / 大种群演化：评估与 LLM 调用次数过多，Token 成本失控；
- **不采用**宽束深层 Beam Search（如 `beam=4, depth=5`）：需要 20 次 LLM 生成，边际收益远低于 Token 惩罚；
- **采用：轻量级多锚点 Pareto 搜索（Lightweight Multi-Anchor Pareto Pool）**。维护上限为 `K = 4` 的非支配前沿与固定命名锚点，每轮只生成 **1 个主候选**（预算充裕且瓶颈多义时最多并行 2 个），兼顾跳出局部最优与极致 Token 效率。

### 5.2 代理目标与候选角色

代理打分公式（值越小越优）：

$$J(c) = 0.5 \cdot \frac{\text{Area}(c)}{\text{Base\_Area}} + 0.3 \cdot \frac{\text{Delay}(c)}{\text{Base\_Delay}}$$

池内 6 类逻辑角色：

| 角色 | 定义与更新规则 | 作用 |
| :--- | :--- | :--- |
| `Gold` | 原始不可变基线（`J = 0.8000`，默认入池） | 绝对安全保底与探索重启源 |
| `Best-Score` | 当前最高信任层内 `J` 最小的候选 | 利用（Exploitation）主锚点与默认交付首选 |
| `Best-Area` | 当前最高信任层内 `Area` 最小的候选 | 偏面积分支锚点（允许 Delay 略高于 `Best-Score`） |
| `Best-Delay` | 当前最高信任层内 `Delay` 最小的候选 | 偏延时分支锚点（允许 Area 略高于 `Best-Score`） |
| `Pareto Front` | 所有不被其他同层/更高层候选在 `(Area, Delay)` 双维度支配的集合（上限 `K <= 4`） | 维持 Area-Delay 多样性，防止单点贪心锁死 |
| `Pending` | 仅通过 `SIM_PASS` 或 `BOUNDED_PASS` 的低信任度候选集合 | 隔离管理，等待 `FinalVerifier` 升级复验，**禁止覆盖 Tier 1** |

### 5.3 信任层级隔离规则

- **Tier 1**：`PROVEN`（无界数学等价证明）
- **Tier 2**：`BOUNDED_PASS` + `SIM_PASS`（有界形式化 + 增强四态仿真通过）
- **Tier 3**：`SIM_PASS`（仅增强四态仿真通过）

**隔离铁律**：
- 任何 Tier 2/3 候选不得覆盖或替换 Tier 1 的 `Best-Score` / `Best-Area` / `Best-Delay`；
- 最终交付排序遵循 `(trust_tier_rank, J, area_um2, delay_ps)`，优先交付已严格证明的最优候选；若 Tier 2/3 候选在 `J` 上显著优于 Tier 1（如 `ΔJ >= 3%`），`FinalVerifier` 会在终审阶段给予额外形式化预算尝试将其升级为 Tier 1。

### 5.4 去重、父候选选择、异常过滤与持久化

- **三级去重**：
  1. 规范化 RTL（去注释/多余空白）的 SHA-256 哈希精确匹配；
  2. 失败/劣解哈希表 `rejected_hashes`，避免 LLM 反复产出已知等价错误或已证无效改写；
  3. PPA 指纹 `(round(Area, 3), round(Delay, 2))` 去重（同指标仅保留源码更短/结构更清晰或验证层级更高者）。
- **父候选选择与探索-利用平衡（确定性可复现）**：
  - Round 1：固定以 `Gold` 为父候选，执行高把握等价安全优化；
  - 上轮刷新 `Best-Score`：继续利用 `Best-Score` 深挖新暴露瓶颈；
  - 连续 1 轮无提升：切换至 `Best-Delay` 或 `Best-Area`（优先选尚未探索过的分支）并切换优化策略族；
  - 连续 2 轮无提升：若仍有预算且有新策略族未试，从 `Gold` 重启一次差异化结构重写；否则触发 `patience` 早停。
- **非法候选与异常指标过滤**：若综合返回 `area_um2 <= 0`、`delay_ps is None`、`seq_cells` 暴增异常（组合电路变成时序电路）、或 `J > 1.20`（严重劣化）且未形成有效 Pareto 权衡，一律拒收不入池。
- **磁盘快照持久化与安全回滚**：每次池更新原子写入 `output/<run_id>/<case>/pool_state.json` 及 `candidates/<hash>.v`（含完整验证证据路径）；任何进程中断、API 崩溃或异常都能从磁盘恢复历史最优。

---

## 6. 综合瓶颈诊断与 LLM 动态优化决策

### 6.1 统一综合口径 (`src/synthesis/evaluator.py`)

与裁判脚本严格保持一致，保证内部评估与外部打分零口径漂移：

```text
read_verilog -sv <rtl>
[chparam -set ...]
hierarchy -check -top <top>
synth -flatten -top <top> -noabc
check -assert
dfflibmap -liberty NangateOpenCellLibrary_typical.lib
abc -liberty NangateOpenCellLibrary_typical.lib -constr abc.constr   # BUF_X1, load 10
opt_clean
stat -json -liberty NangateOpenCellLibrary_typical.lib <top>
write_json mapped.json
read_liberty -lib NangateOpenCellLibrary_typical.lib
delete t:*DFF* t:*SDFF* t:DLH* t:DLL* t:TLAT*
ltp -noff <top>
```

### 6.2 三层瓶颈信息提取与工具边界

| 提取层次 | 具体指标 | 实际工具来源 | 局限与额外映射需求 |
| :--- | :--- | :--- | :--- |
| **直接可用（映射后报告）** | 总面积、组合面积、时序面积与占比、总单元数、按单元类型面积分布与 Top-K、LTP 逻辑深度、ABC `Delay (ps)`、关键路径门序列 + Arrival (`Df`) + Slew (`S`) + `Cin/Cout` + 扇出 (`G`)、组合起止点 | `stat -json` + `abc stime -p` + `ltp -noff`（已从 `output/unified_baseline_dual/case7/synth_gold/gold.log` 与 `case2/synth_gold/gold.log` 实测确认） | 时序电路 `stime -p` 的 `End-point` 可能是内部匿名线（如 `$auto$rtlil.cc:3445:MuxGate$1605`） |
| **直接可用（RTLIL 预映射层）** | 算术单元分布（`$add`/`$sub`/`$mul`/`$div`/`$alu`）、`cmp+sub` 配对链、长 MUX 级联（`$mux`/`$pmux`）、重复寄存器、FSM 候选、高扇出网线 | techmap 前 `write_json` + 结构分析器（借鉴 `structure_analyzer.py`） | 仅代表源结构特征，不直接等同映射后时序瓶颈 |
| **需额外映射（Post-map 反标）** | 将匿名关键路径起止点反标为 `reg:<name>.Q` / `reg:<name>.D` 及源码 `src` 行号；计算门级高扇出节点 Top-K；关联关键路径进位链门型（如连续 `AOI21_X4`/`OAI21_X4`/`NOR4_X4`/`NAND4_X4`） | 遍历 `mapped.json` 中 Liberty 判定为 FF/Latch 的引脚及 `netnames` 的 `attributes.src` 属性 | 经 `abc` 重映射后的内部节点会丢失部分源线名，仅边界寄存器与主端口可可靠反标 |

### 6.3 紧凑瓶颈摘要卡（~200–350 Tokens）

避免将数百行原始 Yosys 日志送给 LLM，压缩为标准 JSON `BottleneckReport`：

```json
{
  "area_um2": 115.18, "comb_area_um2": 115.18, "seq_area_um2": 0.0, "seq_ratio": 0.0,
  "delay_ps": 781.59, "ltp_depth": 12,
  "top_cells_by_area": [["XNOR2_X1", 12, 19.15], ["NAND4_X4", 3, 14.36], ["NOR4_X4", 3, 14.36]],
  "critical_path": {
    "start": "rnd_mode_i[0]", "end": "abs_rounded_o[23]",
    "gates": ["XNOR2_X1", "OAI33_X1", "NAND4_X2", "NOR4_X4", "NAND4_X4", "...(4)...", "XOR2_X2"],
    "max_slew_ps": 117.0, "max_fanout_node": "OAI33_X1(fo=4)"
  },
  "rtlil_patterns": ["late_control_into_wide_inc_chain", "mux_cascade"],
  "recommended_strategies": ["control_data_decouple", "carry_select_precompute"]
}
```

### 6.4 通用电路特征 → 动态优化策略映射表（零公开题硬编码）

| 检出的通用瓶颈特征 | 推荐策略族 | 适用条件与预期收益 |
| :--- | :--- | :--- |
| 相同子表达式 / 多分支重复算术（`$add`/`$sub` 与 `$mux` 并存） | 公共子表达式提取、资源共享 | 降低组合面积 |
| 冗余位宽 / 常量传播 / 不可达分支 | 位宽优化、布尔逻辑化简、条件表达式重构 | 同时降低面积与深度 |
| 长级联 `$mux`/`$pmux`（深度 ≥ 4）或优先级编码 | 多路选择器重构、平衡译码树 | 缩短关键路径 Delay |
| 晚到窄控制信号串行驱动宽加法/递增进位链（如关键路径起于控制位且经连续 `NOR4/NAND4/AOI21`） | 控制/数据解耦、并行预计算、Carry-Select | **显著缩短 Delay**（可同时减少驱动放大缓冲面积） |
| 宽位加减/比较链（`width >= 16`） | 进位链优化、前缀树结构（Kogge-Stone / Brent-Kung） | 降低对数级逻辑深度 |
| 多操作数累加 / 连乘 / 规约链 | 运算树平衡（Tree Balancing） | 将 O(N) 深度降为 O(log N) |
| 重复寄存器（相同 `CLK/RST/EN/D`）或多余流水暂存 | 冗余状态合并、死寄存器裁剪 | **显著降低时序面积占比** |
| FSM 独热/格雷/二进制编码冗余或输出译码过深 | 状态机编码优化、输出逻辑重构 | 降低状态译码延迟或 FF 面积 |

### 6.5 从 `output/manual_opt_case2/` 提炼的可泛化经验

复盘 `output/manual_opt_case2/` 实测结果（`Area 115.178 → 109.060 µm² (-5.31%)`、`LTP 12 → 7 (-41.67%)`、`Delay 781.59 → 368.30 ps (-52.88%)`、`Formal=PASS`、`Sim=PASS`）：
- **原始瓶颈日志信号**：`gold.log` 清楚显示 `Start-point = rnd_mode_i[0]`（控制信号），经过 `OAI33_X1`（`Slew=117.0 ps`）后进入 7 级高驱动力 `NOR4_X4/NAND4_X4` 进位链，终点 `abs_rounded_o[23]`。
- **泛化提炼（不涉及模块名 `fp_rounding`）**：
  1. **瓶颈模式识别**：当关键路径满足“起点为窄位宽控制/模式输入（或非数据总线） + 中段经过 `≥ 4` 级大驱动进位链单元（`NOR4_X4`/`NAND4_X4`/`AOI21_X4`/`OAI21_X4`） + 终点为宽输出总线高位”时，确定性诊断器发出 `late_control_into_wide_inc_chain` 通用标签；
  2. **通用策略模板**：指示 LLM “将晚到控制信号判定与数据路径算术预计算解耦，对宽数据路径按 8-bit 等小块并行预计算，顶层用 Carry-Select 选择最终结果；若存在 `'x'` 默认分支，用显式 `invalid ? {W{1'bx}} : result` 保持四态语义”。
  3. **风险提醒**：必须同时验证参数化通用性（如 `generate` 分块适配任意 `DAT_WIDTH`，且勿写死 `24`），本项应在 M2 补齐非默认参数回归。

---

## 7. 精简且完整的 LangGraph 状态机设计

### 7.1 节点合并原则（18 职责 → 14 高内聚 LangGraph 节点）

将高度相邻、同属 0-Token 确定性执行的职责合理合并，避免过度拆分造成 Checkpoint 序列化与调试负担：

| LangGraph 节点 ID | 覆盖的概念职责 | 节点类型 | 消耗 Token | 支持缓存 | 可并行 |
| :--- | :--- | :---: | :---: | :---: | :---: |
| `InitAndAnalyze` | `InputManager` + `RTLAnalyzer` | 确定性工具 | 否 | 是 (SHA-256) | 否 |
| `BaselineSynthAndDiagnose` | `BaselineSynthesis` + `BottleneckAnalyzer` | 确定性工具 | 否 | 是 | 否 |
| `PlanAndBudgetGate` | `BudgetController[pre-call]` + `StrategySelector` | 控制节点 | 否 | 否 | 否 |
| `CandidateGenerator` | `CandidateGenerator` | **LLM 节点** | **是** | 前缀缓存 | 可选 (≤2) |
| `L0Lint` | `L0Lint` | 验证节点 | 否 | 是 | 否 |
| `L1Formal` | `L1Formal` | 验证节点 | 否 | 是 | 子引擎可并行 |
| `L2Simulation` | `L2Simulation` | 验证节点 | 否 | 是 | 多种子可并行 |
| `CounterexampleExtractor` | `CounterexampleExtractor` | 确定性工具 | 否 | 否 | 否 |
| `PatchRepair` | `PatchRepair` | **LLM 节点** | **是** | 前缀缓存 | 否 |
| `CandidateSynthAndDiagnose` | `CandidateSynthesis` + `BottleneckAnalyzer` | 确定性工具 | 否 | 是 | 否 |
| `EvaluateAndUpdatePool` | `ScoreEvaluator` + `ElitePoolManager` | 控制节点 | 否 | 否 | 否 |
| `StopController` | `BudgetController[ledger]` + `StopController` | 控制节点 | 否 | 否 | 否 |
| `FinalVerifier` | `FinalVerifier` | 验证+控制 | 否 | 否 | 多轨可并行 |
| `ReportGenerator` | `ReportGenerator` | 确定性工具 | 否 | 否 | 否 |

### 7.2 轻量级 `AgentState` TypedDict 定义

大体积产物（VCD、日志、RTL 文本）统一落盘，状态仅保存轻量结构化字段与路径：

```python
class AgentState(TypedDict, total=False):
    # --- 任务元信息 ---
    run_id: str
    case_id: str
    gold_path: str
    work_dir: str
    # --- M1 静态分析与基线诊断 ---
    rtl_profile: dict            # top, ports(signed/width/dir), params(name,default), clk/rst, 4state, confidence
    semantic_guardrails: dict    # 不可变约束清单
    baseline_metrics: dict       # area_um2, comb_area, seq_area, ltp_depth, delay_ps
    baseline_bottleneck: dict    # BottleneckReport
    # --- 迭代控制与搜索 ---
    round_idx: int
    max_rounds: int
    no_improve_streak: int
    active_parent_id: str        # Gold / Best-Score / Best-Area / Best-Delay 节点 ID
    active_strategy: str
    strategy_history: list[str]
    pool_path: str               # pool_state.json 持久化路径
    best_candidate_id: str
    rejected_hashes: list[str]
    sliding_history: list[dict]  # 滑动窗口最近 3 轮精简摘要
    # --- 当轮候选与验证 ---
    cand_id: str
    cand_path: str
    cand_hash: str
    repair_count: int
    max_repairs: int
    verify_status: str           # VerificationStatus 枚举值
    proof_scope: str
    subcheck_results: dict       # {l0, l1_bmc, l1_sby, l1_4state, l1_eqy, l2_sim}
    failure_class: str           # 8 类错误分类之一
    counterexample: dict | None  # ≤15 行 CounterexampleSummary
    cand_metrics: dict | None
    cand_bottleneck: dict | None
    cand_score_j: float | None
    # --- 预算与账本 ---
    prompt_tokens_used: int
    completion_tokens_used: int
    token_budget_in: int
    token_budget_out: int
    elapsed_seconds: float
    runtime_budget_s: float
    llm_calls_used: int
    # --- 终审与交付 ---
    stop_reason: str
    final_verdict: dict          # FinalVerdict（含回滚轨迹、交付路径、信任层级）
    report_path: str
    error_message: str | None
```

### 7.3 14 节点逐项规格表

| 节点 | 输入数据 | 输出数据 | 读写关键状态 | 使用工具 | 成功条件 | 失败条件 | 异常处理 | 下一节点 |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `InitAndAnalyze` | `gold_path`, 配置 | `RTLProfile`, `SemanticGuardrails` | 写 `rtl_profile`, `semantic_guardrails`, `gold_hash` | Python 解析 + Yosys `write_json` | 顶层解析成功 | Gold 无法读取/语法错 | 终止任务并写错误报告 | 成功 → `BaselineSynthAndDiagnose`；失败 → `ReportGenerator` |
| `BaselineSynthAndDiagnose` | `gold_path`, `rtl_profile` | `baseline_metrics`, `baseline_bottleneck`, 初始 `Gold` 入池 | 写 `baseline_*`, `pool_path` | Yosys + ABC + Nangate45 | `area>0` 且指标完整 | 综合超时/崩溃 | 降级跳过部分诊断或终止 | 成功 → `PlanAndBudgetGate`；致命错误 → `ReportGenerator` |
| `PlanAndBudgetGate` | `pool_state`, 预算账本, `strategy_history` | `active_parent_id`, `active_strategy`, 放行信号 | 写 `active_*`, `round_idx` | 确定性策略表 + 预算计算器 | 剩余预算 ≥ 预估单轮成本且未超轮次 | 预算不足 / 无剩余策略 | 优雅置 `stop_reason` | 放行 → `CandidateGenerator`；阻断 → `FinalVerifier` |
| `CandidateGenerator` | 父候选 RTL, 瓶颈卡, 护栏, 滑动历史 | `cand_path`, `cand_hash`, Token 消耗 | 写 `cand_*`, 累加 `*_tokens_used`, `llm_calls_used` | DeepSeek API (或 MockLLM) | 抽出合法 Verilog 代码且非哈希重复 | API 失败/截断/重复输出 | 指数退避重试≤2次；仍败则跳过本轮 | 有效 → `L0Lint`；重复 → `StopController`；API 耗尽 → `FinalVerifier` |
| `L0Lint` | `cand_path`, `gold_path`, `rtl_profile` | L0 检查结果 | 写 `subcheck_results.l0`, `verify_status` | `iverilog`, `verilator`, Yosys `check`, 静态红线 | 语法+接口+参数默认值+`signed`+非网表全过 | 任一红线/签名/语法失败 | 工具缺席记 `ERROR` | `PASS` → `L1Formal`；`FAIL` → `CounterexampleExtractor`；`ERROR` → `StopController` |
| `L1Formal` | `gold_path`, `cand_path`, `rtl_profile` | L1 子结果集（BMC/SBY/`-keepdc`/EQY） | 写 `subcheck_results.l1_*`, `verify_status`, `proof_scope` | Yosys SAT / `&fraig` / SBY / EQY | 无反例且完成证明或有界 | 确凿反例 `FAIL` 或全部超时 | `TimeoutExpired` 标 `TIMEOUT`；崩溃标 `ERROR` | `PROVEN` → `CandidateSynthAndDiagnose`；`FAIL` → `CounterexampleExtractor`；`BOUNDED_PASS`/`TIMEOUT`/`ERROR` → `L2Simulation` |
| `L2Simulation` | `gold_path`, `cand_path`, `rtl_profile` | L2 活性指标 + 4 态 VCD 比对 | 写 `subcheck_results.l2_sim`, 裁决最终 `verify_status` | 自动 TB 生成器 + `iverilog`/`vvp` | 5 项活性全过且四态完全一致 | 不等价 `FAIL` 或活性未过 `INCONCLUSIVE` | 超时标 `TIMEOUT` | `SIM_PASS`/`BOUNDED_PASS+SIM_PASS` → `CandidateSynthAndDiagnose`；`FAIL` → `CounterexampleExtractor`；其他 → `StopController` |
| `CounterexampleExtractor` | L0/L1/L2 日志与 VCD | ≤15 行 `CounterexampleSummary`, `failure_class` | 写 `counterexample`, `failure_class` | SAT 解析器 + `vcd2csv` 风格提取器 | 成功生成压缩反例 | 解析失败退回截断尾日志 | 不抛异常，保留原始路径 | 若 `repair_count < max_repairs` 且属可修复类且预算够 → `PatchRepair`；否则入 `rejected_hashes` → `StopController` |
| `PatchRepair` | 当前 `cand_path`, `counterexample`, `failure_class` | 补丁后 `cand_path` | `repair_count += 1`, 累加 Token | `SEARCH/REPLACE` 解析器 + DeepSeek API | 补丁精确匹配且应用成功 | 匹配失败/API 异常 | 失配则放弃本轮不盲改整文件 | 成功 → **`L0Lint`**（强制重走全链）；失败 → `StopController` |
| `CandidateSynthAndDiagnose` | `cand_path`, `rtl_profile` | `cand_metrics`, `cand_bottleneck`, `cand_score_j` | 写 `cand_metrics`, `cand_bottleneck`, `cand_score_j` | Yosys + ABC + Nangate45 | 合法面积/深度/延时 | 异常指标/综合失败 | 超时/崩溃放弃本轮候选 | → `EvaluateAndUpdatePool` |
| `EvaluateAndUpdatePool` | `cand_*`, `verify_status`, `pool_state` | 更新后 `pool_state.json`, 是否刷新最优 | 写 `pool_path`, `no_improve_streak`, `best_candidate_id` | `ElitePool`（信任隔离+Pareto） | 合法入池并落盘快照 | 劣化/重复/异常拒收 | 原子写入防文件损坏 | → `StopController` |
| `StopController` | 预算账本, `no_improve_streak`, `round_idx`, 收益差 | 是否终止与 `stop_reason` | 写 `stop_reason`, 压缩 `sliding_history` | 确定性规则判定 | 满足早停/轮次/预算/低收益条件 | 未满足继续迭代 | 捕获上游异常安全收尾 | 终止 → `FinalVerifier`；继续 → `PlanAndBudgetGate` |
| `FinalVerifier` | 排序后 `ElitePool` 候选队列 | `FinalVerdict` 与交付 RTL 路径 | 写 `final_verdict` | `unified_eval.py`（公开题）/ 加严 L1+L2+非默认参数（未知题） | 最优候选通过结构化终审 | 候选 FAIL/TIMEOUT/ERROR 无法交付 | **移除失败候选，循环取下一名；全部失败回退 Gold** | 得出最终交付物 → `ReportGenerator` |
| `ReportGenerator` | `AgentState`, `FinalVerdict`, 轨迹 JSON | `report.md`, `summary.json`, `optimized.v` | 写 `report_path` | Python 模板生成器 | 成功落盘（UTF-8 无 BOM + LF） | 写盘失败 | 报错并返回非零退出码 | `END` |

---

## 8. 反例驱动的错误分类与局部修复 (`src/optimizer/patcher.py`)

### 8.1 八类错误分类与差异化路由

| 错误类别 | 典型触发源 | 处置方式 | 是否调 LLM | 备注 |
| :--- | :--- | :--- | :---: | :--- |
| `SYNTAX_ERROR` | L0 `iverilog`/`yosys` 编译错 | `SEARCH/REPLACE` 局部补丁（附精确行号与报错） | 是 | 消耗最少输出 Token |
| `INTERFACE_ERROR` | L0 端口名/顺序/位宽/`signed`/参数默认值不符 | **优先确定性脚本恢复 Gold 模块头部签名**（若体部引用兼容），否则 `SEARCH/REPLACE` 修复 | 否/是 | 不白费 Token 修头声明 |
| `COMB_NEQ` | L1 组合 SAT `FAIL` / L2 组合 `FAIL` | 携带 SAT Witness 精准输入+差异输出做 `SEARCH/REPLACE` 补丁 | 是 | 明确对比 `gold vs cand` |
| `SEQ_NEQ` | L1a `clk2fflogic` / L1b SBY / L2 时序 `FAIL` | 携带触发拍及前一拍状态快照做 `SEARCH/REPLACE` 补丁 | 是 | 重点提示复位/边沿/握手延迟 |
| `X_STATE_MISMATCH` | L1 `-keepdc` / L2 四态 `x/z` 差异 | 携带 `x` 差异周期与 `SemanticGuardrails`，要求恢复原始四态分支或去除擅补复位 | 是 | 禁止删改 Gold 原有 `'x'` |
| `VERIFY_TIMEOUT` | L1/L2 `TimeoutExpired` | **不送 LLM 瞎改代码**；自动切换验证引擎（`&fraig` / `bitwuzla` / `boolector`）或降级 L2 | 否 | 避免误杀有效优化 |
| `PPA_REGRESSION` | 综合 `J` 劣化或无提升 | 记入 `sliding_history` 与策略黑名单，下轮切换策略族与父候选 | 否 | 不在劣化分支上打补丁 |
| `TOOL_ERROR` | 可执行文件缺失、内存超限、脚本故障 | 查环境、清临时目录、有限重试 1 次后熔断记录 `ERROR` | 否 | 绝不把工具崩溃当代码错 |

### 8.2 `SEARCH/REPLACE` 约束与重验铁律

- 补丁协议严格限定为：
  ```text
  <<<<<<< SEARCH
  （精确匹配的原始行）
  =======
  （替换后的新行）
  >>>>>>> REPLACE
  ```
- **次数上限**：每个候选最多触发 `max_repairs = 2` 次局部修复；超过上限或 `SEARCH` 块无法唯一匹配时，直接放弃该候选并将其哈希写入 `rejected_hashes`。
- **全链路重验铁律**：任何经过 `SEARCH/REPLACE` 修改或头部恢复的候选，**必须重新进入 `L0Lint` → `L1Formal` → (`L2Simulation`)** 完整验证流程，严禁跳过验证直接综合或入池。

---

## 9. 预算控制与收敛机制 (`src/workflow/budget.py`)

### 9.1 50 元 DeepSeek 额度预算分配方案

课程输入/输出 Token 敏感度差异显著（输出价格高且受 `3.1M` 额度约束），采用**输入/输出分账独立硬上限**：

| 电路规模分档 | 判定特征 | 动态最大轮数 | 单题 `prompt_tokens` 上限 | 单题 `completion_tokens` 上限 | 单轮 LLM 调用上限 | 单题墙钟上限 |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: |
| Tier S（小型组合） | 纯组合、`< 80` 行 | 3 | 12,000 | 4,000 | 3（1生成+2修复） | 120s |
| Tier M（大组合/中时序） | `80–160` 行或含算术/状态机 | 4 | 20,000 | 6,000 | 3 | 240s |
| Tier L（大型未知时序） | `> 160` 行或 `>= 12` 端口 | 5 | 28,000 | 9,000 | 3 | 360s |

- **全局批跑预算护栏**：单次全量 12 题（8 公开 + 4 模拟 Hidden）设置总输入上限 `300,000`、总输出上限 `100,000`（远低于 50 元上限，留足实验与消融余量），且 CLI 支持 `--max-cost-cny` 软硬熔断。

### 9.2 前置预算闸门（Pre-Call Gate）

在每一次 DeepSeek API 调用和耗时 EDA 任务（`> 15s` 的 L1/终审）启动**前**执行检查：
- 预估本次调用成本 `est_in = len(prompt) / 3`、`est_out = max_tokens_cap`；
- 若 `used_in + est_in > limit_in` 或 `used_out + est_out > limit_out` 或 `elapsed + est_runtime > runtime_budget_s`：立即阻断调用，直接路由 `FinalVerifier` 交付当前最优解；
- 杜绝“轮次完成后才发现已超预算”。

### 9.3 收敛、缓存、重试与上下文压缩

- **早停策略**：连续无提升 `patience = 2` 轮且无未试锚点/策略族即停；若最新一轮刷新收益 `ΔJ < 0.005`（0.5%）且连续 2 轮低收益，提前终止。
- **API 容错**：针对 `429` 限流、连接超时与高峰期抖动（工作日 9:00–12:00 / 14:00–18:00），采用指数退避（2s / 6s）最多重试 2 次；仍失败则返回 `FinalVerifier` 安全回滚 `ElitePool`。
- **内容寻址缓存**：以 `(sha256(normalized_rtl), params_key, tool_version)` 为键缓存综合结果与 L0/L1/L2 验证结果到 `output/.cache/`，消除重复综合与重复验证开销。
- **失败候选去重**：`rejected_hashes` 拦截重复代码，节省无效验证与综合时间。
- **Prompt 前缀稳定与历史压缩**：System Prompt 与 Gold 接口护栏固定在前缀（最大化 DeepSeek Prompt Prefix Cache 命中率）；历史仅保留“基线指标 + 当前最优摘要 + 最近 3 轮滑动窗口改动与结果（单轮 ≤ 2 行）”。

---

## 10. 独立终审与失败回滚机制

### 10.1 终审回滚闭环流程 (`src/workflow/final_verifier.py`)

```text
ElitePool 候选排序（按 trust_tier_rank ↑, J ↑, Area ↑, Delay ↑，剔除 Gold 以外已隔离项）
  │
  ▼
弹出队首最优候选 C（若队列为空 → 回退 Gold RTL，标注 FALLBACK_GOLD）
  │
  ▼
执行独立终审：
  ├── 公开题：scripts/unified_eval.py --formal --eqy --tb-mode both --strict-exit
  └── 未知题：加严 L1（2× 超时 + 备选引擎）+ 多随机种子 L2（3× seed, 2× 周期）+ 合法非默认参数探针
  │
  ▼
依据结构化 FinalVerdict 判定（绝不仅看进程退出码！）
  ├── PASS（static_audit==CLEAN 且无任何 FAIL 且达交付层级）→ 锁定正式交付 C
  └── FAIL / DISQUALIFIED / ERROR / INCONCLUSIVE → 记录失败证据，隔离移除 C，回到队列取下一名重新终审
```

- **Gold 保底不变量**：在最坏情况下（全部优化候选终审失败），系统 100% 自动回退交付未经修改的原始 Gold RTL，守住 Hidden Case `a > 40%` 功能等价基本盘。

### 10.2 `scripts/unified_eval.py` 必改升级清单（M0-Fix 规格）

| 缺陷编号 | 现有位置 | 具体改造要求 |
| :--- | :--- | :--- |
| U1 | L461–L561 | `run_formal_checks()` 增加执行 `manifest.json` 中的 `eqy`（受 `--eqy` 开关控制），输出 `subchecks.eqy` |
| U2 | L640, L668 | `--tb-mode` 增加 `both` 选项，同时执行 `unified_tb` 与 `official_tb` 并分别记录 `sim_unified` / `sim_official` |
| U3 | L403, L457, L505, L534, L551–L556 | 单独捕获 `subprocess.TimeoutExpired` 标 `TIMEOUT`；区分 SBY/Yosys 反例 `FAIL` 与工具崩溃 `ERROR`；修正聚合优先级为 **`FAIL > ERROR > INCONCLUSIVE > TIMEOUT > PASS`** |
| U4 | L736 | 增加 `--strict-exit` 与顶层 `overall_verdict` JSON 字段；任意候选 `FAIL`/`ERROR`/`DISQUALIFIED` 时返回非零退出码（`0`=全部合规PASS，`2`=存在不等价FAIL，`3`=存在TIMEOUT/ERROR/INCONCLUSIVE，`4`=静态审计红线违规） |
| U5 | L712–L722 | 静态审计出现红线标志（`MISSING_TOP`/`PORT_SIGNATURE_MISMATCH`/`PARAM_HEADER_MISMATCH`/`PARAM_DEFAULT_MISMATCH`/`MAPPED_WRAPPER_MODULE`/`YOSYS_INTERNAL_CELLS`/`BITBLAST_NETLIST_ASSIGNS`/`NON_DEFAULT_PARAM_HAZARD`）时标记 `DISQUALIFIED`，**禁止参与综合与 PPA 评分汇总** |
| U6 | L85–L87 | `extract_module_interface()` 增加提取并比对 `parameter` 默认值与 `signed` 端口属性 |
| U7 | L301–L345 | 复用 `src/verifier/l2_sim.py` 的活性自检、全局最早差异 `t_min` 与多周期窗口快照 |
| U8 | L653–L670 | 增加 `--rtl` / `--gold` / `--top` / `--auto-tb` 无 `manifest.json` 单题模式，直接支撑未知 Hidden 电路终审 |

---

## 11. 可复现分层测试与实验设计 (`tests/`)

全部测试均在 WSL2 `Ubuntu-24.04` + `~/eda-venv` 下通过 `python -m pytest tests/` 可复现执行（0 Token，不调用付费 API）：

| 编号 | 测试文件/用例 | 构造方法 | 核心断言与预期状态 |
| :--- | :--- | :--- | :--- |
| T1 | 公开 8 题同源自检 | `benchmarks/public/case1..8/rtl.v` Gold vs Gold | 8/8 `StaticAudit=CLEAN`、L0/L1/L2 全过（组合 `PROVEN`，`case5/8` 至少 `PROVEN`/`BOUNDED_PASS`，`case6` 明确标注四态有界） |
| T2 | 负例注入拦截测试 | 永久化保存 ≥9 类故障夹具（翻转逻辑门、移位错1位、舍入模式错、除零改返回1、漏掉 `valid_out`、虚假 `valid_out` 脉冲、改写异步复位为同步、破坏参数头、注入网表 `$_AND_`） | **100% 拦死**（无一假 PASS），全部触发 `FAIL` 且包含反例或红线标志 |
| T3 | 时钟不跳变假 PASS 拦截 | 定制 TB 使 `clk` 恒为 `0` 或 `x`，输出恒 `0` | 比较器必判 `INCONCLUSIVE`（`clk_edges=0`），**严禁返回 `SIM_PASS`** |
| T4 | 复位未释放假 PASS 拦截 | 定制 TB 令 `rst_n` 始终保持 `0`（低有效复位拉死） | 比较器必判 `INCONCLUSIVE`（`reset_released=False`），**严禁返回 `SIM_PASS`** |
| T5 | `valid` 虚假脉冲测试 | 在时序握手模块空闲拍注入 1 拍虚假 `valid_out=1` | L1 通用 `miter.sv` 与 L2 全局对比均必判 `FAIL` 并准确定位虚假脉冲拍号 |
| T6 | 非默认参数测试 | 参数化模块修改 `parameter` 默认值，以及用合法非默认参数（如 `case2` `DAT_WIDTH=16/32`、`case3` `N=16, Q=7`）实例化比对 | 默认值被改必被 L0 拦截；硬化定宽版在非默认参数下必判 `FAIL` |
| T7 | 四态语义破坏测试 | 将 `case2` 的 `default: 1'bx` 改为 `1'b0`，或将 `case6` 的 `dataOut = 4'hx` 改为 `4'h0` | L1 `-keepdc` 与 L2 均必判 `FAIL` 并标 `X_STATE_MISMATCH` |
| T8 | 未复位寄存器测试 | 在含未复位输出寄存器（如 `case6` 复位不清 `FULL`）设计中擅补复位清零 | L1a `clk2fflogic` / `-keepdc` 必判 `FAIL` |
| T9 | API 异常回滚测试 | MockLLM 模拟 `429` 限流、超时、畸形 Markdown 与截断输出 | 自动重试退避后优雅回退输出 `ElitePool` 合法最优解（或 Gold），不崩溃 |
| T10 | Token 超预算测试 | 设置极小 `token_budget_in/out`，验证前置 `PlanAndBudgetGate` | 在发起超额调用**前**即阻断并触发 `FinalVerifier`，实际消耗不突破硬上限 |
| T11 | 终审失败回滚测试 | 向 `ElitePool` 预置：Rank1（模拟终审 FAIL 的伪最优）、Rank2（合法优解）、Gold | `FinalVerifier` 必移除 Rank1 → 复验交付 Rank2；若 Rank2 也失败则必回退 Gold |
| T12 | 无预置 TB 未知时序电路测试 | 自建 4 个未见过的合成时序电路（90–240 行、7–21 端口：含异步低复位、同步高复位、门控同步复位、握手+未复位数据通路） | 全程零硬编码，自动识别信号极性、通过双向自检（同源 PASS / 注错 FAIL）并跑通 MockLLM 闭环 |
