# G1 名义层原件读回接入正常研究报告

## 问题与原始失败

178836e 的 analyze_rgbd_research.py 仅接收 runs、protocol、output 和 software-only；analyze_research_runs 只从 T16 的 assignments、pools、records 构建指标，compute_research_metrics 无 nominal 原件来源。evaluate_goals 在软件分支仅用两个浮点数给 G1 判定，在正式分支统一 NOT_RUN。现有两份定位读回是针对冻结批次的离线脚本，未进入正常 CLI；旧 readback.py 在导入时执行并用 assert 校验，不能直接充当生产读回。预期 RED 为正常 CLI 不认识新增参数，以及无分母裸两数可触发软件 PASS。保留测试前后证据。

## 假设与限定

可在现有正常研究报告加入可选历史 G1 专区，并沿用冻结原件验证与既有纯算术评分规则。仅修改新建的窄范围读取模块、acceptance 报告组装、正常 CLI、必要的测试与本轮证据；仅在确有复用时调整 metrics。保留原 g1_status 数值边界助手及无参默认调用兼容性。既有 T16 源校验、默认退出码、全局 NOT_RUN 和正式计数不变。

## 执行前置

核对基线及 plan.json 全部输入 SHA。执行机须持有完整私有 originals-manifest、trials/claims 全集和原 scoring 两份盲读、索引和两份评分文件。按冻结根摘要逐项校验清单精确文件集合、长度、SHA，合计 919 项 487931885 字节；逐项核验两份封条、packet、评分产物、分配根与逐槽 allocation/claim。若需加载物理评价 helper，在登记中追加其冻结 SHA，与原评分来源清单交叉核对。正常读取须在优化模式仍执行检查；未知外部路径或目录穿越拒绝。无私有原件环境只能测试软件负控并说明真实验证欠缺。

## 步骤一：入口与输出

在现有 CLI 增加一个显式可选的本地历史来源根参数，在 analyze_research_runs 传递；从固定可信登记绑定公私根而非接受调用方自报可信摘要。将历史专区独立写入 stdout 所示 report.json 与 metrics.json，正常 CLI 即使 T16 前置不足仍能呈现可读的已核证历史结果。对请求了来源而证据无效的情况，给出结构化失败和非成功退出码，分开保存 T16 自身诊断；不允许回退到摘要伪装成功。未提供来源时维持原 T16 流程。裸两数仅可作为数值示例；软件报告缺来源、装配或合法分母时不得签发 G1 PASS。

## 步骤二：逐槽静态结局

沿用 g1_dual_batch_score.score_case 的冻结语义，逐项绑定四个不同 group×两个装配的唯一登记、slot、场景、seed、reset、episode、资产、尝试与 acquisition seal。核验 run、audit、commands、原生步、receipt、claim 与判分包。在线完成由八阶段顺序/准入、无 stop、lease 完成状态得出；独立物理结局由真实逐步样本复算 outcome 与登记提升/放稳 windows。joint 再要求在线完成、物理完成和原安全评估 SCOPED_NO_VIOLATION。分别列分子/已分配分母、每槽首停与原因；缺件给来源不足并保留分母，不得直接将缺件当物理失败。公开摘要只用作复算对照。

## 步骤三：定位盲读

基于既有离线逻辑重构可导入函数。逐槽重建帧索引与实际 RGB-D 档案、两份相同盲读的文件及采集章，核验 file_sha/checksum、唯一 frame、step、时钟、scene、episode、登记允许 ID 及有效深度选择。真值在盲读之后按步对齐。选中帧使用世界系工件中心加旋转后的半高计算顶面中心，以米计算有限欧氏误差，在全部有效逐帧误差上取线性 P90。保留所有拒绝、计数、单位与已采阶段。没有单独身份或深度判定的拒绝项、未达阶段的测量用 null 和理由，不反推缺失字段。每装配逐槽报告有效/采集总数、coverage、P90、超过 10 mm 帧数、拒绝分布。

## 对照与验收

真实正控须重得原单标 376/384、2.676 mm 和低位双标 386/394、2.765 mm（显示三位、内部对照未舍入值），762 个有效帧中超 10 mm 为 0。16 帧拒绝含未见登记标记 12、双码冲突 4。四个固定摆放每装配各 0/4 静态成功，保留每槽来源与结局。各自标明条件定位达到 ≤10 mm、静态成功率低于 90%，不合并成 778 个独立场景。开发抬升与软件夹具排除。T16 总体以及未实测阶段保持原状态，不增加正式接受数。

## 负控与验证

RED 后实施，针对正常 API 与 CLI 核对无参兼容、缺 T16 时的历史展示、非法来源显式失败。内存或小型合成夹具覆盖冒名装配/错槽、重复/漏停机槽、异源帧步、未登记 ID、盲包或独立评分错配、摘要无原件、拒绝帧被删、未完成在线但声明成功、物理或窗口失败仍宣告成功、软件裸两数。不得修改冻结原件。运行针对性回归与旧报告兼容检查。最多一趟完整真实离线 CLI 读回及一趟独立进程只读核算，比较逐槽/逐装配结果与冻结报告并保留规范化摘要。软件测试可用临时合成输入，不重复消耗真实全集。

## 停止与交付

输入不匹配、缺件、物理或身份语义无法绑定时拒绝相应来源；新根因、范围扩大、计划外失败须先留证并另立 Astra 计划。交付两个正常报告文件的可复核输出、源清单/摘要、测试结果与步骤报告；大体量原件仍本地封存。新增正式试次、独立评分试次、现场采图、积分、原生重跑、硬件、模型及外部调用均为零。此次复算历史评价不构成新试次。

## 已复核输入 SHA256

- artifacts/research/process/20261004-ced-development/astra-rounds/round-g1-formal-paired-20261124/trial-allocation.public.json  `5888fad03b9e2572d58dce0c60ae07ef17783276fa9148c221231003ea1aa7b4`
- artifacts/research/process/20261004-ced-development/astra-rounds/round-g1-formal-paired-20261124/paired-results.public.json  `7f05887dc6a711d32862c9cd8c5e17810ba246c1527a3f372abd0b0c5eca75ff`
- artifacts/research/process/20261004-ced-development/astra-rounds/round-g1-formal-paired-20261124/live-visibility.public.json  `d82b077f964edca8271faa438d886fdfeea32f44b0e0e3c3124550c991ab36ee`
- artifacts/research/process/20261004-ced-development/astra-rounds/round-g1-formal-paired-20261124/evidence-verification.public.json  `df763d7a62bf6ef1ad5196cb108457bb8957fa6929a99364653729e5d20d80df`
- artifacts/research/process/20261004-ced-development/astra-rounds/round-g1-formal-paired-20261124/scoring-verification.public.json  `009b8f6af68712cc7de003292f2ae343c47e05faf994edcfbef238a83b62cbbf`
- docs/开题报告_集成电路工程_20261024.md  `183c7e64aca750a3f9f4626e29721e4676dd69ebc12c81e02a6d822f915c726c`
- scripts/graduation/g1_dual_batch_score.py  `24384ffc6df1423d76a2f4b3d4a93e73c485d87c4d90ffc433a07ad4151c4e0c`
- experiments/results/g1-formal-paired-20261124/originals-manifest.json  `642b48f85b742cbc76994c069bfeaf8f02a6caa219c9802bd93ca2895b347490`
- artifacts/research/process/20261004-ced-development/astra-rounds/round-g1-paired-localization-readback-20261129/readback.py  `fd1496cca262fca52a8210a112596f6be232545a9e796e8542472b45d591e939`
- artifacts/research/process/20261004-ced-development/astra-rounds/round-g1-paired-localization-readback-20261129/result.public.json  `94cb201e4f9a99420c10c31b01eed3c260da7adb60ab7b6010db5fc6bc0bc373`
- artifacts/research/process/20261004-ced-development/astra-rounds/round-g1-localization-scope-readback-20261129/read_errors.py  `054101b667f79737ccc56d2ecfddceb27343b5e402df7d39c1e7816494cdb803`
- artifacts/research/process/20261004-ced-development/astra-rounds/round-g1-localization-scope-readback-20261129/result.public.json  `d04005d88b438288c3cc0f53e1adb7d867f59a20a482ffc6055063b05ed6451b`
- artifacts/research/process/20261004-ced-development/astra-rounds/round-g1-formal-paired-20261124/trial-acquisition.public.json  `469c79b0a040f99ed6f3687e8a7bf5b9ceebfeb7938ea3f1214b817c3f3e5e50`
- scripts/analyze_rgbd_research.py  `d2be1ac7dfc80f383eb4eaa9005376934aa178a927b9c4417e4da6837387566d`
- src/cloud_edge_robot_arm/research/acceptance.py  `5a7483b2898bd3a9640a95683de5724610f45bc4fc078bb4cea69a0e54854d89`
- src/cloud_edge_robot_arm/research/metrics.py  `c91ed03513f74983fe55f9349ab30945f9c4e22af08762b68a5e86004feee523`
- tests/test_research_acceptance.py  `69f808a5b96d1bc2d865fb4307327751d02f973ec150c3d69d916bf9db193279`
