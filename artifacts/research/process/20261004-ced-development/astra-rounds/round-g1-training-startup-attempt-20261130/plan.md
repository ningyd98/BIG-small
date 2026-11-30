# 开发训练启动 attempt 事务

上一轮 LEASED/attempt 0 被真实 check_component_lease 的 RUNNING/open attempt 要求拒绝。

只允许明确隔离的本地软件测试 attempt；不授权真实 fit、动作、B03、评分或现场签名。

复核两份只读开发训练协议及 scope，使用分域测试身份和临时 SQLite。
在实际 worker 和仓库上复用 fenced CAS、attempt 表与关闭过程。以事务实际验证断点回滚、并发、过期、明确重试语义。
由真实 check_component_lease 读回 RUNNING 及开放 attempt，检查关闭、错误编号、过期时拒绝。普通选择行为回归，独立只读检查终态。

- artifacts/research/process/20261004-ced-development/astra-rounds/round-g1-training-targeted-startup-lease-20261130/receipts.sha256  5aeee9a21a66f5a23ebb9cdd379615b6c284359766b163a8e37bd4e6b37815b0
- scripts/graduation/g1_training_startup_transaction.py  3527896250befae1c9c56ab47c82699521e7c8f34b2c905385fb839c157085d4
- src/cloud_edge_robot_arm/research/sol_molmo_components.py  572c767dc594decc409fc7ccf041f1a91661877ec4ada4175940fbd949e0539f
- src/cloud_edge_robot_arm/simulation_runtime/worker.py  ac8da399d271a1b3b4c7048cd25ef4a8f693ae9723c7480531d644daeebd005a
- src/cloud_edge_robot_arm/simulation_runtime/sqlite_repository.py  28224eff7ad2c119015cbe0e55fe00c43d667f229f961a194b81583e9fb772ab
- src/cloud_edge_robot_arm/vision/worker_owner.py  b47f799aa800746dd623047a76e3a50c876b7296018dd82579210ba21d2b0382
