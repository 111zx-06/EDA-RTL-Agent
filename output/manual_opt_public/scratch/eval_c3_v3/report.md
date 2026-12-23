# 统一 Testbench 与口径评测报告（candidate）

- 总体裁决 (`overall_verdict`)：**`PASS`**
- TB 模式：`both`
- 工艺库：`/mnt/c/workspace/EDA/pdk/NangateOpenCellLibrary_typical.lib`
- 约束：`set_driving_cell BUF_X1; set_load 10`
- 综合命令：`synth -flatten -noabc; dfflibmap; abc -constr; opt_clean; stat; read_liberty + delete seq + ltp -noff`
- 形式化验证：`已启用 (--formal --eqy)`

| Case | Top | Verdict | Sim | Formal | Area Gold → Cand (µm²) | ΔArea | LTP Gold → Cand | ΔLTP | Delay Gold → Cand (ps) | ΔDelay | 越界/静态审计 |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| `case3` | `fixed_point_subtractor` | PASS | PASS | PASS | 518.966 → 446.614 | -13.94% | 32 → 15 | -53.12% | 995.16 → 669.56 | -32.72% | CLEAN |
