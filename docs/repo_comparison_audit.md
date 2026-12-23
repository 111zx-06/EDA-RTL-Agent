# `opti_demo` 以外两仓库对比与工程越界审计报告

> 审计对象：
> 1. **`EDA-RTL-Optimization-Agent`**：<https://github.com/chippareyner-glitch/EDA-RTL-Optimization-Agent>
> 2. **`AI4Verilog`**：本地只读副本 [references/AI4Verilog](file:///c:/workspace/EDA/references/AI4Verilog)
>
> 基准对照：官方课程基线 [benchmarks/public/case1..8/rtl.v](file:///c:/workspace/EDA/benchmarks/public)（与 [references/opti_demo](file:///c:/workspace/EDA/references/opti_demo) 字节一致）。
> 本报告中所有来自外部仓库的数值均显式标注来源；未在本机 WSL2 实跑复验的数据不作为统一结论，待按第二节命令复跑确认。

---

## 核心结论速览

| 维度 | `EDA-RTL-Optimization-Agent` | `AI4Verilog` |
| :--- | :--- | :--- |
| **Gold RTL 一致性** | **8/8 与官方完全一致** | **0/8 字节一致**（4 题实质篡改逻辑，1 题替换 `div16→div8`，3 题重命名顶层） |
| **Testbench / 验证形态** | 8/8 复用官方 `opti_demo` 原版 TB + Yosys SAT/BMC/`&fraig` | **无 Verilog TB**，依赖逐题手写 `miter.sv` + `.sby` / `.eqy` |
| **仓库内可复验结果产物** | **无 `optimized.v`**（`output/` 仅 `.gitkeep`），仅文档自报数据 | **无 `runs/` 目录**与历史结果文件 |
| **横向直接可比性** | 与官方同题同库，但**仅报 `Levels`、缺 `Delay (ps)`** | **不可直接比较**（换题/改 Gold/验证脚本有假 PASS） |
| **工程越界总判** | **存在红线越界**（门级/AIG 网表回写充当 RTL；规则高度特化公开 8 题；主打成绩实为 0-Token 规则+后端网表） | **存在红线越界**（篡改 Gold RTL 与降维换题；`check.sby` 假 PASS 与 `miter.sv` 断言漏检） |
| **最值得借鉴的亮点** | 四态污点隔离、`dead-X` 可达性证明、`&fraig -y` 提速、精简 witness 反馈 | 坚持纯 RTL 可读改写、`landlock.cpp` 内核沙箱防改 Gold、`abc -constr` 测真实 `Delay (ps)` |

---

## 一、两仓现有结果与可比性核查

### 1.1 `EDA-RTL-Optimization-Agent`（自报数据，无提交的 `optimized.v`）

该仓库的 `output/` 目录仅保留 `.gitkeep`，未提交逐例优化后的 Verilog 产物，以下数值均摘自其 `docs/大作业设计报告.md`（及 `README.md`）的自报记录：

#### 公开测试集 `case1`–`case8`（`local` 模式，Nangate45，**无 `-constr`、仅报 `Levels`**）

| Case | 顶层模块 | 类型 | 基准面积 (µm²) | 优化后面积 (µm²) | ΔArea | 基准深度 (Levels) | 优化后深度 | ΔDepth | 耗时 (s) | 命中优化链 |
| :--- | :--- | :---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | :--- |
| `case1` | `barrel_shifter` | 组合 | 39.368 | 36.708 | -6.76% | 4 | 4 | 0.00% | 16.21 | `shift-stage-order` → `xsafe-deepsyn` → `xsafe-level-aig` |
| `case2` | `fp_rounding` | 组合 | 89.110 | 88.046 | -1.19% | 12 | 11 | -8.33% | 23.50 | `sklansky-arith` → `sklansky-level-opt` |
| `case3` | `fixed_point_subtractor` | 组合 | 431.452 | 378.518 | -12.27% | 32 | 27 | -15.62% | 27.61 | `addsub-mux-share` |
| `case4` | `div_16bit` | 组合 | 749.854 | 709.156 | -5.43% | 62 | 59 | -4.84% | 58.02 | `hybrid-cmp-sub` → `xsafe-share` |
| `case5` | `verified_accu` | 时序 | 158.004 | 156.142 | -1.18% | 10 | 9 | -10.00% | 23.27 | `natural-counter-wrap` → `sklansky-arith` → `sklansky-level-opt` |
| `case6` | `LIFObuffer` | 时序 | 231.952 | 230.090 | -0.80% | 5 | 4 | -20.00% | 17.86 | `compact-msb-pointer` |
| `case7` | `verified_adder_64bit` | 时序 | 2409.428 | 2052.456 | -14.82% | 18 | 17 | -5.56% | 29.21 | `pipeline-partial-sums` |
| `case8` | `verified_radix2_div` | 时序 | 422.142 | 392.882 | -6.93% | 11 | 11 | 0.00% | 43.83 | `conditional-negate` |
| **总计/均值** | **8/8 正收益** | — | **4531.310** | **4043.998** | **-10.75%**（均值 -6.17%） | **154** | **142** | **-7.79%**（均值 -8.04%） | **239.52**\* | 0 Token |

> \*注：原仓 `README.md` 摘要写全量总耗时 `202.96s`，`docs/大作业设计报告.md` 表 1/表 2 写 `239.52s`（两次不同跑批）。

#### 其他模式与实验（自报）

- **纯 LLM 多轮基线（`gemini35_flash_lite_all`）**：仅 **1/8 (12.5%)** 正收益，总面积 `4529.448 µm²`（**-0.04%**），总深度 `154`（**0.00%**），`50,881` Token，`188.24s`。
- **初始单层规则基线（`public_final`）**：2/8 (25.0%) 正收益，总面积 `4519.872 µm²`（-0.25%），总深度 `154`，`609.23s`。
- **混合模式（`deepseek_v41_1214_run`，`hybrid` + `--model-rounds 1` + `--experience`）**：8/8 生成无截断，消耗 `20,321` Token（9 次调用，`187.56s`），最终总面积/深度与纯 `local` 完全相同（`4043.998 µm²` / `142`）——即 **DeepSeek 相对 `local` 增量收益为 0.00%**。
- **纯 DeepSeek 4 轮 + 模型后 Phase 4 `xsafe-*` 精炼**：
  - `case5`：模型删冗余寄存器至 `148.694 µm²`，叠加 `post-polish:xsafe-simple-gates` 至 `147.896 µm²`（`d=10`，较基线 -6.40%，较 `local` -5.28%）。
  - `case6`：模型共享 3 位加减器并精简空满标志至 `222.642 µm²`（`d=5`，较基线 -4.01%，较 `local` -3.24%）。
- **OOD 4 族泛化**：`addsubz_dual` `-15.27%/-10.00%`；`gcd_seq` `-16.15%/-5.04%`；`mult8_halfword` 与 `mac8_seq_shared` 均为 `0.00%/0.00%`。
- **OOD 6 族经验库 A/B/C 消融**（65 次调用，`93,943` Token）：胜出用例三组均为 `2/6`；等价验证通过率 A 组 `8/18 (44.4%)` → B 组 `10/18 (55.6%)` → C 组 `12/18 (66.7%)`。

### 1.2 `AI4Verilog`（无结果产物，且不可直接横比）

- 本地 [references/AI4Verilog](file:///c:/workspace/EDA/references/AI4Verilog) 中**不存在 `runs/` 目录或任何评估报告**（[eval.py](file:///c:/workspace/EDA/references/AI4Verilog/eval.py) 默认输出路径为 `runs/test`）。
- 其 [bench.json](file:///c:/workspace/EDA/references/AI4Verilog/bench.json) 与官方 8 题存在**换题（`div16 → div8`）、改逻辑（`case3/4/5/6`）、改顶层名（`case5/7/8`）**三重差异，且 [scripts/syn.ys](file:///c:/workspace/EDA/references/AI4Verilog/scripts/syn.ys) 与 `EDA-RTL-Optimization-Agent` 的 `yosys/synth.ys` 在综合流程、是否加 `-constr` 及输出指标（`Delay ps` vs `Levels`）上完全不同。

**结论**：在没有统一 Gold RTL、统一 Testbench 和统一 Yosys/ABC 指标前，两仓结果**不具备横向可比性**。

---

## 二、Testbench 与评测口径统一方案

### 2.1 逐题差异对照（官方 `opti_demo` vs 两仓）

| Case | 官方 `top` | `EDA-RTL-Optimization-Agent` | `AI4Verilog` 差异 |
| :--- | :--- | :--- | :--- |
| `case1` | `barrel_shifter` | RTL/TB 与官方一致 | 仅排版差异；无 TB，仅 `check.sby`/`prov.eqy`（硬编码 `/workspace/bench/...`） |
| `case2` | `fp_rounding` | RTL/TB 与官方一致 | 仅排版差异；无 TB、无 `check.sby`，仅 `check.eqy`（硬编码 `DAT_WIDTH=24`） |
| `case3` | `fixed_point_subtractor` | RTL/TB 与官方一致 | **篡改 Gold 逻辑**（同号/异号分支与符号判定重写）；**`check.sby` 读两份 `gold.v` 假 PASS**；`check.eqy` 硬编码路径且仅 `gold-match a` |
| `case4` | `div_16bit` | RTL/TB 与官方一致 | **`bench.json` 替换为 `div8`**；`bench/div16/div16.sv` **篡改 Gold** 为 16 级 `>=` 恢复余数除法；`prov.sby` 改为断言 `A/B` 且 `assume(B!=0)` |
| `case5` | `verified_accu` | RTL/TB 与官方一致 | **重命名为 `accu`**；**篡改 Gold**（`ready_add = valid_in`，`end_cnt = (count=='d3)`）；`miter.sv` 漏检虚假 `valid_out=1` 脉冲 |
| `case6` | `LIFObuffer` | RTL/TB 与官方一致 | **篡改 Gold**（复位分支补写 `FULL = 0;`）；`miter.sv` 加 `initial assume(EN==1); assume(Rst==1);` 且仅在读/复位后比对 `dataOut` |
| `case7` | `verified_adder_64bit` | RTL/TB 与官方一致 | **重命名为 `adder_64bit`**；`miter.sv` 将 `gold_o_en == gate_o_en` 嵌套在 `if (gold_o_en)` 内漏检虚假脉冲 |
| `case8` | `verified_radix2_div` | RTL/TB 与官方一致 | **重命名为 `radix2_div`**；`miter.sv` 擅自加 `assume(divisor != 0)` 与 `assume($stable(sign))`，仅 `gold_res_valid` 时查 `result` |

### 2.2 已落地的统一基准与评测脚本

已在当前仓库建立以下统一资产（均未改动 `references/` 或 `10_Projects/opti_demo/`）：

1. **统一增强 Testbench（8 份，LF 换行）**：[benchmarks/unified/tb/](file:///c:/workspace/EDA/benchmarks/unified/tb)
   - `case1_tb.v`–`case8_tb.v`，原样迁自 `10_Projects/opti_demo/benchmarks/enhanced/stim_*.v`，统一命名并与官方 `top` 一一对齐（保留 `"__VCD__"` 与 `"__SEED__"` 占位符；修正原版 `opti_demo` TB 在零值分支、`EN` 禁用、偶/奇数除数、满/空边界、复位脉冲上的覆盖缺口）。
2. **统一清单与差异索引**：[benchmarks/unified/manifest.json](file:///c:/workspace/EDA/benchmarks/unified/manifest.json)
3. **`AI4Verilog` 对齐模板**：[benchmarks/unified/ai4v_aligned_bench.json](file:///c:/workspace/EDA/benchmarks/unified/ai4v_aligned_bench.json)（指向官方无篡改 Gold 与顶层名；显式禁用原仓有缺陷的 `.sby`/`miter.sv`）。
4. **统一评测与静态越界审计脚本**：[scripts/unified_eval.py](file:///c:/workspace/EDA/scripts/unified_eval.py)
   - **静态边界检查**：顶层名/端口顺序/位宽/参数头一致性、Yosys 内部单元/映射包装器/bit-blasted 网表回写检测、参数化模块定宽硬化风险告警。
   - **统一四态仿真**：支持 `--tb-mode unified`（默认）和 `--tb-mode official`，固定种子 `0xDEADBEEF`，在 `dut` 作用域做时间戳对齐的 `0/1/x/z` 四态比对并强制校验存在已知 `0/1` 输出。
   - **统一综合与时序指标**：固定 `NangateOpenCellLibrary_typical.lib` 与 `abc.constr`（`set_driving_cell BUF_X1`、`set_load 10`），执行：
     ```text
     synth -flatten -top <top> -noabc; check -assert; dfflibmap; abc -constr; opt_clean; stat; ltp -noff
     ```
     同步输出 **Area (µm²)**、**LTP Depth** 与 **ABC Delay (ps)**。

### 2.3 WSL2 复跑命令

> 本次执行所在 Windows 沙箱调用 `wsl` 返回 `Wsl/E_ACCESSDENIED` 且无原生 Windows EDA 二进制，请在本地 WSL2 `Ubuntu-24.04` 终端执行以下命令获取统一实测表：

```bash
source ~/eda-venv/bin/activate
cd /mnt/c/workspace/EDA

# 1. 跑通官方 8 题统一基线（含自检四态仿真 + Area/LTP/Delay）
python3 scripts/unified_eval.py --baseline-only --tb-mode unified --out output/unified_baseline

# 2. 评测 EDA-RTL-Optimization-Agent 导出的候选目录（含 case1.v..case8.v 或 caseN/optimized.v）
python3 scripts/unified_eval.py --candidates-dir /path/to/eda_agent_outputs \
    --label eda_agent --tb-mode unified --out output/eval_eda_agent

# 3. 评测 AI4Verilog 导出的候选目录（支持 <ai4v_name>/run/gate/*.v|.sv 或 caseN.v）
python3 scripts/unified_eval.py --candidates-dir /path/to/ai4v_runs \
    --label ai4verilog --tb-mode unified --out output/eval_ai4verilog
```

---

## 三、工程视角“是否越界”逐项深度审计

### 3.1 `EDA-RTL-Optimization-Agent` 审计

#### 1. 【红线越界】门级 / AIG 网表回写充当 RTL 源码
- **证据位置**：`src/optimizer/rtlil_arith.py`（`generate_rtlil_candidate`）、`src/config.py`（`wrap_param_specialization`）、`yosys/synth.ys`。
- **问题分析**：
  - `xsafe-share`、`xsafe-simple-gates`、`xsafe-deepsyn`、`xsafe-level-aig`、`sklansky-arith`、`sklansky-level-opt`、`hybrid-cmp-sub` 等策略在 Yosys/ABC 内执行 `techmap` + `abc -g simple/aig`（含 `&deepsyn -I 4 -J 30 -T 2`）后，直接通过 `write_verilog -noattr mapped.v` 把**扁平门级/AIG 网表**回写为所谓的“优化后 RTL”。
  - 其公开 8 题主打成绩中有 **5/8 题依赖 RTLIL/ABC 网表输出**（`case1`、`case2`、`case3`、`case4`、`case5`），实质是将后端强综合（`&deepsyn`/`dch`）偷渡到“RTL 源码”里，再交由课程默认浅综合（`abc -liberty`）打分以获取不公平优势，且完全丧失 RTL 可读性与可维护性。
  - 更严重的是，`src/config.py` 默认将 `WRAP_PARAM_SPECIALIZATION=0`（`wrap_param_specialization=False`），此时 `_emit_single_module_with_header` 直接把原 `parameter` 头硬拼到定宽扁平网表上——对 `case2`（`DAT_WIDTH`）、`case3`（`Q/N`）等参数化模块，一旦评分器使用非默认参数实例化，电路功能直接失效（虽可在环境变量开启 wrapper，但默认产物存在参数化隐患）。

#### 2. 【重度越界】Phase 1 规则库高度特化于公开 8 题，主打成绩实为 0-Token 规则+网表而非 LLM
- **证据位置**：`src/optimizer/local_rules.py`、`src/tools/formal_checker.py`（`add_pipeline_observers`）。
- **问题分析**：虽然没有直接硬编码模块名，但多条规则在结构上与公开 8 题严丝合缝：
  - `compact_msb_pointer_array`：用长达 23 行的正则精确匹配 `case6`（`LIFObuffer`）的代码结构，且硬编码 `if k == 2:` 的 3 位指针加减逻辑；
  - `shift_stage_order`：凡是 3 端口且含 `mux` 模式的模块直接重写为右移器，定向命中 `case1`（`barrel_shifter`）；
  - `pipeline_partial_sums`：与 `formal_checker.py` 中 `add_pipeline_observers` 配套服务 `case7`（`verified_adder_64bit`）；
  - `negate_muxes`、`natural_counter_wrap`、`gate_accumulation_input`：分别精准对应 `case8` 与 `case5`。
  - 其自报数据也印证了核心增益来自确定性规则与网表而非 LLM：纯 LLM 仅 **1/8 (-0.04%)**，`hybrid` 模式下 DeepSeek 相对 `local` 增量收益为 **0.00%**。

#### 3. 【中度越界】以无权重逻辑深度 `Levels` 替代时序延迟 `Delay (ps/ns)`
- **证据位置**：`yosys/synth.ys`、`src/tools/synth_evaluator.py`。
- **问题分析**：`synth.ys` 调用 `abc -liberty @LIB@` 时**未传入 `-constr` 负载/驱动约束**，且评测主判据只取拓扑逻辑级数 `Levels`（`mapped_depth`），未提取 ABC 估算 `Delay (ps)` 或 OpenSTA 延时，忽略了扇出、门型驱动能力与长线负载差异，与课程评分公式中的 `S_delay` 口径存在偏差。

#### 4. 【工程亮点（值得吸收）】
- 严格忠于官方 8 题 Gold RTL 与原版 TB，无篡改行为参照；
- **四态污点隔离（`partition_2state_subcircuit`）+ `dead-X` 可达性证明**：在含 `'x'/'z'` 设计中显式守护四态语义；
- **三路自适应形式化加速**：纯二值组合 `&fraig -y` 约简、时序 `clk2fflogic` BMC + `async2sync` 归纳；
- **精简 SAT/VCD Witness 反馈**：输出截断到高信噪比反例片段，有效控制 Token。

---

### 3.2 `AI4Verilog` 审计

#### 1. 【红线越界】篡改 4 题官方 Gold RTL + 替换 `div16→div8` + 重命名 3 题顶层
- **证据位置**：[bench.json](file:///c:/workspace/EDA/references/AI4Verilog/bench.json)、[fixed_sub.v](file:///c:/workspace/EDA/references/AI4Verilog/bench/fixed_sub/fixed_sub.v)、[div16.sv](file:///c:/workspace/EDA/references/AI4Verilog/bench/div16/div16.sv)、[accu.v](file:///c:/workspace/EDA/references/AI4Verilog/bench/accu/accu.v)、[lifo.v](file:///c:/workspace/EDA/references/AI4Verilog/bench/lifo/lifo.v)。
- **问题分析**：
  - `case3` (`fixed_sub.v`)：直接改写了原版 `a==b` 相减、`a!=b` 相加及符号位清零逻辑，与官方 Gold 语义相反；
  - `case4` (`div16.sv` / `bench.json`)：不仅在 `bench.json` 中用降维的 `div_8bit` 替换了 `div_16bit`，还把 `bench/div16/div16.sv` 重写成 16 级 `>=` 恢复余数除法器，删改了原版 9 级 `<` 比较行为；
  - `case5` (`accu.v`)：顶层改名 `accu` 且修改了 `ready_add` 与 `end_cnt` 逻辑；
  - `case6` (`lifo.v`)：擅自在复位分支补写 `FULL = 0;`，掩盖了官方 Gold 复位不写 `FULL` 的原始行为；
  - `case7` / `case8`：分别重命名为 `adder_64bit` 和 `radix2_div`。
  这直接违反“以传入 Gold 为唯一行为真相”的工程铁律。

#### 2. 【红线越界】形式化验证脚本存在假 PASS 与严重漏检
- **证据位置**：[bench/fixed_sub/check.sby](file:///c:/workspace/EDA/references/AI4Verilog/bench/fixed_sub/check.sby)、[bench/accu/miter.sv](file:///c:/workspace/EDA/references/AI4Verilog/bench/accu/miter.sv)、[bench/adder64/miter.sv](file:///c:/workspace/EDA/references/AI4Verilog/bench/adder64/miter.sv)、[bench/lifo/miter.sv](file:///c:/workspace/EDA/references/AI4Verilog/bench/lifo/miter.sv)、[bench/radix2_div/miter.sv](file:///c:/workspace/EDA/references/AI4Verilog/bench/radix2_div/miter.sv)、[bench/div16/prov.sby](file:///c:/workspace/EDA/references/AI4Verilog/bench/div16/prov.sby)。
- **问题分析**：
  - `fixed_sub/check.sby` 连续两次 `read_verilog -sv gold.v` 且把 `#gate.v ${gate}` 注释掉——**无论候选多错都永远假 PASS**；
  - `accu/miter.sv` 与 `adder64/miter.sv` 把控制/握手断言（`gold_valid_out == gate_valid_out`、`gold_o_en == gate_o_en`）写进 `if (gold_valid_out)` / `if (gold_o_en)` 内部——**完全漏检候选的虚假脉冲**；
  - `lifo/miter.sv` 强制 `initial assume(EN == 1); assume(Rst == 1);` 并把 `dataOut` 断言限制在 `check_dataOut` 条件下，跳过了非有效周期的 `4'hx` 四态一致性检查；
  - `radix2_div/miter.sv` 擅自添加 `assume(divisor != 0)` 与 `assume($stable(sign))`，隐藏了除零及运算中翻转 `sign` 的行为；
  - `div16/prov.sby` 改为断言 `result == A / 16'(B)` 而非 Gold-vs-Gate 等价，且硬编码 `div16-2.sv`；
  - 多份 `.eqy` 使用 `nodefault` 单信号匹配（如仅 `gold-match clk` 或 `gold-match a`）且多处脚本硬编码 `/workspace/bench/...` 绝对路径，不可移植。

#### 3. 【中度越界】逐题手写验证脚本、对隐藏未知电路泛化不足
- **证据位置**：[agents/sby_equivalence_check.md](file:///c:/workspace/EDA/references/AI4Verilog/agents/sby_equivalence_check.md)、[agents/rtl_optimize.md](file:///c:/workspace/EDA/references/AI4Verilog/agents/rtl_optimize.md)。
- **问题分析**：评测框架依赖人工提前备好的逐题 `miter.sv`；子代理限制证明深度 ≤ 20、超时（60–180s）则回退由 LLM 自由编写 `iverilog` 随机仿真，在无预置 TB 的隐藏题（`hidden1`–`hidden4`）上容易引入错误假设或遗漏边界条件。

#### 4. 【工程亮点（值得吸收）】
- **坚持纯 RTL 级可读改写**：没有把 ABC 映射网表回写充当 RTL；
- **内核级沙箱防篡改**：[landlock.cpp](file:///c:/workspace/EDA/references/AI4Verilog/landlock.cpp) 通过 Linux Landlock 严格限制 Agent 写权限，物理杜绝改写 Gold；
- **真实时序约束评测**：[scripts/syn.ys](file:///c:/workspace/EDA/references/AI4Verilog/scripts/syn.ys) 与 `extract-area-depth` 使用 `.constr`（`set_driving_cell BUF_X1; set_load 10`）输出 `Delay (ps)` 与关键路径起止点；
- **波形诊断辅助**：`skills/vcd2csv` 将 VCD 压缩成可读 CSV 表格，适合辅助反例分析。

---

### 3.3 横向越界对比总表与对我方项目的红线建议

| 审计条目 | `EDA-RTL-Optimization-Agent` | `AI4Verilog` | 我方 `c:\workspace\EDA` 约束 |
| :--- | :---: | :---: | :--- |
| 篡改 Gold RTL / 换题 | 合规 | **红线越界** | 严禁改动 `benchmarks/public/case*/rtl.v` |
| 门级/AIG 网表回写充当 RTL | **红线越界** | 合规 | 默认坚持可读 RTL 级改写，由 `unified_eval.py` 静态拦截 |
| 参数化模块定宽硬化风险 | **红线越界**（默认关 wrapper） | 合规 | 保留完整参数头与通用表达式 |
| 针对公开 8 题特化规则/脚本 | **重度越界**（Phase 1 正则） | **中度越界**（手写 miter） | 零硬编码用例名，优先面向 `hidden1`–`hidden4` 泛化 |
| 验证器假 PASS / 漏检 / 擅加假设 | 基本合规（需防过度特化观察器） | **红线越界** | 验证器上线前必须通过“同源必 PASS + 注入 Bug 必 FAIL”双向测试 |
| 时序评价指标完整性 | **中度越界**（仅 `Levels`） | 合规（有 `Delay ps`） | 同步记录 Area (µm²)、LTP Depth 与 ABC Delay (ps) |
| 优化核心是否由 LLM 驱动 | **存疑**（`hybrid` 0% 增量） | 合规（Opencode Agent） | 如实区分确定性预处理与 LLM 实际贡献 |
