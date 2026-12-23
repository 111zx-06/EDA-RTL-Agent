# RTL 自动优化 Agent 开发路线图（M0–M4）

> 本文档严格对应 [architecture_design.md](architecture_design.md) v2.0 架构设计，按 **M0 → M4** 给出任务依赖、开发顺序、文件清单、可复现测试方法与量化验收标准。  
> 所有运行命令均在 WSL2 `Ubuntu-24.04` + `~/eda-venv`（`/opt/oss-cad-suite`）中执行。

---

## 1. 里程碑依赖拓扑与开发顺序

```mermaid
flowchart LR
    M0["M0 基线已验证<br/>+ M0-Fix 裁判加固"] --> M1["M1 静态分析<br/>+ 统一综合与瓶颈诊断"]
    M0 --> M2["M2 分层验证金字塔<br/>+ 防假PASS + 反例压缩"]
    M1 --> M2
    M1 --> M3["M3 多锚点 ElitePool<br/>+ LangGraph 闭环"]
    M2 --> M3
    M3 --> M4["M4 未知时序泛化压测<br/>+ 终审报告归档"]
```

**推荐开发顺序**：
1. 先完成 **M0-Fix**（加固 `scripts/unified_eval.py` 并固化负例回归集，确保后续一切评估结果可信）；
2. 实现 **M1**（`src/utils/` 与 `src/synthesis/`，0 Token 拿到全部 `RTLProfile` 与 `BottleneckReport`）；
3. 实现 **M2**（`src/verifier/`，用 M1 产出的 `RTLProfile` 实现零硬编码通用验证与 7 状态裁决格，通过 T1–T8 全部测试）；
4. 实现 **M3**（`src/optimizer/` 与 `src/workflow/`，先用 MockLLM 0 Token 验通全部状态分支与回滚，再填 `.env` 跑单题 DeepSeek 冒烟，最后跑公开 8 题全量）；
5. 完成 **M4**（4 个模拟 Hidden 时序电路端到端泛化压测、消融实验与最终课程报告）。

---

## 2. M0：双轨基线（已完成）与裁判脚本加固（M0-Fix）

### 2.1 当前状态说明
- **已完成且有仓内日志**：
  - `output/unified_baseline_dual/`：公开 8 题 `Sim=PASS`、`Formal=PASS`、`StaticAudit=CLEAN`（8/8）。
  - `output/manual_opt_case2/`：`case2` 人工优化通过 `eval_unified` 与 `eval_official_tb`（`Area -5.31%`、`LTP -41.67%`、`Delay -52.88%`）。
- **需纠正与补齐（M0-Fix）**：
  - 原 `docs/rtl_agent_workflow.html` 中宣称“9/9 负例拦死”，但仓内 `tests/` 仅含 `.gitkeep`，无对应脚本与运行日志；
  - `scripts/unified_eval.py` 存在 8 项实锤缺陷（见 [architecture_design.md §10.2](architecture_design.md)）。

### 2.2 前置依赖
无（基线环境 WSL2 + `/opt/oss-cad-suite` + `~/eda-venv` 已就绪）。

### 2.3 任务清单与涉及文件

| 任务 ID | 任务描述 | 目标文件 |
| :--- | :--- | :--- |
| M0-1 | 修正子检查聚合优先级为 `FAIL > ERROR > INCONCLUSIVE > TIMEOUT > PASS`；区分 `TimeoutExpired` (`TIMEOUT`)、反例 (`FAIL`) 与工具崩塌 (`ERROR`) | `scripts/unified_eval.py` |
| M0-2 | 接入 `--eqy` 执行 `manifest.json` 中的 `eqy` 脚本；`--tb-mode` 增加 `both` 同时运行 `unified` 与 `official` TB | `scripts/unified_eval.py` |
| M0-3 | 增加 `--strict-exit` 与 `overall_verdict` 字段，失败返回非零退出码（`2`/`3`/`4`）；静态审计红线违规标记 `DISQUALIFIED` 并跳过 PPA 评分 | `scripts/unified_eval.py` |
| M0-4 | `extract_module_interface` 增加 `parameter` 默认值与 `signed` 端口属性比对 | `scripts/unified_eval.py` |
| M0-5 | 增加 `--rtl/--gold/--top/--auto-tb` 无 `manifest.json` 单题模式（支持后续 M2/M4 调用） | `scripts/unified_eval.py` |
| M0-6 | 建立永久可复现的 9 类负例夹具目录与回归脚本（补齐无仓内证据的历史缺口） | `tests/fixtures/neg_cases/`, `tests/test_m0_unified_eval.py` |

### 2.4 测试方法

```bash
source ~/eda-venv/bin/activate
cd /mnt/c/workspace/EDA

# 1. 基线双轨 + EQY + 双 TB 复验
python3 scripts/unified_eval.py --baseline-only --tb-mode both --formal --eqy --strict-exit \
    --out output/m0_baseline_verified

# 2. M0-Fix 负例、退出码与缺陷修复回归
python -m pytest tests/test_m0_unified_eval.py -v
```

### 2.5 验收标准
- 公开 8 题在 `--tb-mode both --formal --eqy --strict-exit` 下返回退出码 `0`、`overall_verdict == "PASS"`；
- 9 类负例注入测试 **9/9 拦死**，返回非零退出码，静态违规项被标记 `DISQUALIFIED` 且不输出虚高优化分；
- 人造“子检查 1 `FAIL` + 子检查 2 `TIMEOUT`/`ERROR`”单元测试中，聚合结果严格为 `FAIL`（零掩盖）；
- 仓内保留永久测试脚本与夹具，可随时一键复现。

---

## 3. M1：静态分析、统一综合与瓶颈诊断底座

### 3.1 目标
在 0 Token 消耗下，对任意输入 Verilog/SV RTL 完成结构画像、四态/复位/时钟极性识别、统一口径 Yosys+ABC 综合与紧凑瓶颈摘要提取。

### 3.2 前置依赖
- M0-Fix 完成（统一综合与接口比对口径锁定）。

### 3.3 任务清单与涉及文件

| 任务 ID | 任务描述 | 目标文件 |
| :--- | :--- | :--- |
| M1-1 | 配置与跨平台路径/环境变量管理（读取 `.env`、PDK 路径、预算分档默认值） | `src/utils/config.py` |
| M1-2 | 统一结构化数据模型（`VerificationStatus`, `RTLProfile`, `SemanticGuardrails`, `BottleneckReport`, `CounterexampleSummary`, `EliteCandidate`, `FinalVerdict`） | `src/utils/schemas.py` |
| M1-3 | 通用 Verilog/RTLIL 静态分析器：ANSI/Non-ANSI 端口（顺序/方向/位宽/`signed`）、`parameter` 名与默认值、基于 `$dff/$adff/$sdff/$dffe/$dlatch` 的时钟/复位/门控使能与极性识别及置信度评级、`'x'/'z'`/未复位寄存器/`casex`/`casez`/除零特征扫描 | `src/utils/rtl_analyzer.py` |
| M1-4 | `SemanticGuardrails` 生成器与文件归一化 SHA-256 哈希/内容寻址缓存工具 | `src/utils/cache.py`, `src/utils/verilog_utils.py` |
| M1-5 | 统一 Yosys + ABC + Nangate45 综合评估器（`synth -flatten -noabc; check -assert; dfflibmap; abc -constr; opt_clean; stat -json; write_json; ltp -noff`）与超时/异常区分 | `src/synthesis/evaluator.py` |
| M1-6 | 瓶颈分析器：解析 `stat -json` + `abc stime -p` + `ltp -noff`；techmap 前 RTLIL 模式挖掘（`cmp+sub`、`$mux` 级联、重复寄存器、`late_control_into_wide_inc_chain`）；post-map JSON FF 引脚与 `src` 行号反标；压缩为 ~200–350 Token 摘要卡 | `src/synthesis/bottleneck.py` |
| M1-7 | M1 单元测试（覆盖公开 8 题 + `manual_opt_case2` + 参数化/signed/四态边界） | `tests/test_m1_analysis_synth.py` |

### 3.4 测试方法

```bash
source ~/eda-venv/bin/activate
cd /mnt/c/workspace/EDA
python -m pytest tests/test_m1_analysis_synth.py -v
```

### 3.5 验收标准
- 公开 8 题 `RTLProfile` 提取准确率 **8/8**（组合/时序判定、时钟/复位信号与极性、参数默认值、`signed` 属性、`case2/case6` 四态与未复位标记全部正确且零硬编码模块名）；
- `BaselineSynth` 产出的 `Area (µm²)`、`LTP Depth`、`Delay (ps)` 与 `output/unified_baseline_dual/summary.json` 误差 `< 1e-3`；
- `BottleneckReport` 对 `case2` Gold 自动检出 `late_control_into_wide_inc_chain` 并推荐 `control_data_decouple` / `carry_select_precompute`，对 `case7` 成功反标关键路径起止寄存器名，序列化长度 `<= 400` Tokens；
- 缓存二次命中耗时 `< 50ms`。

---

## 4. M2：分层等价性验证金字塔与反例压缩器

### 4.1 目标
构建零预设 TB 依赖、零硬编码用例名、严格区分 7 种验证状态并彻底消除假 `PASS` 的 L0 / L1 / L2 验证与反例诊断模块。

### 4.2 前置依赖
- M1 完成（复用 `src/utils/schemas.py` 与 `src/utils/rtl_analyzer.py` 产出的 `RTLProfile`）。

### 4.3 任务清单与涉及文件

| 任务 ID | 任务描述 | 目标文件 |
| :--- | :--- | :--- |
| M2-1 | L0 语法/接口/参数默认值/`signed`/网表回写拦截器 + Gold 合法替代参数探针 | `src/verifier/l0_lint.py` |
| M2-2 | L1 通用形式化验证引擎：命名空间 `design -stash` 隔离；组合 `dead-X` 可达性 + `&fraig -y` + `-keepdc` SAT；时序 L1a `clk2fflogic` BMC + L1b 自动无门控 `miter.sv` + SBY (`abc pdr`/`bitwuzla`/`boolector`) + 含四态 `-keepdc -seq K`；可选 EQY 接口；严禁 `assume(divisor!=0)` | `src/verifier/l1_formal.py` |
| M2-3 | L2 增强四态自动仿真器：按 `RTLProfile` 确定性初始化 `clk`/复位/门控使能；四阶段激励（初始化→边界/奇偶/零值/除零/使能关断→异步半周期短复位脉冲/同步重触发→`xorshift32`）；5 项防假 PASS 强制活性自检；全局最早差异 `t_min` 定位与 `[t_min-2T..t_min+T]` 全 I/O 快照；无时钟/无复位/多时钟/低置信度降级策略 | `src/verifier/l2_sim.py` |
| M2-4 | 不可逆 7 状态冲突裁决格聚合器（`FAIL > ERROR > INCONCLUSIVE > TIMEOUT > {PROVEN, BOUNDED_PASS, SIM_PASS}`）与统一校验入口 | `src/verifier/pipeline.py` |
| M2-5 | 反例提取器（L0 报错、L1 SAT Witness、`pair.il` 回查、SBY `trace.vcd`、L2 VCD 压缩表格 ≤15 行）与 8 类错误分类器 | `src/verifier/counterexample.py` |
| M2-6 | M2 全套双向与对抗性测试（覆盖 [architecture_design.md §11](architecture_design.md) 中的 T1–T8） | `tests/test_m2_verifier.py` |

### 4.4 测试方法

```bash
source ~/eda-venv/bin/activate
cd /mnt/c/workspace/EDA
python -m pytest tests/test_m2_verifier.py -v
```

### 4.5 验收标准
- T1（公开 8 题无预置 TB 同源自检）：8/8 无 `FAIL`/`ERROR`/`INCONCLUSIVE`（组合 `PROVEN`，`case6` 准确标注 `BOUNDED_PASS + SIM_PASS` 而非虚标无界四态 `PROVEN`）；
- T2（≥9 类故障负例）：**100% 拦死**，零漏报；
- T3（时钟不跳变）与 T4（复位未释放）：**100% 返回 `INCONCLUSIVE`**，零假 `SIM_PASS`；
- T5（`valid` 虚假脉冲）、T6（非默认参数与默认值篡改）、T7（四态 `'x'` 破坏）、T8（未复位寄存器擅补清零）：**100% 拦截**；
- 全局最早差异测试：在多输出端口制造 `t=120` (`port_b`) 与 `t=500` (`port_a`) 双错时，准确先报 `t=120` 并收集全量差异；
- 所有反例摘要 `<= 15` 行、无完整 VCD 泄露。

---

## 5. M3：多锚点 `ElitePool`、策略选择器与 LangGraph 闭环

### 5.1 目标
打通基于 LangGraph + DeepSeek（含 MockLLM 零成本测试模式）的完整迭代优化闭环，包含前置预算闸门、多锚点 Pareto Pool、`SEARCH/REPLACE` 差量修复与 `FinalVerifier` 终审回滚。

### 5.2 前置依赖
- M1 与 M2 验收通过。

### 5.3 任务清单与涉及文件

| 任务 ID | 任务描述 | 目标文件 |
| :--- | :--- | :--- |
| M3-1 | DeepSeek OpenAI 兼容客户端（分账统计 `prompt_tokens`/`completion_tokens` 与耗时、指数退避重试、高峰期超时控制）+ `MockLLMClient`（0 Token 全分支可测） | `src/optimizer/llm_client.py` |
| M3-2 | Prompt 构建器（固定稳定前缀+护栏最大化前缀缓存命中、滑动窗口最近 3 轮历史压缩、按策略族组装微架构优化指导） | `src/optimizer/prompts.py` |
| M3-3 | 确定性策略选择器（根据 `BottleneckReport` 与 `strategy_history` 动态映射策略族并轮换父候选锚点） | `src/optimizer/strategy.py` |
| M3-4 | 局部修复模块（8 类错误分类路由、确定性头部接口恢复、`SEARCH/REPLACE` 解析与精确应用、`max_repairs=2` 限次保护） | `src/optimizer/patcher.py` |
| M3-5 | 多锚点信任隔离 `ElitePool`（`Gold`/`Best-Score`/`Best-Area`/`Best-Delay`/`Pareto Front`/`Pending`，Tier 1/2/3 隔离，三级去重，异常指标过滤，原子落盘持久化） | `src/workflow/elite_pool.py` |
| M3-6 | 前置预算控制器与早停判定（分档预算 `Tier S/M/L`、输入/输出分账硬上限、调用前预算闸门、`patience=2`、低边际收益早停） | `src/workflow/budget.py` |
| M3-7 | 独立终审与逐名失败回滚器（公开题调 `unified_eval.py --formal --eqy --tb-mode both --strict-exit`；未知题加严 L1+3×seed L2+非默认参数；失败隔离移除取下一名；全败回退 Gold） | `src/workflow/final_verifier.py` |
| M3-8 | 14 节点 LangGraph 状态机装配、报告生成器与 CLI 入口 | `src/workflow/state.py`, `src/workflow/graph.py`, `src/utils/report_writer.py`, `src/main.py` |
| M3-9 | M3 全分支 Mock 测试（覆盖 T9 API 异常回滚、T10 Token 超预算、T11 终审失败回滚、`SEARCH/REPLACE` 重验回路） | `tests/test_m3_workflow_mock.py` |

### 5.4 三阶段推进与测试方法

```bash
source ~/eda-venv/bin/activate
cd /mnt/c/workspace/EDA

# 阶段 A：0 Token 全分支 Mock 回归
python -m pytest tests/test_m3_workflow_mock.py -v

# 阶段 B：填写 .env 后执行单题冒烟（建议非高峰期，先跑小组合 case2）
python3 -m src.main --case case2 --max-rounds 3 --out output/m3_smoke_case2

# 阶段 C：公开 8 题全量闭环批跑（带全局预算护栏）
python3 -m src.main --suite public --max-cost-cny 5.0 --out output/m3_public_run1
```

### 5.5 验收标准
- 阶段 A（Mock）：`tests/test_m3_workflow_mock.py` 100% 通过，涵盖 `T9`、`T10`、`T11`、补丁重验回路、去重拦截与 `pool_state.json` 崩溃恢复；
- 阶段 B（冒烟）：`case2` 单题无崩溃，Token 账本准确记录输入/输出消耗且未超 Tier S 预算，交付物通过 `unified_eval.py --formal --eqy --tb-mode both --strict-exit`；
- 阶段 C（公开 8 题）：**8/8 最终交付物 100% 合法等价（零网表回写、零参数头篡改、零 `FAIL` 交付）**；生成完整 Markdown/JSON 报告与每题优化轨迹，明确标出每题 `ProofScope`（不虚标证明强度）。

---

## 6. M4：未知时序电路泛化加固、压力测试与课程报告

### 6.1 目标
在完全模拟课程 Hidden Case（91–234 行、7–21 端口、无预置 TB 的未知时序电路）条件下验证系统泛化能力、零硬编码特性与预算效率，输出可直接用于课程答辩的完整报告与消融数据。

### 6.2 前置依赖
- M3 公开 8 题闭环验收通过。

### 6.3 任务清单与涉及文件

| 任务 ID | 任务描述 | 目标文件 |
| :--- | :--- | :--- |
| M4-1 | 构建 4 个自研合成未知时序测试电路（90–240 行、7–21 端口，零公开题相似度）：①异步低复位多级流水算术；②同步高复位复杂 FSM + 数据通路；③门控同步复位 + 未复位存储数组；④带 `valid/ready` 握手与除零/有符号运算的迭代单元；并各备 2 个故障负例 | `tests/fixtures/hidden_sim/sim_h1..h4.v` |
| M4-2 | 端到端无预置 TB 泛化压测脚本（验证零硬编码、自动信号识别、双向自检、Mock/实跑闭环、回滚保底） | `tests/test_m4_hidden_generalization.py` |
| M4-3 | 小预算消融实验（对比：单点贪心 vs 多锚点 Pareto Pool；无反例修复 vs `SEARCH/REPLACE`；无前置闸门 vs 带前置闸门） | `scripts/run_ablation.py` |
| M4-4 | 整理最终课程技术方案报告（包含真实可复现实验数据表、证明强度分类、失败案例复盘、Token/耗时成本分析与答辩图） | `docs/final_report.md` |

### 6.4 测试方法

```bash
source ~/eda-venv/bin/activate
cd /mnt/c/workspace/EDA

# 1. 未知时序电路泛化压测（T12）
python -m pytest tests/test_m4_hidden_generalization.py -v

# 2. 端到端实跑 4 个模拟 Hidden 电路（需 .env，受全局预算保护）
python3 -m src.main --suite hidden_sim --max-cost-cny 5.0 --out output/m4_hidden_sim_run
```

### 6.5 验收标准
- T12 全部 4 个模拟 Hidden 电路在无预置 TB 下正确识别时钟/复位/极性（或安全降级 `clk2fflogic`），**同源 4/4 PASS、故障负例 8/8 拦截**；
- 真实运行下 **4/4 最终交付合法等价**（即使某题优化失败也 100% 自动回退至合法更优或 Gold）；
- 总 API 消耗严格控制在 50 元额度安全线内（目标单次全量 12 题实跑远低于 10 元）；
- 最终报告所有数值均附带对应的 `output/<run_id>/summary.json` 可复现路径，零虚构数据。

---

## 7. 关键风险与缓解措施

| 风险 | 影响 | 缓解策略 |
| :--- | :---: | :--- |
| DeepSeek 高峰期（9:00–12:00 / 14:00–18:00）限流或超时 | 拖慢 `S_runtime` 或中断批跑 | 指数退避 + 熔断回滚 `ElitePool`；建议全量批跑避开高峰期 |
| 未知 Hidden 时序电路无法可靠识别同步门控复位 | L2 可能触发 `INCONCLUSIVE` | 优先走不依赖信号识别的 L1a `clk2fflogic`，无法确认则安全回退 Gold 保基本盘 |
| 复杂算术/乘法电路导致 L1 形式化超时 | 增加运行耗时 | 严格控制单引擎短超时（8–30s），超时立即记 `TIMEOUT` 降级 `&fraig` / L2 |
| LLM 擅自修复 Gold 怪癖或改写默认参数 | 验证 `FAIL` 浪费 Token | 前置注入 `SemanticGuardrails`，L0 毫秒级硬拦截，接口问题走确定性恢复 |
| 误把未复现宣称带入答辩报告 | 影响学术诚信与报告得分 | 所有结论强制绑定仓内 `summary.json` 与永久 `pytest` 脚本 |
