# B0 新鲜令牌和真实 SQLite 负控

沿已登记的四臂设计，实现每臂受签名约束的新鲜令牌和单一源码检查点。两个读取批次用原生产作业库创建真实 RUNNING 作业、开放尝试和租约，各自从独立进程提交变更。正序与反序均完成 11 项对照。取消、撤租、发布撤销、换票、错臂、错 owner、旧代、错误签名及两个 SQLite 换 inode 均在下一次检查拒绝。到期等号拒绝，等号前一纳秒通过。独立读回复核对上提交先于拒绝的单调时钟及留存的数据库记录。

在单独的无网挂载沙盒中，锚定的只读发布根通过，实际写操作返回 EROFS。增加真实可写子挂载后，同一锚定器拒绝。冻结源码的 CPython 3.12 检查点为 `VisualWorkerRuntime._validate_role_sources` 第 2249 行，CALL 及其三个缓存位偏移已核对。此预检尚未把新令牌检查连接到实际 MuJoCo worker。

首个预检启动没有设置私有 umask，测试钥匙的 0600 检查在创建作业前终止。原始错误保留。直接用原读函数核实了另一项夹具期望，单独撤租后 job 仍为 RUNNING，原读函数因无唯一活租约拒绝。经 Astra 两份限定计划，补齐启动前提并对齐该项断言，原业务读取和签发逻辑保留。私有归档保存 125 件文件与双批 SQLite 原件，签发私钥由本机独立保存。

本轮新增物理步、普通命令和云端调用均为零，正式 B0 为 0/480。实际 worker 内的撤销至保护停机和 A1 → B1 → B2 → A2 的完整配对仍待验证。

[公开复核回执](preflight.public.json) · [实跑预登记](plan.md) · [启动权限修订](../round-proposal-b0-fresh-arm-control-launch-umask-20261205/plan.md) · [撤租拒绝断言](../round-proposal-b0-fresh-arm-canonical-lease-refusal-20261205/plan.md)
