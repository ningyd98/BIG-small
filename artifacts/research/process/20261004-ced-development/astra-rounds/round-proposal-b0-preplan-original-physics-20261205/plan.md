# 计划采用前的 B0 原生积分与控制原件

## 最小生产交付

新增只读 schema/独立 verifier 模块和 case/preplan-original-physics-v1/，从真实 _RoleBoundPilotExecutor→run_pilot_visual_worker 接入，先限定开发 STATIC、无注入故障、无 adopted PLAN/无技能、真实安全终止。984583 双审 FileNotFoundError assignment.json、v3 UNBOUND/INCOMPLETE；原386积分、387控制缺完整向量。旧原件不能修补。新 schema 明示 OBSERVED_PREPLAN_SOURCE_ONLY，research_acceptance=NOT_ACCEPTED，保持 v2/v3/v4、主结果及正式 freeze 判定原样。存在计划采用或不明确采用边界则此版本不签完整，不把请求失败作为无采用的唯一证据。

## 真实身份两阶段

在 with owner 内、首个真实 reset 前，WorkerRuntimeSource 已通过 create/acquire/start_attempt/RUNNING，沿原 read_visual_worker_lease 验证 job/run/worker/lease/attempt/start、原 assignment hash/role、compiled scene/config、source清单；申请一次新不可重用侧写根及有界记录空间。job 的预分配 plan_id 不充当 adoption。recorder 先于 reset 挂接原唯一 backend observer，在 RESET BEGIN/END 及其嵌套 step0 CAPTURE 读取真实新episode，要求一次清洁 reset、配置/scene/model一致、step0/dt与正本相符；完成后再把真实 lease 图与 reset episode 连接。拒绝 warmup/重置两次/丢owner、错误role或半绑定。不要提前调用 v3 bind_worker_source 或构造 RawEpisodeIdentityV3。

## 采集边界

优先复用 _on_boundary 的真实 event.operation_id、parameters/result/error、_new_interval 的 monotonic边界、_reset_metadata/_reset_result、_physics 的 post_state_payload/control_payload/previous_state_hash 与 _commands。backend._operation_result 已提供真实 CONTROL END control_state（解释为对应积分的 ACTUATOR_PRE）、PHYSICS END 完整 PhysicsStepObservation、COMMAND END command_records 与完成后 physics_state，无需新增 backend API 或前置 state read。_controls 按步键可能覆盖，单靠 _physics 会漏终止时未消费控制；在该 opt-in 上按每个 operation id 记录独立不可变payload引用/控制来源、reset边界与 COMMAND END 完整状态。拒绝各步错配/孤立或重复积分，终止后未积分的真实控制须显式标为未对应物理步，不能制造下一步。核 callback 中数据是否已detach，不可留可变 ndarray/借用缓冲区；预分配有界槽，超限标为部分，禁止热路径磁盘、锁等待或额外stop前读取。原 stop→hold/emergency执行、TTL、WAIT时钟全部原样。

## 落盘与事务

独立 manifest 固定 schema、assignment原内容与摘要、版本/worker源全清单、role、boot身份、reset/terminal、各类流的相对文件/长度/条数/hash、每条 seq、operation/purpose/capture ID、episode/step/sim/monotonic 时钟域和观察器异常。若某字段原始事件不可用明确记录缺失。保留非动作等待与零技能、保护命令的 accepted/sequence/interval及实际终态。安全停机后、backend.shutdown 前且仍有真实owner时取一次最终状态并与 emergency END 建立同一步锁存比较；写侧故障不能替代停机、取消或更改原业务终态。先 stage 物料，owner.__exit__ 的 finish_attempt/release/publication 后只读核最终 SQL+source receipt再原子无覆盖 seal；保留正常失败状态 FAILED 与已释放 lease。将 terminal 等待表/采用事实对完整SQLite私有副本逐项核对，不凭输出缺文件判零。失败/超时/源漂移/无terminal/不完整发布只能产生可识别 partial，不得回填。

## 冷读与软件 RED/GREEN

新增可执行离线入口 read_b0_preplan_originals.py --case <绝对路径> --runtime-copy <已验完整jobs/events SQLite副本> --out <新根>。先以984583证真实缺侧件、软件用实际格式和合法owner通路复现默认v3不发布未绑定向量。新reader独立重算全部SHAs、源清单、ledger所有BEGIN/END和嵌套、控制向量维度/有限性/执行时序、reset→每步previous/post、终态保护顺序与末状态、无停后积分、owner/lease及各状态阶段。按真实 settle 界用原 sample_physical_observation 与 evaluate_evidence 重算全序列、与发布指标关联；保留UNKNOWN字段。拒缺/移位/重复control或physics、跨job绑定、伪accepted/adoption、假末步、篡改向量、额外reset/故障、未关闭lease、重用已seal目录、部分I/O。旧v2/v3/v4回归独立原判。

## 单次原生验收

仅在软件RED/GREEN、source rehash、合法当前 role 和实际资费为零的离线输运预检后：新开发 assignment、去重物理几何/seed、唯一 case/SQLite 和lease，单槽固定 STATIC；沿原 run_pilot_visual_worker 正常 renderer/软件EGL、同步 reset/settle、RGB-D planner实际入口；选择原支持的确定丢包日程且在 provider 发送前证实取消传输，netns断网、对外POST=0。若原输运无法证明零外呼或需要放松角色/执行保护则停在离线预检。保持原10秒/5秒/120秒及1:1等待、渲染锁、硬安全、原资源上限；无动作派发。成功条件是实际 preplan 失败/SAFE_STOP、真实收齐物理/执行器/命令与正确归属、两次独立冷验一致；不是任务成功或正式样本。首次原生如保护或时限先到，一次留 partial，不重试同槽。

## 资格与最早拒绝

现有15/5/13 快照直接包含 execution.py（端），此次优先仅改 pilot_worker/raw_recorder/新模块以避免不必要的触面，但必须重算全部实际角色和 worker/recorder 成员及 import闭包，新增模块进入冻结来源。最新角色包仅在正常生产验证器对实施树仍判 available 时复用；若真实角色源变更，单独经真实 Sol 资格轮后才能依赖新绑定，此轮不付费。最早拒绝源/范围不一致在setup，owner缺失不绑定，RESET无法见证不绑定episode，任一原流或终态缺失不签完整。新侧件不构成正式 pool、全程UTC、恢复动作授权或采纳证明。

## 输入 SHA256

- ff59324d60860e2b95e1cf7e546b5e982b4946c9a232cdbac287caba544b58e5  /tmp/bigsmall-b0-v3-audit.hUCIVg/first/matrix-a/verified.json
- ff59324d60860e2b95e1cf7e546b5e982b4946c9a232cdbac287caba544b58e5  /tmp/bigsmall-b0-v3-audit.hUCIVg/first/matrix-b/verified.json
- 2bf8f1b5853b4f8c833c63d86ea2012045674f63662725e40817d8268c904b8b  /tmp/bigsmall-b0-v3-audit.hUCIVg/first/historical/checked.json
- 2bf8f1b5853b4f8c833c63d86ea2012045674f63662725e40817d8268c904b8b  /tmp/bigsmall-b0-v3-audit.hUCIVg/first/current/checked.json
- 85af3251c85072a9a756be2d47e151bad5d16892022e8ff5ca1177d67e5eeaee  /tmp/bigsmall-b0-v3-audit.hUCIVg/first/program.sha256
- d0fa03775f357108cf6cea90269c49492c248ee7bd8acc463ec2717213e74b83  cache/research/proposal-all-tests-sol62-20261130/plan-wait-sol62-worker-984583/worker/case/pilot-worker-source.json
- 94a9c202003fb03b0dc987f2b11ebbeffcb68abd94f30fc352c90c72e5e18f9b  cache/research/proposal-all-tests-sol62-20261130/plan-wait-sol62-worker-984583/worker/case/episode.json
- 36a73993de4869c1b68b5a38ad1abe1bf2506554e09147d70b38b1f705cbf24c  cache/research/proposal-all-tests-sol62-20261130/plan-wait-sol62-worker-984583/worker/case/physical-evidence.json
- 6ae948b77669ce92f67a30e5780f481da7e3f5518cd8f48ed592ce1abefd3a89  cache/research/proposal-all-tests-sol62-20261130/plan-wait-sol62-worker-984583/worker/case/commands.json
- 463de4fa51ded2b4fcf69ebd693d8649eb0f2abd6b8ba0a0ec50eb72862654b8  cache/research/proposal-all-tests-sol62-20261130/plan-wait-sol62-worker-984583/worker/case/raw_episode_v3/allocation-ledger.json
- 1b851e28239428db73e305c3dc36310ade1ae5999f807c5b91d014471d9a54f9  cache/research/proposal-all-tests-sol62-20261130/plan-wait-sol62-worker-984583/worker/case/raw_episode_v3/raw-artifacts.json
- b7b9852da49675410e649142b4bcebd50c6c0cfdfc8b315de736eb7258cce9ee  artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-v3-original-audit-20261205/plan.json
- 0546688b66b3753c37e2cc03b20d96e501a6dce38421ed19a3c496c006e44aa5  cache/research/proposal-all-tests-sol62-20261130/b0-current-41628692-sol-role-20261205/role-evidence/nominal/probe/role-probe-report.json
- 7d977bf5e51cd113ecff3fc9660eac2d9cee73d09825e918ba0acad039872ccf  /tmp/bigsmall-g3-v4-live.aWDESp/runtime/scripts/run_rgbd_pilot.py
- 494523dfc6995ab3c33565b1da615484b935e0ec4b01c64d13390d7ee84c410f  /tmp/bigsmall-g3-v4-live.aWDESp/runtime/src/cloud_edge_robot_arm/research/pilot_worker.py
- 916811e0149906832c9dd73907d02c2713e0eb5036f0eb700f8582666e330f14  /tmp/bigsmall-g3-v4-live.aWDESp/runtime/src/cloud_edge_robot_arm/vision/raw_recorder_v3.py
- 69cbfd55c37c9dfd675bd0ecbaf50d7b178c77f442cd8735ec59c5b1b2ce9c64  /tmp/bigsmall-g3-v4-live.aWDESp/runtime/src/cloud_edge_robot_arm/simulation/mujoco/backend.py
- eef577b8d707a87113dd7efa909750cb3de17a9e2d2fa84cba73ef12ec707ef5  /tmp/bigsmall-g3-v4-live.aWDESp/runtime/src/cloud_edge_robot_arm/vision/execution.py
- de95ed7cdf6b960e00598cde4b4a157ba7276040cd9d60980b5348b063ff359b  /tmp/bigsmall-g3-v4-live.aWDESp/runtime/src/cloud_edge_robot_arm/vision/worker_owner.py
- 474edd2f17ab644565710beaadfd9e4fd6cfa519f7ce4762637fbbc42e496332  /tmp/bigsmall-g3-v4-live.aWDESp/runtime/src/cloud_edge_robot_arm/research/raw_episode_v3.py
- 0643bb7e110431d3e023acb21d08583e48b8b25defe0c1e4402be9424ac4b770  /tmp/bigsmall-g3-v4-live.aWDESp/runtime/src/cloud_edge_robot_arm/research/raw_episode_v4.py
- bc356e95951705e7a734431f0dfbf2a06a0aa0be310090c4fbcf328446913a99  /tmp/bigsmall-g3-v4-live.aWDESp/runtime/src/cloud_edge_robot_arm/research/freeze_evidence.py
- a0b5891a70752400dcf0dea0cbe837476114148000b9eb345c27fe468860af50  /tmp/bigsmall-g3-v4-live.aWDESp/runtime/src/cloud_edge_robot_arm/simulation/mujoco/episode_evaluator.py
