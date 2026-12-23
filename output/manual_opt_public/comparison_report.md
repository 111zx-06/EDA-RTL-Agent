# 公开 8 题横向对比报告：Gold Baseline vs Agent (`run1`/`run2`) vs Manual Opt

- 终审总体裁决 (`overall_verdict`)：**`PASS`**
- 评测口径：Nangate45 (`BUF_X1` / `load 10`)，`unified` + `official` 双 TB + `formal` + `eqy` + `--strict-exit`
- 代理目标：`J = 0.5 * (Area / Base_Area) + 0.3 * (Delay / Base_Delay)`（越低越优，Gold 基线 = `0.8000`）

## 1. 逐题 PPA 与代理分数 `J` 对比

| Case | Base Area / Delay / LTP | `run1` `J` | `run2` `J` | Manual Winner | Manual Area (Δ%) | Manual Delay (Δ%) | Manual LTP | Manual `J` (Δ%) | 裁决 |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `case1` | `45.752` / `213.25` / `5` | `0.78398` | `0.80000` | `c1_v5` | `43.890` (-4.07%) | `213.39` (+0.07%) | `5` | **`0.77985`** (-2.52%) | `PASS` |
| `case2` | `115.178` / `781.59` / `12` | `0.80000` | `0.80000` | `c2_v4` | `104.006` (-9.70%) | `392.36` (-49.80%) | `7` | **`0.60210`** (-24.74%) | `PASS` |
| `case3` | `518.966` / `995.16` / `32` | `0.80000` | `0.80000` | `c3_v3` | `446.614` (-13.94%) | `669.56` (-32.72%) | `15` | **`0.63214`** (-20.98%) | `PASS` |
| `case4` | `840.560` / `2775.26` / `67` | `0.80000` | `0.80000` | `c4_v6` | `689.738` (-17.94%) | `2662.54` (-4.06%) | `62` | **`0.69810`** (-12.74%) | `PASS` |
| `case5` | `172.634` / `361.95` / `10` | `0.77741` | `0.80000` | `c5_v6` | `153.216` (-11.25%) | `335.90` (-7.20%) | `9` | **`0.72217`** (-9.73%) | `PASS` |
| `case6` | `256.158` / `304.14` / `6` | `0.75246` | `0.80000` | `c6_v6` | `213.332` (-16.72%) | `198.01` (-34.90%) | `5` | **`0.61172`** (-23.53%) | `PASS` |
| `case7` | `2498.804` / `581.70` / `18` | `0.80000` | `0.80000` | `c7_v3` | `2050.062` (-17.96%) | `438.89` (-24.55%) | `10` | **`0.63656`** (-20.43%) | `PASS` |
| `case8` | `445.018` / `476.51` / `11` | `0.79810` | `0.78558` | `c8_v3` | `412.034` (-7.41%) | `420.50` (-11.75%) | `12` | **`0.72768`** (-9.04%) | `PASS` |

## 2. 全局汇总

| 指标 | Gold Baseline | `live_public_run1` | `live_public_run2` | `manual_opt_public` |
| :--- | :---: | :---: | :---: | :---: |
| 平均 `J` | `0.80000` | `0.78899` (-1.38%) | `0.79820` (-0.23%) | **`0.67629`** (-15.46%) |
| 总面积 (µm²) | `4893.070` | — | — | **`4112.892`** (-15.94%) |
| 总关键路径延时 (ps) | `6489.56` | — | — | **`5331.15`** (-17.85%) |

## 3. 非默认参数 SAT 复验

- **case2 (DAT_WIDTH=16)**: `PASS`
- **case3 (Q=7, N=16)**: `PASS`

## 4. 各题变体实测明细与优化手法

### `case1` — Barrel shifter stage-order & structure tuning (2->1->4 shift order)
| 变体 | 裁决 | Flags | Area (µm²) | Delay (ps) | LTP | `J` |
| :--- | :---: | :--- | ---: | ---: | ---: | ---: |
| `c1_v1` | `PASS` | `CLEAN` | 44.156 | 214.26 | 5 | 0.78398 |
| `c1_v2` | `PASS` | `CLEAN` | 44.688 | 214.26 | 5 | 0.78979 |
| `c1_v3` | `PASS` | `CLEAN` | 59.850 | 191.95 | 5 | 0.92410 |
| `c1_v4` | `PASS` | `CLEAN` | 65.968 | 198.52 | 5 | 1.00021 |
| `c1_v5` ★ | `PASS` | `CLEAN` | 43.890 | 213.39 | 5 | 0.77985 |

### `case2` — Shared LSB0/1 rounding decision + parallel 12-bit block incrementer + carry-select + 4-state 'x' preservation
| 变体 | 裁决 | Flags | Area (µm²) | Delay (ps) | LTP | `J` |
| :--- | :---: | :--- | ---: | ---: | ---: | ---: |
| `c2_v1` | `PASS` | `CLEAN` | 109.060 | 368.30 | 7 | 0.61481 |
| `c2_v2` | `PASS` | `CLEAN` | 110.124 | 376.51 | 7 | 0.62258 |
| `c2_v3` | `PASS` | `CLEAN` | 113.848 | 419.45 | 7 | 0.65523 |
| `c2_v4` ★ | `PASS` | `CLEAN` | 104.006 | 392.36 | 7 | 0.60210 |

### `case3` — Zero-b_eff early ab_xor + folded bit-0 cin + 2-bit-grouped Sklansky (p=p_or) + shared carry-free sum_nz + binary-tree cmp
| 变体 | 裁决 | Flags | Area (µm²) | Delay (ps) | LTP | `J` |
| :--- | :---: | :--- | ---: | ---: | ---: | ---: |
| `c3_v1` | `PASS` | `CLEAN` | 454.328 | 804.03 | 16 | 0.68011 |
| `c3_v2` | `PASS` | `CLEAN` | 478.268 | 750.24 | 17 | 0.68696 |
| `c3_v3` ★ | `PASS` | `CLEAN` | 446.614 | 669.56 | 15 | 0.63214 |

### `case4` — Unified single MAJ3 gt_c carry chain shared into c_sub=gt_c|eq_p + XOR-gated remainder (zero MUX2)
| 变体 | 裁决 | Flags | Area (µm²) | Delay (ps) | LTP | `J` |
| :--- | :---: | :--- | ---: | ---: | ---: | ---: |
| `c4_v1` | `PASS` | `CLEAN` | 907.858 | 2602.85 | 55 | 0.82139 |
| `c4_v2` | `PASS` | `CLEAN` | 927.808 | 2557.95 | 54 | 0.82841 |
| `c4_v3` | `PASS` | `CLEAN` | 892.962 | 2626.51 | 53 | 0.81509 |
| `c4_v4` | `PASS` | `CLEAN` | 708.624 | 2706.39 | 63 | 0.71407 |
| `c4_v5` | `PASS` | `CLEAN` | 756.238 | 2747.11 | 57 | 0.74680 |
| `c4_v6` ★ | `PASS` | `CLEAN` | 689.738 | 2662.54 | 62 | 0.69810 |

### `case5` — Dead reg removal + minimal FSM + zero post-adder 3:1 mux (is_add-gated raw Brent-Kung p=a^b carries + 2-bit top inc)
| 变体 | 裁决 | Flags | Area (µm²) | Delay (ps) | LTP | `J` |
| :--- | :---: | :--- | ---: | ---: | ---: | ---: |
| `c5_v1` | `PASS` | `CLEAN` | 174.762 | 379.61 | 11 | 0.82080 |
| `c5_v2` | `PASS` | `CLEAN` | 159.600 | 429.19 | 9 | 0.81798 |
| `c5_v3` | `PASS` | `CLEAN` | 169.442 | 399.42 | 9 | 0.82181 |
| `c5_v4` | `PASS` | `CLEAN` | 160.132 | 335.24 | 8 | 0.74165 |
| `c5_v5` | `PASS` | `CLEAN` | 168.112 | 325.41 | 7 | 0.75662 |
| `c5_v6` ★ | `PASS` | `CLEAN` | 153.216 | 335.90 | 9 | 0.72217 |

### `case6` — 24-FF Shift-Register Stack with cnt=4-SP encoding (FULL<=cnt_next[2], EMPTY=~|cnt) + unified tos_en shift + 4-state safety
| 变体 | 裁决 | Flags | Area (µm²) | Delay (ps) | LTP | `J` |
| :--- | :---: | :--- | ---: | ---: | ---: | ---: |
| `c6_v1` | `PASS` | `CLEAN` | 250.040 | 304.80 | 6 | 0.78871 |
| `c6_v2` | `PASS` | `CLEAN` | 241.262 | 287.72 | 6 | 0.75473 |
| `c6_v3` | `FAIL` | `CLEAN` | 232.750 | 341.42 | 6 | 0.79108 |
| `c6_v4` | `PASS` | `CLEAN` | 212.268 | 248.51 | 6 | 0.65946 |
| `c6_v5` | `PASS` | `CLEAN` | 217.854 | 259.37 | 6 | 0.68107 |
| `c6_v6` ★ | `PASS` | `CLEAN` | 213.332 | 198.01 | 5 | 0.61172 |

### `case7` — 270-FF Stage-4-only enable + 201 unreset DFF_X1 (-160.8 um^2) + 5+5+6 CSel Stage-1 adders + 9+7 split inc
| 变体 | 裁决 | Flags | Area (µm²) | Delay (ps) | LTP | `J` |
| :--- | :---: | :--- | ---: | ---: | ---: | ---: |
| `c7_v1` | `PASS` | `CLEAN` | 2188.382 | 453.65 | 12 | 0.67185 |
| `c7_v2` | `PASS` | `CLEAN` | 2168.166 | 465.06 | 12 | 0.67369 |
| `c7_v3` ★ | `PASS` | `CLEAN` | 2050.062 | 438.89 | 10 | 0.63656 |

### `case8` — 30-FF merged 4-bit FSM (-3 FFs) + Sklansky (p=R|N) + ripple-OR cond_neg8 + unreset sign regs
| 变体 | 裁决 | Flags | Area (µm²) | Delay (ps) | LTP | `J` |
| :--- | :---: | :--- | ---: | ---: | ---: | ---: |
| `c8_v1` | `PASS` | `CLEAN` | 418.152 | 419.41 | 12 | 0.73387 |
| `c8_v2` | `PASS` | `CLEAN` | 408.576 | 449.02 | 12 | 0.74175 |
| `c8_v3` ★ | `PASS` | `CLEAN` | 412.034 | 420.50 | 12 | 0.72768 |
| `c8_v4` | `PASS` | `CLEAN` | 435.442 | 397.29 | 11 | 0.73937 |

