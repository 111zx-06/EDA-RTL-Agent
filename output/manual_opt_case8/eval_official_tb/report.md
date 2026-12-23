# 统一 Testbench 与口径评测报告（manual_opt_case8_official_tb）

- TB 模式：`official`
- 工艺库：`/mnt/c/workspace/EDA/pdk/NangateOpenCellLibrary_typical.lib`
- 约束：`set_driving_cell BUF_X1; set_load 10`
- 综合命令：`synth -flatten -noabc; dfflibmap; abc -constr; opt_clean; stat; ltp -noff`
- 形式化验证：`未启用 (加 --formal 开启)`

| Case | Top | Sim | Formal | Area Gold → Cand (µm²) | ΔArea | LTP Gold → Cand | ΔLTP | Delay Gold → Cand (ps) | ΔDelay | 越界/静态审计 |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| `case8` | `verified_radix2_div` | PASS | N/A | 445.018 → 418.152 | -6.04% | 11 → 12 | +9.09% | 476.51 → 419.41 | -11.98% | CLEAN |
