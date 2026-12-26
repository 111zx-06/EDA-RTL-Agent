# RTL_peer_28_20261226 归档整理与深度分析报告

> **核心结论**：同行 28 题对照包（`RTL_peer_28_20261226.zip`）已原样归档至 [`benchmarks/peer_rtl28/`](../benchmarks/peer_rtl28/) 并通过 **36/36 SHA-256 校验**。其评估对象是我方历史快照 **`V23P @ 3e93790`**（早于 `a2646a2` 四态 `xprop`/`control_xz` 与当前未提交的 P1/P2 `scalar_inc`/`shared_addsub`）。
>
> - 在 `3e93790` 上，`onlineD` 的 21 份改写**二值输入全过（`defined_g = 7.337%` vs `onlineH 2.174%`）**，但 **16/21 份改写在 X/Z 四态压力测试下失败**，严格口径跌至 `2.164%`（与 `onlineH 2.174%` 打平）。
> - 在当前代码库（`a2646a2 + P1/P2`，Yosys 0.72）上跑 0-Token 探针后发现：**`analyze_rtl` 28/28 全对**、`run_synthesis` 28/28 `cell_count > 0` 且 12/12 时序面积与 Yosys 0.33 **完全一致**、确定性结构命中从 `0/28` 升至 **`2/28`**（`transfer_12`、`probe72_08`），但 **16 例 `xz_fail` 中仍有 11 例未被当前四态门禁覆盖**（7 例组合因 `has_4state_literals=False` 跳过 `l1_comb_xprop`，4 例时序因触发位位于多位总线而超出 `control_xz` 单比特范围）。

---

## 1. 归档整理与完整性核验

| 项目 | 结果 |
| :--- | :--- |
| 源压缩包 | `C:\Users\lllzx\Downloads\xwechat_files\wxid_rlibjpsjuvtd11_d4a1\msg\file\2026-12\RTL_peer_28_20261226.zip`（81,783 字节，37 个条目，含 `SHA256SUMS`） |
| 归档位置 | [`benchmarks/peer_rtl28/`](../benchmarks/peer_rtl28/)（剥离外层 `RTL28/` 前缀，保留原字节不改换行） |
| 完整性校验 | `sha256sum -c SHA256SUMS` → **36/36 `OK`**（exit code `0`） |
| 项目兼容索引 | [`benchmarks/peer_rtl28/manifest.json`](../benchmarks/peer_rtl28/manifest.json)（28 条记录，匹配 `benchmarks/manifest.json` 约定） |
| 工艺库 SHA-256 | `pdk/NangateOpenCellLibrary_typical.lib` = `8d540a4d4cf6d09d27c87ad067857a9c0c2eeb023ab7a56e058cd3113db4e9b1`（与 `check_one.py` 一致） |
| 本地工具链 | Yosys `0.72+34`、Icarus Verilog `14.0`、`sby`、`eqy`、`verilator`、`z3`、`bitwuzla`、`boolector`、`yices`；**未安装 OpenSTA (`sta`)**，直接运行 `check_one.py` 前需先安装 OpenSTA |
| 数据文件编码注意 | `data/cases.csv` 首列含 UTF-8 BOM（`\ufefftop`），读取脚本统一使用 `encoding="utf-8-sig"` |

### 1.1 目录结构

```text
benchmarks/peer_rtl28/
├── README.md        # 原始说明与数据字典
├── reference.md     # 同行完整报告正文
├── index.html       # 离线交互报告
├── manifest.csv     # 原始清单（控制信号与 SHA-256）
├── manifest.json    # 本次生成的项目兼容索引（含行数、位宽、4-state 标记）
├── SHA256SUMS       # 36 文件校验清单
├── check_one.py     # 单题外部复测脚本（依赖 OpenSTA + Yosys 0.33 + iverilog 12.0）
├── data/
│   ├── cases.csv    # 213 行逐题逐轨明细
│   ├── summary.csv  # 11 轨 × 分组汇总
│   └── paired.csv   # onlineH vs onlineD 配对重采样统计
└── rtl/
    ├── transfer_01.v .. transfer_16.v   # T16 迁移题（10 组合 + 6 时序 clk/rst 高有效）
    └── probe72_01.v .. probe72_12.v     # S12 自建题（6 组合 + 6 时序 clk/rst_n 低有效）
```

### 1.2 28 题规模画像

- **分组与类型**：共 28 题 = `T16`（10 组合 + 6 时序，高有效 `rst`）+ `S12`（6 组合 + 6 时序，低有效 `rst_n`）。总计 16 组合、12 时序。
- **代码规模**：行数 20–306 行（中位数 124 行）；端口数 3–19 个；**无参数化模块（`params_nonempty = 0`）**。
- **四态字面量**：9/28 题源码含四态字面量——组合 4 题（`transfer_03`、`transfer_05`、`probe72_09`、`probe72_10`），时序 5 题（`transfer_11`、`transfer_13`、`transfer_14`、`transfer_15`、`transfer_16`）。
- **无未复位寄存器**：`analyze_rtl` 在 28 题上均未检出 `unreset_registers`。
- **样本局限**：两批题均曾用于同行 `H7.4` 开发（尤其 `S12`），不能直接外推课程隐藏集名次；`onlineD`/`onlineH` 为单次在线冷跑采样。

---

## 2. 评测版本对齐

> [!IMPORTANT]
> 本压缩包评估的是历史提交 **`3e937906484cfd07fde33a12f21f54a929e89d99`** 的 `V23P`（即我方 2026-12-24 版），**不包含**：
> 1. `a2646a2` 新增的四态 `l1_comb_xprop` / `control_xz` 检查与 Reuse Steps 1–3；
> 2. 当前工作区未提交的 P1/P2 确定性重写（`scalar_inc` / `shared_addsub` / 防截断提示）。
>
> 此外，同行裁判使用 **Yosys 0.33 + OpenSTA 2.0.17 + Icarus Verilog 12.0**；而我方本地探针使用 **Yosys 0.72+34**（且无 OpenSTA）。所有跨版本数字已在第 6 节单独对齐。

---

## 3. 核心对照结果与多口径拆解

计分定义：单题面积/延时降幅 `100 × (1 - out / orig)`，正值表示改善；综合降幅 **`G = (5 × area_pct + 3 × delay_pct) / 8`**。原件、报错、超时、`xz_fail` 在严格口径下均按 `G = 0` 计入分母。

### 3.1 主对照：`onlineD`（V23P @ `3e93790`）vs `onlineH`（H7.4）

| 样本组 | 模式 | N | 交付通过 | 改写通过/改写 | 原件 | X/Z 差 | 错 / 超时 | 严格 `area%` | 严格 `delay%` | **严格 `G%`** | **限二值 `defined_g%`** | `safe_g%` | `robust_g%` | `B_g%` | 已知 Token | 预留 | 总题秒 | 中位秒 | P90 秒 |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `first28` | `onlineH` | 28 | 23 | 7/7 | 16 | 0 | 2 / 3 | +3.72 | -0.40 | **2.174** | 2.174 | 0.526 | 0.409 | 2.087 | 68,725 | 14,996 | 10,396.7 | 334.1 | 720.0 |
| `first28` | `onlineD` | 28 | 12 | 5/21 | 7 | **16** | 0 / 0 | +2.58 | +1.46 | **2.164** | **7.337** | **1.992** | **1.870** | 2.029 | 856,331 | 31,520 | **1,797.8** | **54.7** | **97.5** |
| `T16` | `onlineH` | 16 | 12 | 3/3 | 9 | 0 | 2 / 2 | +2.27 | -0.22 | 1.338 | 1.338 | 0.205 | 0.000 | 1.063 | 45,981 | 14,996 | 6,137.9 | 347.0 | 720.0 |
| `T16` | `onlineD` | 16 | 8 | 4/12 | 4 | 8 | 0 / 0 | +3.22 | +1.78 | **2.679** | **8.429** | **2.378** | **2.165** | **2.495** | 586,781 | 0 | **1,121.3** | **65.6** | **88.5** |
| `S12` | `onlineH` | 12 | 11 | 4/4 | 7 | 0 | 0 / 1 | +5.65 | -0.65 | **3.289** | 3.289 | 0.953 | 0.953 | **3.453** | 22,744 | 0 | 4,258.8 | 312.6 | 686.6 |
| `S12` | `onlineD` | 12 | 4 | 1/9 | 3 | 8 | 0 / 0 | +1.73 | +1.05 | 1.476 | **5.880** | **1.476** | **1.476** | 1.406 | 269,550 | 31,520 | **676.5** | **42.5** | **97.5** |

关键观察：
1. **稳定性与速度**：`onlineD` **0 错误、0 超时、0 二值差异**，总题秒较 `onlineH` 快 **5.8×**（中位数 54.7s vs 334.1s）。`onlineD` 生成 21 份有效改写（`onlineH` 仅 7 份），但已知 Token 消耗约为 `onlineH` 的 **12.5×**（856,331 vs 68,725）。
2. **口径分水岭**：在**限定二值输入 + 形式检查**（`defined_g`）下，`onlineD` 的 21 份改写全部通过且大幅领先；但加入 X/Z 四态测试后，16 份归零，导致严格 `G` 跌去 **5.173 个百分点**。
3. **延时与稳健性**：即便在严格口径下，`onlineD` 的 `delay_pct`（`+1.46%` vs `-0.40%`）、`safe_g`（`1.992%` vs `0.526%`）和 `robust_g`（`1.870%` vs `0.409%`）均优于 `onlineH`——`onlineH` 更偏向用延时退步换面积（如 `probe72_02` 面积降 53.67%、延时退步 13.27%）。

### 3.2 配对统计与敏感性分析（`paired.csv`，`onlineH - onlineD`）

| 组 | 指标 | `onlineH` | `onlineD` | `H - D` (pp) | H 胜 / D 胜 / 平 | 95% Bootstrap CI | 留一法 LOO 范围 | 极端影响题（min / max） |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| `first28` | `g`（严格） | 2.174 | 2.164 | **+0.011** | 2 / 6 / 20 | `[-2.451, +2.869]` | `[-1.047, +0.829]` | `probe72_02` / `transfer_01` |
| `first28` | `area_pct` | 3.722 | 2.583 | +1.138 | 4 / 4 / 20 | `[-1.920, +5.799]` | `[-0.807, +1.692]` | `probe72_02` / `transfer_01` |
| `first28` | `delay_pct` | -0.405 | 1.464 | **-1.869** | 1 / 7 / 20 | `[-4.911, +0.428]` | `[-2.381, -0.610]` | `transfer_03` / `transfer_01` |
| `first28` | `safe_g` | 0.526 | 1.992 | **-1.466** | 1 / 3 / 24 | `[-4.165, +0.128]` | `[-1.642, -0.237]` | `transfer_03` / `transfer_01` |
| `first28` | `defined_g` | 2.174 | 7.337 | **-5.162** | 5 / 15 / 8 | **`[-8.538, -2.345]`** | `[-5.480, -4.201]` | `probe72_02` / `transfer_08` |
| `first28` | `robust_g` | 0.409 | 1.870 | -1.461 | 0 / 2 / 26 | `[-4.160, 0.000]` | `[-1.516, -0.233]` | `transfer_02` / `transfer_01` |
| `T16` | `g`（严格） | 1.338 | 2.679 | -1.341 | 1 / 3 / 12 | `[-4.448, +0.695]` | `[-1.801, +0.042]` | `transfer_10` / `transfer_01` |
| `T16` | `defined_g` | 1.338 | 8.429 | **-7.091** | 1 / 10 / 5 | **`[-12.098, -2.807]`** | `[-7.639, -5.489]` | `transfer_11` / `transfer_08` |
| `S12` | `g`（严格） | 3.289 | 1.476 | +1.812 | 1 / 3 / 8 | `[-1.589, +7.117]` | `[-0.620, +2.548]` | `probe72_02` / `probe72_04` |
| `S12` | `defined_g` | 3.289 | 5.880 | -2.591 | 4 / 5 / 3 | `[-6.441, +0.391]` | `[-3.137, -0.966]` | `probe72_02` / `probe72_03` |

严格 `G` 的 95% 置信区间横跨 0（`[-2.451, +2.869]`），单题 `transfer_01` 或 `probe72_02` 就能翻转正负号；而二值 `defined_g` 上 `onlineD` 的领先幅度在统计上显著（CI 全负，`[-8.538, -2.345]`），在迁移集 `T16` 上尤为明显（`+7.091 pp`）。

### 3.3 全 11 轨消融与预算对照

| 组 | 模式 | N | 通过 | 改写通过/改写 | 原件 | X/Z 差 | 错 / 超时 | 严格 `G%` | `defined_g%` | `safe_g%` | `B_g%` | Token | 总题秒 | 中位秒 |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `first28` | `onlineD` | 28 | 12 | 5/21 | 7 | 16 | 0 / 0 | 2.164 | **7.337** | 1.992 | 2.029 | 856,331 | 1,797.8 | 54.7 |
| `first28` | `Dlive` | 28 | 11 | 4/21 | 7 | 17 | 0 / 0 | 2.042 | 7.269 | 1.870 | 1.930 | 869,245 | 1,854.7 | 51.7 |
| `first28` | `Dtwo` | 28 | 13 | 2/17 | 11 | 15 | 0 / 0 | 0.694 | 5.781 | 0.694 | 0.859 | 399,679 | 1,182.1 | 34.3 |
| `S12` | `Dwide` | 12 | 5 | 1/8 | 4 | 7 | 0 / 0 | 1.351 | 6.547 | 1.351 | 1.177 | 440,579 | 1,069.8 | 67.2 |
| `first28` | `D` | 28 | 28 | 0/0 | 28 | 0 | 0 / 0 | 0.000 | 0.000 | 0.000 | 0.000 | 0 | 59.0 | 2.1 |
| `first28` | `offlineH` | 28 | 24 | 8/8 | 16 | 0 | 2 / 2 | 2.571 | 2.571 | 0.526 | 2.686 | 0 | 8,109.1 | 246.6 |
| `first28` | `onlineH` | 28 | 23 | 7/7 | 16 | 0 | 2 / 3 | 2.174 | 2.174 | 0.526 | 2.087 | 68,725 | 10,396.7 | 334.1 |
| `first28` | `H` | 28 | 20 | 8/8 | 12 | 0 | 6 / 2 | 2.571 | 2.571 | 0.526 | 2.686 | 0 | 5,421.2 | 109.8 |

> 注：另含 `Hlong`（3 题限时 1800s，1 题通过）、`Hdeep` / `Hwide`（`probe72_10` 专用译码扩搜），见 [`data/summary.csv`](../benchmarks/peer_rtl28/data/summary.csv)。`Dlive` 为补齐求解器前的初跑，与 `onlineD` 差异仅在 `transfer_15`/`transfer_16`/`probe72_05` 三题重跑。

---

## 4. 28 题逐题对比与典型案例

### 4.1 逐题明细（`onlineD` vs `onlineH`）

| 题目 | 组 | 类型 | 严格胜方 | `D` 状态 | `D` 严格 G% | `D` 二值 G% | `D` A%/T% | `D` Token | `D` 秒 | `H` 状态 | `H` 严格 G% | `H` A%/T% | `H` Token | `H` 秒 |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `transfer_01` | T16 | comb | **`onlineD`** | pass | **+34.64** | +34.64 | +34.46 / +34.95 | 32,284 | 43.6 | pass | +12.57 | +20.65 / -0.91 | 5,269 | 206.7 |
| `transfer_02` | T16 | comb | tie | `xz_fail` | 0.00 | +6.70 | — | 29,630 | 53.7 | unchanged | 0.00 | — | 2,470 | 115.8 |
| `transfer_03` | T16 | comb | **`onlineD`** | pass | **+4.81** | +4.81 | +13.19 / -9.16 | 48,511 | 72.5 | pass | +3.29 | +3.58 / +2.81 | 3,909 | 542.4 |
| `transfer_04` | T16 | comb | tie | `xz_fail` | 0.00 | +11.76 | — | 25,881 | 41.0 | unchanged | 0.00 | — | 4,370 | 155.8 |
| `transfer_05` | T16 | comb | tie | unchanged | 0.00 | 0.00 | — | 32,540 | 39.2 | timeout | 0.00 | — | 0 | 720.0 |
| `transfer_06` | T16 | comb | tie | pass | 0.00 | 0.00 | 0.00 / 0.00 | 23,973 | 39.5 | unchanged | 0.00 | — | 1,761 | 128.8 |
| `transfer_07` | T16 | comb | tie | unchanged | 0.00 | 0.00 | — | 55,434 | 70.4 | timeout | 0.00 | — | 0 | 720.0 |
| `transfer_08` | T16 | comb | tie | `xz_fail` | 0.00 | **+31.12** | — | 33,646 | 67.5 | unchanged | 0.00 | — | 7,606 | 345.1 |
| `transfer_09` | T16 | comb | tie | unchanged | 0.00 | 0.00 | — | 27,299 | 68.8 | unchanged | 0.00 | — | 4,382 | 152.9 |
| `transfer_10` | T16 | comb | **`onlineH`** | `xz_fail` | 0.00 | **+26.09** | — | 52,299 | 55.7 | pass | **+5.56** | +12.13 / -5.39 | 3,700 | 349.0 |
| `transfer_11` | T16 | seq | tie | `xz_fail` | 0.00 | -1.13 | — | 59,032 | 207.0 | unchanged | 0.00 | — | 3,591 | 646.0 |
| `transfer_12` | T16 | seq | tie | `xz_fail` | 0.00 | +6.59 | — | 22,996 | 49.7 | unchanged | 0.00 | — | 2,563 | 229.9 |
| `transfer_13` | T16 | seq | tie | `xz_fail` | 0.00 | +4.45 | — | 41,911 | 83.4 | error | 0.00 | — | 0 | 538.8 |
| `transfer_14` | T16 | seq | tie | unchanged | 0.00 | 0.00 | — | 31,587 | 63.7 | unchanged | 0.00 | — | 3,203 | 314.9 |
| `transfer_15` | T16 | seq | tie | `xz_fail` | 0.00 | +6.42 | — | 32,873 | 88.5 | error | 0.00 | — | 0 | 588.2 |
| `transfer_16` | T16 | seq | **`onlineD`** | pass | **+3.41** | +3.41 | +3.86 / +2.64 | 36,885 | 77.1 | unchanged | 0.00 | — | 3,157 | 383.5 |
| `probe72_01` | S12 | comb | tie | `xz_fail` | 0.00 | +1.66 | — | 18,164 | 28.4 | unchanged | 0.00 | — | 1,208 | 84.2 |
| `probe72_02` | S12 | comb | **`onlineH`** | `xz_fail` | 0.00 | **+25.16** | — | 8,209 | 24.9 | pass | **+28.57** | +53.67 / -13.27 | 1,246 | 302.1 |
| `probe72_03` | S12 | comb | tie | `xz_fail` | 0.00 | **+20.47** | — | 21,467 | 42.5 | unchanged | 0.00 | — | 1,386 | 90.1 |
| `probe72_04` | S12 | comb | **`onlineD`** | pass | **+17.72** | +17.72 | +20.81 / +12.56 | 11,249 | 32.0 | pass | +11.44 | +12.17 / +10.23 | 1,428 | 686.6 |
| `probe72_05` | S12 | seq | tie | unchanged | 0.00 | 0.00 | — | 13,491 | 66.8 | unchanged | 0.00 | — | 1,483 | 323.1 |
| `probe72_06` | S12 | seq | tie | `xz_fail` | 0.00 | -0.99 | — | 12,954 | 49.8 | unchanged | 0.00 | — | 1,421 | 243.4 |
| `probe72_07` | S12 | seq | **`onlineD`** | `xz_fail` | 0.00 | -2.56 | — | 25,229 | 70.2 | pass | -0.31 | +0.19 / -1.14 | 1,365 | 462.0 |
| `probe72_08` | S12 | seq | tie | unchanged | 0.00 | 0.00 | — | 13,762 | 37.4 | unchanged | 0.00 | — | 1,152 | 166.2 |
| `probe72_09` | S12 | comb | tie | `xz_fail` | 0.00 | +8.33 | — | 25,541 | 41.4 | unchanged | 0.00 | — | 2,477 | 270.5 |
| `probe72_10` | S12 | comb | tie | unchanged | 0.00 | 0.00 | — | 35,995 | 42.6 | timeout | 0.00 | — | 5,220 | 720.0 |
| `probe72_11` | S12 | seq | **`onlineD`** | `xz_fail` | 0.00 | +0.97 | — | 37,285 | 97.5 | pass | -0.24 | +1.82 / -3.66 | 1,973 | 361.0 |
| `probe72_12` | S12 | seq | tie | `xz_fail` | 0.00 | -0.20 | — | 46,204 | 143.0 | unchanged | 0.00 | — | 2,385 | 549.8 |

> 注：`probe72_07` 与 `probe72_11` 的 `strict_winner = onlineD` 是因为 `onlineD` 判 `xz_fail` 计 `0.00`，而 `onlineH` 交付了合法但微幅负收益（`-0.31%`、`-0.24%`）的版本。真正靠正收益领先的严格胜场为 `onlineD` 4 场（`transfer_01`、`transfer_03`、`transfer_16`、`probe72_04`）vs `onlineH` 2 场（`transfer_10`、`probe72_02`）。

### 4.2 代表性案例

- **`transfer_01`（V23P 最大亮点）**：并行比较三对分数并保留平局优先级，用窄胜负关系替代宽数据交换网络，面积 **-34.46%**、路径 **-34.95%**、`G = +34.64%`、`B_g = +34.80%`、`robust_g = +34.64%`，跨映射完全稳健。
- **`probe72_04`（算术结构改写典范）**：借位选择 + 高位增量 + 分层加法树，面积 **-20.81%**、路径 **-12.56%**、`G = +17.72%`，大幅超越 `onlineH`（`+11.44%`），且耗时仅 32.0s（vs 686.6s）。
- **高潜力但因 X/Z 归零的 4 题**：`transfer_08`（二值 `G = +31.12%`）、`transfer_10`（`+26.09%`）、`probe72_02`（`+25.16%`）、`probe72_03`（`+20.47%`）。这 4 题合计贡献了 `102.84 pp` 的潜在收益。

---

## 5. 五大核心瓶颈与根因诊断

### 5.1 瓶颈 1：四态 X/Z 差异导致 16/21 份改写归零（合计损失 `5.173 pp`）

使用 `RTL28/README.md` 规定的激励拼接顺序（复位在前，其余非时钟输入按接口顺序拼接）对全部 16 例 `first_mismatch` 做端口级位归因，**16/16 位宽完全精确匹配**，`binary_diff == 0` 全部为 0，且 **`xz_diff == x_only_diff`（16/16 纯 X 即可 100% 复现）**。

| 题目 | 组 | 类型 | `3e93790` 内部标签 | 外部证明 | `xz_diff` | 二值 `G%` | 源码含 4-state | 首个触发端口与位 | 端口类别 | **当前代码库是否覆盖** |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- | :---: | :---: |
| `transfer_02` | T16 | comb | `PROVEN` | SAT | 2,778 | +6.703 | `False` | `telemetry[8]=x` (w=9) | 多位总线 | **未覆盖**（跳过 `xprop`） |
| `transfer_04` | T16 | comb | `PROVEN` | SAT | 4,655 | +11.758 | `False` | `alarm_vec[9]=x` (w=10) | 多位总线 | **未覆盖**（跳过 `xprop`） |
| `transfer_08` | T16 | comb | `PROVEN` | SAT | 4,355 | +31.123 | `False` | `slot_avail[11]=x` (w=12) | 多位总线 | **未覆盖**（跳过 `xprop`） |
| `transfer_10` | T16 | comb | `PROVEN` | SAT | 3,297 | +26.095 | `False` | `local_caps[2]=x` (w=8) | 多位总线 | **未覆盖**（跳过 `xprop`） |
| `probe72_01` | S12 | comb | `PROVEN` | SAT | 461 | +1.662 | `False` | `request[4]=x` (w=8) | 多位总线 | **未覆盖**（跳过 `xprop`） |
| `probe72_02` | S12 | comb | `PROVEN` | SAT | 7,036 | +25.158 | `False` | `left[9]=x` (w=10) | 多位总线 | **未覆盖**（跳过 `xprop`） |
| `probe72_03` | S12 | comb | `PROVEN` | SAT | 662 | +20.474 | `False` | `offset[1]=x` (w=2) | 多位总线 | **未覆盖**（跳过 `xprop`） |
| `probe72_09` | S12 | comb | `PROVEN` | SAT | 1,405 | +8.332 | **`True`** | `request[3]=x` (w=4) | 多位总线 | **已覆盖**（`l1_comb_xprop`） |
| `transfer_11` | T16 | seq | `SIM_PASS` | BMC10 | 9,440 | -1.132 | `True` | `token_value[6]=x` (w=8) | 多位总线 | **未覆盖**（仅扰动 1-bit） |
| `transfer_12` | T16 | seq | `PROVEN` | BMC10 | 1,640 | +6.587 | `False` | `push[0]=x` (w=1) | 1-bit 控制 | **已覆盖**（`control_xz`） |
| `transfer_13` | T16 | seq | `BOUNDED_PASS` | BMC10 | 304 | +4.447 | `True` | `fall_threshold[7]=x` (w=8) | 多位总线 | **未覆盖**（仅扰动 1-bit） |
| `transfer_15` | T16 | seq | `PROVEN` | BMC4+IND | 2,377 | +6.423 | `True` | `sample_weight[7]=x` (w=8) | 多位总线 | **未覆盖**（仅扰动 1-bit） |
| `probe72_06` | S12 | seq | `PROVEN` | BMC10 | 8,754 | -0.988 | `False` | `in_valid[0]=z` (w=1) | 1-bit 控制 | **已覆盖**（`control_xz`） |
| `probe72_07` | S12 | seq | `PROVEN` | BMC10 | 2,138 | -2.561 | `False` | `restart[0]=x` (w=1) | 1-bit 控制 | **已覆盖**（`control_xz`） |
| `probe72_11` | S12 | seq | `PROVEN` | BMC4+IND | 2,109 | +0.965 | `False` | `sample[3]=z` (w=8) | 多位总线 | **未覆盖**（仅扰动 1-bit） |
| `probe72_12` | S12 | seq | `PROVEN` | BMC4+IND | 908 | -0.202 | `False` | `restart[0]=x` (w=1) | 1-bit 控制 | **已覆盖**（`control_xz`） |

**汇总**：16 例 `xz_fail` 损失二值收益总和 `+144.8449 pp`（摊到 28 题为 **`5.173 pp`**）。当前代码库（`a2646a2 + P1/P2`）已覆盖 **5/16**（1 组合 + 4 时序），仍有 **11/16** 处于盲区——**且其中 7 例组合电路贡献了 `122.97 pp`（占总损失的 84.9%）**！根因非常明确：`src/verifier/l1_formal.py:898-906` 仅在 `profile.has_4state_literals` 为 `True` 时才触发 `run_comb_xprop_check()`，但普通二值源码（`if/else`、三目、优先编码器）被改写为异或/掩码后同样会在输入含 `X` 时产生严重四态差异。

### 5.2 瓶颈 2：ABC Delay 代理与 OpenSTA 实际到达时间（`A_ps`）偏差

在全部 21 份 `onlineD` 改写交付上对比 `ABC_d%` 与 OpenSTA `STA_d%`：

- 相关性：Pearson `r = 0.9474`，Spearman `ρ = 0.9386`（整体趋势高度一致，ABC 仍适合早期快排）。
- 偏差幅度：MAE = **`2.887 pp`**，最大单题偏差 **`21.311 pp`**（`probe72_03`：`STA_d% = +26.22%` vs `ABC_d% = +4.91%`，因原件 `A_orig_ps = 928.2` 而 `orig_ABC_ps = 282.73`）。
- 符号翻转：1 例（**`probe72_07`**：`ABC_d% = +2.04%` 预测提速，而 `STA_d% = -0.48%` 实际略慢）。
- **4 例负 `defined_g` 交付（全部为时序题）**：
  - `transfer_11`：`a% = +2.45%`、`STA_d% = -7.10%`（`ABC_d% = -1.75%`）→ `g_ABC = +0.88%` 而 `g_STA = -1.13%`；
  - `probe72_12`：`a% = -0.61%`、`STA_d% = +0.48%`（`ABC_d% = +1.18%`）→ `g_ABC = +0.06%` 而 `g_STA = -0.20%`；
  - `probe72_06`：`a% = -0.36%`、`STA_d% = -2.03%`（`ABC_d% = -0.27%`）→ `g_ABC = -0.33%`、`g_STA = -0.99%`；
  - `probe72_07`：`a% = -3.81%`、`STA_d% = -0.48%`（`ABC_d% = +2.04%`）→ `g_ABC = -1.62%`、`g_STA = -2.56%`。

### 5.3 瓶颈 3：Token 消耗结构与空转成本

按 `onlineD` 最终状态拆解 `856,331` 已知 Token（197 次请求，1,797.8 总题秒）：

| 最终状态 | 题数 | Token | 占比 | 请求数 | 累计秒 | 题目 |
| :--- | :---: | :---: | :---: | :---: | :---: | :--- |
| `pass` | 5 | 152,902 | **17.86%** | 33 | 264.7 | `transfer_01`, `transfer_03`, `transfer_06`, `transfer_16`, `probe72_04` |
| `xz_fail` | 16 | 493,321 | **57.61%** | 119 | 1,144.1 | 见 5.1 表 |
| `unchanged` | 7 | 210,108 | **24.54%** | 45 | 389.0 | `transfer_05`, `transfer_07`, `transfer_09`, `transfer_14`, `probe72_05`, `probe72_08`, `probe72_10` |

**7 道未产生改写的题目空耗了 210,108 Token（占 24.54%）**，其中 `transfer_07` 单题消耗 `55,434` Token；而在 `Dwide`（S12 放宽至 8 轮、宽度 4）中 Token 增长 **+63.45%**（`269,550 → 440,579`），但严格 `G` 反而从 `1.476%` 降至 `1.351%`。这表明单靠堆砌轮次边际收益递减，必须依赖更早的结构/验证门禁与早停。

### 5.4 瓶颈 4：确定性结构通道泛化覆盖率

- 在 `3e93790`（`D` 轨）上，28 题命中率为 **`0/28`**（全部 0.000%）。
- 在当前代码库（Probe C，含 P1/P2 新结构 `scalar_inc`、`shared_addsub` 与 `reset_trim`）上，命中率升至 **`2/28`**（`transfer_12:reset_trim`、`probe72_08:reset_trim`，0 错误），但仍未覆盖其他 26 题（尤其算术/选择/优先编码类组合电路）。

### 5.5 瓶颈 5：Yosys 跨版本 `stat` 文本解析脆弱性

同行在 Yosys 0.33 下观测到 `cell_count = 0` 与 `seq_area_um2 = 0`。检查源码定位在 [`src/synthesis/evaluator.py#L163-L173`](../src/synthesis/evaluator.py#L163-L173)：当前只用 3 列文本正则 `^\s+(\d+)\s+([0-9.]+)\s+([A-Za-z0-9_]+)\s*$` 解析 `stat -liberty` 文本，未利用同一次运行已落盘的 `stat_json` 或 `mapped.json` 做兜底交叉核对。

---

## 6. 当前代码库（`a2646a2 + P1/P2`，Yosys 0.72）0-Token 实测探针

由 [`scripts/analyze_peer_rtl28.py`](../scripts/analyze_peer_rtl28.py) 执行，完整明细见 [`output/peer_rtl28_analysis/analysis.json`](../output/peer_rtl28_analysis/analysis.json)。

| 探针 | 检查对象 | 结果 |
| :--- | :--- | :--- |
| **Probe A** | `analyze_rtl()` 静态与 Yosys 结构画像 | **28/28 `kind_match`、28/28 `clock_match`、28/28 `reset_match`**（0 误判，高/低有效复位均精确识别）；9/28 `has_4state_literals=True`；0/28 `unreset_registers` |
| **Probe B** | `run_synthesis()` Yosys 0.72 vs 同行 Yosys 0.33 | **28/28 `PASS`**；**28/28 `cell_count > 0`** 且与 `mapped.json` 单元数逐题相等；**12/12 时序题 `seq_area_um2 > 0` 且与 Yosys 0.33 `A_orig_seq` 逐位完全一致**；总面积均值 `383.971` vs `414.333 µm²`（Pearson `r = 0.9832`，最大单题差异 `probe72_10` `-181.944 µm²`）；ABC 延时 Pearson `r = 0.9704`；Yosys 0.33 下 `orig_ABC_ps` 与 `A_orig_ps` 相关系数 `r = 0.9385` |
| **Probe C** | `recognize_arithmetic()` 确定性结构匹配 | 从 `3e93790` 的 `0/28` 提升至 **`2/28`**：`transfer_12`（`reset_trim`）、`probe72_08`（`reset_trim`），**0 报错** |
| **Probe D** | 当前四态门禁对 16 例 `onlineD` `xz_fail` 的理论覆盖 | 仅覆盖 **5/16**（`probe72_09` + 4 例 1-bit 控制时序）；**仍有 11/16 未覆盖**（7 例 `has_4state_literals=False` 组合 + 4 例多位总线时序） |

> Probe B 证明：同行观察到的 `seq_area_um2=0` 和 `cell_count=0` 纯粹是 **Yosys 0.33 的 `stat` 文本格式差异**，在 Yosys 0.72 下总面积、时序分项和单元计数均完全正确，也未漏算 DFF。

---

## 7. 针对本项目的可执行改进优先级（P0 / P1 / P2）

| 优先级 | 事项 | 当前状态 | 建议动作 |
| :---: | :--- | :---: | :--- |
| **P0** | 消除组合电路 7/8 的 X/Z 盲区 | `l1_comb_xprop` 仅在 `has_4state_literals=True` 时触发 | 在 `run_l1_formal` 或 L2 快筛中，对**所有组合电路**（或至少含 `if/case/?:` / 掩码改写的候选）追加廉价单比特 X 差分或轻量 `xprop` 检查，并将首个触发端口与位反例送入现有修补节点（**仅此一项即可覆盖 122.97 pp / 84.9% 的历史 X/Z 损失**） |
| **P0** | 补充多位总线 X/Z 抽样 | `control_xz` 仅扰动 1-bit 非时钟/非复位输入 | 对时序电路每条多位输入总线（如 `token_value`、`fall_threshold`、`sample_weight`、`sample`）追加少量定向单比特 X 扰动（MSB/LSB/随机位各 1 次），覆盖剩余 4/16 `xz_fail` |
| **P1** | 综合统计解析加 JSON 兜底 | Yosys 0.72 正常，0.33 文本正则失效 | 在 `src/synthesis/evaluator.py` 中优先/兜底读取 `stat_json` 或 `mapped.json` 汇总 `cell_count`、`seq_area_um2`，并对缺字段或未映射单元显式报错 |
| **P1** | 负收益与代理偏差护栏 | 存在 `probe72_07` 符号翻转与 `probe72_03` 21.3 pp 偏差 | 若环境后续安装 OpenSTA，可仅对入围 Top-K（原件 / 最小面积 / 最短 ABC / 最优 J）做端点最长到达时间终审复核，并单独标记 `area_pct > 0 && delay_pct >= 0` 的 `safe` 候选 |
| **P2** | 降低空转 Token 浪费 | 7 题 `unchanged` 空耗 24.54% Token | 在 `Dtwo` vs `onlineD` 基线上跟踪“连续 2 轮无新结构突破”早停与重复模式拦截，控制单题 Token 上限 |
| **P2** | 扩充通用结构重写面 | 确定性命中已从 `0/28` 升至 `2/28` | 将 `transfer_01`（窄胜负关系前 K 选择）、`probe72_04`（借位选择 + 分层加法树）沉淀为通用优化模式提示或 RTLIL 识别候选；严禁针对题名硬编码 |

---

## 8. 复现命令

```bash
source ~/eda-venv/bin/activate
unset VERILATOR_BIN
cd /mnt/c/workspace/EDA

# 1. 校验同行归档包完整性（36/36 OK）
(cd benchmarks/peer_rtl28 && sha256sum -c SHA256SUMS)

# 2. 重新运行 0-Token 分析与本地探针（不调用 LLM）
python -B scripts/analyze_peer_rtl28.py --write-manifest --out output/peer_rtl28_analysis/analysis.json
```

> 注：若后续在 WSL 中安装了 OpenSTA (`sta`)，可使用 `LIBERTY=/mnt/c/workspace/EDA/pdk/NangateOpenCellLibrary_typical.lib OPENSTA=$(which sta) python3 benchmarks/peer_rtl28/check_one.py <top> <candidate.v>` 执行单题外部 A/B 双流程与 OpenSTA 端点复测（需注意 Yosys 版本差异）。
