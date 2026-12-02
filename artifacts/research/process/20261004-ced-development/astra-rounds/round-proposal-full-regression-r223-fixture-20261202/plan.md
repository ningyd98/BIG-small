# R223 公共写入竞态的两个输出目录

gpt-6.2-astra · 仅计划

1. 原 standard-04 为165 passed/9 failed，共174节点。R223 的资源报告在 finally 读 BIGSMALL_R223_RESOURCE_ROOT，可能遮住原始 case 路径的错误；CASE_ROOT 也在246和313行读取。两目录必须预建、非符号链接、彼此不同，每个 node 以 sha256(nodeid).json 独占写入。Nov30 历史 JUnit、verification.public 和 step-report 已记录原模块9/9、两类回执与恢复/清理。05–07 的原 terminal 均为0，保留当前波次。

2. 新 sibling current-5191-full-regression-r223-fixture-01，沿用当前被验证 bwrap --unshare-net 仅 lo、拒绝付费/外网/真机、同仓库根/解释器/审计和 renderer 双锁、仓外 TMP、独立空 vault。仅给目标片设置 BIGSMALL_R223_RESOURCE_ROOT 和 BIGSMALL_R223_CASE_ROOT，分别指向本次新建0700空 resources 和 cases。启动前拒绝重用、软链和相同 inode；不引用历史输出目录。保留当前原始缺变量 RED。运行原模块9项及整个 standard-04 原 selectors，两次各自独立 stage 和 basetemp，不改源码、并发屏障、断言或 other-shard 环境。

3. 独立 cold reader 比较9个 exact nodeid、JUnit 和每个 node 的两份 SHA 命名原报告，9+9文件无多无少，逐节点检查断言完成、observers_restored、cleanup_errors为空、exit_exception 及 mode/backend/second_connection 的真实业务判定。模块9/9、原片174/174，原165保持通过；任何真实业务失败需按原始 cause 单列。只以完整片 successor 替换覆盖索引，保留原04失败及05–07终态和整个5191运行。

4. 静态盘点只读：由当前5191 nodeids 提取319个实际收集的 test 模块，对 AST 的 Load 上下文 os.environ[...] 枚举得5个字面键、7个读取位置，逐个列于 JSON。除两个 R223 外有上轮 R413_STAGE_DIR 及 operational runtime 的 BIGSMALL_R158_LEGACY_GOLDENS 和 BIGSMALL_R158_COMMAND。后两者含读取既有 golden 和合法 phase 断言，不能用空文件或自造值。本轮只记录观察，不给其它模块注入任何环境变量。该静态结果限直接下标，间接 helper、动态 getattr、getenv/.get、子进程和可选参数不在其证明范围。

逐处静态读取、319个模块与证据 SHA256 见 [plan.json](plan.json)。
