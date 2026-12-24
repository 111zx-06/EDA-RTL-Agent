# ABC 关键路径与 RTL 源码的关联核查

本次只读分析使用 [v2.3 第 1 组公开基线](../output/v23_live_paired/public/1/V23) 的 gold.log、gold_mapped.json、gold_pre_techmap.json。八份公开 RTL 与生成日志时的冻结版本逐一核对，文件哈希一致。没有重新综合或修改优化流程。

| 设计 | ABC 起点 | 逻辑终点 | 门数 | 匹配的门级路径数 | RTLIL 候选单元数 |
|---|---|---|---:|---:|---:|
| [case1](#case1) | `ctrl[2]` | `ins_00.out` | 4 | 2 | 7 |
| [case2](#case2) | `rnd_mode_i[0]` | `abs_rounded_o[23]` | 11 | 1 | 9 |
| [case3](#case3) | `a[2]` | `c[31]` | 30 | 1 | 23 |
| [case4](#case4) | `B[1]` | `odd[7]` | 63 | 1 | 29 |
| [case5](#case5) | `data_in[1]` | `data_out[7].D` | 10 | 1 | 3 |
| [case6](#case6) | `SP[1]` | `stack_mem[0][3].D` | 5 | 1 | 39 |
| [case7](#case7) | `b3_ff2[0]` | `s3[15].D` | 18 | 1 | 3 |
| [case8](#case8) | `SR[9]` | `REMAINER[1].D` / `SR[9].D` | 11 | 1 | 6 |

## 统计口径

1. 在映射网表内，用 ABC 起止名称和位号确定两端。若匿名终点连接触发器 D，通过同一触发器的 Q 找寄存器名与位号，再去映射前网表查该位原始 D。两份 JSON 的连线编号各自独立。
2. 从起点开始，按日志中的完整单元类型序列逐级扩展。每步对同一输出位累计匹配路径数，只读取最后到达终点的计数。本库这批组合单元的输出脚为 Z 或 ZN。其他库需要从库定义解析引脚方向。匹配计数基于拓扑，未做路径可激活性证明。
3. 在映射前的单元图上，保留起点可达且能到达终点的组合边，将这些边所属的单元去重。MUX 的数据按位对应、选择端影响各位，加减法第 k 位考虑第 0 到 k 位的进借位依赖，比较和归约保留相关输入。触发器断开，禁止跨周期遍历。这是本批算子上的保守结构分析。
4. 读取候选单元的 `attributes.src` 并保留多个位置。以下位置去掉了文件前缀，同类型、同位置的多实例合并显示。门级匹配和 RTLIL 追踪通过端点关联，未把门延迟逐个归给源码行。

## 如何理解结果

- case1 的两条匹配路径在映射网表内分别是 12 → 29 → 33 → 39 → 13 和 12 → 29 → 38 → 39 → 13。它们的门型序列相同。第 44 行是共享模块定义，修改前还要核对实例位置，例如 `ins_00` 的 `$scopeinfo.cell_src` 指向第 36 行。
- case5 的匿名终点对应映射后 D 位 98、Q 位 21，即 `data_out[7]`。映射前对应的 `$adff` 的 D[7] 是位 82。反向经两级 MUX 到达第 57 行加法，原始数据直通分支的第 7 位不依赖 `data_in[1]`。
- case8 的两个名称指向同一个寄存器位，起点是本周期 Q，终点是下一次写入的 D。别名去重时仍应区分 D 与 Q。

以下为本次核查的证据清单。候选单元的排列顺序不表示时间先后。每题链接均指向原始文件。

## case1

[源码](../benchmarks/public/case1/rtl.v) · [ABC 日志](../output/v23_live_paired/public/1/V23/case1/baseline_synth/gold.log) · [映射网表](../output/v23_live_paired/public/1/V23/case1/baseline_synth/gold_mapped.json) · [映射前结构](../output/v23_live_paired/public/1/V23/case1/baseline_synth/gold_pre_techmap.json)

- ABC 终点名称为 `ins_00.out`。
- 映射后从位 12 到位 13，映射前从位 12 到位 13。

```text
BUF_X4 → MUX2_X1 → MUX2_X2 → MUX2_X2

$mux 44.12-44.25  × 7
```

## case2

[源码](../benchmarks/public/case2/rtl.v) · [ABC 日志](../output/v23_live_paired/public/1/V23/case2/baseline_synth/gold.log) · [映射网表](../output/v23_live_paired/public/1/V23/case2/baseline_synth/gold_mapped.json) · [映射前结构](../output/v23_live_paired/public/1/V23/case2/baseline_synth/gold_pre_techmap.json)

- ABC 终点名称为 `abs_rounded_o[23]`。
- 映射后从位 29 到位 56，映射前从位 29 到位 56。

```text
XNOR2_X1 → OAI33_X1 → NAND4_X2 → NOR4_X4 → NAND4_X4 → NOR4_X4 →
NAND4_X4 → NOR4_X4 → NAND4_X4 → NOR3_X4 → XOR2_X2

$logic_not 23.26-23.26|23.9-36.16  × 2
$eq 33.67-33.67|23.9-36.16
$eq 32.66-32.66|23.9-36.16
$eq 31.38-31.38|23.9-36.16
$eq 30.24-30.24|23.9-36.16
$mux 23.26-23.26|23.9-36.16
$pmux 33.67-33.67|23.9-36.16
$add 39.28-39.50
```

## case3

[源码](../benchmarks/public/case3/rtl.v) · [ABC 日志](../output/v23_live_paired/public/1/V23/case3/baseline_synth/gold.log) · [映射网表](../output/v23_live_paired/public/1/V23/case3/baseline_synth/gold_mapped.json) · [映射前结构](../output/v23_live_paired/public/1/V23/case3/baseline_synth/gold_pre_techmap.json)

- ABC 终点名称为 `c[31]`。
- 映射后从位 4 到位 97，映射前从位 4 到位 97。

```text
XOR2_X2 → AOI21_X4 → OAI21_X4 → AOI21_X4 → AOI211_X2 → OR2_X4 →
OAI21_X4 → OAI21_X4 → OAI211_X4 → AOI21_X4 → AOI21_X4 → OAI21_X4 →
OAI211_X4 → AOI21_X4 → AOI21_X4 → OAI21_X4 → OAI211_X4 → AOI21_X4 →
AOI21_X4 → OAI21_X4 → OAI211_X4 → NAND3_X2 → NAND3_X2 → AOI21_X4 →
AOI21_X4 → OAI21_X4 → XOR2_X2 → NAND4_X2 → NOR4_X2 → AOI21_X2

$gt 25.7-25.26
$add 30.17-30.36
$gt 38.7-38.26
$add 39.17-39.36
$mux 25.7-25.26|25.3-35.7  × 2
$logic_not 31.8-31.23
$mux 38.7-38.26|38.3-48.7  × 2
$logic_not 40.8-40.23
$mux 24.10-24.36|24.7-49.6  × 5
$mux 31.8-31.23|31.4-34.18
$mux 40.8-40.23|40.4-43.18
$mux 17.5-17.21|17.2-49.6  × 6
```

## case4

[源码](../benchmarks/public/case4/rtl.v) · [ABC 日志](../output/v23_live_paired/public/1/V23/case4/baseline_synth/gold.log) · [映射网表](../output/v23_live_paired/public/1/V23/case4/baseline_synth/gold_mapped.json) · [映射前结构](../output/v23_live_paired/public/1/V23/case4/baseline_synth/gold_pre_techmap.json)

- ABC 终点名称为 `odd[7]`。
- 映射后从位 19 到位 42，映射前从位 19 到位 49。

```text
BUF_X4 → XOR2_X2 → AOI21_X1 → OAI21_X2 → AOI21_X2 → OAI21_X2 →
AOI21_X2 → OR2_X2 → AOI221_X2 → NOR2_X4 → MUX2_X1 → OR2_X1 →
AOI21_X1 → OAI21_X1 → AOI211_X2 → OAI22_X2 → NAND2_X2 → MUX2_X1 →
OAI221_X1 → AOI22_X1 → OAI211_X1 → AOI221_X2 → NOR3_X1 → NOR3_X1 →
OAI221_X1 → AOI222_X1 → OAI21_X1 → AOI21_X4 → NOR3_X1 → NOR3_X2 →
OAI221_X1 → AOI22_X1 → OAI211_X1 → AOI22_X1 → OAI22_X2 → NAND2_X4 →
MUX2_X1 → AOI221_X1 → OAI21_X1 → AOI21_X1 → OAI211_X1 → AOI21_X2 →
OAI21_X1 → NAND3_X1 → AOI221_X1 → OAI21_X1 → AOI221_X2 → OAI21_X1 →
AOI21_X2 → NOR2_X2 → MUX2_X1 → OAI22_X1 → AOI221_X2 → OAI21_X4 →
NAND3_X4 → MUX2_X2 → NOR2_X2 → AOI211_X1 → OAI33_X1 → AOI21_X1 →
OAI21_X1 → XNOR2_X1 → AOI211_X2

$lt 56.28-56.57
$sub 56.64-56.93
$lt 58.19-58.56
$sub 60.50-60.87
$lt 62.19-62.56
$sub 64.50-64.87
$lt 66.19-66.56
$sub 68.50-68.87
$lt 70.19-70.56
$sub 72.50-72.87
$lt 74.19-74.56
$sub 76.50-76.87
$lt 78.19-78.56
$sub 80.50-80.87
$lt 82.19-82.56
$sub 84.50-84.87
$lt 86.19-86.56
$sub 88.55-88.92
$reduce_bool 89.25-89.42
$mux 56.26-56.117
$mux 60.26-60.117
$mux 64.26-64.117
$mux 68.26-68.117
$mux 72.26-72.117
$mux 76.26-76.117
$mux 80.26-80.117
$mux 84.26-84.117
$mux 88.31-88.122
$mux 50.19-50.76
```

## case5

[源码](../benchmarks/public/case5/rtl.v) · [ABC 日志](../output/v23_live_paired/public/1/V23/case5/baseline_synth/gold.log) · [映射网表](../output/v23_live_paired/public/1/V23/case5/baseline_synth/gold_mapped.json) · [映射前结构](../output/v23_live_paired/public/1/V23/case5/baseline_synth/gold_pre_techmap.json)

- ABC 终点名称为 `$auto$rtlil.cc:3445:MuxGate$332`。
- 映射后从位 5 到位 98，映射前从位 5 到位 82。

```text
NOR2_X2 → OAI21_X2 → AOI21_X4 → AOI211_X2 → OAI21_X2 → AND2_X4 →
OAI21_X2 → XOR2_X1 → MUX2_X2 → MUX2_X2

$add 57.23-57.41
$mux 56.16-56.23|56.12-58.10
$mux 53.16-53.37|53.12-58.10
```

## case6

[源码](../benchmarks/public/case6/rtl.v) · [ABC 日志](../output/v23_live_paired/public/1/V23/case6/baseline_synth/gold.log) · [映射网表](../output/v23_live_paired/public/1/V23/case6/baseline_synth/gold_mapped.json) · [映射前结构](../output/v23_live_paired/public/1/V23/case6/baseline_synth/gold_pre_techmap.json)

- ABC 终点名称为 `$auto$rtlil.cc:3445:MuxGate$1462`。
- 映射后从位 82 到位 90，映射前从位 17 到位 170。

```text
BUF_X4 → NOR3_X4 → NOR3_X4 → AOI221_X2 → MUX2_X1

$reduce_bool 28.24-28.34
$sub 33.26-33.35
$eq 39.21-39.38  × 3
$logic_not 39.21-39.38
$mux 28.24-28.34
$eq 36.21-36.43  × 3
$logic_not 36.21-36.43
$pmux 39.21-39.38
$not 32.21-32.33
$pmux 36.21-36.43
$mux 37.30-37.57|37.26-45.20  × 2
$logic_and 32.21-32.47
$mux 32.21-32.47|32.17-45.20  × 4
$mux 27.26-27.34|27.22-48.16  × 5
$mux 20.17-20.25|20.13-48.16  × 6
$mux 17.13-17.20|17.9-49.12  × 7
```

## case7

[源码](../benchmarks/public/case7/rtl.v) · [ABC 日志](../output/v23_live_paired/public/1/V23/case7/baseline_synth/gold.log) · [映射网表](../output/v23_live_paired/public/1/V23/case7/baseline_synth/gold_mapped.json) · [映射前结构](../output/v23_live_paired/public/1/V23/case7/baseline_synth/gold_pre_techmap.json)

- ABC 终点名称为 `$auto$rtlil.cc:3445:MuxGate$1605`。
- 映射后从位 396 到位 441，映射前从位 299 到位 613。

```text
XOR2_X2 → AOI21_X4 → OAI21_X4 → AOI21_X4 → OAI21_X4 → AOI21_X4 →
OAI21_X4 → AOI21_X4 → AOI211_X2 → OAI21_X4 → AOI21_X4 → AOI21_X4 →
AOI21_X4 → AOI21_X4 → AOI211_X2 → AOI21_X2 → XNOR2_X1 → MUX2_X2

$add 171.21-171.36
$add 171.21-171.41
$mux 170.14-170.20|170.10-176.8
```

## case8

[源码](../benchmarks/public/case8/rtl.v) · [ABC 日志](../output/v23_live_paired/public/1/V23/case8/baseline_synth/gold.log) · [映射网表](../output/v23_live_paired/public/1/V23/case8/baseline_synth/gold_mapped.json) · [映射前结构](../output/v23_live_paired/public/1/V23/case8/baseline_synth/gold_pre_techmap.json)

- ABC 终点名称为 `$auto$rtlil.cc:3445:MuxGate$1157`。
- 映射后从位 100 到位 152，映射前从位 84 到位 258。

```text
XNOR2_X2 → OAI21_X4 → AOI221_X2 → OR3_X4 → AOI21_X4 → OAI21_X2 →
AOI21_X4 → OAI21_X4 → MUX2_X1 → OAI222_X1 → AND2_X2

$add 35.30-35.59
$mux 37.25-37.58
$mux 60.17-60.26|60.14-73.12
$mux 61.16-61.22|61.13-72.16
$mux 50.17-50.52|50.14-73.12
$mux 42.12-42.15|42.9-73.12
```
