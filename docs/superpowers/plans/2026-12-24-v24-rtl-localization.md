# RTL 优化 Agent v2.4 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans or superpowers:subagent-driven-development to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**目标**　交付可拒绝误定位、可离线复查的源码定位器，并在相同预算下验证受限局部搜索的净收益。

**架构**　复用综合产物，独立计算路径证据、源码候选和可写权限。先只写诊断文件，再通过独立开关接入 LangGraph。验证、评分和终审不依赖模型的自我判断。

**技术栈**　WSL2 Ubuntu-24.04、Python 3.12、LangGraph、Yosys/ABC、Icarus Verilog、SBY、EQY、pytest。

**设计依据**　[v2.4 设计与验收方案](../../v24_design.md) · [项目约束](../../../AGENT.md) · [现有路径证据](../../abc_rtl_source_trace.md)

## 全局约束

- M1 已执行，见 [实测与验收记录](../../v24_m1_report.md)。M2、M3 待实施。终端从仓库根目录运行，使用现有 `~/eda-venv`。文档与脚本使用 UTF-8 无 BOM、LF。每项只检查自己的变更并记录测试结果和证据位置。按任务独立提交时不要包含用户已有变更。
- 不改 Gold、现有基准输入、工艺库、时延约束、历史评分和 `references/`。禁止在生产逻辑按题名、已知信号名或行号做决策。源文件名和实例名只用于解析输入、追踪归属。
- 不使用 OpenSTA 或 Yosys `sta`。沿用 `J=0.5×面积比+0.3×延迟比`、原有预算、验证信任层级和终审回滚。M1/M2 不发模型请求，M3 单独核准预算后才运行。每批写入新的 `output/v24/<run_id>/`。

## 优先防范的失败

| 输入或故障 | 预期结果 | 任务 |
|---|---|---|
| 同一日志含多个路径块，最长的排在首位 | 门型、端点和延迟来自同一块 | 1 |
| 匿名 D 端、Q 别名、非零下标、总线升序 | 对应正确的物理位，跨周期回边截断 | 2 |
| 宏展开、多个实例共用定义、部分 `src` 丢失 | 保留诊断，禁止误开放共享源码 | 3 |
| 已切换父本，仍收到旧补丁或整模块修复 | 原子拒绝，不修改父本 | 5 |
| 二态输入验证通过，复位变成 X/Z 后多写入状态 | 循环与独立终审都能拒绝并给出反例 | 4 |

## M1 · 定位与验证可分别交付

### 任务 1　完整路径解析和门级匹配

新增 `src/synthesis/path_matcher.py`、`tests/test_v24_path.py`。调整 `src/synthesis/bottleneck.py` 的 `_parse_abc_critical_path` 和 `_back_annotate_endpoints`，兼容旧报告字段。读取 `src/synthesis/evaluator.py` 已导出的日志与 JSON。

- [x] 写 `test_max_delay_keeps_own_endpoints`，构造 800 ps 和 300 ps 两块，断言结果为首块的起点、终点和门序列。再写 `test_two_equal_gate_sequences`，断言两条同型路径返回 multiple，截断日志返回 incomplete。
- [x] 运行 `pytest -q tests/test_v24_path.py`，先确认旧逻辑端点错配或接口缺失。
- [x] 实现 `parse_paths(log: str) -> list[PathRecord]` 和 `match_path(path: PathRecord, mapped: dict, liberty: Path) -> GateMatch`。记录延迟、起止点、完整门型、状态、可选唯一边序列和原因。动态规划按层累积，计数上限为 2。缺失引脚方向查库，拒绝猜测未知引脚。
- [x] 重跑该文件和 `pytest -q tests/test_m1_analysis_synth.py`，确认旧报告字段可用。独立记录本项改动。

### 任务 2　位级依赖图与时序边界

新增 `src/synthesis/rtlil_tracer.py`、`tests/test_v24_trace.py`，消费任务 1 的 `GateMatch`。

- [x] 写 `test_d_to_q_alias_and_upto`，覆盖升序、非零索引、多别名、同一 Q 到下一拍 D。写 `test_bit_precision`，断言加法低位可影响高位，MUX 数据输入低位不能直接影响高位。增加符号扩展、移位、常量、未知单元和环路样本。
- [x] 运行 `pytest -q tests/test_v24_trace.py`，先确认缺少位级追踪能力。
- [x] 实现 `trace_cone(match: GateMatch, mapped: dict, pre: dict) -> Cone`。先按名称、层次、位序和寄存器锚点跨图转换，分别在各图解释位编号。遍历使用已访问集合。输出起止位、候选节点、保守近似原因、边界与别名。未知存储语义或组合环禁止自动编辑。
- [x] 重跑该文件，断言所有正例连通且不会穿过 FF，负例有原因。独立记录本项改动。

### 任务 3　源码区域、面积线索与离线回放

新增 `src/synthesis/source_locator.py`、`scripts/v24_trace_replay.py`、`tests/test_v24_regions.py`、`tests/fixtures/v24/`。接口使用 `src/utils/schemas.py` 的 `SynthMetrics`。

- [x] 写 `test_shared_definition_is_readonly`、`test_stale_src_is_readonly`、`test_area_hint_cannot_grant_write`。准备至少 24 个带标注的变体，标注文件仅供验收器读取。变体包含改名、变宽、位序变化、分层、时序反馈、多路径和无可靠源码等情形。
- [x] 运行 `pytest -q tests/test_v24_regions.py`，先确认尚无可验收区域输出。
- [x] 实现 `locate_regions(cone: Cone, pre: dict, metrics: SynthMetrics, parent: Path) -> list[Region]`。以当前源码完整语句为边界，仅开放可独立核对的写入范围。保留区域 ID、父本哈希、字节范围、源码行列、目标、只读依赖、证据、等级和降级原因。面积提示以单元构成和重复运算为依据，禁止按门数伪造逐行面积。
- [x] 运行 `python scripts/v24_trace_replay.py --root output/v23_live_paired --repeat 1 --variant V23 --out output/v24/m1-replay`。读取现成 16 套基线，逐题生成 `trace.json`、`regions.json` 和总表。目录冲突时使用新批次名。缺产物必须计入分母并标明。
- [x] 重跑单测及变体评估。公开 8 题对照历史快照验证边界，7 条唯一、1 条多解。变体按设计稿验收前两名命中率、误放行及可写覆盖率。未达标时停留在诊断模式，记录本项改动。

### 任务 4　补齐四态控制验证

新增 `src/verifier/control_probe.py`、`tests/test_v24_control_probe.py`。接入 `src/verifier/pipeline.py`、`src/workflow/graph.py` 和 `src/workflow/final_verifier.py`，复用 `src/verifier/l2_sim.py` 的仿真与比较设施。

- [x] 写 `test_reset_xz_state_divergence`，回放复位后注入 X/Z、尝试写入、恢复再读出的历史差异。增加合法对照、无时钟、极性变化、控制端口改名、无可观测输出和超时测试。组合题复测未知控制引发的输出差异。
- [x] 运行 `pytest -q tests/test_v24_control_probe.py`，确认历史错误候选会暴露当前覆盖缺口。
- [x] 实现 `probe_controls(gold: Path, candidate: Path, profile: RTLProfile, work: Path, timeout_s: float) -> dict`。按识别出的控制端生成激励，比较全部输出。返回 PASS、FAIL、INCONCLUSIVE 或 NOT_APPLICABLE，记录输入、首个分歧、采样时刻、覆盖和用时。对已识别且受影响的控制场景，FAIL 或 INCONCLUSIVE 均禁止晋升。无适用端口不额外阻断。
- [x] 重跑本项及 `pytest -q tests/test_v23_comb_guard.py tests/test_v23_delivery.py`。确认公开独立裁决、无测试台裁决均执行附加检查，失败后能回滚，不提升证明等级。独立记录本项改动。

## M2 · 在现有轮次内接入局部搜索

### 任务 5　限制生成和修复范围

调整 `src/optimizer/prompts.py`、`src/optimizer/patcher.py`。新增 `tests/test_v24_scoped_patch.py`。保留旧 `valid_local_change` 给原有救援分支。

- [ ] 写 `test_patch_stale_parent`、`test_repair_cannot_escape` 和 `test_unique_rhs_only`。拒绝重复 SEARCH、跨区域编辑、插入额外语句、修改非阻塞赋值、整模块响应、截断补丁。合法多行同一右值应通过。
- [ ] 运行 `pytest -q tests/test_v24_scoped_patch.py`，确认当前补丁接口不能约束指定父本与位置。
- [ ] 实现 `build_region_messages(parent: str, region: Region) -> list[dict[str, str]]` 和 `apply_region_patch(parent: str, region: Region, response: str) -> tuple[bool, str, str]`。只下发目标语句和必要声明、控制条件、前次评分。检查字节范围、语句边界、父本哈希和区域 ID。拒绝时返回原文和原因。首版不开放新函数、新寄存器或跨语句重写。
- [ ] 重跑本项及 `pytest -q tests/test_v23_local_rewrite.py`，确认旧路径兼容。独立记录本项改动。

### 任务 6　调度、早停和结果追踪

调整 `src/utils/config.py`、`src/workflow/state.py`、`src/workflow/graph.py`、`src/optimizer/strategy.py`、`src/utils/report_writer.py`。新增 `tests/test_v24_workflow.py`。复用 `src/workflow/budget.py` 和 ElitePool。

- [ ] 写 `test_off_matches_existing_search`、`test_local_consumes_one_slot`、`test_polish_still_stops`、`test_budget_wins`、`test_parent_change_invalidates_trace`。使用录制响应和拒绝网络请求的假客户端。
- [ ] 运行 `pytest -q tests/test_v24_workflow.py`，确认开关和调度均尚未接入。
- [ ] 新增 `localization_mode`，可取 off、observe、hint、scoped，默认 off。observe 只产出诊断。hint 只添加证据。scoped 按设计稿从至多两个候选选一个，替代一次普通搜索。优先顺序为硬预算、结构与精修、现有控制失败救援、主动局部、普通策略。首版不占首轮正交探索，不触发额外软早停豁免。
- [ ] 在基线和候选综合后关联当前父本证据。对缺失、过期或超时的定位执行降级。所有生成、格式重试和修复都要检查范围、记账并保留轮次语义。无效局部回复不得自动退成整模块生成。报告按父本、区域、目标、验证、分项收益和最终交付串联。
- [ ] 重跑本项及 `pytest -q tests/test_v23_budget.py tests/test_m3_workflow_mock.py tests/test_v23_delivery.py`。确认开关关闭时搜索顺序与旧版一致，额外四态检查单独记录。独立记录本项改动。

## M3 · 归因和版本验收

### 任务 7　独立矩阵与报告

新增 `scripts/v24_matrix.py`、`scripts/v24_report.py`、`tests/test_v24_matrix.py`。复用 v2.3 冻结、配对及费用账本机制，使用新输出目录，禁止修改历史快照。

- [ ] 写 `test_pairing_requires_same_contract`、`test_missing_rows_fail_acceptance`、`test_no_live_default`、`test_no_cross_repeat_best`。缺少同批 D 时相对 D 的效率必须显示未验证。
- [ ] 运行 `pytest -q tests/test_v24_matrix.py`，确认缺少上述矩阵约束。
- [ ] 实现离线默认模式。A、B、C 分别对应 off、hint、scoped，安全验证一致。另保留完全冻结的历史版只读结果，用来说明新验证改变了哪些旧结论。冻结新题、配对顺序、样本名单、模型与预算后方可发起独立评估。
- [ ] 运行 `pytest -q tests/test_v24_matrix.py`、`python scripts/v24_matrix.py --dry-run --out output/v24/matrix-preview`，再在禁用真实客户端的环境运行 `pytest -q`。验收请求数 0、费用 0、缺行不算通过。独立记录本项改动。
- [ ] 单独确认真实调用及费用上限后，按设计稿运行同批对照。若 J、泛化、安全或成本未过线，保留原搜索默认值，单独发布已通过的定位报告和安全修复。严禁用离线回放替代模型生成收益。
