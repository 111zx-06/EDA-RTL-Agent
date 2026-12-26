# RTL 自动优化 · 28 题跨组交流

直接用浏览器打开 index.html。页面内置逐题数据，无需联网或启动服务。选择某一行可看原始面积、端点最长路径、证明类型和首个差异。reference.md 为正文的文字版。

## 内容与使用范围

- rtl 目录下有 transfer_01 至 transfer_16 和 probe72_01 至 probe72_12 的原始单模块输入。两批题都曾用于 H7.4 开发，适合定位问题与回归测试。建议用独立新题评估泛化。
- manifest.csv 提供输入哈希和控制信号。T16 的时序题为 clk、rst 高有效，S12 的时序题为 clk、rst_n 低有效。以各源文件中的事件控制确定同步或异步行为。
- 包内没有候选答案、历史记录、API 密钥、优化器或第三方工具。随附脚本只调用本机工具。供两组课程交流使用，若要转发或提交外部模型，请另行确认相应授权。

## 复测自己生成的 RTL

Linux 环境下使用 Python 3、Yosys 0.33（含 ABC）、OpenSTA 2.0.17、Icarus Verilog 12.0。命令在本目录执行。将下面两个工具路径改为本地实际位置。工艺库可使用 V23P 仓库 pdk 下的同名文件，输入和库均会校验 SHA-256。

~~~bash
sha256sum -c SHA256SUMS
export LIBERTY=/path/to/EDA-RTL-Agent/pdk/NangateOpenCellLibrary_typical.lib
export OPENSTA=/path/to/sta
python3 check_one.py transfer_01 rtl/transfer_01.v
python3 check_one.py transfer_01 /path/to/your/transfer_01.v
~~~

第一次使用原件自检，A 流程应得到面积 400.596、最长路径 1222.851 ps、证明 IDENTICAL 和收益 0。第二次使用自行生成的单文件同名顶层实现，端口和参数保持一致。只运行可信、可综合、无外部依赖的代码。工具输出格式随版本变化，版本不兼容或工具超时需单列记录。

每次执行在 /tmp 下新建独立目录，首行打印地址。result.json 汇总结果，audit 下可查映射网表、端点、激励、形式证明和编译日志。运行结束后目录仍保留。脚本既不启动优化器也不调用模型，因此不能用于测算优化器的时间和 Token。

- A 为主映射，B 为敏感性分析。area 与 ps 的两个数依次为原件和候选。raw 表示未经功能判定的测量值，strict_g 才计入通过情况。核对时以相同网表和负载为准。
- 同字节输入直接判为原件。其他输入比较接口，运行 Icarus 差分以及组合 SAT 或时序 10 步有界检查。时序验证有深度限制，四态激励采用采样。这个便携脚本只执行首轮证明和差分，没有批量实验的超时复核、归纳检查和纯 X 复验。TIMEOUT 与 ERROR 需要单列，不应报成确定反例。
- 退出码 0 表示主流程有测量且功能通过。非零请查看结果和日志。失败、超时、未决、原件都保留在分母内并记零收益，有效负收益不截断。

## 数据字典

- data/cases.csv 为逐题明细。对照主跑只筛选 track 为 onlineH 和 onlineD 的记录，各 28 行。track 表示运行模式，其中 D 表示关闭模型的结构消融，onlineD 才是 V23P 默认 D 变体的在线测试。各辅助模式见正文。
- status 表示独立判定。internal 为各工程内部标签，proof 为独立形式证据。binary_diff、xz_diff 是不匹配观测次数，x_only_diff 是仅用 X 复查的次数。空白表示无记录或不适用。first_mismatch 里 stim 为复位在前、其余非时钟输入按接口顺序拼接的激励。
- A_orig 与 A_out 为原件和实际交付的外部测量。seq 是时序单元分项，ps 是最长到达时间，ABC_ps 供对照。area_pct、delay_pct 和 g 已按严格口径计分。defined_g 限二值输入并保留形式证据，safe_g 要求面积下降且不变慢，robust_g 要求两套映射和轻重载均满足正文标准，B_g 使用 B 流程，binSim_g 只供仿真诊断。
- tokens 为已有回执的输入加输出，reserved 为未确认的用量上界。wall_s 和 limit_s 以秒计。
- data/summary.csv 按运行模式和测试组统计。first28 为 T16 加 S12，不能再次和子组求和。多个模式可能复用同一次运行，禁止将各行成本累加为总消耗。
- data/paired.csv 为同题配对。H_minus_D 取 H7.4 减 V23P，boot_l 与 boot_h 是按题配对重采样的 95% 区间，exclude1_min 和 exclude1_max 为每次去掉一题后均值差的范围。该区间未校正题库偏向或模型多次采样波动。
