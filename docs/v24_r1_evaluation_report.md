# v2.4-R1 单臂在线评测与加固审计报告

> **核心结论**：在**保留第 1 层（内部 X/四态）与第 2 层（1-bit 控制口 `control_xz`）、不引入第 3 层全数据总线强行注 X/Z**的策略下，本轮 v2.4-R1 完成了 `evaluator.py` 跨版本 JSON 兜底、`budget.py` 微收益防重置守卫（`MIN_MEANINGFUL_GAIN = 0.001`）以及 M2 组合结构（`mux_addsub` + `mux_addsub_reset_trim` + 锁控局部改写）的首次在线回归。
>
> - **16/16 全部完成、16/16 全部优于 Gold（`complete=True`，0 报错，0 限流，实际结算 `¥1.029488 / ¥3.50`，墙钟 `353.78s`）。**
> - **全批均值 `J = 0.72339`**，较同条件基线 `v23p_step3_ab (OFF)` 的 `0.73738` 下降 **`-0.01399`**，总 Token 从 `374,774` 降至 **`297,232`（-20.69%）**，总耗时从 `1,136.92s` 降至 **`910.25s`（-19.94%）**，LLM 调用从 `86` 降至 **`67`（-22.09%）**。
> - **公开 8 题持续通过三重验收**：`8/8` 改善、**`J = 0.70982`**（≤ `0.720`）、**`Token = 84,409`**（≤ `145,000`）。
> - **独立四态审计 `23/23` 零失败**（含默认与有效非默认参数组合，覆盖全部时序 `control_xz` 与 `case2` `l1_comb_xprop`）。

关联产物：[审计 JSON](../output/v24_r1_review/audit.json) · [Peer28 0-Token 探针](../output/v24_r1_peer_probe/analysis.json) · [Mock 门禁](../output/v24_r1_mock/results.json) · [Live 汇总](../output/v24_r1_live/results.json) · [评测脚本](../scripts/v24_r1_eval.py)

---

## 1. 本轮改动与 0-Token 门禁

| 项目 | 改动 / 结果 |
| :--- | :--- |
| 跨版本综合解析兜底 | [`src/synthesis/evaluator.py`](../src/synthesis/evaluator.py) 新增 `_load_liberty_cell_areas` 与 `_parse_stat_metrics`，在 Yosys 0.33 等缺失三列文本单元表时自动回退至 `stat_json.num_cells_by_type` / `mapped.json`，确保 `cell_count`、`seq_area_um2` 与 `comb_area_um2` 准确提取，并诊断 `unmapped_cells` |
| 微收益噪声防重置 | [`src/workflow/budget.py`](../src/workflow/budget.py) 新增 `MIN_MEANINGFUL_GAIN = 0.001`，`settle_round()` 不再让 `0 < ΔJ < 0.001` 的微小噪声改善重置 `no_improve_streak`（同时保持 `gain == 0.0` 历史回放哨兵兼容） |
| 单元测试与全量回归 | 新增 [`tests/test_v24_r1_hardening.py`](../tests/test_v24_r1_hardening.py)；定向 **19/19 通过**，全量 `pytest -q tests/` **187/187 通过**（0 失败） |
| `peer_rtl28` 0-Token 探针 | [`output/v24_r1_peer_probe/analysis.json`](../output/v24_r1_peer_probe/analysis.json)：`analyze_rtl` **28/28** 全对、`run_synthesis` **28/28** `PASS`（`cell_count > 0`、`seq_area > 0` 12/12）、确定性结构命中 `2/28`（`transfer_12:reset_trim`、`probe72_08:reset_trim`，0 报错） |
| 16 题 0-Token Mock 门禁 | `output/v24_r1_mock`：**16/16 完成、`rc=0`、费用 `¥0.0000`**（1 轮结构命中 `sim_h1:0.66627`、`opcode_mac:0.74772`） |

---

## 2. 分组对比（vs `step3_ab OFF` 与 `p1v2 V23P`）

固定模型与预算约定：`deepseek-flash`、`reasoning_effort=none`、`use_cache=False`、`agent_variant=D`、`init_beam_k=2`、`ENABLE_PARENT_SAMPLING=0`、`max_cost_cny=3.50`。

| 集合 | `v24_r1` 改善 | `v24_r1` 平均 J | `step3_ab OFF` 平均 J | `ΔJ` vs `OFF` | `p1v2 V23P` (r1/r2 均值) J | `v24_r1` Token (vs `OFF`) | `v24_r1` 累计秒 (vs `OFF`) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **`public` (8)** | **8/8** | **`0.70982`** | 0.71405 | **`-0.00423`** | 0.71093 (`16/16`) | `84,409` (`+5.7%`) | `291.63s` (`-12.8%`) |
| **`hidden_sim` (4)** | **4/4** | **`0.72058`** | 0.75285 | **`-0.03227`** | 0.75720 (`8/8`) | **`48,102`** (**`-42.8%`**) | **`250.97s`** (**`-34.5%`**) |
| **`blind` (4)** | **4/4** | **`0.75331`** | 0.76858 | **`-0.01527`** | 0.77679 (`3/4`) | **`164,721`** (**`-21.9%`**) | **`367.65s`** (**`-12.3%`**) |
| **合计 (16)** | **16/16** | **`0.72339`** | 0.73738 | **`-0.01399`** | 0.73356 (`27/28`) | **`297,232`** (**`-20.7%`**) | **`910.25s`** (**`-19.9%`**) |

> 注：`p1v2 V23P` 行对应 28 份历史任务（`public` 与 `hidden_sim` 各 2 轮、`blind` 1 轮）；`step3_ab OFF` 与 `v24_r1` 均为 16 题单轮。

---

## 3. 16 题逐题明细（`v24_r1_live`）

面积/延时降幅定义：`100 × (1 − final / base)`，正值表示变优。

| 集合 | 题目 | 面积% | 延时% | **J** | 验证状态 | 停止原因 | LLM 调用 | Token | 耗时(s) | 预估费用 |
| :--- | :--- | :---: | :---: | :---: | :---: | :--- | :---: | :---: | :---: | :---: |
| `public` | `case1` | +4.65% | -0.47% | `0.77817` | `PROVEN` | `max_rounds(4/4)` | 5 | 13,629 | 29.87 | ¥0.04884 |
| `public` | `case2` | +9.47% | +40.28% | `0.63180` | `PROVEN` | `polish_no_gain` | 1 | 2,698 | 17.78 | ¥0.00924 |
| `public` | `case3` | +13.48% | +11.74% | `0.69738` | `PROVEN` | `polish_failed` | 1 | 4,155 | 20.95 | ¥0.01627 |
| `public` | `case4` | +17.94% | +4.06% | `0.69810` | `PROVEN` | `polish_no_gain` | 1 | 4,138 | 34.29 | ¥0.01457 |
| `public` | `case5` | +5.86% | -2.23% | `0.77741` | `PROVEN` | `max_rounds(5/5)` | 6 | 15,926 | 38.96 | ¥0.05399 |
| `public` | `case6` | +4.47% | +29.54% | `0.68906` | `PROVEN` | `polish_failed` | 1 | 2,684 | 39.03 | ¥0.00942 |
| `public` | `case7` | +17.61% | +24.55% | `0.63831` | `PROVEN` | `polish_no_gain` | 1 | 6,801 | 43.38 | ¥0.02309 |
| `public` | `case8` | -1.20% | +12.54% | **`0.76836`** | `PROVEN` | `max_rounds(5/5)` | 8 | 34,378 | 67.37 | ¥0.13363 |
| `hidden_sim` | `sim_h1` | **+22.32%** | **+16.66%** | **`0.63843`** | `PROVEN` | `polish_improved` | **1** | **3,682** | 44.33 | ¥0.01201 |
| `hidden_sim` | `sim_h2` | -0.22% | +8.10% | `0.77681` | `PROVEN` | `patience(2)` | 5 | 18,554 | 41.81 | ¥0.07211 |
| `hidden_sim` | `sim_h3` | +15.54% | -11.07% | **`0.75548`** | `BOUNDED_PASS` | `max_rounds(5/5)` | 7 | 23,049 | 154.77 | ¥0.08216 |
| `hidden_sim` | `sim_h4` | +8.14% | +15.90% | `0.71160` | `PROVEN` | `polish_failed` | 1 | 2,817 | 10.06 | ¥0.01015 |
| `blind` | `bypass_queue` | +16.01% | -1.40% | `0.72415` | `PROVEN` | `max_rounds(6/6)` | 7 | 34,153 | 69.32 | ¥0.10128 |
| `blind` | `opcode_mac` | **+24.91%** | -24.10% | **`0.74772`** | `PROVEN` | `max_rounds(6/6)` | 4 | 22,062 | 50.85 | ¥0.08452 |
| `blind` | `pipeline_arithmetic` | +8.95% | -14.20% | **`0.79785`** | `PROVEN` | `max_rounds(6/6)` | 6 | 31,387 | 54.11 | ¥0.09889 |
| `blind` | `protocol_arbiter` | +4.10% | +11.99% | **`0.74354`** | `BOUNDED_PASS` | `max_rounds(6/6)` | 12 | 77,119 | 193.37 | ¥0.25933 |

---

## 4. 关键机制亮点与实证归因

1. **M2 组合结构 `mux_addsub` + `mux_addsub_reset_trim` 在线兑现巨大收益**
   - `sim_h1`：Round 1 `mux_addsub`（`0.66627`, 0 tok）→ Round 2 `reset_trim`（`0.79003`, 0 tok）→ Round 3 `mux_addsub_reset_trim`（`0.64185`, 0 tok）→ Round 4 `critical_path_polish`（**`0.63843`**, 仅 **1 LLM call / 3,682 tok**），较 `step3_ab OFF` 的 `0.74637 / 31,519 tok` **J 降 `-0.10794`、Token 降 `-88.32%`**，且通过 `alt[PROVEN,PROVEN]` 与 3 组 `control_xz`。
   - `opcode_mac`：Round 1 `mux_addsub` 直接交付 **`0.74772`**（面积 `-24.91%`, 0 tok），较 `step3_ab OFF`（`0.76668 / 35,203 tok`）**J 降 `-0.01896`、Token 降 `-37.33%`**。
   - `pipeline_arithmetic`：Round 3 `mux_addsub_reset_trim`（`0.79785`, 0 tok）**首次破基线并保留 `PROVEN + alt[PROVEN,PROVEN]`**，较 `step3_ab OFF`（`0.80000 / 57,356 tok`）**Token 降 `-45.28%`**。
2. **复杂时序题同步突破**：`case8` 降至 **`0.76836`**（vs `0.78558`），`sim_h3` 降至 **`0.75548`**（vs `0.77856`），`protocol_arbiter` 降至 **`0.74354`**（vs `0.78348`，同时 Token 从 `87,983` 降至 `77,119`）。
3. **验证与账本干净**：
   - 独立审计 [`audit.json`](../output/v24_r1_review/audit.json)：**`23/23` 通过、`0` 失败**（覆盖 13 个非 Gold 时序交付的默认与有效参数 `control_xz`，以及 `case2` 的 3 组 `l1_comb_xprop`）。
   - 账本：`spent = ¥1.029488`、`reserved = 0`、`halted = False`、`throttle_events = []`。

## 5. 观察到的局限与后续备选

- 遥测小瑕疵：`summary.json` 顶层 `proven_plans` 在结构轮结束后为空列表，但 `events` 中完整记录了 `mux_addsub` / `reset_trim` / `mux_addsub_reset_trim` 的 `PROVEN` 轨迹。
- `protocol_arbiter` 单题仍消耗 `77,119` Token（占全批 25.9%），本轮靠 R4→R6 实质改进（`0.77111 → 0.74354`）打满 6/6 轮并换回 `ΔJ = -0.03994` 的显著收益，后续若再优化可聚焦复杂仲裁器的 `local_sharing` 补丁格式成功率（R3 出现 1 次 `PARSE_ERROR`）。
- 外部 28 题对照集 [`benchmarks/peer_rtl28/`](../benchmarks/peer_rtl28/manifest.json) 本轮仅执行了 0-Token 探针，未消耗额度做在线冷跑；在 0/1 口径下历史 `onlineD @ 3e93790` 已有 `defined_g = +7.337%`。

## 6. 复现命令

```bash
source ~/eda-venv/bin/activate
unset VERILATOR_BIN
cd /mnt/c/workspace/EDA

python -m pytest -q tests/
python -B scripts/analyze_peer_rtl28.py --out output/v24_r1_peer_probe/analysis.json
python -B -m scripts.v24_r1_eval --mode mock --out output/v24_r1_mock --jobs 4
python -B -m scripts.v24_r1_eval --mode live --out output/v24_r1_live --jobs 4 --max-cost-cny 3.5 --audit-out output/v24_r1_review/audit.json
```
