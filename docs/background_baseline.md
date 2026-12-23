# 项目正式双轨背景基准文件清单

> 本文档锁定本仓库的**正式评测背景基准**：**官方原版不可变 Gold RTL + 轨道 A 修复对齐版形式化验证（SBY/EQY/四态 Yosys）+ 轨道 B 增强四态仿真 Testbench + 统一工艺库与评测脚本**。
> 原有参考目录 [references/opti_demo](file:///c:/workspace/EDA/references/opti_demo) 与 [references/AI4Verilog](file:///c:/workspace/EDA/references/AI4Verilog) 全程保持只读未改动。

---

## 一、背景文件架构总览

| 组成 | 路径 | 角色与铁律 |
| :--- | :--- | :--- |
| **唯一 Gold RTL** | [benchmarks/public/case1..8/rtl.v](file:///c:/workspace/EDA/benchmarks/public) | 课程官方原版考题，**严禁修改**；一切等价性验证与 PPA 对比的唯一行为真相 |
| **轨道 A：形式化验证套件** | [benchmarks/unified/formal/case1..8/](file:///c:/workspace/EDA/benchmarks/unified/formal) | 借鉴 `AI4Verilog` 的 `miter.sv` / `check.sby` / `check.eqy` 形态，彻底修复路径硬编码、假 PASS、断言漏检、模块改名及未安装求解器问题，并补齐四态/FRAIG 专项脚本 |
| **轨道 B：增强四态仿真 TB** | [benchmarks/unified/tb/case1..8_tb.v](file:///c:/workspace/EDA/benchmarks/unified/tb) | 统一对齐官方 `top`、保留 `__VCD__`/`__SEED__` 占位符，补齐原版 `opti_demo` TB 在零值、边界、使能、除零/偶数除数与异步复位脉冲上的盲区 |
| **工艺库（PDK）** | [pdk/NangateOpenCellLibrary_typical.lib](file:///c:/workspace/EDA/pdk/NangateOpenCellLibrary_typical.lib) | 统一映射标准单元库（`$TECHLIB`） |
| **统一索引与模板** | [benchmarks/unified/manifest.json](file:///c:/workspace/EDA/benchmarks/unified/manifest.json)<br>[benchmarks/unified/ai4v_aligned_bench.json](file:///c:/workspace/EDA/benchmarks/unified/ai4v_aligned_bench.json) | 公开 8 题全量元数据（含形式化脚本与修复记录）及对齐后的 `AI4Verilog` 任务模板 |
| **统一评测与越界审计脚本** | [scripts/unified_eval.py](file:///c:/workspace/EDA/scripts/unified_eval.py) | 一键跑通静态越界审计 + 四态 VCD 仿真 + `--formal` 形式化验证 + 统一 `Area (µm²) / LTP Depth / Delay (ps)` |
| **全量基线实测指标总表** | [docs/baseline_metrics.md](file:///c:/workspace/EDA/docs/baseline_metrics.md) | 公开 8 题 + 4 个模拟隐藏时序题实测 Area / Delay / LTP / 关键路径，以及四套参考综合口径逐题实跑对照 |

### 统一口径硬性约定

- **模板占位符**：全部 `.sby` / `.eqy` / `.ys` 使用 `${gold}`、`${gate}`、`${miter}`、`${top}`，零 `/workspace/bench/...` 硬编码路径。
- **命名空间隔离**：全部 `.sby` 与 `.ys` 在读取 `gold.v` 和 `gate.v` 时均通过 `chparam`（如有参数）+ `hierarchy -check -top` + `proc; flatten; opt_clean; rename; design -stash` + `design -copy-from` 独立展开，防止子模块（如 `mux2X1`）冲突。
- **求解器约定**：仅使用本地 `/opt/oss-cad-suite` 已安装求解器（`bitwuzla`、`boolector`、`abc pdr`），全面移除 `suprove`。
- **严格对齐 Gold**：不擅加 `assume (B != 0)` / `assume (divisor != 0)` / `assume ($stable(sign))`；控制/握手断言（`valid_out`、`o_en`、`res_valid`、`EMPTY`、`FULL`）全部置于 `if (gold_...)` 门控之外。

---

## 二、公开 8 题文件对照与相对 `AI4Verilog` 修复明细

| Case | 官方 `top` | Gold RTL | 轨道 A 形式化文件 | 轨道 B 仿真 TB | 相对 `AI4Verilog` 的关键修复 |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `case1` | `barrel_shifter` | [rtl.v](file:///c:/workspace/EDA/benchmarks/public/case1/rtl.v) | [miter.sv](file:///c:/workspace/EDA/benchmarks/unified/formal/case1/miter.sv) / [check.sby](file:///c:/workspace/EDA/benchmarks/unified/formal/case1/check.sby) / [check.eqy](file:///c:/workspace/EDA/benchmarks/unified/formal/case1/check.eqy) | [case1_tb.v](file:///c:/workspace/EDA/benchmarks/unified/tb/case1_tb.v) | 去硬编码路径、`design -stash` 隔离 `mux2X1`、`suprove` → `smtbmc bitwuzla` |
| `case2` | `fp_rounding`<br>(`DAT_WIDTH=24`) | [rtl.v](file:///c:/workspace/EDA/benchmarks/public/case2/rtl.v) | [miter.sv](file:///c:/workspace/EDA/benchmarks/unified/formal/case2/miter.sv) / [check.sby](file:///c:/workspace/EDA/benchmarks/unified/formal/case2/check.sby) / [check.eqy](file:///c:/workspace/EDA/benchmarks/unified/formal/case2/check.eqy) / [check_4state.ys](file:///c:/workspace/EDA/benchmarks/unified/formal/case2/check_4state.ys) | [case2_tb.v](file:///c:/workspace/EDA/benchmarks/unified/tb/case2_tb.v) | 补齐 `miter.sv` 与 `check.sby`；二态 SBY 限 `rnd_mode_i <= 3'd4` 防 `1'bx` 误判；新增 `check_4state.ys`（`-keepdc`）无假设证明全部 8 模式（含 `default: 1'bx`） |
| `case3` | `fixed_point_subtractor`<br>(`Q=15, N=32`) | [rtl.v](file:///c:/workspace/EDA/benchmarks/public/case3/rtl.v) | [miter.sv](file:///c:/workspace/EDA/benchmarks/unified/formal/case3/miter.sv) / [check.sby](file:///c:/workspace/EDA/benchmarks/unified/formal/case3/check.sby) / [check.eqy](file:///c:/workspace/EDA/benchmarks/unified/formal/case3/check.eqy) | [case3_tb.v](file:///c:/workspace/EDA/benchmarks/unified/tb/case3_tb.v) | **修复原 `check.sby` 读两份 `gold.v` 假 PASS 致命 Bug**；移除 `check.eqy` 的 `nodefault` 单信号 hack；`chparam` + `design -stash` + `smtbmc bitwuzla` |
| `case4` | `div_16bit` | [rtl.v](file:///c:/workspace/EDA/benchmarks/public/case4/rtl.v) | [miter.sv](file:///c:/workspace/EDA/benchmarks/unified/formal/case4/miter.sv) / [check.sby](file:///c:/workspace/EDA/benchmarks/unified/formal/case4/check.sby) / [check_fraig.ys](file:///c:/workspace/EDA/benchmarks/unified/formal/case4/check_fraig.ys) | [case4_tb.v](file:///c:/workspace/EDA/benchmarks/unified/tb/case4_tb.v) | **恢复官方 `div_16bit`**（废除 `div_8bit` 替代）；由自断言 `A/B` 改为 Gold-vs-Gate 等价；**移除 `assume (B != 0)`**；新增 `check_fraig.ys`（`&fraig -y` 加速） |
| `case5` | `verified_accu` | [rtl.v](file:///c:/workspace/EDA/benchmarks/public/case5/rtl.v) | [miter.sv](file:///c:/workspace/EDA/benchmarks/unified/formal/case5/miter.sv) / [check.sby](file:///c:/workspace/EDA/benchmarks/unified/formal/case5/check.sby) | [case5_tb.v](file:///c:/workspace/EDA/benchmarks/unified/tb/case5_tb.v) | 恢复顶层名 `verified_accu`；**断言移出 `if (gold_valid_out)` 门控**防漏检虚假脉冲；`suprove` → `abc pdr`（支持 `initial assume`） |
| `case6` | `LIFObuffer` | [rtl.v](file:///c:/workspace/EDA/benchmarks/public/case6/rtl.v) | [miter.sv](file:///c:/workspace/EDA/benchmarks/unified/formal/case6/miter.sv) / [check.sby](file:///c:/workspace/EDA/benchmarks/unified/formal/case6/check.sby) / [check_4state.ys](file:///c:/workspace/EDA/benchmarks/unified/formal/case6/check_4state.ys) | [case6_tb.v](file:///c:/workspace/EDA/benchmarks/unified/tb/case6_tb.v) | 严格保留复位不写 `FULL` 与非弹栈周期 `dataOut = 4'hx`；二态 SBY 用 `full_defined` / `dataOut_defined` 界定有定义周期并全周期强制比对 `EMPTY`；新增 `check_4state.ys`（`memory_map + opt_dff -keepdc + sat -seq 12 -set-init-undef`）；`suprove` → `abc pdr` |
| `case7` | `verified_adder_64bit`<br>(`DATA_WIDTH=64, STG_WIDTH=16`) | [rtl.v](file:///c:/workspace/EDA/benchmarks/public/case7/rtl.v) | [miter.sv](file:///c:/workspace/EDA/benchmarks/unified/formal/case7/miter.sv) / [check.sby](file:///c:/workspace/EDA/benchmarks/unified/formal/case7/check.sby) | [case7_tb.v](file:///c:/workspace/EDA/benchmarks/unified/tb/case7_tb.v) | 恢复顶层名 `verified_adder_64bit`；**`o_en` 与 `result` 断言移出 `if (gold_o_en)` 门控**；`chparam` + `design -stash` + `smtbmc boolector / bitwuzla` |
| `case8` | `verified_radix2_div` | [rtl.v](file:///c:/workspace/EDA/benchmarks/public/case8/rtl.v) | [miter.sv](file:///c:/workspace/EDA/benchmarks/unified/formal/case8/miter.sv) / [check.sby](file:///c:/workspace/EDA/benchmarks/unified/formal/case8/check.sby) | [case8_tb.v](file:///c:/workspace/EDA/benchmarks/unified/tb/case8_tb.v) | 恢复顶层名 `verified_radix2_div`；**移除 `assume (divisor != 0)` 与 `assume ($stable(sign))`**；复位后全周期断言 `res_valid` 与 `result`；`suprove` → `abc pdr` |

> 注：参数化题目（`case2`/`case3`/`case7`）在 `check.sby` 中通过 `chparam` 于 `flatten` 前固化参数，因此 `miter.sv` 内以无 `#(...)` 方式例化 `gold`/`gate`，确保 `prep -top miter` 与 `design -stash` 展平完全兼容。

---

## 三、WSL2 双轨自检与评测命令

> 当前 Windows 沙箱调用 `wsl` 返回 `Wsl/E_ACCESSDENIED`，请在本地 WSL2 `Ubuntu-24.04` 终端中执行：

```bash
source ~/eda-venv/bin/activate
cd /mnt/c/workspace/EDA

# 1. 双轨基线自检（Gold vs Gold：四态 VCD 仿真 + SBY/Yosys 形式化 + 统一 Area/LTP/Delay）
python3 scripts/unified_eval.py --baseline-only --tb-mode unified --formal \
    --out output/unified_baseline_dual

# 2. 评测任意候选目录（双轨验证 + 静态越界审计 + 统一综合指标）
python3 scripts/unified_eval.py --candidates-dir /path/to/candidates \
    --label my_agent --tb-mode unified --formal \
    --out output/eval_my_agent
```
