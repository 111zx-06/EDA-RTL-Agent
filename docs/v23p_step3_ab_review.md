# Step 3 单变量在线 A/B 审计报告（`ENABLE_PARENT_SAMPLING=0 vs 1`）

- 完整度：`complete=True`，总耗时 `822.252s`
- 账本：`settled=176`，`pending=0`，`halted=False`，总花费 `¥2.606514 / ¥5.00`
- 固定条件：同一份工作区代码（含 A1 `case6` Tier-2 polish 早停修复），`deepseek-flash`、`reasoning_effort=none`、`use_cache=False`、`agent_variant=D`、`init_beam_k=2`、`temperature=1.0`、`seed=42`，16 题交替先手。

## 分组汇总

| Suite | OFF 均分 J | ON 均分 J | ΔJ (ON−OFF) | ON 胜/平/负 | OFF 改进 | ON 改进 | OFF Tok | ON Tok | ON 触发采样 |
| --- | ---: | ---: | ---: | :---: | :---: | :---: | ---: | ---: | ---: |
| `public` | 0.71405 | 0.71405 | +0.00000 | 1/6/1 | 8/8 | 8/8 | 79,864 | 84,535 | 2 |
| `hidden_sim` | 0.75285 | 0.75710 | +0.00425 | 1/1/2 | 4/4 | 3/4 | 84,103 | 73,250 | 2 |
| `blind` | 0.76858 | 0.76841 | -0.00017 | 2/1/1 | 3/4 | 3/4 | 210,807 | 240,958 | 2 |
| `total` | 0.73738 | 0.73840 | +0.00102 | 4/8/4 | 15/16 | 14/16 | 374,774 | 398,743 | 6 |

## `case6` Tier-2 Polish 早停核查

- `OFF`: J=`0.68906`, calls=`1`, total_tokens=`2,679`, stop=`polish_failed`, verify=`PROVEN`
- `ON`:  J=`0.68906`, calls=`1`, total_tokens=`2,689`, stop=`polish_failed`, verify=`PROVEN`

## 逐题明细

| Suite | Case | OFF J | ON J | ΔJ | OFF Tok | ON Tok | ON 采样(used/fb) | OFF 状态 | ON 状态 |
| --- | --- | ---: | ---: | ---: | ---: | ---: | :---: | --- | --- |
| `blind` | `bypass_queue` | 0.72415 | 0.72400 | -0.00015 | 30,265 | 48,270 | 1/0 | PROVEN | PROVEN |
| `blind` | `opcode_mac` | 0.76668 | 0.76243 | -0.00425 | 35,203 | 49,230 | 1/0 | PROVEN | PROVEN |
| `blind` | `pipeline_arithmetic` | 0.80000 | 0.80000 | +0.00000 | 57,356 | 60,087 | 0/1 | PROVEN | PROVEN |
| `blind` | `protocol_arbiter` | 0.78348 | 0.78721 | +0.00373 | 87,983 | 83,371 | 0/2 | BOUNDED_PASS | BOUNDED_PASS |
| `hidden_sim` | `sim_h1` | 0.74637 | 0.74637 | +0.00000 | 31,519 | 20,818 | 0/0 | PROVEN | PROVEN |
| `hidden_sim` | `sim_h2` | 0.77681 | 0.80000 | +0.02319 | 18,138 | 17,764 | 2/0 | PROVEN | PROVEN |
| `hidden_sim` | `sim_h3` | 0.77856 | 0.77044 | -0.00812 | 31,652 | 31,854 | 0/0 | BOUNDED_PASS | BOUNDED_PASS |
| `hidden_sim` | `sim_h4` | 0.70966 | 0.71160 | +0.00194 | 2,794 | 2,814 | 0/0 | PROVEN | PROVEN |
| `public` | `case1` | 0.79473 | 0.77817 | -0.01656 | 16,046 | 13,906 | 1/0 | PROVEN | PROVEN |
| `public` | `case2` | 0.63180 | 0.63180 | +0.00000 | 2,704 | 2,941 | 0/0 | PROVEN | PROVEN |
| `public` | `case3` | 0.69738 | 0.69738 | +0.00000 | 3,986 | 4,351 | 0/0 | PROVEN | PROVEN |
| `public` | `case4` | 0.69810 | 0.69810 | +0.00000 | 4,050 | 4,210 | 0/0 | PROVEN | PROVEN |
| `public` | `case5` | 0.77741 | 0.79399 | +0.01658 | 12,881 | 16,422 | 1/0 | PROVEN | PROVEN |
| `public` | `case6` | 0.68906 | 0.68906 | +0.00000 | 2,679 | 2,689 | 0/0 | PROVEN | PROVEN |
| `public` | `case7` | 0.63831 | 0.63831 | +0.00000 | 7,786 | 9,267 | 0/0 | PROVEN | PROVEN |
| `public` | `case8` | 0.78558 | 0.78558 | +0.00000 | 29,732 | 30,749 | 0/1 | PROVEN | PROVEN |

## 结论与默认开关建议

- ON 在本轮单变量实测中未展现出一致且显著的净优势，维持默认 `ENABLE_PARENT_SAMPLING=0`。
