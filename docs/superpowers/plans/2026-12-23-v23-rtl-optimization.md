# RTL 优化 Agent v2.3 实施计划与设计评审

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**目标**　在保留 Gold 行为和独立终审的前提下，让四态反例在循环内得到修复，减少无收益调用，用冻结 D 与 v2.3 同批成对验证质量和成本。

**架构**　让验证管线统一决定 L1 后的动作，LangGraph 继续编排修复和回滚。按完成的轮次结算搜索，按实际请求结算费用。冻结两版后由独立脚本驱动、审计和汇总。

**技术栈**　WSL2 Ubuntu-24.04、`~/eda-venv`、Python 3.12、LangGraph、Yosys/ABC、Icarus Verilog、SBY、EQY、pytest。

**依据**　本次 v2.3 需求、[AGENT.md](../../../AGENT.md)、[v2.2 最终评测](../../v22_final_evaluation_report.md)、[独立复核](../../v22_independent_review.md)。下列任务均为待实施项。本文中的数字来自归档核对或条件推算。

## 全局约束

- Gold 是唯一行为依据，保留原有缺陷、复位漏清、握手时序、`'x` 和 `'z`。控制与数据输出逐拍比对，禁止把控制断言置于有效信号门控内。
- 不改 `benchmarks/public/`、`references/`、`output/v22_baseline/`、历史实验、工艺库、ABC 约束和评分。新产物只写新目录，文档和脚本均为 UTF-8 无 BOM、LF。
- `src/` 只依赖输入 RTL、端口签名、依赖关系、反例和综合特征。题号、已知模块名、信号名均不得作为规则。旧测试保留，新增变名与变宽检验。
- 保留 ElitePool 信任分层、已验证最优存档、候选隔离与按序终审。只有严格优于 Gold 且合规的 RTL 才替换 Gold。终审拒绝后依次回滚，不能改写先前证据。
- 模型、探索及审阅配置统一为 `deepseek-flash`，`DEEPSEEK_REASONING_EFFORT=none`、`DEEPSEEK_EXPLORE_REASONING_EFFORT=none`，补丁同为 `none`。全量离线通过前禁止真实请求。A、B、可选 C 共用 ¥10.00 上限。禁止跨批取优。
- 当前目录没有 Git 元数据。每个任务结束保存改动文件摘要、测试命令、退出码与证据路径，不依赖 Git 标签。所有后续命令均在指定 WSL 环境执行。

## 评审重点

1. 形式化已通过，但强制 L2 超时、波形缺失或被参数扫描新 RTL 绕过。任务 1 要求直接阻止该候选入池。
2. 第一轮结构已达标，后续结构才解锁更优解。任务 2 要求先走完合法确定性方案，再开始计精修额度。
3. 两次反例发生在同轮生成和补丁中，第二路探索与保守模式相撞。任务 3 保留第二路 Gold 父本与正交目标，收紧可编辑范围。
4. 参数化候选没有有效替代参数，或隐藏题三次仿真仅部分完成。任务 4 禁止把覆盖缺口当作通过。
5. 请求已发出但用量或任务摘要缺失。任务 5 保留在途预留，暂停付费派发，防止超支或漏计。

## 评审结论与定量依据

**建议实施 P0 和 P1，先保护探索机会，再验证节省量。** 关键证据来自[同批 D 清单](../../../output/v22_live_full_ad_r1/manifest.json)和[逐题记录](../../../output/v22_live_full_ad_r1/results.json)。在 WSL2 中按原脚本算法只读复算，当前 `src/**/*.py` 摘要为 `35310ca3dc39bb1a19fa8bc9166eb4faed6f3c818d226ef83040ab7a3034087e`，与 D 一致。工艺库及 12 份输入也匹配。这个摘要没有覆盖评测脚本，冻结时另计。

| 已核实的行为 | 对方案的影响 |
|---|---|
| [实际失败文件](../../../output/v22_live_full_ad_r1/public/1/D/case3/candidates/r3_ebcb8aee_p1.v) 使用 `always @(a, b)`，读取块外连续驱动的派生量。[原终审](../../../output/v22_live_full_ad_r1/public/1/D/case3/final_verify/attempt_1_r3_ebcb8aee/unified_eval_out/summary.json) 两套 TB 在 t=0 均失败，SBY、EQY 均通过。Gold 同样有显式列表。 | 静态命中只触发仿真。首差决定是否修补，禁止全局替换敏感列表。 |
| `graph.py` 把 L1 PROVEN 直接送综合，`pipeline.py` 独立判断是否跑 L2，`param_sweep.py` 又能用只过 L0/L1 的 RTL 替换已验路径。 | 三处共享判定与证据。强制仿真未完成时，旧聚合逻辑可能仍返回 PROVEN。 |
| [结构流水线](../../../output/v22_live_full_ad_r1/public/1/D/case7/summary.json) 第 1 轮 J=0.70550 已超过 10% 改善，第 4 轮才到 0.63784。 | 不能在首次跨过 0.72 时截断结构搜索。 |
| 历史 `case3` 首个高收益候选在第 3 轮，`case6`、`case8` 首次破基线在第 4 轮。三者前两轮均无符合现有阈值的 Pareto 救援锚点。 | 机械地在第 2 轮停止会错过三次机会。优先把匹配的策略放进前两路，另报提前停止错失的历史候选。 |
| [模拟流水线](../../../output/v22_live_full_ad_r1/hidden_sim/1/D/sim_h1/summary.json) 的 7 次 SEQ_NEQ 有 6 次涉及同一标志。第 1 轮已有两个失败版本。[累加器](../../../output/v22_live_full_ad_r1/public/1/D/case5/summary.json) 四轮均通过内部证明但 J 全高于 0.8。 | 前者需要按验证事件归因，后者需要主动改变首轮引导。仅依赖反例不能覆盖两者。 |

### 目标是否可达

- 历史公开 8 题合计 J=5.86565。只把 `case3` 替换成[离线修正版](../../../output/v22_review/trial/case3/sensitivity.v)的 0.72199，均值为 **0.723455**，达到 7/8 后距 0.720 还差合计 **0.02764**，距 0.705 还差 **0.14764**。应优先争取存储、累加和条件减法收益。
- 模拟隐藏若只把一题从 0.8 降至离线 0.74637，均值为 **0.75821**，余量仅 0.00179。不能用手写副本替换模型交付。
- 逐一核对八题的 `llm_logs` 首行与各自 `summary.json`，共 211,574 Token。降至 145,000 需省 **66,574（31.47%）**。按历史请求做删除试算，若两道已收敛结构题各只保留第一次精修生成，可省 `(48,292−5,837)+(21,484−8,987)=54,952`。再去掉另两道首轮已改善题的第 4 轮 7,225 和 10,089，可到 **139,308**，仅余 5,692 容纳新增开销。新提示、修复次数和模型输出会变化，这项试算只定位开销。
- 旧 D 累计 505.513 秒的八折约为 404.41 秒。正式验收以**本批配对 D** 的累计秒数为分母，另列历史参照。增加快筛后要分别计仿真、综合、形式化、LLM 和终审开销。

## 任务 0　先冻结对照，再修改生产逻辑

**新增**　`scripts/v23_freeze.py`、`tests/test_v23_snapshot.py`。**只读依赖**　`scripts/v22_matrix.py`、`scripts/unified_eval.py`、`benchmarks/unified/manifest.json`。

- [ ] 写 `test_frozen_imports_and_digest`，断言 `assert manifest["legacy_src_digest"] == historical["sources"]["D"]`。在临时副本改一字节应拒跑，复用已有目录应报错，清单内不得有密钥、缓存或历史输出。先执行 `python -m pytest -q tests/test_v23_snapshot.py` 观察缺失实现。
- [ ] 实现 `freeze(root: Path, dest: Path, label: str) -> dict`。独占新建目录，按原字节复制 `src/**/*.py`、两份评测脚本及清单实际依赖的 Gold、统一和官方 TB、形式化模板、模拟输入与工艺库。保留相对路径，记录每个文件的路径、长度、SHA-256、旧算法摘要和工具版本。禁止复制 `.env`。D 快照先核对旧摘要，v2.3 用独立清单。
- [ ] 在改动 `src/` 前执行下列命令。D 的工作进程和其启动的公开终审子进程都应加载冻结树内的模块。所有输出放在快照外，记录实际导入文件路径。控制组保持 `agent_variant="D"`，实验组也沿用 D 的证明调度，用源码树区分版本，避免改成未知变体而关闭特性。

```bash
source ~/eda-venv/bin/activate
cd /mnt/c/workspace/EDA
export PYTHONDONTWRITEBYTECODE=1
unset VERILATOR_BIN
python -m scripts.v23_freeze --label v22d --out output/v23_frozen_d
python -m pytest -q tests/test_v23_snapshot.py
```

- [ ] 验收冻结树启动、12 题清单、库和历史 D 摘要一致。后续复用已核验的同一份冻结树，任何漂移停止实验。原 `output/v22_baseline/` 存放的是 v2.1，不能用作本次对照。

## 任务 1　P0　统一组合验证和反例修复

**新增**　`src/verifier/comb_guard.py`、`tests/test_v23_comb_guard.py`、`tests/test_v23_comb_replay.py`。
**修改**　`src/verifier/pipeline.py`、`src/verifier/l2_sim.py`、`src/verifier/counterexample.py`、`src/workflow/graph.py`、`src/workflow/state.py`、`src/synthesis/param_sweep.py`、`src/optimizer/patcher.py`、`src/utils/verilog_utils.py`。

- [ ] 先写 `test_comb_route_parity`、`test_late_derived_signal`、`test_required_l2_timeout`、`test_sweep_does_not_inherit_proof`。覆盖多种命名、5/13/37 位、显式列表完整或缺项、只读原始输入的通配列表、连续赋值和声明赋值、注释假命中、仅候选含 `'x`、多个端口先后出错、初态相同但下一向量错误。`python -m pytest -q tests/test_v23_comb_guard.py` 应先暴露旧路由直通。

```python
assert fast.failure_class == "X_STATE_MISMATCH"
assert fast.counterexample.first_diff_time == 0
assert late.counterexample.first_diff_time > 0
assert timed_out.status == "TIMEOUT" and not timed_out.is_acceptable_for_synth
assert not failed_sweep["improved"]
```

- [ ] 在 `comb_guard.py` 实现 `comb_risks(profile: RTLProfile, gold: str, cand: str) -> tuple[str, ...]`。剥离注释和字符串，识别显式非边沿事件表、组合块读取派生量、X/Z 字面量含无位宽形式、casex/casez 等。区分 `@*`、`@(*)`、`always_comb` 与显式列表。任一风险即筛，复杂语法无法判定时保守筛查。时序电路沿用原路径。
- [ ] 在 `pipeline.py` 定义 `plan_after_l1(status: str, profile: RTLProfile, risks: tuple[str, ...], *, force_l2: bool = False) -> Literal["reject", "fast", "full", "done"]`。图的 L1 节点保存动作，`verify_candidate` 和参数扫描共用该函数与结果裁决。L1 FAIL 一票否决。强制完整验证或未得到 PROVEN 时保留原完整 L2，存在风险且已证明才跑 fast，其余直接结束。完整仿真已覆盖首点和定向激励时不重复运行。未包含初态的外部 TB 不能替代快筛。
- [ ] 复用 `run_l2_simulation`、`generate_auto_tb`、`compare_vcd_four_state_global`，保留 `l2_sim` 键，`extra` 记录模式、风险、种子和向量数。用相同驱动的独立 Gold/候选波形，比较 t=0 同一时间戳内最后稳定值、全零/全一、符号边界、交替、单端口翻转及 64 组固定种子随机输入。逐位严格匹配 X/Z，不跳过首点。非默认参数用展开后的实际位宽。强制仿真须 SIM_PASS，超时、空波形、缺端口、活性不足均不入池。保留原证明范围，抽样不提升证明等级。
- [ ] 在 `param_sweep.py` 对每个拟入选变体应用同一验证策略，仍只接纳 PROVEN。返回获胜 RTL 的哈希、子检查和证明范围并同步更新图状态。变体失败保留已验父本，禁止沿用父本证明。
- [ ] 首差由 `extract_counterexample` 记录时间、输入、差异端口和双方值。X/Z 不同为 X_STATE_MISMATCH，已知值不同为 COMB_NEQ。进 `node_patch_repair`，先尝试 `try_comb_sensitivity_fix(text: str, profile: RTLProfile) -> str | None`。仅当可唯一定位到漏列派生读依赖的纯组合块、无边沿/延时/锁存风险时改候选敏感列表。其他情况走既有受限 SEARCH/REPLACE。结构生成和单次精修仍允许零 Token 修复。重复反例、修复上限和硬预算仍有效。每次修改后从 L0 重验。
- [ ] 回放实际 `r3_ebcb8aee_p1.v`，并追加由原始生成和第 1 次补丁开始的全路径回放。Mock 显式返回用量为零的 `LLMResponse`，仅替代模型。断言坏哈希未入池、修复发生于综合前、修后独立双 TB、SBY、EQY 和两组非默认参数通过。另测歧义时的 Mock 补丁和失败回滚。禁用自定义终审替身。
- [ ] 执行 `python -m pytest -q tests/test_v23_comb_guard.py tests/test_v23_comb_replay.py tests/test_m2_verifier.py`，要求全过。常规负载下好坏样本各跑 20 次，统计包含编译、仿真和解析的中位数、P95、最大值及低于 0.5 秒比例。目标 P95 <0.5 秒，性能超标须报告，禁止为赶时限跳过检查。

## 任务 2　P0　按轮结算与结构后精修

**修改**　`src/utils/config.py`、`src/workflow/budget.py`、`src/workflow/state.py`、`src/workflow/graph.py`、`src/optimizer/strategy.py`、`src/optimizer/prompts.py`。**复用**　`src/optimizer/structures.py::available_plans` 与 `src/workflow/elite_pool.py`。**新增**　`tests/test_v23_budget.py`。

- [ ] 先写 `test_patience_boundary`、`test_beam_and_retry`、`test_last_rescue`、`test_structural_chain_and_polish`。运行 `python -m pytest -q tests/test_v23_budget.py`，旧代码应在提前停止与精修上限断言失败。

```python
assert [TIER_BUDGETS[k].patience for k in "SML"] == [2, 2, 3]
assert [TIER_BUDGETS[k].max_rounds for k in "SML"] == [4, 5, 6]
assert first_gain_then_flat == {"S": 3, "M": 3, "L": 4}
assert retry_rounds_counted == 1 and rescue_count <= 1
assert completed_structures == 4 and polish_llm_calls <= 1
```

- [ ] 将散落在生成、补丁、反例与入池节点的连续无改善计数收敛到 `budget.py::settle_round(state: AgentState, *, improved: bool, gain: float) -> dict`。用 `last_settled_round` 防止重复计数。同轮补丁、哈希重试和 PPA 重试只计实际调用和时间，结束后结算一次。保持 Tier-2 严格改善活跃 J 可清零、Tier-3 不覆盖 Tier-1 的行为。小收益单独沿用原阈值。
- [ ] 去掉 `patience + 1`。保留 `init_beam_k=2` 的两次独立 Gold 探索和用户设置的最大轮数。建议两路皆未刷新时把初始探索合计为一次停滞，避免第 2 轮直接结束。第 1 路刷新、第 2 路未提升则计一次，第 2 路刷新则清零。分别记录原始轮数和早停计数。后续 S/M 连续 2 次、L 连续 3 次停止。此保护仍可能截掉第 4 轮的晚收益，任务 3 将相关方向前置，任务 6 单列风险。
- [ ] 判断顺序为硬预算和终止错误、同轮合法重试、最大轮次、结构精修结束、剩余确定性方案与未完成的双路探索、保守改写请求、软早停与一次 Pareto 救援。调用预算覆盖生成、规划、补丁和两种去重。救援必须锁定尚未修复的锚点及方向，不得越过硬停止或精修上限，不叠加第二轮救援。
- [ ] 通过 `structural_best_id`、`polish_used`、`round_kind` 区分确定性方案、普通生成、精修和救援。仅当已接纳的最优确定性候选具有无界主证明、`(J_gold-J_best)/J_gold >= 0.10` 且 `available_plans` 耗尽才触发。按未舍入 J 比较。Gold、仅有界证明、普通 LLM 改善和未完成结构链均不触发。
- [ ] 锁定该候选和最新关键路径，最多一轮、一次 LLM 生成，关闭额外付费重试与补丁。失败、持平、改善均转终审，改善先存档。保留确定性候选以便精修版参数失败时回退。`structures_only` 直接终审，`model_plans` 默认关闭。记录 `polish_failed`、`polish_no_gain`、`polish_improved` 等真实原因。
- [ ] 验收 `python -m pytest -q tests/test_v23_budget.py tests/test_agent_v2_upgrades.py tests/test_v22_structures.py tests/test_p0_p1_regressions.py`。覆盖 9.99%/10%、无界与有界、无剩余轮数、强制错误、重复锚点和最后一轮 PPA 重试。真实 EDA 配合 Mock 验证两步和四步结构链均保留。

## 任务 3　P1　把控制反例转成局部改写约束

**修改**　`src/utils/rtl_analyzer.py`、`src/utils/schemas.py`、`src/verifier/counterexample.py`、`src/workflow/state.py`、`src/workflow/graph.py`、`src/synthesis/bottleneck.py`、`src/optimizer/strategy.py`、`src/optimizer/prompts.py`、`src/optimizer/playbook.py`、`src/optimizer/patcher.py`。**新增**　`tests/test_v23_local_rewrite.py`。

- [ ] 先写 `test_control_streak`、`test_beam_under_control_lock`、`test_local_patch_scope`、`test_feature_cards_after_rename`。运行 `python -m pytest -q tests/test_v23_local_rewrite.py` 复现当前缺失的模式切换。

```python
assert two_distinct_control_failures.next_mode == "local_arithmetic"
assert duplicate_failure.streak == 1 and data_only.streak == 0
assert renamed_features == original_features
assert not changed_reset.accepted and not changed_extension.accepted
```

- [ ] 实现 `control_mismatches(profile: RTLProfile, cex: CounterexampleSummary) -> tuple[str, ...]`。复用 `diff_ports` 和现有单比特候选，结合 RTLIL 中比较/归约结果、进位位、选择和使能依赖、状态寄存器来源判断。不能把所有单比特数据都当标志。若增加端口角色字段，同时更新 `RTLProfile` 和 `graph._profile_from_dict`。
- [ ] 按单题连续验证事件计数。两个不同候选哈希的 SEQ_NEQ 均涉及控制类输出即触发，允许同轮生成和补丁分别贡献一次，混合数据与标志也计。重复上报同一版本只计一次。验证通过、其他失败或缺少归因时打断连续性。触发后锁存到下一新轮，同轮重试不消耗。受硬预算约束，不能无限覆盖耐心停止。
- [ ] 保守轮从 Gold 或已验证父本开始。若恰逢第 2 路探索，仍用 Gold，选择与首路正交的局部面积或时延目标。用单独的系统提示替换原先鼓励大幅修改寄存器和复位的段落，生成与补丁共用约束。锁定复位、流水延迟、使能、分支优先级、握手、溢出判定和输出采样。仅允许可定位算术赋值的 RHS 局部补丁，越界、无锚点、整模块回退和不明类型均拒收，不能静默放宽。
- [ ] 在父本上提取可编辑表达式与位宽、符号、扩展、截断和进位使用方式。对于同宽无符号操作数，显式零扩展至相同结果宽度时才提示尝试 `(a & b) + (a | b)` 与已有 `a + b` 共享。控制判定可以读取该数据结果，判定逻辑本身保持原样。条件加减保留借位、符号、饱和和原有 X 行为。改写仅产生候选，必须完整复验。
- [ ] 扩展已有 `small_storage_array` 和算术探针。按由索引/译码驱动的寄存器组、指针反馈、读写选择识别小存储。首两路比较索引与移位，保留满空、门控复位、旁路与并发优先级。符号与幅值分离、比较与加减共享、寄存器反馈加法及钳位选择各按数据依赖匹配，将条件算术或共享方向前置。结合关键路径、MUX、FF 和面积时延变化，只注入最相关的两张卡。
- [ ] 运行 `python -m pytest -q tests/test_v23_local_rewrite.py tests/test_m4_hidden_generalization.py tests/test_agent_v2_upgrades.py`。另用模拟流水线反例回放验证提示切换、合法局部补丁、控制篡改和异宽负例。旧模拟集和合成小样本可以用于开发，任务 6 的新盲测不进入此步骤。

## 任务 4　终审覆盖与逐轮证据

**修改**　`src/workflow/final_verifier.py`、`src/workflow/graph.py`、`src/verifier/pipeline.py`、`src/utils/report_writer.py`。**新增**　`tests/test_v23_delivery.py`。

- [ ] 写 `test_no_alt_coverage_rolls_back`、`test_hidden_seed_timeout`、`test_quarantine_then_rank2`、`test_event_ledger_survives_retry`。先跑 `python -m pytest -q tests/test_v23_delivery.py`，再实现以下守卫。关键断言为 `assert not no_alt_attempt["passed"]`、`assert not missing_seed_attempt["passed"]` 和 `assert delivered_id == next_legal_id`。
- [ ] 保留公开独立 `unified_eval.py` 双 TB、形式化与适用的 EQY。未知电路保留加强 L1、三种种子各 600 周期 L2。要求所有必需仿真实际通过。形式化降级如实记录为 BOUNDED_PASS 或 SIM_PASS。单个求解器超时后取得的独立有效证明照实记录，任何 FAIL 均否决。
- [ ] 沿用 Gold 预探测和最多两组有效非默认参数。参数化优化件至少有一组有效覆盖且所有选中组均须通过展开、端口签名和形式化检查。无覆盖或任一未决均隔离并继续回滚。BOUNDED_PASS 标明深度，不能计为无界。保留 Gold 的任务也列出 Gold 自检情况。覆盖率分母写明候选数和参数组数，不把两组检查外推为任意参数。
- [ ] 逐轮事件记录候选及父本哈希、策略、修复序号、验证子项和作用域、首差、综合指标、入池、预算变化和终止原因。为同轮重复尝试分配独立序号，事件日志独立于提示滑窗。报告区分未产生改进、终审否决后回退 Gold、退至次优、成功优化和未完成。复跑任务 4 测试与 `tests/test_m3_workflow_mock.py` 全过。

## 任务 5　配对驱动、模型默认值与硬预算

**新增**　`scripts/v23_matrix.py`、`scripts/v23_ledger.py`、`tests/test_v23_matrix.py`、`tests/conftest.py`。**修改**　`src/utils/config.py`、`src/optimizer/llm_client.py`。旧矩阵只作参考。

- [ ] 先写 `test_defaults_without_env`、`test_manifest_pairing`、`test_reservation_on_crash`、`test_bad_request_stops_dispatch`。运行 `python -m pytest -q tests/test_v23_matrix.py`。要求 `assert len(a_tasks) == 48 and len(b_tasks) == 8`，`assert spent + reserved <= cap`，`assert missing_usage.halted`。
- [ ] 修正配置类和加载器仍有的 `deepseek-chat`、空 effort、探索 `low` 回退，显式覆盖能力保留。正式批次固定主模型、探索和审阅变量、两项 effort、生成上限 16,384、修复上限 2,048、双路探索和相同工具超时。请求前逐项校验。若服务拒绝 effort，停止该批，不得静默删除后重试。没有独立审阅调用时记为未使用。
- [ ] 实现 `build_tasks(repeats: int = 2) -> list[dict]`。默认 plan，另有 mock、live。每一对任务相邻执行，用题目序号与重复序号奇偶交替先后。两版冷缓存、相同工作盘和并发，建议 `jobs=1` 消除负载竞争。每个工作进程独立加载选定快照和配置，由外层驱动从根目录加载必要环境变量，按相同方式在两版原客户端的请求边界挂接账本。保留各自原始提示、请求参数和响应解析，D 的源码、搜索、证明逻辑不改。测试包含子进程模块来源和预算拒绝时的最优回滚。
- [ ] 实现 `reserve(request_id: str, input_upper: int, max_output: int) -> bool` 与 `settle(request_id: str, usage: dict | None) -> None`。现有脚本按任务结束才扣费，提示字符数除三也只能估计用量。新脚本使用单一持久账本，在实际网络请求前按可核验输入上界含消息模板开销和完整输出上限预留，按服务返回用量清算。禁用不受控自动重试，每次物理重试单独记费。估算使用仓库单价每百万输入 ¥2、输出 ¥8，同时在实测前核对服务计价，按较保守上限预留。若无可靠价格或上界，停止派发。
- [ ] 缺 usage、连接中断、402、进程崩溃、模型配置偏离或余额不足时停止新请求，未知费用保留预留并标记待核。日志禁止输出密钥。逐条记录生成、补丁、去重和规划请求，区分工作流调用数与网络尝试数。工作进程有独立超时及进程组清理，残缺对和失败照实入账。
- [ ] 执行 `python -m pytest -q tests/test_v23_matrix.py tests/test_v23_snapshot.py tests/test_agent_v2_upgrades.py`，核验未设置环境变量的默认值、显式覆盖、旧版来源隔离、任务顺序、异常熔断、重试和断点账本。正式运行前完成所有策略、提示词和实验脚本的版本锁定。

## 任务 6　策略封存、盲测资格与全量离线门禁

**新增**　`tests/fixtures/hidden_blind_v23/` 下的四个 RTL、`tests/test_v23_blind.py`、`scripts/v23_report.py`、`tests/test_v23_report.py`。

- [ ] 先完成任务 7 的报告脚本和合成记录测试，再做 `python -m scripts.v23_freeze --label v23 --out output/v23_frozen_candidate`。锁定生产代码、提示、评分、驱动、账本及报告脚本哈希，之后才创建下列独立 RTL。不得从历史候选复制或按优化难易筛题。盲测文件作为两版共享的只读输入，独立计算摘要。

| 拟建文件 | 规模目标 | 时序行为 |
|---|---|---|
| `pipeline_arithmetic.v` | 约 175 行，14 口 | 参数化多级定点运算，停顿、舍入和逐级有效位 |
| `protocol_arbiter.v` | 约 210 行，21 口 | 多接口请求、锁定、回压与轮转仲裁 |
| `bypass_queue.v` | 约 195 行，16 口 | 门控队列，空旁路、满时读写冲突与指针回绕 |
| `opcode_mac.v` | 约 225 行，18 口 | 多操作码运算、乘累加、饱和、进位与结果保持 |

- [ ] 写 `test_blind_shapes_and_selfcheck`，检查文件数为 4、无预置 TB、每题 `assert 150 <= lines <= 240 and 12 <= len(profile.ports) <= 21`，且为时序。每题实际执行 Yosys/ABC、Gold 对 Gold 的独立 SBY、自动 TB 四态仿真和适用的非默认参数检查。形式化保存引擎与证明范围，不能以同文件哈希短路替代。临时注入可观测标志或数据错误必须检出。禁止根据结果反调策略或提示。
- [ ] 写只读历史轨迹回放测试 `tests/test_v23_budget.py::test_history_replay`，比较旧规则、直接 2/2/3 和保护初始探索的停止轮、被截候选及节省请求。回放只能评估既有轨迹，不能假装知道改变父本或提示后的模型输出。用零用量 Mock 检查生成、补丁、去重、回滚和终止路径。
- [ ] 在 `tests/conftest.py` 用自动生效的夹具拦截真实客户端请求，测试用缓存与临时文件指向新目录。执行下列命令，记录收集数、原 52 项及新增项、运行环境和退出码。任何失败、跳过、未执行或快照漂移均不得进入付费阶段。Mock 测试中显式构造的模拟 Token 单列，实际 API 调用和费用均应为零。

```bash
export DEEPSEEK_MODEL=deepseek-flash DEEPSEEK_EXPLORE_MODEL=deepseek-flash
export DEEPSEEK_REVIEWER_MODEL=deepseek-flash
export DEEPSEEK_REASONING_EFFORT=none DEEPSEEK_EXPLORE_REASONING_EFFORT=none
export DEEPSEEK_MAX_TOKENS=16384 INIT_BEAM_K=2
DEEPSEEK_API_KEY='' python -m pytest -q tests/ -ra
DEEPSEEK_API_KEY='' python -m pytest -q tests/test_agent_v2_upgrades.py -k test_zero_hardcoding_in_src
python -m scripts.v23_matrix --mode plan --out output/v23_plan --repeats 2 --jobs 1 --max-cost-cny 10
python -m scripts.v23_matrix --mode mock --out output/v23_mock --repeats 2 --jobs 1 --max-cost-cny 10
```

- [ ] 验收原有测试全部执行且新增测试全过，历史失败样本在两条验证路径同判，修后独立终审通过，四份盲题资格检查通过。Mock 的 56 个任务只验证编排与留痕，不汇入真实优化成绩。保存离线证据索引和版本摘要供 live 启动检查。

## 任务 7　同批实测与交付报告

**交付**　`docs/v23_evaluation_report.md`，新批次目录内的 `manifest.json`、`results.json`、`calls.jsonl`、`pairs.csv`、逐题 `summary.json` 和交付 RTL。复用任务 6 的报告脚本与测试。

- [ ] 先以合成记录测试 `test_no_cherry_picking`、`test_missing_pair`、`test_no_coverage_is_not_pass` 和 `test_call_reconciliation`。执行 `python -m pytest -q tests/test_v23_report.py`。要求 `assert gold_j == 0.8`、`assert incomplete_pair.excluded_from_paired_mean`、`assert total_cost == sum(request_costs)`。重复任务键须报错，不能只保留最优行。
- [ ] 通过任务 6 后执行一次正式批次。A 含 12 题 × 2 版本 × 2 重复，B 含 4 题 × 2 版本 × 1 重复。按历史 D 每 12 题约 ¥1.1836 估算，A 约 **¥4.73**。B 全属 L 级，按两版现有每题 70,000 输入、64,000 输出及仓库单价试算，8 项合计 **¥5.216**。两数相加约 ¥9.95，前者是历史均值，后者是假定严格遵守每题上限的压力情形，不能据此承诺必能跑完。预算不足优先保留完整配对，未完成显式列出。

```bash
python -m scripts.v23_matrix --mode live --out output/v23_live_paired --repeats 2 --jobs 1 --max-cost-cny 10
python -m scripts.v23_report --run output/v23_live_paired --out docs/v23_evaluation_report.md
```

- [ ] C 默认为关，仅在 A、B 完整且能预留全部额外费用时启用。通过同批次清单的可选 C 任务，按 3 次配对比较 v2.3 默认与 v2.3 开启 `--model-plans`，两侧确定性方案、单轮精修额度、总 Token 和耗时上限相同。当前开关在多个合法结构可选时请求规划，可能改变底座。记录规划调用、选项、回退及精修父本哈希，只有底座相同才比较精修净增益，父本不同时只评价整体流程。不得把“模型规划”与“多一轮精修”混为一项。预先约定三对完整、至少两胜、配对 J 差中位数小于零、最差 J 不退化、无额外非法或回退，才认为有继续研究的价值。未运行、无触发或收益不稳定均保持关闭。
- [ ] `scripts/v23_report.py` 按实验、套件、题目、重复序号和版本唯一关联。逐轮列父本、检查、反例类型、调用、输入/输出 Token、用时、费用。逐题列两版 J、面积、时延、差值、轮数、早停原因、Gold 保留或回滚、终审尝试和否决、证明范围、参数值、失败类别和 RTL 哈希。冻结 D 未记录的字段从原始日志补取，无法恢复标为缺失。
- [ ] 审计两版实际交付，逐题重算原公式 `J = 0.5 × 面积比 + 0.3 × 时延比`，按归档精度核对。参数覆盖、终审失败和非法交付独立计数。Gold 以 0.8 进入均值，不能标作新证明。缺对展示已发生的费用和原因，不补零、不换题、不合并其他批次。按重复列整套结果，再报完整配对的均值、中位、最差和胜平负。两次重复只作工程筛查。
- [ ] 对照下表逐项写明达标、未达标或证据不足，附命令、原始证据索引、逐请求与逐题账本差额、风险和下一步。最后复核两份源码快照、输入、工艺库与只读目录未发生写入。

| 项目 | 验收口径 |
|---|---|
| 合规 | 全部离线用例 PASS，非法交付 0。所有参数化交付有效非默认参数通过率 100%，同时列出各项覆盖数和有界范围。 |
| 公开 8 题 | 每次完整重复单列 ≥7/8、平均 J ≤0.720 和冲刺 ≤0.705。另列 `case2/4/7` 逐次 J、最差值、证明和回退，不合并为一次最优。 |
| 原模拟 4 题 | 每次 ≥3/4、平均 J ≤0.760。 |
| 盲测 4 题 | 崩溃、失控超时、非法交付均为 0。列优化率、补丁截断数/补丁调用数、生成截断、求解器超时、最终降级、Token 和耗时，分母为零记不适用。 |
| 公开效率 | 每次 8 题合计 ≤145,000 Token，相对同批 D 降幅 ≥30%，逐题累计用时降幅 ≥20%，平均 J 不高于同批 D。另列总墙钟时间和历史参照。 |
| 费用 | 已结算、待核预留、失败和中断合并审计。区分按用量估算与服务商实际扣费，所有实验累计 ≤¥10.00。 |
