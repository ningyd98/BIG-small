# 指定训练作业的启动租约

原 acquire_lease 只按 backend/优先级选取，poll_once 获取后即进入 attempt。尚无指定训练启动事务。

仅本地临时测试库；禁止真实 fit 作业库、分配、attempt、B03、复位、积分、曝光、硬件。

1. 读取两槽真实 prepare handoff，绑定父 SHA、run/task/plan 与槽。
2. 在原 SQLite 取租约事务中加入明确目标选择，普通队列继续按优先级选择。训练 worker 到取得租约为止。
3. 隔离临时库验证高优先级旁项、两 worker 竞争同槽、跨槽、过期、异常释放及重试。核对 job 与 lease 状态和零 attempt。
4. 独立读取测试库及冻结输入，保留所有失败；签名资格另查同次 RUNNING attempt 和源帧。

基线 0571735bd137b01c2ce6b34263e764b4ddb94e32。执行前逐文件核对下列 SHA256。

- src/cloud_edge_robot_arm/simulation_runtime/sqlite_repository.py  7d88d90290e7c227b94a8053ea2a9adef9bb4d0862d27668061a25e66bf5093b
- src/cloud_edge_robot_arm/simulation_runtime/worker.py  35844661596f08b704ee4b5a04a16c487f2d708e8283918e4353208e318b433e
- scripts/graduation/g1_training_task_factory.py  dced84536d9182064e14bed5dbb7a07422ebad71cca328be73d9b6cd79a405b0
- scripts/graduation/g1_training_startup_protocol.py  c95d316d98ed9ae6205e8c99cff229be4ea5f731ebf0380e8cef4740bb61d816
- experiments/results/g1-training-unified-runtime-20261130/startup-protocols/train-supervised-fit/fit-a/protocol.json  c195a495d2a09e6cc18ec6f8f2449c2a8cf1ac0f0e8c740c5d128e2d8ee1bcc1
- experiments/results/g1-training-unified-runtime-20261130/startup-protocols/train-supervised-fit/fit-b/protocol.json  f8046ca0e20ae448cf1cdf5c4e6c1fc0d654261b13c24d234a93f20f0f46b93d
- experiments/results/g1-training-unified-runtime-20261130/startup-protocols/train-supervised-fit/index.json  f073ff2124d0c0f0b116540d6c099a31b581720e468348f82caeff1555481125
