# B0 当前角色离线预检和待批探针登记

开发基线 `b59f0bed7aece3213c864a4e1cff6d1ba0d3ae9f`。上轮在 AssertionError: src/cloud_edge_robot_arm/vision/observations.py 首拒，零请求、零预扣。

1. 复核基线、父链及 SHA。先复读 settling 首拒，比较三角色整张键表和散列；相对11月26日快照只允许所列四处变化。再独立比较历史报告到本代的累积差异，保留原 capture/planner 换代；边缘表逐项仍须一致。审阅三文件历史 diff，包括显示/序列化、执行及跟踪行为；指纹相符只证实身份。

2. 隔离网络命名空间，禁止 socket 连接、真实 opener、模型服务/凭据查询和相机初始化。用原 source_fingerprints、read_role_config、_hash_sources 生成本代三张全表。独立复算每个源文件 SHA、键集合及角色归属。复核父计划13 pins、47件历史文件的路径长度和SHA，原 verify_role_probe_evidence 继续拒绝历史充作本代。原供应商、设置和两个不同图通道仅从登记配置及历史文件复核。

3. 冷读既有 selection 三件，核对120组各4周期、每周期120行、480唯一分配与结果逐行绑定、均 NOT_EXECUTED、零请求且未选周期。复核原分配摘要。生成全新 b0-preflight.public.json（独占创建），保留原 runner 消费字段 active_role_fingerprints、actual_cloud_requests=0、case_status_counts、assignment_file_sha256，明确 SOFTWARE_ONLY。由另一读取器据源文件及既有分配重建，拒绝旧表、单字段篡改和输入错配。

4. 冻结第二阶段同目录 registration/plan.json 后再测试加载。以 settling 父计划为模板，保留原13条来源约束（含旧公开收据），新增已独立读回的新公开收据路径和实测 SHA，current_preflight_public 指向新件；登记本轮计划SHA、三个当前源SHA及原脚本SHA。严禁预填将来哈希或让执行入口自签现状。使用原字节 probe_scope.py 及 run_paid_probe.py，隔离执行前者 preflight_inputs() 及复制自后者的完整角色表比较，不进入 execute()。真实输出 lexists 两端均须假。

5. 在新私有 fixture 目录分配独立 replay_output；用现行 _attempt、原四帧与四条历史响应，经原 parser/opener 替身重放四槽，独立比对四份请求原字节及响应、目标判定、顺序和拒绝重复/第五槽。历史角色对象仅为回放上下文。真实照片、深度、实例帧及历史 wire 均只在本机，fixture 账本单列。任何原始字节、命中或槽位差异保留首拒，停止登记，不改 golden 或重拍。

6. 登记通过只代表断网来源及历史兼容性。真实单组继续共用 current-source-01、原两锁、排他 startup 和先预扣的四槽（1 cold+3 warm，0补跑），原 gpt-6.1-sol、原 provider/route/settings；真实外发仍待明确授权。不得执行付费入口、启动硬件或新选周期。原文件只读。

## 四处角色差异

- cloud src/cloud_edge_robot_arm/vision/observations.py  `ba4084710e44ad6dfa4b1e94ab94a3e645e09839f600f5bc18628acb23fb60fc` → `42e3c2b6a00c1e48db15da8e79ccda4af72eb6a1262d000e68c674eaa5261b4a`
- device src/cloud_edge_robot_arm/vision/execution.py  `69f2c1b7dabc0106697eb656bff67da331d4b5386433ae62b9f4f9ff094189f0` → `3200406ed37d3b45ec094ed65cb9ea2f871de682dd7e5d889f057d2a41878d31`
- device src/cloud_edge_robot_arm/vision/observations.py  `ba4084710e44ad6dfa4b1e94ab94a3e645e09839f600f5bc18628acb23fb60fc` → `42e3c2b6a00c1e48db15da8e79ccda4af72eb6a1262d000e68c674eaa5261b4a`
- device src/cloud_edge_robot_arm/vision/tracking.py  `9c8cf00659dd3542d21f108df21a1880b3b540d07e9fd2fcd7ce020a1d6d876b` → `760da7138c4ea6c6b7dffbf585fb62dc9923d35b2b94c27a482b3c08cf5b0356`

## 输入 SHA256

- `artifacts/research/process/20261004-ced-development/astra-rounds/round-b0-settling-reader-rebinding-20261130/plan.json`  `5824a525621375611a7a29f35b2546ee6c5f21901a4746e6ae8a017eeb46b790`
- `artifacts/research/process/20261004-ced-development/astra-rounds/round-b0-settling-reader-rebinding-20261130/rejection.public.json`  `96a45b214d9a9f631b1beb990688272fb9913f3cb642523a9cfb087052b2bf09`
- `artifacts/research/process/20261004-ced-development/astra-rounds/round-b0-settling-reader-rebinding-20261130/check_registration.py`  `ac3a59377f2dc1879f82f012e7a0a1c1a5247e77bca5d7a1464c1b2c7c7efdca`
- `artifacts/research/process/20261004-ced-development/astra-rounds/round-b0-settling-reader-rebinding-20261130/probe_scope.py`  `c0c58522f19b919c64ced572408f8897b0c49a273898e4c8c330dbb8b0aee301`
- `artifacts/research/process/20261004-ced-development/astra-rounds/round-b0-settling-reader-rebinding-20261130/run_paid_probe.py`  `e477fd1a39ca12222cc12db6d36a1b3a3181da23475bcfe384de21280d85163f`
- `artifacts/research/process/20261004-ced-development/astra-rounds/round-b0-current-wire-role-preflight-20261126/preflight.py`  `05391eb12abe502f8676ff241baee7728b4e9e00e89eebb9f85e672bcd3f0eb7`
- `artifacts/research/process/20261004-ced-development/astra-rounds/round-b0-current-wire-role-preflight-20261126/plan.json`  `33e01fbfe19d60868bbcf0e8fc1bf594e7c34c9a59807d9d78d330357e15b9fd`
- `artifacts/research/process/20261004-ced-development/astra-rounds/round-b0-current-wire-role-preflight-20261126/b0-preflight.public.json`  `7279e99da619c6a4b3f4c72882f5846b67475941313c5198de878b3d1d529baf`
- `artifacts/research/process/20261004-ced-development/astra-rounds/round-b0-historical-wire-replay-20261126/plan.json`  `39332c05fe5ba52dfc6fdb319f5cece62d0e466ff66aeb9f3e96489449bc5933`
- `artifacts/research/process/20261004-ced-development/astra-rounds/round-b0-historical-wire-replay-20261126/replay_historical_wire.py`  `c69e5920b7a4e33fe21a715bd1ade8b5675827a4471ad200f81a2d40476aa5e1`
- `artifacts/research/process/20261004-ced-development/astra-rounds/round-b0-historical-wire-replay-20261126/verify_replay.py`  `5a07911e60822b0521ec3929301602f4a8f2a0845e3d0aa6f499d8c15162682c`
- `artifacts/research/process/20261004-ced-development/astra-rounds/round-b0-historical-wire-replay-20261126/wire-replay.public.json`  `68a4e58a8be2b515f68485fb34d23553b7e65f71f378a58c190ced359404cb15`
- `configs/research/ced_selection.yaml`  `a0ba392eb4e6b631c5f0f50838fb2bc17f1b53efae25ea204e2cada81ea2aba8`
- `cache/research/raw/20261126-b0-role-preflight/current-wire-01/selection/assignments.json`  `17908a2e3dbead3c6353434fa0a453f6556f743796584d9b8f240a57db8a103f`
- `cache/research/raw/20261126-b0-role-preflight/current-wire-01/selection/results.json`  `1f66ed025c69e461fed9df70ce82bee2ce940fdb58a251b2495b6d4d6e87db0c`
- `cache/research/raw/20261126-b0-role-preflight/current-wire-01/selection/summary.json`  `07eb82c9fd18fd03fefcf0d23c2ae3273088324d3f1418c4b5c8c386ff262812`
- `artifacts/research/process/20261004-ced-development/astra-rounds/round-b0-current-role-probe-20261126/run_registered_probe.py`  `4249dbd57d8f053e756d5ec0c286d20e08f40624f0e97bb31ebe6dd99334f3f6`
- `artifacts/research/process/20261004-ced-development/astra-rounds/round-p1-development-readiness-20261119/b0/nominal-role-probe-manifest.json`  `be308d48b2825a6706b9049bd5f818454e164a0111e9712526175e51f86c7ab0`
- `configs/research/ced_roles.yaml`  `a8c21a58b28d7850e5d577027409e4e1db18be659219f33c2ed029fc06479e47`
- `scripts/probe_rgbd_model.py`  `a6d8f61e6c278a2b06ae9a6abdcbb9d17dcee73666aa6735ee6ad0a6653dab94`
- `scripts/probe_rgbd_roles.py`  `36343558606df726e44301822b698e6c7213ad6f3bee1bfdba34ba72d29ad64a`
- `src/cloud_edge_robot_arm/model_control/service.py`  `4dfcc62648f5ed3c4096907621429dcd1f7879662d9ad0fa14060d05c1f5550e`
- `src/cloud_edge_robot_arm/research/freeze_evidence.py`  `8d47b59f52ff510adbe6190c37f6c04aa2b21593590b71b175f9f7dd2052cc51`
- `src/cloud_edge_robot_arm/vision/capture.py`  `12424f34802d1b08c32624c423e3f113760b26ad6302736df17e968b9216e5a7`
- `src/cloud_edge_robot_arm/vision/model_resolver.py`  `e75a94929529a4537a980e33fa4645285baee85aaec0b5597b426c347cd41e04`
- `src/cloud_edge_robot_arm/vision/planner.py`  `9b3146ba19ee01f55b7eb45d9d7e5cd6384d009695679a377e04a034fddb6781`
- `src/cloud_edge_robot_arm/vision/role_models.py`  `cfc28c29856be9cedcb0b8ca626d6e51e83cec8eaf2c0f637a03b71f757b81bf`
