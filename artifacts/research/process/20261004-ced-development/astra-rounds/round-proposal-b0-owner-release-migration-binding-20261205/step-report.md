# B0 私有候选核对迁移原行

私有候选固定生产初始化留下的全部有序迁移行。每次读取在同一个只读 SQLite 快照里核对版本与原 UTC 时间文本。正常作业的完整所有权收据仍与生产读取一致。

两个独立断网进程实际复测了三种数据库变更。删除版本 1、增加版本 2、改写版本 1 的合法时间文本，均触发候选拒绝。三个试次的 DDL 摘要始终不变。候选拒绝后，原测试迁移行保持变更后的字节值。两个执行均退出 0，两份反序读回逐字一致。修改只在私有诊断程序中，原生产初始化与读法保持。

修订后尚未重新计量。先前约 19.3 ms 的结果适用于修订前候选。未协调写者与文件换走再换回的边界仍存在，未取得生产准入或正式 B0 样本。

## 复现

基础软件作业及所有权读取进入 B0 同库只读对照的 `offline` 目录。将该目录的 `run_owner_cases.py` 与本轮候选 `probe_owner.py`、`schema_cases.py`，以及 DDL 轮次的 `launch_owner_cases.py` 放进同一个新的私有目录。使用原安装器和固定角色包运行启动器的 `--orders AB,BA`，再用本轮 `readback_schema_pair.py` 逐次读原 DDL 与修订轮的两个输出根。所有 SQLite 文件留在本机。

[本轮校验](verification.public.json) · [原始五组对照](../round-proposal-b0-owner-release-ddl-migration-controls-20261205/step-report.md) · [Astra 计划](plan.md)
