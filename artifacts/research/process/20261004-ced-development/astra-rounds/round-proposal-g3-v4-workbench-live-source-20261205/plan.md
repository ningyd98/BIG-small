# Workbench 在线 v4 源登记与一次真实 Sol PLAN

## 基线和目的

0524 已真实证明离线 SOFTWARE_ONLY 转换，38 份原件，v3 INVALID；0522 已证明当前一类 Workbench 真实角色/两份 SQLite/单次请求/安全停机，但该历史运行没有 v4。目标是用新登记真实 ONLINE_CED Capture-only 作业，取得一个新的 Sol PLAN 及新 v4 原图。基线候选来自 3cee91ba 的工作副本，正式实施前必须核交付 commit、本地与远端及下列候选生产文件一致；任何产品字节差异先解释。独立冻结本轮实现后最终 commit、配置和 hash，再开始角色资格。 已在交付裸库逐字核对新 commit aa5eb5ac5301e413f950516cdd61cb31530367d2 的 16 个候选/入口/配置源，全部匹配；远端同步沿交付要求另验。

## 生产入口和登记

只接 SimulationWorker 正常执行、S01_NORMAL_STATIC / PCSC / RGBD / VISION_CLOSED_LOOP + OPENCV + CAPTURE_ONLY_V1 + ORIGINAL_FRAME_10S_V1。在白名单参数内增加显式 v4 版本与一次性登记 nonce（持久且包含在 normalized_config、manifest、reproducibility_hash）。任一 draft/当前行/manifest 声明就严格逐项比对；错误或声明丢失早拒。外部私有 prereg 单独冻结源 generation、seed、角色配置、场景/配置/真实默认 scene.xml、公用预期 nonce；排除循环自引用。由真实 validate/create_run 的 queued receipt 补上实际 job/run/assignment，claim 后在 publication_guard 下从唯一已打开 attempt 与活 lease 算 attempt_id，直接复用 bind_worker_source 的 assignment 和 attempt_source 规范化逻辑。禁止仿造 episode_id 或预造租约，后续用被观察 reset 的真实 ID 终绑定。保持默认 Workbench 及 pilot_worker 无声明原路径。

## 生命周期与执行接线

worker.py 在构建 MuJoCoPhysicsBackend 前选受限 ONLINE_CED 见证配置，原 runtime_source 的 required_sources 加入 v4 代码和必要的生产入口。真实顺序 INITIALIZE→ATTACH→RESET→SEAL→DETACH→SHUTDOWN，诊断软件另保原 WARMUP_RESET 顺序。原 observer 在 reset 前安装，不添加 warmup、时钟采样或真实 stop 前读。若 registration 的 owner 标识要在 reset 后才齐，则 recorder 先接不可变 prereg 与一次性待绑定句柄，在 bind_worker_source 中由实际 lease + reset 唯一封结；禁止无绑定发布。实际 owner 线程、fault 计数及原生 mutation evidence 必须与上轮等强，审 worker 回调及可能线程，若不能证明封存窗口单后端 writer，保留 INCOMPLETE。保留拒绝 v1 requested、无额外物理读、重复 flush 不写、严格 v3 parity 与 v4 终帧校验。无需登记新的姿态标记或修改历史 marker/asset 或角色权限。

## 独立终态证据

Raw v4 manifest 在 recorder flush 时早于作业最终落库，故由可信监督器在 worker 自然结束后单独原子封一份 terminal-binding receipt。以新 attempt 的 nonce、绑定 generation、job/run/attempt/lease/episode、manifest SHA、两个 SQLite 文件族及角色包 SHA 连接。worker-source.json 不是独立真相。关闭所有生产 writer；将 jobs/events SQLite 含成套 WAL/SHM 复制至独立私有目录，对副本恢复一致性、quick_check，保留两边 snapshot 文件哈希和前后无写证据，不能只以 immutable=1 丢弃非空 WAL。独立重建真实 OPEN→terminal 的 attempt/owner/acquired_at/ended_at、lease release、唯一计划/adoption、预算、票 RESERVED→TAKEN→CAPTURED 或真实 fresh 无票、无普通技能；同时核 job.draft/manifest/reproducibility 对应 nonce 和实际 registration。跨两个库分别读回，不宣称跨库原子事务。只有从独立预期 prereg 开始、真实终态与 raw 全连接、v4 共享核心 COMPLETE 才签 ONLINE_CED source COMPLETE。缺/混/复用证据→INCOMPLETE 或 INVALID，software-only 不能顶替。

## 代码与无费准入

TDD 在 tests/test_raw_episode_v4.py、tests/test_workbench_initial_frame_refresh.py 和新 tests/test_workbench_raw_v4_source.py。缺 worker、注入伪 role/hash、错 nonce/错 commit/旧0522库、替换 lease、取消、两 attempts、未终态/未释放、swap jobs/events、WAL-only 终态、缺媒体/早 seal、warmup 顺序错误、clock source 切换均须拒绝。正常 single attempt + 正常单 reset 两库双读可通过；旧 v3 和0524 软件双读原样。运行 .venv/bin/python -m pytest -q tests/test_raw_episode_v3.py tests/test_visual_raw_recorder_v3.py tests/test_raw_episode_v4.py tests/test_terminal_transition_v1.py tests/test_workbench_initial_frame_refresh.py tests/test_workbench_raw_v4_source.py，复跑原 177 项来源集合。重复注册/nonce、去掉参数或重用能力必须拒。先完成真实无网 Workbench queue-dry-02，必须证明 backend 安装见证、资源与时钟实际可达，网络注入允许按真实未采用原因停机，禁声称在线资格。

## 实际运行次序

实现后在新隔离根建立经审计的 run_stage.sh 和两个冷读器 sibling，沿已签 0522 命令 ABI，禁止直接运行旧硬编码 seed/路径/COMMIT。预登记 queue-dry-02=2026120525，paid-once=2026120526（先全登记去重，同几何非独立正式组）；新数据库、来源固定的新 role-runtime/live-runtime 两出口和锁。沿原角色八个 modes 逐个运行 bash run_stage.sh role budget MODE，然后 role asset、role vault。核旧 gate 在新 src 的拒绝，若且唯若现有包逐文件逐配置在当前 verify_role_probe_evidence 可用才复用，否则 bash run_stage.sh role paid 一冷三暖最多4 POST、在途1、零重试，接 role cold a 及 role cold b。每个角色调用留实际账本和零运动。随后依次 bash run_stage.sh workbench check、workbench vault、workbench queue-dry-02，全部通过后实际执行一次 bash run_stage.sh workbench paid-once。角色和业务分别计费，业务仅一条真实 PLANNER POST，现有授权无需另问一般费用；仅向登记 Sol provider 发送此前获准的合成两图及固定 schema，若主体/域/权限实变先走既有专用审查，禁绕过。活动加密 profile，不导出凭据。

## 时钟、停机与交付

沿 UTC_LEGACY_VETO、CLOCK_BOOTTIME/monotonic/UTC 原始双端和同 clock-domain，原 120s task、125s transport envelope、PLAN 原帧 10s、局部 RGB-D 5s、advance_physics_during_wait=false，原 held-reply 对照及最大延迟/失败原样，不改时间戳或插动作。抢占 renderer/业务/资源锁失败即暂停。严格沿 0522 当前成本/token/网络白名单，角色和单业务总不超过5次且最多一次在途。真实回复需保留输入/输出账本、actual 采用或拒绝；即使迟到也消耗唯一槽，不重试。两冷进程从新终态独立副本核验配置原绝对路径只读挂入及整个图、媒体、真实物理终态与安全样本，分别报 model、capture、graph、physical verdict；0 普通技能，捕获或停机不代表放置成功。若部署关闭声明，旧流程可回滚，已封原件不可改。校准与标记家族/生产相机权威、真正 protected MOVE 权限、抓取和区内连续稳定、正式 G3 及 FINAL 均需后续独立证据。

## 输入 SHA256

- `cdd9e29b040424703c0a52d1e540dc8dd410d0520b58425f03a94f01890b3b01`  `/tmp/bigsmall-g3-blind-frame.9kP0JY/live/launchers/check_workbench_admission.py`
- `88f64bd84ac189cdef1774d904571da8a58759bb415068a6aec80e82135149e4`  `/tmp/bigsmall-g3-blind-frame.9kP0JY/live/launchers/read_live_capture.py`
- `487316028760a6794dad8089c054f7742f6920beb23d4ea944283d18489b8a53`  `/tmp/bigsmall-g3-blind-frame.9kP0JY/live/launchers/run_workbench_bound.py`
- `5bae3c8c02c7ec9dd8def2a7783d843cc157d2648160833189f5daae076c5154`  `/tmp/bigsmall-g3-blind-frame.9kP0JY/live/launchers/verify_sol_role.py`
- `2a8f4fe0d8bcd7c341235b1951a25d48c59f6e138741eccb913d7a798530d3bd`  `/tmp/bigsmall-g3-blind-frame.9kP0JY/live/role-evidence/nominal/probe/role-probe-report.json`
- `9ec3f29c9a8c60b7206a55c531b64023b893a9d006975e1efb8b50856cbd8bb8`  `/tmp/bigsmall-g3-blind-frame.9kP0JY/live/role-runtime/configs/research/ced_roles.yaml`
- `4af248a2038fe83d2b12c18b7cb644ca0a8e953a2c5b1ca34762e3c0c7979e0a`  `/tmp/bigsmall-g3-blind-frame.9kP0JY/live/run_cold.sh`
- `88ad186aecb796d9889871c01d9d174e35b3f8be9c352c7db8d434d7a0e0a23e`  `/tmp/bigsmall-g3-blind-frame.9kP0JY/live/run_stage.sh`
- `9ec3f29c9a8c60b7206a55c531b64023b893a9d006975e1efb8b50856cbd8bb8`  `/tmp/bigsmall-g3-original-graph.7LKRIA/runtime/configs/research/ced_roles.yaml`
- `3204ba036610ed3831a4b56493f6a4566346a7b9342cc366d38f24753f225526`  `/tmp/bigsmall-g3-original-graph.7LKRIA/runtime/src/cloud_edge_robot_arm/repositories/event_autonomy/sqlite.py`
- `474edd2f17ab644565710beaadfd9e4fd6cfa519f7ce4762637fbbc42e496332`  `/tmp/bigsmall-g3-original-graph.7LKRIA/runtime/src/cloud_edge_robot_arm/research/raw_episode_v3.py`
- `f5a3b3845dde35665c02cd0489cf6430d9525847ed08b63275b19f8e197ad502`  `/tmp/bigsmall-g3-original-graph.7LKRIA/runtime/src/cloud_edge_robot_arm/research/raw_episode_v4.py`
- `17294df36246e63e0dd46e4c95f9fad29785fa888e8c5a5711a1cff7a5771c2f`  `/tmp/bigsmall-g3-original-graph.7LKRIA/runtime/src/cloud_edge_robot_arm/simulation/mujoco/backend.py`
- `429e922859e951191243b2bf286bd63effc27c6d088f63cb758ed4003f986e9e`  `/tmp/bigsmall-g3-original-graph.7LKRIA/runtime/src/cloud_edge_robot_arm/simulation_runtime/sqlite_repository.py`
- `65fc357b187eb621a928c3e610fe57c1bcf4696729cb082e331aad90d5637edd`  `/tmp/bigsmall-g3-original-graph.7LKRIA/runtime/src/cloud_edge_robot_arm/simulation_runtime/worker.py`
- `eb4a93099841c6c9b0a91dbd5225a2f3a249d32a52b34eb46a854623eef2acb4`  `/tmp/bigsmall-g3-original-graph.7LKRIA/runtime/src/cloud_edge_robot_arm/simulation_workbench/models.py`
- `eef577b8d707a87113dd7efa909750cb3de17a9e2d2fa84cba73ef12ec707ef5`  `/tmp/bigsmall-g3-original-graph.7LKRIA/runtime/src/cloud_edge_robot_arm/vision/execution.py`
- `65c5556a2a0046769446fc0ef62781381cf90b93538b8e7dcb58b52368c3db81`  `/tmp/bigsmall-g3-original-graph.7LKRIA/runtime/src/cloud_edge_robot_arm/vision/operational_windows.py`
- `c779332fc01ae3a0342ff1a10a77fe823050d249b721321c176128d4c06bdc44`  `/tmp/bigsmall-g3-original-graph.7LKRIA/runtime/src/cloud_edge_robot_arm/vision/raw_recorder_v3.py`
- `de95ed7cdf6b960e00598cde4b4a157ba7276040cd9d60980b5348b063ff359b`  `/tmp/bigsmall-g3-original-graph.7LKRIA/runtime/src/cloud_edge_robot_arm/vision/worker_owner.py`
- `c5a2555670d6ce41348be50f62fcacfaa84ab41c3978236b1548a5d4aa6c5f87`  `/tmp/bigsmall-g3-original-graph.7LKRIA/runtime/src/cloud_edge_robot_arm/vision/worker_runtime.py`
- `32bf3d60c6f6cf80b2fe946dba377cb9764ce327ec6c2c46e388f4ed5052fda9`  `/tmp/bigsmall-g3-original-graph.7LKRIA/runtime/tests/test_raw_episode_v4.py`
- `5134c61f92f49df978f129140e4a3b16ffbf4f3a005c3efbe522ceb2b9b9e03c`  `/tmp/bigsmall-g3-original-graph.7LKRIA/runtime/tests/test_terminal_transition_v1.py`
- `26a9f7642a2ea9e885efcc2772aa6efb10d452c76a2e5620b262f6163bd67155`  `/tmp/bigsmall-g3-original-graph.7LKRIA/runtime/tests/test_visual_raw_recorder_v3.py`
- `00fa2719b78bca6b8274caf521c1856ff764391d1512df857f5107f4cb031a1e`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-g3-v4-frame-version-parity-20261205/plan.json`
- `7204f2b447b37275b198be6544bbe6701c5a82b78ea9a9f841b12701c506ac44`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-g3-workbench-cold-role-config-mount-20261205/plan.json`
- `1869f0d853ac229a25da8befba4cce59e8929217dc9ca3e9741347b5559c6149`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-g3-workbench-live-sol62-capture-only-20261205/plan.json`
- `2ed8b662dfd09a8e7af9ec36d03b6acca5f23f74ba2f0578e0e4ccf079c6f321`  `cache/research/proposal-all-tests-sol62-20261130/g3-workbench-live-sol62-capture-2026120522/readback/verified-a.json`
- `2ed8b662dfd09a8e7af9ec36d03b6acca5f23f74ba2f0578e0e4ccf079c6f321`  `cache/research/proposal-all-tests-sol62-20261130/g3-workbench-live-sol62-capture-2026120522/readback/verified-b.json`
- `d83d77c5cb9ca486c2816910fb0c9913df20aa10762e762882ef2411020d0db9`  `cache/research/proposal-all-tests-sol62-20261130/g3-workbench-live-sol62-capture-2026120522/role/cold-a.json`
- `d83d77c5cb9ca486c2816910fb0c9913df20aa10762e762882ef2411020d0db9`  `cache/research/proposal-all-tests-sol62-20261130/g3-workbench-live-sol62-capture-2026120522/role/cold-b.json`
- `8b27071d6154286481911370c9fb056a952be81c57d828656e7dda1fe56ba4bb`  `cache/research/proposal-all-tests-sol62-20261130/g3-workbench-live-sol62-capture-2026120522/workbench/held-reply-offline-controls.json`
- `f2a186a173f3ca98670c014181c0684a7663a9e1caf5498eeed11e16fe2f41fb`  `cache/research/proposal-all-tests-sol62-20261130/g3-workbench-live-sol62-capture-2026120522/workbench/offline-controls.json`
- `59939f52026f9ccd6d5916d2a2ae743b66eca4cf8097c395461eccfb38012cbc`  `cache/research/proposal-all-tests-sol62-20261130/g3-workbench-live-sol62-capture-2026120522/workbench/paid-once/capture-only-witness.json`
- `8f01f95b49e15342192c8d3498e5b8f8b5102dbe26ddd527e04b231ce3f19f82`  `cache/research/proposal-all-tests-sol62-20261130/g3-workbench-live-sol62-capture-2026120522/workbench/paid-once/frame-age.json`
- `8c3c33d022d8145a92369baf37032c08830e1cf23701c95bbd5383d509696b0c`  `cache/research/proposal-all-tests-sol62-20261130/g3-workbench-live-sol62-capture-2026120522/workbench/paid-once/outcome.json`
- `a32d515ce21d8227a39848588f4fa5352e3544a1531af7c92e34c1164411706a`  `cache/research/proposal-all-tests-sol62-20261130/g3-workbench-live-sol62-capture-2026120522/workbench/paid-once/queued.json`
- `8febed5cc4cfdcd849a461b80a6cdcfb7d716187767616e1dd4f6ce05fe8ab1c`  `cache/research/proposal-all-tests-sol62-20261130/g3-workbench-live-sol62-capture-2026120522/workbench/paid-once/simulation/events.sqlite`
- `fd4c9fda9cd3f9ae7c962b0ddf37232294d55580e1aa165aa06129b8549389eb`  `cache/research/proposal-all-tests-sol62-20261130/g3-workbench-live-sol62-capture-2026120522/workbench/paid-once/simulation/events.sqlite-shm`
- `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855`  `cache/research/proposal-all-tests-sol62-20261130/g3-workbench-live-sol62-capture-2026120522/workbench/paid-once/simulation/events.sqlite-wal`
- `2122f143d5a0bf0f3d7c18153ff3e684df5c55963bc238d73db935e7a327601a`  `cache/research/proposal-all-tests-sol62-20261130/g3-workbench-live-sol62-capture-2026120522/workbench/paid-once/simulation/jobs.sqlite`
- `fd4c9fda9cd3f9ae7c962b0ddf37232294d55580e1aa165aa06129b8549389eb`  `cache/research/proposal-all-tests-sol62-20261130/g3-workbench-live-sol62-capture-2026120522/workbench/paid-once/simulation/jobs.sqlite-shm`
- `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855`  `cache/research/proposal-all-tests-sol62-20261130/g3-workbench-live-sol62-capture-2026120522/workbench/paid-once/simulation/jobs.sqlite-wal`
- `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855`  `cache/research/proposal-all-tests-sol62-20261130/g3-workbench-live-sol62-capture-2026120522/workbench/paid-once/simulation/jobs.sqlite.publication.lock`
- `c7248c7de43c37d59fb4aed36f9cb25c788e04a1abbc9c4fa9cfb2a27d37b092`  `cache/research/proposal-all-tests-sol62-20261130/g3-workbench-live-sol62-capture-2026120522/workbench/paid-once/simulation/phase11_1/runtime/sim-6852882a1cc7/rgbd-attempts/lease-f07b9b682d1f4031/raw_episode_v3/raw-consistency.json`
- `531bf34d87873ae3dfbaee291ee48fb15a6e430206b2e003a9711e2c6319b1da`  `cache/research/proposal-all-tests-sol62-20261130/g3-workbench-live-sol62-capture-2026120522/workbench/paid-once/simulation/phase11_1/runtime/sim-6852882a1cc7/rgbd-attempts/lease-f07b9b682d1f4031/raw_episode_v3/worker-source.json`
- `d6dc5ea323049670b3d9420f474bd1638251c109b9c54759939b0113d831b8bd`  `cache/research/proposal-all-tests-sol62-20261130/g3-workbench-live-sol62-capture-2026120522/workbench/paid-once/transport.json`
- `a0fad64adc40a5fbeb3613bbc1d6d53b279f5e3fca0359b76d5929139a93c823`  `cache/research/proposal-all-tests-sol62-20261130/g3-workbench-original-graph-2026120524/native/owner-exit.json`
- `836e9e90791abcb35ffd6e418a0e02c0e2bb23a5e5d50cf9e023f495f6c141d8`  `cache/research/proposal-all-tests-sol62-20261130/g3-workbench-original-graph-2026120524/native/raw_episode_v4/manifest.json`
- `6d1809fd6a77799fe7445205cf130079625d4930d955a51cadd6140cffe7d5a3`  `cache/research/proposal-all-tests-sol62-20261130/g3-workbench-original-graph-2026120524/readback/original-files.sha256`
- `6b020790c09fde2342cf7e76dba8135ee9842c263fb4154ccd2a11da6bc412fd`  `cache/research/proposal-all-tests-sol62-20261130/g3-workbench-original-graph-2026120524/readback/verified-a.json`
- `6b020790c09fde2342cf7e76dba8135ee9842c263fb4154ccd2a11da6bc412fd`  `cache/research/proposal-all-tests-sol62-20261130/g3-workbench-original-graph-2026120524/readback/verified-b.json`
- `ea332a8a84b7f1f9ca0c4e4a0805c5a21dd2866747a82aea0a6b1587a06a3d30`  `cache/research/proposal-all-tests-sol62-20261130/g3-workbench-original-graph-2026120524/run-limits.json`
