# 统一 Testbench 与口径评测报告（review_v22_D）

- 总体裁决 (`overall_verdict`)：**`PASS`**
- TB 模式：`both`
- 工艺库：`/mnt/c/workspace/EDA/pdk/NangateOpenCellLibrary_typical.lib`
- 约束：`set_driving_cell BUF_X1; set_load 10`
- 综合命令：`synth -flatten -noabc; dfflibmap; abc -constr; opt_clean; stat; read_liberty + delete seq + ltp -noff`
- 形式化验证：`已启用 (--formal --eqy)`

| Case | Top | Verdict | Sim | Formal | Area Gold → Cand (µm²) | ΔArea | LTP Gold → Cand | ΔLTP | Delay Gold → Cand (ps) | ΔDelay | 越界/静态审计 |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| `case1` | `barrel_shifter` | PASS | PASS | PASS | 45.752 → 43.624 | -4.65% | 5 → 5 | +0.00% | 213.25 → 214.26 | +0.47% | CLEAN |
| `case2` | `fp_rounding` | PASS | PASS | PASS | 115.178 → 104.272 | -9.47% | 12 → 7 | -41.67% | 781.59 → 450.90 | -42.31% | CLEAN |
| `case3` | `fixed_point_subtractor` | PASS | PASS | PASS | 518.966 → 518.966 | +0.00% | 32 → 32 | +0.00% | 995.16 → 995.16 | +0.00% | CLEAN |
| `case4` | `div_16bit` | PASS | PASS | PASS | 840.560 → 689.738 | -17.94% | 67 → 62 | -7.46% | 2775.26 → 2662.54 | -4.06% | CLEAN |
| `case5` | `verified_accu` | PASS | PASS | PASS | 172.634 → 172.634 | +0.00% | 10 → 10 | +0.00% | 361.95 → 361.95 | +0.00% | CLEAN |
| `case6` | `LIFObuffer` | PASS | PASS | PASS | 256.158 → 243.922 | -4.78% | 6 → 7 | +16.67% | 304.14 → 273.17 | -10.18% | CLEAN |
| `case7` | `verified_adder_64bit` | PASS | PASS | PASS | 2498.804 → 2052.988 | -17.84% | 18 → 10 | -44.44% | 581.70 → 440.24 | -24.32% | CLEAN |
| `case8` | `verified_radix2_div` | PASS | PASS | PASS | 445.018 → 439.166 | -1.32% | 11 → 12 | +9.09% | 476.51 → 455.56 | -4.40% | CLEAN |
