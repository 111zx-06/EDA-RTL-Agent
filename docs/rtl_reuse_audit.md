# 四个 RTL 仓库的源码复用评估

**先改造 RTL-Timer 的路径统计，再小范围试验 RTLScout 的父本选择。** 如果目标是让局部候选真正进入验证，优先解决本地右值检查器与定位结果的兼容问题。现有 6 个可写右值连加括号的探针都未通过。四个仓库均未提供能直接填补这个接口的完整实现。

2026-12-26（UTC+8）｜本地 `main` 的 HEAD 为 `3e93790`，评估包含工作区未提交修改。按当前 v2.3+XZ 流程及 [v2.4 提案](v24_design.md) 评估。只查指定的 4 个公开仓库，均未归档，未设星数门槛。逐一查阅默认分支提交、源码、示例、许可及公开问题。外部证据均为 **E2 静态检查**。本地运行了[独立核查脚本](rtl_reuse_probe.py)，没有安装或运行这四个仓库，也没有测出新的 J 收益。

## 1. 决策表

| 目标 | 落到的模块 | 决策与工作量 | 接入后保留的边界 |
|---|---|---|---|
| 路径诊断 | [RTL-Timer · get_path_feat](https://github.com/hkust-zhiyao/RTL-Timer/blob/206ff4078368c251d2fafaffcc648282c68316f1/report_example/timing_path.py#L88-L153) | **首选，改造 M**。复用统计方法，重写输入和门型分类 | ABC 原始块决定路径。只给诊断与策略排序提供信息 |
| 父本多样性 | [RTLScout · ElitePool.sample](https://github.com/huawei-csl/rtlscout/blob/668ce585301c2dc14975438b4ec1eb0b7c1a0287/rtlscout/multirun.py#L92-L119) | **改造 S**。抽出采样逻辑，固定随机种子 | 同可信层、同设计，限定普通搜索，保留原有回滚 |
| 离线结果复查 | [RTLScout · pareto_front](https://github.com/huawei-csl/rtlscout/blob/668ce585301c2dc14975438b4ec1eb0b7c1a0287/rtlscout/extract_pareto.py#L148-L170) | **可复用 S**。纯函数，限同口径二维数据 | 在线池已有可信层和去重，保持不变 |
| 算术模式发现 | [SymRTLO · CommonSubexpressionTemplate](https://github.com/NellyW8/SymRTLO/blob/fa9e27580a637e73c863e45a8e87dd6e894a30c1/templates_optimize/sample_templates/commonSub.py#L68-L96) | **参考 M**。独立实现表达式键和收益排序 | 只标记重复锥，保持原始 RTL 位宽与上下文 |
| 自动重写 | [SymRTLO · CriticalPathTemplate](https://github.com/NellyW8/SymRTLO/blob/fa9e27580a637e73c863e45a8e87dd6e894a30c1/templates_optimize/sample_templates/criticalPath.py#L63-L122) | **拒绝原实现**。可能截位、错拍、删除语句 | 不接入生成器 |
| 等价饱和 | [ORConf · EqsatPass](https://github.com/gussmith23/2025-orconf-demo/blob/028667cc40fa35d81f12b64492466baf6729ab9e/yosys-plugin/eqsat.cc#L7-L106) | **参考 L**。研究组合锥的规则和提取接口 | 主流程不加载该插件，不替换整个顶层 |

S 表示独立函数或小适配器，M 需转换表示或改造有限模块，L 涉及工具链、训练或跨模块重构。分值用于估计接入便利性，优先级还考虑本地功能重叠与数据覆盖。

| 评估单元 | 契合 30% | 复现 20% | 低接入成本 15% | 维护 15% | 工程质量 10% | 许可 10% | 加权 / 5 |
|---|---:|---:|---:|---:|---:|---:|---:|
| RTLScout 离线前沿 | 4 | 4 | 5 | 5 | 4 | 4 | 4.30 |
| RTLScout 采样 | 4 | 4 | 4 | 5 | 3 | 4 | 4.05 |
| RTL-Timer 路径统计 | 5 | 3 | 3 | 2 | 3 | 5 | 3.65 |
| SymRTLO 公共子表达式 | 3 | 2 | 2 | 1 | 1 | 0 | 1.85 |
| ORConf 插件与提取器 | 2 | 1 | 1 | 1 | 1 | 0 | 1.20 |

各项为基于下列证据的工程判断。许可未确认时只参考思路。前沿函数最易抽取，但本地已有同类能力。路径统计能利用当前丢弃的逐门信息，边际价值更高。

## 2. 本地接口与实测

当前流程为 [Gold/父本综合](../src/synthesis/evaluator.py#L74-L101) → [ABC 路径和端点](../src/synthesis/bottleneck.py#L99-L189) → [结构计划或搜索](../src/workflow/graph.py#L336-L390) → [局部补丁检查](../src/workflow/graph.py#L609-L616) → L0/L1/L2 → 同口径综合 → [分层候选池](../src/workflow/elite_pool.py#L109-L156) → [参数、四态复验与回滚](../src/workflow/final_verifier.py#L255-L407)。沿用 Nangate45、ABC 约束和 [J = 0.5 × 面积比 + 0.3 × 延迟比](../src/synthesis/evaluator.py#L24-L33)，越小越好。时序估计、相似性、候选采样概率均不能改变验证结论。

### 2.1 为什么先检查右值接口

[v2.4 M1 报告](v24_m1_report.md)与[离线产物](../output/v24/m1-replay/summary.json)存在。当前工作区未找到已接入主图的 M1 定位器。下表是用历史 M1 区域测试当前 `valid_local_change` 的兼容性，不能解读为原有工作流拒绝了 6 次真实优化。

脚本对 16 份 regions.json 取 `writable=true`，逐项核对原始文件字节 SHA-256，在 `[begin,end)` 外只加一对括号。5 个设计产生 6 个探针，**0/6 通过**。对照组中，同宽向量 `a+b` 加括号通过，改成 `a+1` 被拒绝。[检查器当前限定简单等号赋值、已声明向量、同型操作数及算术语法。](../src/optimizer/patcher.py#L136-L165)

| 位置 | 右值 | 与检查器冲突的条件 |
|---|---|---|
| [case2 L39](../benchmarks/public/case2/rtl.v#L39) | `abs_value_i + round_up` | 标量进位未进入向量类型表 |
| [case5 L57](../benchmarks/public/case5/rtl.v#L57) | `data_out + data_in` | 非阻塞赋值，操作数为 10、8 位 |
| [case7 L171](../benchmarks/public/case7/rtl.v#L171) | `a3_ff2 + b3_ff2 + c2` | 拼接左值、非阻塞赋值、标量进位 |
| [case8 L35、37](../benchmarks/public/case8/rtl.v#L35-L37) | 扩位加法、条件选择 | 第一处为拼接左值，第二处为三元表达式 |
| [bypass_queue L37](../tests/fixtures/hidden_blind_v23/bypass_queue.v#L37) | `count_o == 3'd4` | 比较逻辑，超出算术规则 |

**建议先支持带标量进位的无符号连续赋值。** 新接口接收父本原始字节哈希、顶层、参数、区域范围、左值宽度、带符号信息和新的 RHS。按字节仅替换一处，确认区域外字节及赋值类型不变，解析并核对重新展开后的扩展、截断和驱动。第一版仍拒绝跨拍、拼接左值、未知宽度和条件分支。原始字节哈希和[归一化 RTL 哈希](../src/utils/verilog_utils.py#L43-L50)各有用途，不能互换。禁止简单删除旧过滤条件。通过范围检查后仍须对 Gold 做全部验证。

### 2.2 现有日志能提供什么

在 [v23p_live_xz](../output/v23p_live_xz) 的 V23P 组，28/28 份 Gold 日志具有单一端点块，逐门扇出、Cout、slew 均可提取，门序列和本地解析器一致。按首轮 16 个不同设计去掉重复实验后，共有 **247** 个非输入门。RTL-Timer 原向量的五类门只覆盖 **37/247（15.0%）**。仅 AOI21 与 OAI21 就有 90 个。这个比例描述类别直方图的覆盖度，其他门仍可贡献扇出等连续特征。

[case6 第一次 Gold](../output/v23p_live_xz/public/1/V23P/case6/baseline_synth/gold.log#L1138-L1144) 有 5 级。逐级扇出为 9、5、8、4、1，均值 5.4，总体方差 8.24。Cout 均值 12.88 fF，slew 均值 35.82 ps。Cout 是 ABC 输出负载代理，不能直接解释为 PrimeTime 的寄生电容。

28 份 summary 记录 127 个 attempt，其中 53 个 beam、58 个 search、12 个 structure、4 个 polish。剔除局部及 Pareto 专项修复后有 **46 个普通搜索轮次，分布在 24 个运行中**。23/28 个最终池在最佳可用非 Gold 可信层内至少有两个不同 J。最终池只说明选择空间，不能倒推每一轮都有多个可选父本。


## 3. RTL-Timer · 保留特征统计，放弃直接迁移训练流水线

[核查提交 206ff40，2025-05-29](https://github.com/hkust-zhiyao/RTL-Timer/commit/206ff4078368c251d2fafaffcc648282c68316f1) · [BSD-3-Clause](https://github.com/hkust-zhiyao/RTL-Timer/blob/206ff4078368c251d2fafaffcc648282c68316f1/LICENSE#L1-L18) · 研究实现。若移植代码，按分发形式保留版权、条件与免责说明。

1. [run_one_design](https://github.com/hkust-zhiyao/RTL-Timer/blob/206ff4078368c251d2fafaffcc648282c68316f1/vlg2bog/scr_ys/auto_run_vlg2bog.py#L5-L32) 生成 Yosys 脚本并写入 `read -verific`。[bog4pt](https://github.com/hkust-zhiyao/RTL-Timer/blob/206ff4078368c251d2fafaffcc648282c68316f1/vlg2bog/scr_ys/bog4pt.py#L6-L15) 负责复制和重命名。实际报告来自[商用综合与 PrimeTime 流程](https://github.com/hkust-zhiyao/RTL-Timer/blob/206ff4078368c251d2fafaffcc648282c68316f1/README.md#L5-L52)。不能把重命名脚本当成 STA 入口。
2. [parse_slack_rpt](https://github.com/hkust-zhiyao/RTL-Timer/blob/206ff4078368c251d2fafaffcc648282c68316f1/report_example/parse_timing_rpt_bog.py#L37-L65) 调用 [timing_slack_rpt_parser.parse_rpt](https://github.com/hkust-zhiyao/RTL-Timer/blob/206ff4078368c251d2fafaffcc648282c68316f1/report_example/timing_path.py#L204-L239)。它按 Startpoint、Endpoint 和固定列标题分块。[add_cell](https://github.com/hkust-zhiyao/RTL-Timer/blob/206ff4078368c251d2fafaffcc648282c68316f1/report_example/timing_path.py#L44-L86) 区分 cell/net 行，解析 `*_Xn`，对未知格式有断言。输出 `dict[endpoint, list[16]]`。同一终点多条路径以后写覆盖先写。
3. [get_path_feat](https://github.com/hkust-zhiyao/RTL-Timer/blob/206ff4078368c251d2fafaffcc648282c68316f1/report_example/timing_path.py#L88-L153) 输出末级 arrival、路径长度减 3、AND2/OR2/INV/XOR2/MUX2 数量，以及 fanout、cap、transition 各自的总和、均值、总体方差。BUF 被计数但没写入向量。零扇出和零电容被真值判断跳过，空列表的均值/方差可能为 NaN。**第 0 项是到达时间**，代码又将它存入 `reg_slack_dct` 及 `bog_slack`。真正的 `label_slack` 来自另一份网表标签。
4. [change_reg_name / align_reg_name](https://github.com/hkust-zhiyao/RTL-Timer/blob/206ff4078368c251d2fafaffcc648282c68316f1/report_example/align_reg_name_BOG_to_net.py#L8-L55) 会把 `acc[3]` 改为 `acc_reg_3_`，再取字典交集。重名可能覆盖，覆盖率分母是网表字典长度。适合核对特定工具命名。项目应优先使用[同一网表中的 D/Q 与 bit 对应](../src/synthesis/bottleneck.py#L264-L345)，跨快照通过端口、层次和位号核对，多个匹配保留歧义。
5. [特征拼接](https://github.com/hkust-zhiyao/RTL-Timer/blob/206ff4078368c251d2fafaffcc648282c68316f1/preprocess/get_feat_label_timing_slack.py#L4-L37) 将 8 个设计特征及 16 个路径特征与标签配对，实际写 pickle。[training](https://github.com/hkust-zhiyao/RTL-Timer/blob/206ff4078368c251d2fafaffcc648282c68316f1/RTL_timing_model/train_infer_k_fold_BOG.rank.py#L58-L115) 按设计分组，取已按标签降序排列的行位置生成 0–3 档，以 XGBoost 的 pairwise 目标训练，配置 CUDA。[testing](https://github.com/hkust-zhiyao/RTL-Timer/blob/206ff4078368c251d2fafaffcc648282c68316f1/RTL_timing_model/train_infer_k_fold_BOG.rank.py#L18-L54) 计算覆盖率。另有[回归训练](https://github.com/hkust-zhiyao/RTL-Timer/blob/206ff4078368c251d2fafaffcc648282c68316f1/RTL_timing_model/train_infer_k_fold_BOG.slack.py#L66-L92)。预处理默认 [xag/init_word](https://github.com/hkust-zhiyao/RTL-Timer/blob/206ff4078368c251d2fafaffcc648282c68316f1/preprocess/get_feat_label_timing_slack.py#L68-L85)，排序默认 [sog/route_word](https://github.com/hkust-zhiyao/RTL-Timer/blob/206ff4078368c251d2fafaffcc648282c68316f1/RTL_timing_model/train_infer_k_fold_BOG.rank.py#L140-L161)，需显式统一。入口还依赖 NumPy、pandas、scikit-learn 和本地 stat_。未确认有可直接匹配本项目的预训练权重。[作者明确说明实验的商用综合和 STA 标签无法公开](https://github.com/hkust-zhiyao/RTL-Timer/issues/4#issuecomment-4610062080)。

**建议接口**　让 [ABC 解析器](../src/synthesis/bottleneck.py#L91-L189) 在每个块内保留 `(gate, fanout, slew_ps, cout_ff?)`，只在选定完整块后计算统计。按实际非 PI 行计长，门型按本地库分组，保留 NAND/NOR、AOI/OAI、XOR/XNOR、MUX、BUF/INV 与 other。缺测返回空值及样本数，保留真零。仅将少数高区分度字段加入 [diagnose_bottleneck](../src/synthesis/bottleneck.py#L676-L722) 和 [playbook](../src/optimizer/playbook.py#L90)。不将单条关键路径外推为逐寄存器裕量，不将门延迟分配给某行 RTL。

## 4. RTLScout · 可拆函数和必须保留的本地能力

[核查提交 668ce58，2026-12-24](https://github.com/huawei-csl/rtlscout/commit/668ce585301c2dc14975438b4ec1eb0b7c1a0287) · [BSD-3-Clause-Clear](https://github.com/huawei-csl/rtlscout/blob/668ce585301c2dc14975438b4ec1eb0b7c1a0287/LICENSE#L1-L14)，需保留声明，明确不授予专利许可。整包 [Python ≥3.12 与依赖](https://github.com/huawei-csl/rtlscout/blob/668ce585301c2dc14975438b4ec1eb0b7c1a0287/pyproject.toml#L1-L22) 包括 Spire HDL、Amaranth、LLM SDK 等。本地 Python 3.12.3 满足版本下限。抽取独立函数可避免导入整个 runner。

- **离线前沿。** [find_passing_evals](https://github.com/huawei-csl/rtlscout/blob/668ce585301c2dc14975438b4ec1eb0b7c1a0287/rtlscout/extract_pareto.py#L100-L145) 假定 `eval_*/result.json` 配套 workspace。本地直接从同一设计、相同工艺与验证口径的结果构造字典，调用 [pareto_front(rows, "area_um2", "delay_ps")](https://github.com/huawei-csl/rtlscout/blob/668ce585301c2dc14975438b4ec1eb0b7c1a0287/rtlscout/extract_pareto.py#L148-L170)。函数只需 Python 内建对象，返回原字典的子集。先按面积、延迟升序排序，再保留严格刷新最小延迟的点。例 `(10,5),(10,6),(12,4),(12,4)` 得 `(10,5),(12,4)`。相同坐标只留一个，先按可信度挑代表。勿将跨设计绝对面积混排，勿以其均值归一化评分替代 J。
- **采样。** [make_elite_entry](https://github.com/huawei-csl/rtlscout/blob/668ce585301c2dc14975438b4ec1eb0b7c1a0287/rtlscout/multirun.py#L180-L206) 筛查 passed、成本及设计目录。[update / sample](https://github.com/huawei-csl/rtlscout/blob/668ce585301c2dc14975438b4ec1eb0b7c1a0287/rtlscout/multirun.py#L64-L119) 维护按主次成本排序的 Top-K，按负成本 z 分数除温度做 softmax，同分均匀。它用全局随机数，空池和非正温度需要调用方防护。[compute_fresh_probability](https://github.com/huawei-csl/rtlscout/blob/668ce585301c2dc14975438b4ec1eb0b7c1a0287/rtlscout/multirun.py#L141-L147) 将独立重启概率线性衰减至下限。[构造任务](https://github.com/huawei-csl/rtlscout/blob/668ce585301c2dc14975438b4ec1eb0b7c1a0287/rtlscout/multirun.py#L649-L671) 在多个独立运行之间选种子，[完成后才更新池](https://github.com/huawei-csl/rtlscout/blob/668ce585301c2dc14975438b4ec1eb0b7c1a0287/rtlscout/multirun.py#L730-L747)。移到本地单次运行的轮间属于新假设。
- **经验提示。** [build_seed_prompt](https://github.com/huawei-csl/rtlscout/blob/668ce585301c2dc14975438b4ec1eb0b7c1a0287/rtlscout/multirun.py#L297-L345) 合并种子成本和过去运行摘要。可改成一条已验证的策略、面积/延迟变化和失败原因。不要将 BOUNDED_PASS 标成 PROVEN，摘要必须计入 Token 预算。

**接入点**　只在 [select_parent_and_strategy](../src/optimizer/strategy.py#L184-L224) 完成专项修复分流后、按父本读取瓶颈前试验。仍使用[本地可信层和隔离机制](../src/workflow/elite_pool.py#L80-L109)。仅对同层、未隔离的非 Gold 候选，以 `score_j` 代替 cost。至少两个有效候选且平台期才启用，固定顺序与独立随机种子，记录抽样概率。空池、非有限数或配置异常回到原策略。保留 Gold 重启、结构计划、定向修复、终审排序。首轮实验仅改变选父本这一项。


## 5. SymRTLO · 模板存在，默认路径未启用

[核查提交 fa9e275，2025-10-24](https://github.com/NellyW8/SymRTLO/commit/fa9e27580a637e73c863e45a8e87dd6e894a30c1) · 研究原型。[仓库根目录](https://github.com/NellyW8/SymRTLO/tree/fa9e27580a637e73c863e45a8e87dd6e894a30c1)未见明确许可或 README，未确认复制与再分发授权。建议独立实现通用算法，避免复制源码或规则文本。

**调用链。** [RAG_cleaned.main](https://github.com/NellyW8/SymRTLO/blob/fa9e27580a637e73c863e45a8e87dd6e894a30c1/RAG_cleaned.py#L729-L765) 读取 RTL，调用 [run_fsm_optimize](https://github.com/NellyW8/SymRTLO/blob/fa9e27580a637e73c863e45a8e87dd6e894a30c1/workflow.py#L747-L758)、[callRAG](https://github.com/NellyW8/SymRTLO/blob/fa9e27580a637e73c863e45a8e87dd6e894a30c1/RAG_cleaned.py#L314-L347)，最后调用 [VerilogCodeRewriter.rewrite_code](https://github.com/NellyW8/SymRTLO/blob/fa9e27580a637e73c863e45a8e87dd6e894a30c1/RAG_cleaned.py#L366-L406)。主入口把 `sub_remove_result` 固定为跳过值，模板分支不会触发。即便改开关，该分支还有开发机绝对路径、占位密钥和字符串与列表拼接问题，随后构造建议时也没有并入 `sub_suggestion`。不能把模板目录里的算子当成已验证的端到端能力。

- **公共子表达式。** [optimize_verilog](https://github.com/NellyW8/SymRTLO/blob/fa9e27580a637e73c863e45a8e87dd6e894a30c1/templates_optimize/sample_templates/optimize.py#L286-L326) 请求模型推荐模板，用 Pyverilog 解析并生成代码，返回代码、模板名和说明。[commonSub](https://github.com/NellyW8/SymRTLO/blob/fa9e27580a637e73c863e45a8e87dd6e894a30c1/templates_optimize/sample_templates/commonSub.py#L24-L94) 只从连续赋值进入，递归收集加减乘除，按复杂度和出现次数排序。[表达式键](https://github.com/NellyW8/SymRTLO/blob/fa9e27580a637e73c863e45a8e87dd6e894a30c1/templates_optimize/sample_templates/commonSub.py#L119-L147) 仅对加法、乘法排序操作数。键没有编码有效位宽、符号与扩展，插入的临时赋值在该方法内没有配套宽度声明。若 `a+b` 同时用于 8 位和 9 位目的端，直接共享 8 位临时量可能丢进位。建议在[本地 RTLIL 分析](../src/utils/arithmetic.py#L639-L661)里把输入 bit 序列、参数宽度、符号、输出宽度、截断点和时序边界编码到键，只产出候选位置。综合器可能已经合并同式，复综合才可判断收益。
- **常数乘法。** [MultiplyByConstantTemplate](https://github.com/NellyW8/SymRTLO/blob/fa9e27580a637e73c863e45a8e87dd6e894a30c1/templates_optimize/sample_templates/multiplyConstant.py#L56-L108) 对可用 Python int 转换的 4、5、9 改成移位或移位加法，带位宽的 `4'd4` 不走该分支。[本地独立 Icarus 样例](rtl_reuse_probe.py#L27-L56) 中，4 位无符号输入的全部 16 种二态值上，4 位输出 `x * 4` 与 `x << 2` 一致。但输入 `000x` 时分别为 `xxxx` 和 `0x00`，输入 `000z` 时为 `xxxx` 和 `0z00`。这验证了规则的四态反例，没有执行上游模板。
- **时序风险。** [CriticalPathTemplate](https://github.com/NellyW8/SymRTLO/blob/fa9e27580a637e73c863e45a8e87dd6e894a30c1/templates_optimize/sample_templates/criticalPath.py#L23-L132) 收集非阻塞加法，按三项分组。四项和会引入无显式位宽的中间 reg，非阻塞读到前一拍部分和，再加本拍剩余项。修改时选首个 always 块并只保留其末语句与新赋值。此路径不满足逐拍等价。
- **FSM 与检索。** [workflow.py](https://github.com/NellyW8/SymRTLO/blob/fa9e27580a637e73c863e45a8e87dd6e894a30c1/workflow.py#L572-L587) 将模型生成的 Python 写入固定文件后[启动子进程](https://github.com/NellyW8/SymRTLO/blob/fa9e27580a637e73c863e45a8e87dd6e894a30c1/workflow.py#L63-L70)，不应接进本地优化进程。[检索](https://github.com/NellyW8/SymRTLO/blob/fa9e27580a637e73c863e45a8e87dd6e894a30c1/RAG_cleaned.py#L26-L49) 依赖外部 embedding、OpenAI、pandas、NumPy 等，[动态阈值](https://github.com/NellyW8/SymRTLO/blob/fa9e27580a637e73c863e45a8e87dd6e894a30c1/RAG_cleaned.py#L135-L201) 结合相似度拐点与 0.55 下限。[mock 测试](https://github.com/NellyW8/SymRTLO/blob/fa9e27580a637e73c863e45a8e87dd6e894a30c1/test_rag_mock.py#L41-L97) 不能证明重写等价。小规则集优先沿用本地 playbook。

## 6. ORConf · 适合研究接口，缺少可用的优化提取器

[核查提交 028667c，2025-09-12](https://github.com/gussmith23/2025-orconf-demo/commit/028667cc40fa35d81f12b64492466baf6729ab9e) · 演示原型。[根目录](https://github.com/gussmith23/2025-orconf-demo/tree/028667cc40fa35d81f12b64492466baf6729ab9e)未见明确许可，Churchroad 是[独立子模块](https://github.com/gussmith23/2025-orconf-demo/blob/028667cc40fa35d81f12b64492466baf6729ab9e/.gitmodules#L1-L3)，需单独核实许可和版本。

- [simple/run.sh](https://github.com/gussmith23/2025-orconf-demo/blob/028667cc40fa35d81f12b64492466baf6729ab9e/examples/simple/run.sh#L1-L17) 加载两个 Yosys 插件，读入 SV、执行 proc 和 eqsat。示例的[设计](https://github.com/gussmith23/2025-orconf-demo/blob/028667cc40fa35d81f12b64492466baf6729ab9e/examples/simple/simple.sv#L3-L14)仅有一个与门。[规则](https://github.com/gussmith23/2025-orconf-demo/blob/028667cc40fa35d81f12b64492466baf6729ab9e/examples/simple/rewrites.egglog#L1-L12) 交换两个输入，执行一轮并用 subsume 移除原式以显示变化。它没有展示面积、延迟优化或跨拍正确性。
- [EqsatPass::execute](https://github.com/gussmith23/2025-orconf-demo/blob/028667cc40fa35d81f12b64492466baf6729ab9e/yosys-plugin/eqsat.cc#L11-L80) 接收 RTLIL Design，经 Churchroad backend 导出 tmp.egglog，读取 CHURCHROAD_DIR，拼接 cargo 命令。支持多个 `--egglog-script`、一个 `--extract-script` 及 `--output-egraph`。[回写](https://github.com/gussmith23/2025-orconf-demo/blob/028667cc40fa35d81f12b64492466baf6729ab9e/yosys-plugin/eqsat.cc#L83-L106) 读取 tmp_output.sv，移除原顶层，再把 orconf_demo_top 改回原名并做 proc/opt/clean。需要 Rust、匹配本机 Yosys ABI 的[插件编译环境](https://github.com/gussmith23/2025-orconf-demo/blob/028667cc40fa35d81f12b64492466baf6729ab9e/yosys-plugin/Makefile#L1-L4)和 Churchroad。固定文件名要求独立工作目录。顶层改名不能证明参数头或源级结构仍在。
- [retime 入口](https://github.com/gussmith23/2025-orconf-demo/blob/028667cc40fa35d81f12b64492466baf6729ab9e/examples/retime/run.sh#L1-L11) 指向 [extract.py](https://github.com/gussmith23/2025-orconf-demo/blob/028667cc40fa35d81f12b64492466baf6729ab9e/examples/retime/extract.py#L9-L107)。其契约是 JSON 节点 `{op, children, eclass}` 到 `{class_id: node_id}`，依赖 [Pydantic 2.11.7](https://github.com/gussmith23/2025-orconf-demo/blob/028667cc40fa35d81f12b64492466baf6729ab9e/requirements.txt#L1-L5)。该快照第 107 行字符串未闭合，另有未定义的 `Id` 类型和字符串子节点 ID 被当对象使用的问题。即使修好，`extract` 仍取每类首节点，[主入口](https://github.com/gussmith23/2025-orconf-demo/blob/028667cc40fa35d81f12b64492466baf6729ab9e/examples/retime/extract.py#L127-L138) 也未调用 legal。此问题针对自定义提取示例，不能推断 simple 必然失败。

**若后续研究**，将单个无状态、固定宽度的组合 RHS 转入等价类，限制规则数和节点数，拒绝循环依赖，提取少量候选并回填原范围。先验证交换律、宽度不一致、共享子图与不可达环，再做四态检查和同口径综合。不得把 e-class 成员关系直接视为四态证明。

## 7. 最小验证与复现

1. **先做离线诊断。** 扩展[不完整分块回归](../tests/test_v23_plus_improvements.py#L117-L133)，加入零值、缺 Cout、重复端点、多个报告块。28 份日志上的旧端点、门序列及评分必须保持一致。先只写诊断，若无法改变策略选择则停止扩展。
2. **再验证编辑边界。** 增加带标量进位的无符号加法正例，配套进位丢失、修改左值、切换阻塞类型、跨父本哈希、非默认参数和 X/Z 反例。只对新接口支持的类型开放写入。其余继续只读。
3. **单独评估父本策略。** 以现有流程为对照，固定任务、轮数、预算、模型、种子与综合配置。每轮仅使用当时可见的候选，记录父本、策略、最终合法 J、Token、耗时、回滚和四态失败。按题配对，公开集与自建集分报。出现新增错误交付即停用。现有记录不能用于声称反事实的 PPA 收益。

本地复现依赖保留的 M1 结果、冻结源快照、V23P 日志和候选池，部分产物受 Git 忽略规则影响。脚本读取 trace 中的 WSL 绝对路径，仅允许项目 output 与 tests/fixtures。Icarus 在临时目录运行。执行环境为 Ubuntu-24.04、Python 3.12.3，本地 Yosys 0.72+34。此次未重新综合。

```bash
cd /mnt/c/workspace/EDA
source ~/eda-venv/bin/activate
PYTHONPATH=. python -B docs/rtl_reuse_probe.py
```

应核对 `patch controls True False`、`regions=6, accepted=0`、`full_abc=28`、`first_repeat_full_abc=16`、`five types=37`。若没有原始数据，不能将缺失样本当成零命中。
