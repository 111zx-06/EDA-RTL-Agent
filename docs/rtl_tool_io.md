# RTL 优化工具的输入、处理逻辑与输出

以公开题 [case2 的 fp_rounding](../benchmarks/public/case2/rtl.v#L39) 为例。定位时先用 ABC 找到慢路径的两端，再用 Yosys 的 RTLIL 结构解释这两端为什么有关联。候选改写要分别过功能验证和同条件综合。

## 1. 一份源码，两种视角

Yosys 是综合工具。RTLIL 是 Yosys 在内存中表示电路的中间语言，贯穿多个综合阶段。ABC 是独立的逻辑综合与映射工具，Yosys 通过 `abc` 命令调用它。[Yosys 的 RTLIL 说明](https://yosyshq.readthedocs.io/projects/yosys/en/latest/yosys_internals/formats/rtlil_rep.html) · [Yosys 的 ABC 接口](https://yosyshq.readthedocs.io/projects/yosys/en/latest/cmd/index_passes_techmap.html)

下面对应 [case2 实际综合脚本](../output/v23_live_paired/public/1/V23/case2/baseline_synth/gold.ys) 和 [项目的脚本生成逻辑](../src/synthesis/evaluator.py#L73)。开启诊断导出时，Yosys 保存设计，导出结构快照，再恢复设计做完整综合。

```text
rtl.v + 顶层名 + 参数
  └─ Yosys 读入并展开设计，保存初始 RTLIL
      ├─ 诊断分支   proc → flatten → opt_expr -keepdc → opt_clean
      │             └─ write_json → gold_pre_techmap.json   算子、位宽、连线、源码位置
      └─ 综合分支   恢复初始设计 → synth -noabc → check → dfflibmap
                    └─ Yosys 提取组合网络 → 临时 input.blif
                        └─ ABC + 标准单元库 + 驱动和负载条件
                            ├─ stime -p → gold.log         延迟、门序列、端点
                            └─ output.blif → 回到 Yosys
                                ├─ write_json → gold_mapped.json   映射后连接
                                ├─ stat → gold_stat.json、gold.log  数量和面积
                                └─ 去除时序单元后 ltp → gold.log    组合深度
```

图中最后三项按用途并列。实际先统计面积、保存映射网表，最后才为测深度删除指定时序单元。ABC 读取临时 BLIF 组合网络，诊断用的 JSON 由项目的 Python 代码读取。

## 2. 每个工具在算什么

| 环节 | 输入 | 处理逻辑 | 输出和用途 |
|---|---|---|---|
| Yosys 前端和 `proc` | Verilog、顶层、参数 | 将表达式表示为运算单元，将过程中的条件和更新规则转换成选择器、触发器等电路结构 | RTLIL 中的单元与连接，可导出 JSON 追溯源码 |
| Yosys `synth -noabc`、`dfflibmap` | 原始设计、Liberty 库 | 优化并分解宽运算，得到简单逻辑，单独映射触发器。本例纯组合，无触发器 | 供 ABC 处理的组合网络及其边界 |
| ABC 逻辑优化与映射 | 简单逻辑网络、标准单元库 | 用与非图 AIG 表示布尔逻辑，复用相同结构，尝试等价改写，再用库里的门实现逻辑，调整缓冲和驱动强度 | 映射后的门级网络，含 `NOR4_X4`、`XOR2_X2` 等具体单元 |
| ABC `stime -p` | 映射网络、库延迟模型、输入驱动、输出负载 | 根据输入转换时间、负载和各输入引脚到输出的延迟估算到达时间，回溯最晚到达的路径 | 估计延迟、起止点、逐级门和转换时间 |
| Yosys `stat -liberty` | 映射网表、库面积 | 按单元类型统计实例数，并按库面积累加 | 总单元面积和各类单元数量，未计入布线和布局空白 |
| Yosys `ltp -noff` | 本项目处理后的组合网表 | 逐级统计经过的单元数，寻找层数最多的路径 | 无时间单位的逻辑深度和路径 |
| 项目 Python 诊断 | 映射前后 JSON、ABC 日志、端口信息 | 分析端点、扇出、运算类型、位宽及连接关系，筛选可疑结构 | 瓶颈标签、候选策略。进一步追踪驱动关系可限定修改范围 |

本例 ABC 日志里可看到 `strash`、`dc2`、`&nf`、`buffer`、`upsize`、`dnsize`、`stime -p` 等步骤。AIG 用两输入与节点和可取反的边表达逻辑，结构相同的节点可以共享。最终映射可以用一个复杂标准单元实现多个简单节点的功能。[ABC 的 AIG 实现](https://github.com/berkeley-abc/abc/blob/master/src/base/abc/abcAig.c) · [Yosys 调用 ABC 的脚本](https://github.com/YosysHQ/yosys/blob/main/passes/techmap/abc.cc)

## 3. 怎样从 781.59 ps 找到第 39 行

### 第一步，读测量结果

使用 Nangate typical 库，[abc.constr](../output/v23_live_paired/public/1/V23/case2/baseline_synth/abc.constr) 指定输入驱动 `BUF_X1` 和输出负载 10 fF。基线日志报告 `WireLoad = "none"`。

| 同一份设计 | 起点 | 终点 | 报告值 |
|---|---|---|---|
| [ABC 最慢路径](../output/v23_live_paired/public/1/V23/case2/baseline_synth/gold.log#L704) | `rnd_mode_i[0]` | `abs_rounded_o[23]` | 11 个门，781.59 ps |
| [Yosys 最深路径](../output/v23_live_paired/public/1/V23/case2/baseline_synth/gold.log#L845) | `rnd_mode_i[2]` | `abs_rounded_o[23]` | 12 级 |
| [Yosys 面积统计](../output/v23_live_paired/public/1/V23/case2/baseline_synth/gold_stat.json) | 全模块 | 全模块 | 80 个单元，115.178 µm² |

直观地看，`ltp` 每过一个单元加 1。ABC 则对每个输入方向估算“上游到达时间 + 本级延迟”，并取最晚到达者。门类型、引脚、驱动能力和负载都会改变本级延迟，所以 11 个门的路径可能比 12 级的路径更慢。

本项目从日志中提取 `Delay` 的最大值、顶层 `Chip area` 和 `length`，见 [指标解析](../src/synthesis/evaluator.py#L142)。`stat` 做统计。本流程未调用 Yosys `sta` 或 OpenSTA。这里的延迟适合同条件比较候选，不能直接换算成签核频率或建立、保持裕量。

### 第二步，用映射前的结构还原依赖

打开 [gold_pre_techmap.json](../output/v23_live_paired/public/1/V23/case2/baseline_synth/gold_pre_techmap.json)。在 `modules.fp_rounding` 下，`ports` 和 `netnames` 给出名称与连线编号的对应关系，`cells` 给出单元和端口，`attributes.src` 记录可用的源码位置。按连接关系可读出下面一条依赖链。

```text
rnd_mode_i[0]  编号 29
    ↓ 参与模式比较，例如 $eq 的输入 [29,30,31]，输出 77
$pmux  选择端含 77，输出 64，对应 round_up          rtl.v 第 23–36 行
    ↓
$add   A = [2 … 25]    abs_value_i，24 位
       B = [64]        round_up，1 位
       Y = [33 … 56]   abs_rounded_o，24 位         rtl.v 第 39 行
    ↓
abs_rounded_o[23]  编号 56
```

`[64]` 表示一根编号为 64 的线，宽度是 1 位。编号只在这份快照的模块内解释。跨到 [映射后网表](../output/v23_live_paired/public/1/V23/case2/baseline_synth/gold_mapped.json) 时，要重新解析连接，通过端口或寄存器边界关联。优化会合并、拆分和删除逻辑，不能按编号硬配，也不能把 781.59 ps 全算在第 39 行上。

### 第三步，提出可检验的改写

原式为 `assign abs_rounded_o = abs_value_i + round_up;`。当低 23 位全为 1 时，是否加 1 可以影响最高位。因此值得测试让数据先计算两个候选值，等舍入决定到达后再选择，缩短控制信号到结果的依赖链。

项目的[现有规则](../src/synthesis/bottleneck.py#L466)用起点端口宽度 ≤ 4、终点宽度 ≥ 8、路径中匹配指定门型的数量 ≥ 4 筛选这种结构。[离线演示的定位器](../output/case2_offline_demo/demo.py#L64)进一步检查输出驱动、加数宽度和控制输入依赖，再把修改范围限定到该赋值。这个演示按本题的最高输出位和赋值形式做了检查，推广时应按实际端点位和驱动关系定位。

## 4. 谁来判断改写是否正确

本例功能验证比较原始 RTL 与候选 RTL。验证脚本里的 `gate.v` 指候选 RTL。ABC 输出的标准单元网表用于综合评估。

| 工具 | 输入 | 逻辑与输出 |
|---|---|---|
| Verilator / Icarus、Yosys 接口检查 | 候选 RTL、原始接口 | 语法、顶层、端口方向、位宽和参数检查，输出错误或通过 |
| [SBY + Bitwuzla](../benchmarks/unified/formal/case2/check.sby) | 两份 RTL、[miter 断言与假设](../benchmarks/unified/formal/case2/miter.sv) | 两个设计共享输入，证明各个输出相等。本例假设舍入模式为 0–4 |
| [Yosys SAT](../benchmarks/unified/formal/case2/check_4state.ys) | 两份 RTL、`miter -equiv` | 寻找使差异信号 `trigger` 非零的输入。本例覆盖 0–7 模式，检查非法模式引发的输出 X 差异。`-set-def-inputs` 限定外部输入为确定的 0/1 |
| [EQY](../benchmarks/unified/formal/case2/check.eqy) | 原始设计、候选设计、等价策略 | 匹配两侧逻辑并用 SAT 检查等价，输出证明结果或失败信息 |
| Icarus `iverilog` + `vvp` | 两份 RTL、测试平台 | 分别编译运行，由脚本比较输出波形，能观察具体 0/1/X/Z 激励下的差异，覆盖范围限于测试向量 |

离线演示里，A 在非法模式下被 SAT 找到反例。B 通过项目检查，但额外的 7,936 组单比特 X/Z 注入中有 2,608 组不一致。C 保留两条加法表达式并显式处理未知控制值，通过项目终验，额外注入中有 0 组不一致。有限测试仍不能证明所有 X/Z 组合等价。

| 指标 | 原始 RTL | [离线候选 C](../output/case2_offline_demo/change.diff) |
|---|---:|---:|
| ABC 估计延迟 | 781.59 ps | 381.87 ps |
| ABC 最慢路径门数 | 11 | 7 |
| Yosys 最长拓扑路径 | 12 | 8 |
| Yosys 单元面积 | 115.178 µm² | 126.084 µm² |

[离线演示结果](../output/case2_offline_demo/results.json)中，C 的估计延迟下降 51.1%，面积增加 9.5%。原版和 C 仍命中同一个窄控制信号标签。因此，标签适合筛选位置，最终取舍要看验证结果与重新综合的实测指标。
