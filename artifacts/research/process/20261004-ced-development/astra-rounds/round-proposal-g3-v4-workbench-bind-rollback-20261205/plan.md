# Workbench 在线 v4 两阶段绑定修复

## 问题与证据

候选 bind_worker_source 在第一次 publication_guard 下设置 _raw_v4.registration，随后 bind_source 写 _identity；第二次真实租约读取和 owner 比对通过后才形成 _worker_source_metadata。raw_v4_source_bound 仅检查 _identity，_publish_raw_v4 未要求 worker-source.json。异常窗口可把未完成的 ONLINE_CED 绑定报告为已绑定。首次 half-bind-red 确实失败，但发生在更早的真实 assignment 与 reset scenario 对照，尚未触及第二读取；与 230 项已过的旧回归分开保全。

## 限定修改

保留原 v3 两次真实租约核对、原异常传播、任意时刻的真实停机及合法的不完整 v3 原件。ONLINE_CED 生成的 registration 和元数据先存在局部变量，第一阶段只保留旧 v3 所需信息；第二读取、owner 精确相等、metadata 完整构建之后才由原独占 recorder 一次提交 v4 完整绑定（prefer 单一不可变结果，最后设置）。任何提前返回/元数据异常均不能令 v4 已绑定；失败作业不得凭相同身份或缓存重试复活 registration。区分 SOFTWARE_ONLY 原注册路径。stop-return 记账及状态查询应使用同一绑定条件。封存在线 manifest 前再次要求完整绑定、当前 identity/registration/metadata 一致、实际 worker-source.json 被原 writer 写出且长度/摘要匹配文件和 originals 清单；缺件、错件、跨 attempt 或替换均拒绝且无已发布 manifest。拒绝不删 v3 原件，不把单个数据库锁描述为跨库事务。

## 验证

先修专用 test fixture，真实 seed、scenario、job manifest、observed reset 一致；真实第一读成功后仅第二次读取注入预定 lease 丢失，断言到达次数、故障身份及原异常；另测真实第二读返回不同 owner、metadata 构建中断。保留独立目标 RED（现候选 source_bound 错真），再改 recorder。正常退出/异常退出均检查 raw_v4_source_bound=false、v4 manifest 不存在、实际停机一次、旧 v3 可保留；成功双读应绑定、封存准确 worker-source SHA。另测无元数据/缺文件/同长篡改、SOFTWARE_ONLY 原件和幂等 flush。运行 .venv/bin/python -m pytest -q tests/test_workbench_raw_v4_source.py::test_lost_lease_during_binding_cannot_publish_online_graph，随后原 online-writer 230 项加本轮新增测试。保留每次 stdout/JUnit/exit、源码与夹具 SHA；新问题另记。此轮无网络、无付费、无新模拟或正式成果。

## 输入 SHA256

- `ca500fcebf11fff8199ec8fea7c300361e04b0f01e27271c0778fc89ad12c64c`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-g3-v4-workbench-live-source-20261205/plan.json`
- `e57f6635cb5cc3acebda2775d590d2b4cb3c47be5d46734ca0566e0b970574ef`  `/tmp/bigsmall-g3-v4-live.aWDESp/half-bind-red.stdout`
- `12373aeee925076a203d776cf000b9dbfe2faa7f90520f9cbb1a019a8e6844f7`  `/tmp/bigsmall-g3-v4-live.aWDESp/half-bind-red.xml`
- `f167c25a13a9f1485f80c5ab99e4177c0918668e1382a16986ccb0f0947dbb76`  `/tmp/bigsmall-g3-v4-live.aWDESp/online-writer-regression.stdout`
- `76fe44f237e87a176df54a8c8ffc6c3b06b05ea057fd1aab907671bfbdfc4af6`  `/tmp/bigsmall-g3-v4-live.aWDESp/runtime/src/cloud_edge_robot_arm/vision/raw_recorder_v3.py`
- `0643bb7e110431d3e023acb21d08583e48b8b25defe0c1e4402be9424ac4b770`  `/tmp/bigsmall-g3-v4-live.aWDESp/runtime/src/cloud_edge_robot_arm/research/raw_episode_v4.py`
- `283df3dd186d548512621a23e7e7df30f53443c64d902912640166d4b05f761e`  `/tmp/bigsmall-g3-v4-live.aWDESp/runtime/src/cloud_edge_robot_arm/research/workbench_v4_admission.py`
- `dac4ffe750bb967642b04e70d4a290582ee3ed43c2a5d8d57528dd1f0182951b`  `/tmp/bigsmall-g3-v4-live.aWDESp/runtime/src/cloud_edge_robot_arm/simulation_runtime/worker.py`
- `45420a92ebe8b88307adcfc676f21d3bc8aacb905fb5e00ca1002a3a2931b014`  `/tmp/bigsmall-g3-v4-live.aWDESp/runtime/tests/test_workbench_raw_v4_source.py`
