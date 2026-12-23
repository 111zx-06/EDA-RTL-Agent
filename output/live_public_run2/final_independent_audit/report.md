# 统一 Testbench 与口径评测报告（live_public_run2_audit）

- 总体裁决 (`overall_verdict`)：**`PASS`**
- TB 模式：`both`
- 工艺库：`/mnt/c/workspace/EDA/pdk/NangateOpenCellLibrary_typical.lib`
- 约束：`set_driving_cell BUF_X1; set_load 10`
- 综合命令：`synth -flatten -noabc; dfflibmap; abc -constr; opt_clean; stat; read_liberty + delete seq + ltp -noff`
- 形式化验证：`已启用 (--formal --eqy)`

| Case | Top | Verdict | Sim | Formal | Area Gold → Cand (µm²) | ΔArea | LTP Gold → Cand | ΔLTP | Delay Gold → Cand (ps) | ΔDelay | 越界/静态审计 |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| `case1` | `barrel_shifter` | PASS | PASS | PASS | 45.752 → 45.752 | +0.00% | 5 → 5 | +0.00% | 213.25 → 213.25 | +0.00% | CLEAN |
| `case2` | `fp_rounding` | PASS | PASS | PASS | 115.178 → 115.178 | +0.00% | 12 → 12 | +0.00% | 781.59 → 781.59 | +0.00% | CLEAN |
| `case3` | `fixed_point_subtractor` | PASS | PASS | PASS | 518.966 → 518.966 | +0.00% | 32 → 32 | +0.00% | 995.16 → 995.16 | +0.00% | CLEAN |
| `case4` | `div_16bit` | PASS | PASS | PASS | 840.560 → 840.560 | +0.00% | 67 → 67 | +0.00% | 2775.26 → 2775.26 | +0.00% | CLEAN |
| `case5` | `verified_accu` | PASS | PASS | PASS | 172.634 → 172.634 | +0.00% | 10 → 10 | +0.00% | 361.95 → 361.95 | +0.00% | CLEAN |
| `case6` | `LIFObuffer` | PASS | PASS | PASS | 256.158 → 256.158 | +0.00% | 6 → 6 | +0.00% | 304.14 → 304.14 | +0.00% | CLEAN |
| `case7` | `verified_adder_64bit` | PASS | PASS | PASS | 2498.804 → 2498.804 | +0.00% | 18 → 18 | +0.00% | 581.70 → 581.70 | +0.00% | CLEAN |
| `case8` | `verified_radix2_div` | PASS | PASS | PASS | 445.018 → 443.422 | -0.36% | 11 → 12 | +9.09% | 476.51 → 456.45 | -4.21% | CLEAN |
