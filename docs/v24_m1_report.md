# v2.4 M1 离线定位与验证报告

[展开 16 题的源码与门序列](../output/v24/m1-replay/index.html) · [逐题 JSON](../output/v24/m1-replay/summary.json) · [四态探针记录](../output/v24/ctrl1/summary.json) · [实施清单](superpowers/plans/2026-12-24-v24-rtl-localization.md)

**16 道已有例题都能追到相关源码，5 题有适合局部尝试的右值。** 另外 11 题给出只读证据。40 个新综合的标注变体中，32 个可局改样本全部命中目标行，8 个保守样本全部拒绝开放写入。结果说明这套算法能处理多种结构，尚未证明它在未知设计上的定位准确率或优化收益。

## 1. 范围与口径

- 只执行 M1。复用本地 Yosys/ABC、Nangate typical、Icarus、现有形式化和回滚机制。未调用模型 API，未引入 OpenSTA 或 Yosys `sta`。没有改写基准输入、旧交付或历史成绩。
- 读取 v2.3 第一次 V23 的 16 套基线，使用冻结快照或批次清单的原始字节哈希校验源码。每题保存 `trace.json` 和 `regions.json`。另对工作区 [case2](../benchmarks/public/case2/rtl.v#L39) 单独重综合，[结果](../output/v24/m1-single/summary.json)仍为 11 个门、9 个 RTLIL 单元、第 39 行。
- 14 题有明确端点和唯一匹配的完整门序列，1 题多解，1 题起点需推断。唯一匹配按拓扑与门型统计。不同抽象层通过边界位关联，不能据此把门级延迟分摊给某一行。
- 级别 A 表示单个可核对运算，B 表示局部多个运算或相邻赋值，C 表示只读，D 表示没有可靠源码位置。字节范围采用左闭右开，行号从 1 开始。M1 不自动改写这些范围。主动局部生成、补丁约束和策略调度留到 M2。
- 面积分析只输出全局库单元构成及同型同宽重复运算、宽多路选择器的审查线索。真正能否共享、节省多少面积，需对改写重新综合。

## 2. 现有例题

“优先行”是结构候选列表的前两项。只读题的优先行也可能只是控制条件或共享定义。相关单元列对同一 RTLIL 实例去重，和门数含义不同。

| 样本 | ABC 门数 | 相关单元 | 优先行 | 等级 | 解释 |
|---|---:|---:|---|---|---|
| [case1](../output/v24/m1-replay/public/case1/trace.json) | 4 | 7 | 44 | C | 两条同门型路径，共享 MUX 定义，另存 7 个实例位置 |
| [case2](../output/v24/m1-replay/public/case2/regions.json) | 11 | 9 | 39、23 | A | 仅第 39 行的条件加法 |
| [case3](../output/v24/m1-replay/public/case3/regions.json) | 30 | 23 | 30、39 | C | 加法落在分离分支，不能当作同一局部语句 |
| [case4](../output/v24/m1-replay/public/case4/regions.json) | 63 | 29 | 56、60 | C | 多级比较、选择与减法，候选过多 |
| [case5](../output/v24/m1-replay/public/case5/trace.json) | 10 | 3 | 57、53 | A | 匿名终点还原为 data_out[7].D，仅第 57 行累加右值 |
| [case6](../output/v24/m1-replay/public/case6/trace.json) | 5 | 39 | 33、17 | C | 指针影响多级选择，候选分散 |
| [case7](../output/v24/m1-replay/public/case7/regions.json) | 18 | 3 | 171、170 | B | 第 171 行内两次加法，控制条件只读 |
| [case8](../output/v24/m1-replay/public/case8/trace.json) | 11 | 6 | 35、37 | B | 两个名称指向同一位，保留本拍 Q 与下拍 D 的边界 |
| sim_h1 | 19 | 4 | 56、57 | C | 由反相输出 QN 找到 op_s1[0] |
| sim_h2 | 13 | 10 | 29、32 | C | 校验和更新 |
| [sim_h3](../output/v24/m1-replay/hidden_sim/sim_h3/trace.json) | 5 | 114 | 30、37 | C | 映射后触发器对应存储器字。保留可能写口，停止在存储边界 |
| sim_h4 | 10 | 10 | 24、26 | C | 寄存器反馈逻辑 |
| bypass_queue | 5 | 21 | 37、109 | A | 可审查计数比较表达式，实际改动仍需验证控制语义 |
| opcode_mac | 19 | 26 | 83、87 | C | 多个输入别名与状态输出 |
| [pipeline_arithmetic](../output/v24/m1-replay/blind/pipeline_arithmetic/trace.json) | 15 | 7 | 71、74 | C | 匿名起点已消失，依靠扇出和门序列推断。合并寄存器保留多个 D 候选 |
| protocol_arbiter | 9 | 149 | 60、62 | C | 依赖集合很大，优先行仅供排查 |

## 3. 通用性检查

生产实现依据引脚方向、位连接、运算类型、源码跨度与层次关系做决策。测试程序单独保存标注，不把答案传给定位器。运行时未使用题号、指定模块名、预置行号或指定控制端口名。

| 批次 | 可局改样本 | 前两名命中 | 开放正确范围 | 应只读 | 错误开放 |
|---|---:|---:|---:|---:|---:|
| [基础变体](../output/v24/m1-variants/results.json) | 24 | 24 | 24 | 8 | 0 |
| [同型算子干扰](../output/v24/m1-parallel/results.json) | 8 | 8 | 8 | 0 | 0 |

基础组覆盖重命名、移行、5/9/17/24 位、加减法、非零下标升序总线、使能、反馈、嵌套运算、子模块和宏。干扰组在一个模块中放置三个有可观测输出的同型运算，打乱目标行，主数据宽度为 12–33 位。测试只检查目标行与只读范围，不能代表所有 SystemVerilog 语法。另有单元测试覆盖同型路径多解、截断日志、寄存器合并、未知算子、循环及哈希错位。

**首轮失败与修正。** 升序总线样本首轮 4 例未命中。ABC 的空格加方括号表示内部位偏移。将其与源码下标分开处理，结合 `offset` 和 `upto` 生成源名称，复测全部通过。对匿名端点不使用跨图编号比较。

## 4. 功能验证发现

四态检查已接入搜索循环和独立终审，含有效非默认参数组合。使用窄输入寻找控制候选，单时钟设计覆盖复位后立即注入、先写入再注入和恢复观察。先稳定数据再改变异步复位，避免测试台在同一时间片内制造采样竞争。组合电路还对数据位注入未知值。所有输出按四态波形比较。有限激励的 PASS 不提升形式化证明等级。

| 样本 | 观察 |
|---|---|
| [case2 首次交付](../output/v24/ctrl1/case2_v23/probe.json) | t=400，舍入辅助位为 x1，Gold 低位保持已知值，旧候选出现 xx。离线 A、B 同样有反例，C 通过本轮 516 步 |
| [case6 首次交付](../output/v24/ctrl1/case6_v23/probe.json) | t=4573，Rst 为 X，Gold 的 dataOut 为 0000，候选为 xxxx。公开及未知电路的回滚测试均拒绝该交付 |
| [case7 首次交付](../output/v24/ctrl1/case7_v23/probe.json) | t=443，异步复位经过 X 后，结果流水线失配。另复现了旧移位按位或模板对 Z 的破坏，已将使能移位改为直接连线 |

三个 Gold 自比均通过。case7 的保留复位方案 `presum_reset` 和 `presum_blocks` 均通过定向测试，[去复位](../output/v24/ctrl1/case7_presum_trim/probe.json)和[分块去复位](../output/v24/ctrl1/case7_presum_blocks_trim/probe.json)均失败。用离线模拟响应跑结构搜索后，较优合法候选 J 为 0.68010，旧结果 0.63784 未通过新增检查。旧预算测试的 4 个通过方案更新为 2 个通过、1 个拒绝、1 个因前置条件失败未调度，并检查拒绝项没有评分。旧补丁成功测试使用能保持四态语义的新样本，原样本单独保留为负例。

## 5. 复现

| M1 任务 | 实现与回归 |
|---|---|
| 门级匹配 | [路径解析与动态规划](../src/synthesis/path_matcher.py) · [多路径和截断用例](../tests/test_v24_path.py) |
| 依赖回溯 | [位级追踪](../src/synthesis/rtlil_tracer.py) · [时序、别名和存储器边界](../tests/test_v24_trace.py) |
| 源码定位 | [区域判定](../src/synthesis/source_locator.py) · [归档回放](../scripts/v24_trace_replay.py) · [16 题断言](../tests/test_v24_replay.py) |
| 四态验证 | [控制探针](../src/verifier/control_probe.py) · [参数与复位](../tests/test_v24_control_probe.py) · [历史反例与回滚](../tests/test_v24_history.py) |

初次全量回归发现，原补丁正例和 case7 旧结构预期依赖新增检查会拒绝的候选。修正模板与回归样本后，第二次全量运行 [109 项通过，1 项失败](../output/v24/pytest-final.log)。唯一失败的旧测试仍将去复位的 80 位实现标为正例。确认该实现有复位 X 反例后，保留这条失败断言，并使用保留复位的版本验证原有正例和位宽篡改负例。修改后此用例单独复跑通过。

[最后一次联动复测](../output/v24/m1-regression.log)覆盖全部 M1 测试、补丁修复、非默认位宽和两项结构早停，27/27 通过，耗时 112.97 秒。与全量运行有重复，不能相加。最后一次测试样本调整后没有重跑整套 110 项。

在仓库根目录的 WSL 环境运行。输出目录参数须使用新的名称，以免覆盖已有证据。历史回放依赖原始批次、冻结快照和本地路径。单题入口可直接读取新的顶层 RTL。

```bash
source ~/eda-venv/bin/activate
python scripts/v24_trace_replay.py --root output/v23_live_paired --repeat 1 --variant V23 --out output/v24/recheck
python scripts/v24_trace_report.py output/v24/recheck
python scripts/v24_trace_replay.py --rtl benchmarks/public/case2/rtl.v --top fp_rounding --out output/v24/recheck-single
python tests/fixtures/v24/variants.py output/v24/recheck-variants
python tests/fixtures/v24/variants.py output/v24/recheck-parallel --parallel-outputs
python tests/fixtures/v24/control_replay.py output/v24/recheck-controls
python -m pytest -q tests --tb=short
```

## 6. 限制和交接

定位器是独立离线入口，未改变模型提示词、主动搜索轮数或扩大补丁权限。对缺失源码、复杂多行表达式、黑盒、未确认的存储器语义和分散组合逻辑采取保守降级。控制探针仅覆盖有限输入，控制候选以 1–4 位端口为主，不能证明任意未知值等价。多时钟、无有效激励或超时等情况需查看 INCONCLUSIVE。历史盲题已用于调试，后续评测需要新样本。
