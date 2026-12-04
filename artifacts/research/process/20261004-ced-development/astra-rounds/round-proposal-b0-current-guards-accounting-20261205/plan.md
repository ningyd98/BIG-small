# B0 当前 WAIT 守卫的独立分项实测

## 原结果与新问题

347.308 ms 是旧原生八步批次，预算 8/240 s=33.333 ms；来源 176.524、owner/lease 77.672、其他 guard 49.833 ms，三者全省仍余约 43.278 ms。不可将旧量当新耗时。旧实际 worker inventory 的 53 个路径都在 984583 的 597 项 source export 中，其中 17 项摘要不同（含 execution、worker_runtime、SQLite、backend）；后者是导出清单，不是每次 guard 读取 597 文件的证据。984583 真实 worker 为 MODEL_REQUEST_FAILED 正确停止，1 请求、0动作、267证据样本，未取得物理成功；根目录 cold-a/b 为四角色资格。现缺当代 cooperative checkpoint/取消取数与入口/出口及每步联合的互斥成本。旧 pending_claim 只测 active 与 owned_wait 等局部。先按函数及字段清点历史原件，若已有同 SHA、拓扑、负载和时序的全覆盖读回即引用，跳过重复执行。

## 可执行准备

未来单独私有无网无设备软件工作目录。git show/只读导出 fe46，逐项比对 import origins、984583 发布清单、实际 worker source hashes 与角色审批范围；按同版本真实 capture bytes 和深度/帧绑定验证可读。复用 measure_pending_claim.measure 的合法仓库/worker 工厂，独立创建 jobs/events SQLite、正常提交并取得有效 job/attempt/lease，在合法 fixture 内生成当前开发角色绑定（若使用当前真包需通过真实验证），用原 reserve_capture(initial=True)→complete_capture→reserve_plan 取得本实例 exact PLAN id。输入只读、仅新夹具允许写；历史库不得作为可写源，不手填行/时间/lease/claim，不延长原有效期或回填历史帧 UTC。若原帧已过期，只作为像素/深度来源，由软件 fixture 明示产生当时的 capture 时间和新身份；新帧只作软件计量。若不能从正常入口成立即终止。

## 调用边界与对照

A 无插桩 wall，B 粗粒度透明包裹原调用，独立新 SQLite 进程 AB/BA（每序一对），固定空闲 CPU、相同电源与路径深度；每臂3预热、至少12个独立有效八次回调批，临近原时限则另建正常短命 attempt，不跨 claim 拼批。固定无动作软件 step 驱动依次回放八个观察回调，明确零积分；调用原 _advance_wait_steps(8, checkpoint)、前后 check_active 和两次 assert_owned_plan_wait、monitor_physics_state→check_active、每步 checkpoint。用原 bounded_model_call/cooperative_wait 接线和真实 policy.cancelled 回调，local barrier 替代模型网络 callable，固定 pending 到第八回调后才允许 ready，分别验证 pre-acquire、post-acquire、pending delivery 阶段；记录实际 check_cancelled/check_deadline/inspect_ready 次数与调用点，不能把测试驱动称为完整原生 collect。原 observer thread 与 _wait_step_checkpoint 生命周期须真实建立/清除。若只能完成子入口，明确已测层级；不可外推完整 wall。校准当代 source 逐项 hash/读取数、配置投影、bootstrap 真实行/严格解码、lease/job/attempt SELECT 与连接、source 其他路径工作、cooperative cancellation、调用间隙；按嵌套栈计算互斥叶与未归属时间。记录 A/B 分布、全量原始时标、调用序列、批内/批间离散与透传开销；SQL/源路径细探针仅作另次计数控制，禁止把插桩成本当收益。

## 安全与决策

从独立连接真实撤销/取消、换源或 revision、错误/外来 claim、三硬安全、在第 k 个 checkpoint 触发 ready/timeout 分别验证既有拒绝/停止及不多推进；比较 payload 和数据库前后，区分 heartbeat 等真实异步更新。原 1:1、5/10/120 s 与硬安全不变。无 G3 renderer、无 seed 占用、零云/命令/原生积分。限各进程90 s、总15分钟、≤256 MiB 新输出，超限保留不完整。分别计算每个可避免部分在八次回调的乐观上限及距 33.333 ms 实际差额；只有两序均显示同一大项贡献超过一半且超出探针扰动，才称软件主因；如分散就报告分散。若显示重复 JSON/投影主导，下一候选限在单次调用已取得相同不可变行后复用纯解析，真实读、独立连接可见性、时间与来源内容核验保持；若退出/取消查询主导，下一候选先证明查询语义与外部撤销/换 inode 可见性等价。给出即使全部消除仍需承担的成本；若不足单项解决则停止微优化路线，提交具名联合瓶颈与剩余预算。此轮只对软件 guard 归因，不准入新物理 B0 或付费试次。

## 输入 SHA‑256

- `373658e31e06624ca77c0885c86c7a9ba78b6e67191cd56ec0d03f06144f397b`  `cache/research/proposal-all-tests-sol62-20261130/plan-wait-sol62-worker-984583/cold-a.json`
- `373658e31e06624ca77c0885c86c7a9ba78b6e67191cd56ec0d03f06144f397b`  `cache/research/proposal-all-tests-sol62-20261130/plan-wait-sol62-worker-984583/cold-b.json`
- `7c9b441635a95712985b0b1df7e26233f30e6719b8f519412dcc541e1c26104b`  `cache/research/proposal-all-tests-sol62-20261130/plan-wait-sol62-worker-984583/runtime-manifest.json`
- `9a683d97ce545c46442a169b0ca93556b070d60455e0e351678b7d8cc41aae7d`  `cache/research/proposal-all-tests-sol62-20261130/plan-wait-sol62-worker-984583/worker/source-hashes.json`
- `8f6ba52c52ae912633291dd53c609c7931618b58abafdf06e864b6d79bb6c8c7`  `cache/research/proposal-all-tests-sol62-20261130/plan-wait-sol62-worker-984583/worker.claim.json`
- `dfb5a7477399dc2ac6abf3b625ec78e86160caf4188c445026af373c1a70f9c4`  `cache/research/proposal-all-tests-sol62-20261130/plan-wait-sol62-worker-984583/worker/outcome.json`
- `d0fa03775f357108cf6cea90269c49492c248ee7bd8acc463ec2717213e74b83`  `cache/research/proposal-all-tests-sol62-20261130/plan-wait-sol62-worker-984583/worker/case/pilot-worker-source.json`
- `77b8bd15aa248cac2f7a627a1637c0cc9f90b13d4501b961f688b9504399e5d6`  `cache/research/proposal-all-tests-sol62-20261130/plan-wait-sol62-worker-984583/worker/case/frames/001/observation.json`
- `a832aa087e17ac65e5d9d23fc1b3c7301b83f4b5bcf5f64abb356f65835f43f8`  `cache/research/proposal-all-tests-sol62-20261130/plan-wait-sol62-worker-984583/worker/case/frames/001/depth.f32`
- `ca87b4ed63079fb0384f14672ac3fb3cc90a44e1a601811ff4902a5e48a1287b`  `cache/research/proposal-all-tests-sol62-20261130/plan-wait-sol62-worker-984583/worker/case/frames/001/rgb.png`
- `8284cdc15b6390b946f48e3572e7ec14e969a004ca5c990d4cc1d19e3ae54d8d`  `cache/research/proposal-all-tests-sol62-20261130/b0-sensor-frame-freeze-native-01/native/native-timing.json`
- `e72d814085c80648fa88d2c0b17a558140c7bef3a8a837f935d5738fdad1a9de`  `cache/research/proposal-all-tests-sol62-20261130/b0-sensor-frame-freeze-native-01/native/actual-worker-sources.json`
- `55b24952b5db7521a7b08776993bbd5e7bbf4e8ac75201c19f3beb23a91f0387`  `cache/research/proposal-all-tests-sol62-20261130/b0-wait-pending-projection-01/run-import02-a1/result.json`
- `5e3bc8a7b487b4e9263e9b60ddb0050cfcf85511a1eaf21320118fdeaa888621`  `cache/research/proposal-all-tests-sol62-20261130/b0-wait-pending-projection-01/run-import02-b1/result.json`
- `c1129f8e818fc4f7a86ec37b79120bad3c1c3bcaae8d3f8247253eeae576884b`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-source-fresh-read-20261202/measure_pending_claim.py`
- `4d76e24fae20550d86f6854711200847a9fe62799586e7b8382654461f288454`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-native-wait-eight-step-profile-20261202/run_wait_profile.py`
- `bcebe20f128d5ec13bfde17d48e6467a437ca675e7c02c3c12461887c0a53d61`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-realtime-check-admission-20261203/step-report.md`
- `b30b3fc3ca74065984b285b4956140cee3cbc071e76408e52fe6c6a27a9eed4b`  `git:fe46c8925a94808d13d1fe02d6b3f09fca366053:src/cloud_edge_robot_arm/vision/execution.py`
- `08f80709e63600fbea2de6f70fcc7e2acfcb44fc3ba3a21dc6234284f356e4e8`  `git:fe46c8925a94808d13d1fe02d6b3f09fca366053:src/cloud_edge_robot_arm/vision/request_control.py`
- `100bc8d81f7a77b2a78a465240a6f31d13b64b2df0baef623dc7bb5697512db7`  `git:fe46c8925a94808d13d1fe02d6b3f09fca366053:src/cloud_edge_robot_arm/vision/worker_runtime.py`
- `de95ed7cdf6b960e00598cde4b4a157ba7276040cd9d60980b5348b063ff359b`  `git:fe46c8925a94808d13d1fe02d6b3f09fca366053:src/cloud_edge_robot_arm/vision/worker_owner.py`
- `6ef1a4e97213d3c1821896cc154fa75aa26de7db2820e39d6b8489e6e09cbac7`  `git:fe46c8925a94808d13d1fe02d6b3f09fca366053:src/cloud_edge_robot_arm/repositories/event_autonomy/sqlite.py`
- `429e922859e951191243b2bf286bd63effc27c6d088f63cb758ed4003f986e9e`  `git:fe46c8925a94808d13d1fe02d6b3f09fca366053:src/cloud_edge_robot_arm/simulation_runtime/sqlite_repository.py`
- `494523dfc6995ab3c33565b1da615484b935e0ec4b01c64d13390d7ee84c410f`  `git:fe46c8925a94808d13d1fe02d6b3f09fca366053:src/cloud_edge_robot_arm/research/pilot_worker.py`
