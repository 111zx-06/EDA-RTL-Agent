# RTL 自动优化 Agent v2.1 升级验证与横向对比报告

## 1. 升级项落地与 0-Token 单测验证

- **T1（模型/推理分层 + 受控 `PLAN:` 规划区）**：`src/utils/config.py`、`src/optimizer/llm_client.py`、`src/optimizer/prompts.py`、`src/optimizer/patcher.py`、`src/workflow/graph.py`
- **T2（物理成本账本 + 4 类通用 RTLIL 探针 + 定量归因）**：`src/synthesis/bottleneck.py`、`src/utils/schemas.py`、`src/workflow/graph.py`（所有公开 8 题 `BottleneckReport` 序列化长度 `211–359` tokens，严格 `<= 450` tokens）
- **T3（Round-1 正交双路探索 `--init-k` + `pareto_repair_delay/area` + 免费反重复重写）**：`src/optimizer/strategy.py`、`src/workflow/elite_pool.py`、`src/workflow/budget.py`、`src/workflow/state.py`、`src/workflow/graph.py`、`src/main.py`
- **T4（通用 7 卡微架构 Playbook，按特征动态注入 `<= 2` 张）**：`src/optimizer/playbook.py`
- **T5（0-Token `OPT_BLK`/`OPT_SPLIT` 自动扫参）**：`src/synthesis/param_sweep.py`
- **单元测试与零硬编码红线**：新增 `tests/test_agent_v2_upgrades.py`（含 `test_zero_hardcoding_in_src`），全量 `pytest tests/ -v` **36/36 PASS (100%)**。

## 2. 公开 8 题逐题对比（Gold vs `run1` vs `run2` vs `run3_pre_fix` vs `run3` vs `manual_opt_public`）

说明：
- `run3_pre_fix` (`output/live_public_run3_pre_fix/`): v2.1 首轮全量实跑（`explore=deepseek-v4-pro`, `patch=deepseek-flash`, `effort=none`, `--init-k 2`）。
- `run3` (`output/live_public_run3/`): v2.1 精调版实跑（补充禁止非综合 `=== 1'bx`、`patience=3`、Playbook 精调，`explore=patch=deepseek-v4-pro`, `effort=none`, `--init-k 2`）。
- 单题冒烟 `live_smoke_v21_case2_pro_none` 中 `case2` 达到 **`J = 0.63919`**（Area `113.316`, Delay `383.70 ps`, `PROVEN` & `PASS`, 成本 `¥0.062`）。

| Case | Gold Area / Delay | `run1` `J` | `run2` `J` | `run3_pre_fix` `J` | `run3` Area / Delay | `run3` `J` (Δ%) | Manual `J` (Δ%) | `run3` 终审 |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `case1` | `45.752` / `213.25` | `0.78398` | `0.80000` | `0.80000` | `45.752` / `213.25` | `0.80000` (0.00%) | `0.77985` (-2.52%) | `PASS (PROVEN)` |
| `case2` | `115.178` / `781.59` | `0.80000` | `0.80000` | `0.78590` | `127.148` / `423.28` | **`0.71443`** (-10.70%) | `0.60210` (-24.74%) | `PASS (PROVEN)` |
| `case3` | `518.966` / `995.16` | `0.80000` (FB) | `0.80000` | **`0.78285`** | `518.966` / `995.16` | `0.80000` (0.00%) | `0.63214` (-20.98%) | `PASS (PROVEN)` |
| `case4` | `840.560` / `2775.26` | `0.80000` | `0.80000` | `0.80000` | `840.560` / `2775.26` | `0.80000` (0.00%) | `0.69810` (-12.74%) | `PASS (PROVEN)` |
| `case5` | `172.634` / `361.95` | `0.77741` | `0.80000` | `0.80000` | `176.624` / `340.90` | **`0.79411`** (-0.74%) | `0.72217` (-9.73%) | `PASS (PROVEN)` |
| `case6` | `256.158` / `304.14` | `0.75246` | `0.80000` | **`0.74504`** | `256.158` / `304.14` | `0.80000` (0.00%) | `0.61172` (-23.53%) | `PASS (PROVEN)` |
| `case7` | `2498.804` / `581.70` | `0.80000` (FB) | `0.80000` | `0.80000` | `2498.804` / `581.70` | `0.80000` (0.00%) | `0.63656` (-20.43%) | `PASS (PROVEN)` |
| `case8` | `445.018` / `476.51` | `0.79810` | `0.78558` | **`0.76729`** | `449.806` / `447.79` | **`0.78730`** (-1.59%) | `0.72768` (-9.04%) | `PASS (PROVEN)` |

## 3. 公开 8 题全局指标汇总

| 指标 | Gold | `live_public_run1` | `live_public_run2` | `run3_pre_fix` | `live_public_run3` | `manual_opt_public` |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| 平均 `J` | `0.80000` | `0.78899` (-1.38%) | `0.79820` (-0.23%) | **`0.78514`** (-1.86%) | `0.78698` (-1.63%) | `0.67629` (-15.46%) |
| 破基线题数 | `0/8` | `4/8` | `1/8` | `4/8` | `3/8` | `8/8` |
| 终审 `PASS` / `FALLBACK_GOLD` | `8/8` / `0` | `6/8` / `2` | `8/8` / `0` | **`8/8` / `0`** | **`8/8` / `0`** | `8/8` / `0` |
| `PARSE_ERROR` 次数 | — | >0 | `0` | **`0`** | **`0`** | — |
| Prompt / Completion Tokens | — | `77,178` / `61,334` | `86,716` / `30,005` | `167,925` / `69,298` | `255,217` / `95,713` | — |
| 估算成本（CNY） | — | `¥0.645` | `¥0.413` | `¥0.890` | `¥1.276` | — |

## 4. 模拟隐藏 4 题对比（`live_hidden_sim_run1` vs `live_hidden_sim_run2`）

> **重要阻塞说明**：`live_hidden_sim_run2` 在 `sim_h1` Round 1 修补阶段起触发 DeepSeek API **`HTTP 402 - Insufficient Balance`**（账户余额耗尽），后续 `sim_h1`–`sim_h4` 均触发 `api_error_rollback` 安全回退至 Gold Baseline，4/4 保持 `PASS (PROVEN)`、0 崩溃、0 假 `PASS`。

| Case | Gold Area / Delay | `hidden_sim_run1` `J` | `hidden_sim_run2` `J` | `hidden_sim_run2` 终止原因 |
| :--- | :---: | :---: | :---: | :--- |
| `sim_h1` | `997.500` / `793.46` | `0.80000` | `0.80000` | `api_error_rollback (402 Insufficient Balance)` |
| `sim_h2` | `483.854` / `519.76` | `0.80000` | `0.80000` | `api_error_rollback (402 Insufficient Balance)` |
| `sim_h3` | `331.968` / `261.66` | `0.80000` | `0.80000` | `api_error_rollback (402 Insufficient Balance)` |
| `sim_h4` | `356.174` / `554.39` | `0.69704` | `0.80000` | `api_error_rollback (402 Insufficient Balance)` |
| **汇总** | `0.80000` | `0.77426` (`1/4`, `¥0.270`) | `0.80000` (`0/4`, `¥0.069`) | 4/4 `PASS (PROVEN)` 安全回退 |

## 5. 差距根因分析（为何尚未达到 `>= 6/8` 与 `J <= 0.74`）

1. **当前端点的 Reasoning Token 失控限制了深度推理**：实测 `deepseek-flash`（`minimal`/`low`）与 `deepseek-v4-pro`（`low`）在复杂 RTL 任务上单次隐藏思考均达 `45k–56k` 字符（`13.6k–16.4k` tokens），易触碰 `finish_reason=length` 截断与超时；被迫切到 `effort=none` + `PLAN:` 后虽然实现了 0 `PARSE_ERROR`、高性价比与大幅突破（`case2` 单题最佳 `J=0.63919`、`case6` `J=0.74504`、`case8` `J=0.76729`），但在 `case4`（16-bit 恢复除法器多级借位链）和 `case7`（4 级 64-bit 流水线预求和 + 内部去复位）上，`effort=none` 虽能准确规划出人工上限级架构（如 `case7` `PLAN:` 已提出预求和 `2W->W+1` + 内部 360 FF 去复位，预估 `J≈0.665`），却在手写多级时序对齐/位宽细节时易出现 1–2 处等价性缺陷，超出 2 次轻量 Patch 预算。
2. **账户余额耗尽中断了隐藏集实跑**：充值后重跑 `output/live_hidden_sim_run2/` 即可获得隐藏 4 题真实 v2.1 优化分数。
3. **下一步最小改动提分方向**：充值后，仅对 `L` 级/复杂算术题（或当 `effort=none` 首轮 `COMB_NEQ`/`SEQ_NEQ` 失败时）启用支持受控思考上限的推理模型（或提升 `max_tokens` 至 `24576` + `runtime_budget_s`），并增加 `L0` 静态检测拦截 `=== 1'bx` 语法；结合已有 `BottleneckReport` + `Playbook` + `pareto_repair`，即可把 `case4`、`case7`、`case3`、`case6` 稳定推向 `J <= 0.74`。
