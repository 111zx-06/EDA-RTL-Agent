# 全量基线综合指标参考文档（Nangate45）

> **数据来源**：WSL2 `Ubuntu-24.04` + `/opt/oss-cad-suite`（Yosys + ABC）+ `pdk/NangateOpenCellLibrary_typical.lib` 实测汇总，原始 JSON 位于 [`output/all_baselines_metrics.json`](../output/all_baselines_metrics.json)。
> **适用范围**：公开 8 题（`benchmarks/public/case1..8/rtl.v`，不可变 Gold）+ 4 个无预置 TB 模拟隐藏时序题（`tests/fixtures/hidden_sim/sim_h1..h4.v`）。

---

## 1. 本项目统一口径基线（`unified` — 正式评测与优化目标口径）

统一综合流（与 `scripts/unified_eval.py` 和 `src/synthesis/evaluator.py` 完全一致）：
1. `read_verilog -sv` -> `synth -top <top>`
2. `dfflibmap -liberty $TECHLIB`（时序触发器映射至标准单元）
3. `abc -liberty $TECHLIB -constr abc.constr`（`set_driving_cell BUF_X1` / `set_load 10`）-> `opt_clean -purge`
4. `stat -liberty $TECHLIB` 采集 **Total / Comb / Seq Area (µm²)** 与单元数
5. `read_liberty -lib $TECHLIB` + `delete t:*DFF* t:*SDFF* t:DLH* t:DLL* t:TLAT*` 后运行 `ltp -noff` 采集无时序环的组合逻辑深度 **LTP Depth**
6. 从 `abc` `PrintStats` 日志提取物理关键路径延时 **ABC Delay (ps)**

### 1.1 公开 8 题基线指标（`case1`–`case8`）

| Case | Top 模块 | 类型 | 行数/端口 | 参数 / FF 位数 | Total Area (µm²) | Comb Area (µm²) | Seq Area (µm²) | Seq 占比 | Cells | LTP Depth | ABC Delay (ps) | Top-1 高面积单元 | 关键路径 (`Start -> End`) |
| :--- | :--- | :---: | :---: | :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | :--- | :--- |
| `case1` | `barrel_shifter` | 组合 | 45 / 3 | — / 0 FF | `45.752` | `45.752` | `0.000` | `0.0%` | 31 | 5 | `213.25` | `MUX2_X1` (10 / 18.62) | `ctrl [2]` -> `ins_00.out` |
| `case2` | `fp_rounding` | 组合 | 46 / 8 | `DAT_WIDTH=24` / 0 FF | `115.178` | `115.178` | `0.000` | `0.0%` | 80 | 12 | `781.59` | `XNOR2_X1` (12 / 19.15) | `rnd_mode_i [0]` -> `abs_rounded_o [23]` |
| `case3` | `fixed_point_subtractor` | 组合 | 51 / 3 | `Q=15, N=32` / 0 FF | `518.966` | `518.966` | `0.000` | `0.0%` | 393 | 32 | `995.16` | `XNOR2_X1` (63 / 100.55) | `a [2]` -> `c [31]` |
| `case4` | `div_16bit` | 组合 | 92 / 4 | — / 0 FF | `840.560` | `840.560` | `0.000` | `0.0%` | 740 | 67 | `2775.26` | `NOR2_X1` (134 / 106.93) | `B [1]` -> `odd [7]` |
| `case5` | `verified_accu` | 时序 | 77 / 6 | — / 13 FF | `172.634` | `103.474` | `69.160` | `40.1%` | 87 | 10 | `361.95` | `DFFR_X1` (13 / 69.16) | `data_in [1]` -> `reg:data_out[7].D` |
| `case6` | `LIFObuffer` | 时序 | 51 / 8 | — / 25 FF | `256.158` | `143.108` | `113.050` | `44.1%` | 136 | 6 | `304.14` | `DFF_X1` (25 / 113.05) | `SP [1]` -> `reg:stack_mem[0][3].D` |
| `case7` | `verified_adder_64bit` | 时序 | 195 / 7 | `DATA_WIDTH=64, STG_WIDTH=16` / 360 FF | `2498.804` | `583.604` | `1915.200` | `76.6%` | 777 | 18 | `581.70` | `DFFR_X1` (360 / 1915.20) | `b3_ff2 [0]` -> `reg:s3[15].D` |
| `case8` | `verified_radix2_div` | 时序 | 83 / 9 | — / 47 FF | `445.018` | `295.792` | `149.226` | `33.5%` | 266 | 11 | `476.51` | `DFF_X1` (33 / 149.23) | `SR [9]` -> `reg:REMAINER[1].D` |
| **合计** | **8 公开题** | **4 组合 + 4 时序** | — | **445 FF** | **`4893.070`** | **`2646.434`** | **`2246.636`** | **`45.9%`** | **2510** | **161** | **`6489.56`** | — | — |

### 1.2 模拟隐藏时序 4 题基线指标（`sim_h1`–`sim_h4`，无预置 TB）

| Case | Top 模块 | 行数/端口 | 复位特征 | FF 位数 | Total Area (µm²) | Comb Area (µm²) | Seq Area (µm²) | Seq 占比 | Cells | LTP Depth | ABC Delay (ps) | 关键路径 (`Start -> End`) |
| :--- | :--- | :---: | :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | :--- |
| `sim_h1` | `pipe_mac_alu` | 102 / 10 | `arst_n` (低有效异步) | 89 | `997.500` | `609.140` | `388.360` | `38.9%` | 575 | 19 | `793.46` | `$auto$dfflibmap...` -> `alu_wide [16]` |
| `sim_h2` | `packet_fsm_ctrl` | 107 / 11 | `s_rst` (高有效同步) | 37 | `483.854` | `307.496` | `176.358` | `36.4%` | 318 | 13 | `519.76` | `data_i [1]` -> `reg:checksum_o[7].D` |
| `sim_h3` | `gated_ring_buf` | 70 / 9 | `clr` (高有效同步, `gate=ce`) | 13 | `331.968` | `191.786` | `140.182` | `42.2%` | 171 | 6 | `261.66` | `ce` -> `reg:mem[0][2].D` |
| `sim_h4` | `iter_gcd_unit` | 66 / 10 | `rst` (高有效同步) | 22 | `356.174` | `256.690` | `99.484` | `27.9%` | 230 | 11 | `554.39` | `reg_a [1]` -> `reg:reg_a[0].D` |
| **合计** | **4 模拟隐藏题** | — | — | **161** | **`2169.496`** | **`1365.112`** | **`804.384`** | **`37.1%`** | **1294** | **49** | **`2129.27`** | — |

---

## 2. 四套参考综合口径横向对照（公开 8 题）

为排查跨仓库/跨脚本指标差异，下表对比了同一份不可变 Gold RTL 在四套综合流程下的实测结果：

- **`unified`（本项目正式口径）**：`synth` + `dfflibmap` + `abc -constr (BUF_X1 / load 10)` + `stat` + 删 DFF 后 `ltp -noff`。
- **`AI4Verilog` 口径**：`read_verilog` + `hierarchy/proc/opt/fsm/memory/techmap` + `dfflibmap` + `abc -constr (BUF_X1 / load 10)`，与 `unified` 仅在早期通用综合 pass 顺序上略有差异，Area/Delay/LTP 高度一致。
- **`no_constr`（`EDA-RTL-Optimization-Agent` 口径）**：`synth` + `dfflibmap` + 无驱动/负载约束 `abc -liberty`（不输出物理 `delay_ps`，仅统计 `Area` 与 `LTP`，因无驱动约束单元尺寸更小，面积偏低约 5%–20%）。
- **`opti_demo` 原版口径（存在已知缺陷）**：漏做 `dfflibmap` 且未删黑盒 FF 直接 `ltp -noff`，导致：
  1. 时序题（`case5`–`case8`）漏计全部 `$dff/$adff` 触发器面积（`has_unk=true`，如 `case7` 漏计 360 个 DFF 导致面积被低估 80%）；
  2. `ltp -noff` 把未映射的 `$dff/$adff` 当作组合穿越单元，触发虚假组合环（`loop=true`，`case5/6/8`）并严重虚高逻辑深度（如 `case5` 10 -> 51、`case7` 18 -> 68、`case8` 11 -> 80）。

| Case | `unified` Area | `unified` Delay (ps) | `unified` LTP | `AI4Verilog` Area | `AI4Verilog` Delay (ps) | `AI4Verilog` LTP | `no_constr` Area | `no_constr` LTP | `opti_demo` Area | `opti_demo` LTP | `opti_demo` 异常标记 |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | :--- |
| `case1` | `45.752` | `213.25` | 5 | `45.752` | `213.25` | 5 | `39.368` | 4 | `44.688` | 3 | 正常（纯组合） |
| `case2` | `115.178` | `781.59` | 12 | `116.774` | `719.26` | 11 | `89.110` | 12 | `88.046` | 11 | 正常（纯组合） |
| `case3` | `518.966` | `995.16` | 32 | `501.942` | `1033.51` | 32 | `431.452` | 32 | `426.132` | 32 | 正常（纯组合） |
| `case4` | `840.560` | `2775.26` | 67 | `851.200` | `2650.26` | 62 | `774.858` | 64 | `794.010` | 61 | 正常（纯组合） |
| `case5` | `172.634` | `361.95` | 10 | `171.304` | `356.65` | 10 | `158.004` | 10 | `76.342` | 51 | `has_unk`, `loop` |
| `case6` | `256.158` | `304.14` | 6 | `285.152` | `245.63` | 6 | `231.952` | 5 | `111.986` | 16 | `has_unk`, `loop` |
| `case7` | `2498.804` | `581.70` | 18 | `2645.104` | `590.70` | 18 | `2409.428` | 18 | `485.716` | 68 | `has_unk` |
| `case8` | `445.018` | `476.51` | 11 | `452.998` | `479.51` | 11 | `422.142` | 11 | `239.666` | 80 | `has_unk`, `loop` |

---

## 3. 代理评分基准约定

- 代理综合目标公式（越低越优，Gold 基线恒为 `J = 0.8000`）：
  $$J = 0.5 \times \frac{\text{Area}}{\text{Base\_Area}} + 0.3 \times \frac{\text{Delay}}{\text{Base\_Delay}}$$
- 交付硬红线：仅当候选通过 `FinalVerifier` 独立终审且满足 `score_j < 0.8000 - 1e-6` 时才允许交付，否则自动安全回退至不可变 Gold RTL。
