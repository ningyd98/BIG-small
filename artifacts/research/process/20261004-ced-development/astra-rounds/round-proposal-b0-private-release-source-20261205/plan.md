# B0 私有发布树与生产来源校验

## 判别问题

证据提交4900ace6220ffe066a0855f44dcbfbaf3a6fcd6a，源代416286920ece20bc7029e36eee42f25cef345a18。984576 原生八步347.308ms/33.333ms，来源176.524ms；fe46软件每批18次×53文件约118ms。封印导入已验证代码字节，但外部替换仍使正常磁盘验证拒绝。本次比较独立私有文件系统发布树与共享宿主 inode 的只读 bind。正文附旧53路径在当前树重算的逐件SHA；这只是测试输入候选，必须与现行实际 worker 派生列表及授权 generation 独立对账。597项宽清单不代替53。

## 冻结与构建

0700临时根、无实际作业。两次独立新进程由正常离线 worker 配方复原真实 expected/required_paths、逐路径与本表及 Git blob 比较；不允许删项或以当前数据签发角色。仅对普通规范相对路径、无链接/遍历/重名/多余文件，逐件打开同fd读入、验证冻结摘要，写新 memfd 并加 WRITE/GROW/SHRINK/SEAL 后重读。新 bwrap 私有 user/net/pid/mount ns，建立 /release tmpfs 及必要目录，逐个 --file FD /release/<canonical-path>，最后 --remount-ro /release、--cap-drop ALL、清环境/禁缓存。新进程关闭所有装配fd和写别名；不要从宿主绑定该 release。正式 handler 若要求固定绝对 root，以同布局创建私有目标而非 symlink；生产 pin_worker_source_inventory 在两个冷进程均调用原 required_paths 和真实 frozen root。

## 不变性边界

核对全部层级实际 mountinfo id/device/传播/ro,nosuid,nodev、无意外子挂载，祖先到根不可改，实际 cap 集合、no_new_privs、ns inode、uid与继承 FDs/proc 可见性。内核、宿主受信监督者和装配者可信；宿主特权篡改不在承诺内。以自有夹具对照写/截断、同目录 rename、路径/父目录替换与在新子命名空间重挂载/覆盖同一权威名。只探测自身试验树；若子沙盒可制造不同视图，必须将命名空间身份差异和权威读取者边界明确判负，不能声称通用不可变；需后继证明受信 handler 无此自由或逐次校验原 namespace。真实宿主独立 writer 按屏障修改私有 staging 外副本：共享 ro-bind 负控须实际看见同inode内容变动，私有树完整清单应不变。错摘要/漏件/非规范路径/错release身份必须拒绝；no permissions 本身不等于成功。

## 闭包实证

用冻结生产 pin 的精确来源文件执行检查；记录 handler __file__、import origin和读取清单。若 handler 或 venv 需53外材料，另列只读受信验证工具/依赖与其 SHA、挂载和实际所有源，不能把外部 import 当发布树执行闭包。沿 probe_scenario_successor 原真实角色绑定/场景构造走无渲染场景编译；普通源码负控、缺角色包/失效、XML include/mesh/包资源/运行时来源或 root 不相符分别保留。先测只含53；依赖不足可另以完整已固定依赖的只读试验报告，不伪造角色，不发起重新认证。不得 backend.reset、积分、EGL、HTTP或访问生产DB。

## 计时和撤销

两独立冷构建记录装配/封印/复制时间及字节。固定CPU、单业务、3预热/12批×18次，成对 AB/BA 无探针比较普通副本与私有发布树上原校验器；结果记录每批单调时长、中位/p95/最大、实际53成员，cold/hot分开。若身份与闭包均成立，可加独立下界：每观察真实从锚定fd取 mount/dev/inode + 同时核 namespace/路径指向，每次从专用新SQLite独立事务读当前发布代/撤销状态；另一独立真实写者提交撤销/代际切换，随后观察必须拒绝（定义线性化读点）。该表若非生产发布者须明确为新研究夹具，不能称原 worker live 租约或可信签发。保留原生产pin调用路径，绝不把此下界用于通过任何业务检查。组装失败仍报告具体最高可证边界。

## 操作与验收

后续仅私有 prepare_release.py / probe_release.py / read_release.py 脚手架，两次真实 namespace + 两次冷读，新输出；每进程≤120s、≤512MiB临时写入，记录stderr/exit/底层操作、预后SHA。默认沙盒若 EPERM，保留拒绝并仅以 require_escalated 请求一次同一冻结脚本运行，保持隔离选项、无出站/真实硬件；拒绝则停。正式样本0、云0；即使私有树和下界均通过，也不能推出实际1:1、现有外部角色有效、权限撤销原子性或整应用交付资格。后继生产架构需独立可观测的构建签发、全依赖闭包及对租约/取消/更新并发的等价证明。

## 输入 SHA256

- e72d814085c80648fa88d2c0b17a558140c7bef3a8a837f935d5738fdad1a9de  cache/research/proposal-all-tests-sol62-20261130/b0-sensor-frame-freeze-native-01/native/actual-worker-sources.json
- 8284cdc15b6390b946f48e3572e7ec14e969a004ca5c990d4cc1d19e3ae54d8d  cache/research/proposal-all-tests-sol62-20261130/b0-sensor-frame-freeze-native-01/native/native-timing.json
- 35c1667bcecd517654a3f8b7f7619e16b271489b480a5866cff55fe11f4c9fef  cache/research/proposal-all-tests-sol62-20261130/b0-sensor-frame-freeze-native-01/native/registration.json
- 9a683d97ce545c46442a169b0ca93556b070d60455e0e351678b7d8cc41aae7d  cache/research/proposal-all-tests-sol62-20261130/plan-wait-sol62-worker-984583/worker/source-hashes.json
- c1b2095e6a34fe264f65bd28bd33a25610e4e67b848fd2a1b1ab61d11814d281  artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-current-guards-accounting-20261205/verification.public.json
- ff7387611bfe209d18c0bd94be57a9e0a779f8397238859e2cfc35f1425f10f6  artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-current-guards-accounting-20261205/measure_current_wait.py
- bc7a700846af9c220644a72e06b537225dc9ec753e4e739e4e750102fa19424f  artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-sealed-import-runtime-20261203/sealed-import.public.json
- c4785e3192f06595b1ea7f2e68fe8b9e88cdbb17e1e94cc4d9f6ac866c29e615  artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-sealed-import-runtime-20261203/probe_scenario_successor.py
- 42989e7c727c9c793fc7ea5688c33a95c5fbf30e76103cb3b40db2aab8c0d530  artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-source-fresh-read-20261202/link-window.public.json
- 552ac83eebfbb208329241ba37efb717a61dfba1a6fa4e3d094421c916805ec0  artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-source-fresh-read-20261202/link-recovery.public.json
- c5a2555670d6ce41348be50f62fcacfaa84ab41c3978236b1548a5d4aa6c5f87  /tmp/bigsmall-g3-v4-live.aWDESp/runtime/src/cloud_edge_robot_arm/vision/worker_runtime.py
- de95ed7cdf6b960e00598cde4b4a157ba7276040cd9d60980b5348b063ff359b  /tmp/bigsmall-g3-v4-live.aWDESp/runtime/src/cloud_edge_robot_arm/vision/worker_owner.py
- e318903862396f96de3df57264e0158682b952fd3fb53ac23d876413e7b30f71  /usr/bin/bwrap

## 当前53成员 SHA256

- 66a0e27047e530a141259f1d74155d404d71a4d7cae4520f7e0c87140dbe87e2  assets/robots/franka_panda/scene.xml
- 2c6c8443747ba5f324d045879cf04362f62c62be9f0a00f9a68e7906dd95fb1e  scripts/probe_rgbd_model.py
- 2d82d3ef391e46c5009e4bf011c840a40f3b14879361106a9c26060b9e9a2463  scripts/probe_rgbd_roles.py
- 7d977bf5e51cd113ecff3fc9660eac2d9cee73d09825e918ba0acad039872ccf  scripts/run_rgbd_pilot.py
- 2b868e844a4f104aba4cf70af97955115db131ee75669bab574adaf527420363  src/cloud_edge_robot_arm/datasets/rgbd/capture.py
- dba68e874a0b6b128beed39a8b416449d982a6a13bd16ac8c084486788246738  src/cloud_edge_robot_arm/datasets/rgbd/models.py
- cb46973249c6bc122b45c33bdcf5ba92a3caa84682f174d9f3dff84f47dc3f39  src/cloud_edge_robot_arm/edge/evidence/conditions.py
- 25553a2957d78fbf78c55cb57b4dd90da5095dbebcc68705e885933317e73e42  src/cloud_edge_robot_arm/edge/evidence/models.py
- cb71ee7c8e05bdb751b34ce6be17c0c7fa29d7cd20fa557b240592d426552674  src/cloud_edge_robot_arm/edge/evidence/validator.py
- 9e38a56ba3c4cfe80b8cb17f9deb39917b342c3b7658ea3c88c2f1c31ce37a12  src/cloud_edge_robot_arm/edge/recovery/verification_router.py
- d0ecfd4a5616b5404524554224280376e3f2dc56670417ce05e35c82aa648bc2  src/cloud_edge_robot_arm/edge/runtime/skill_executor.py
- e2afac8c9f2e06270b9975562842d56177d2aa9ed05b833f0126f64951156cf9  src/cloud_edge_robot_arm/edge/safety/shield.py
- c02f6966eeeef459cf9dd454b1658cece0768dc69f48f0e74184d394bbbec09e  src/cloud_edge_robot_arm/model_control/endpoint_security.py
- f41ac5606e0c363df7c6af8eb556b4e6a4e59143689f01b69b960d9873a871b7  src/cloud_edge_robot_arm/model_control/service.py
- eada5b4ef32ba37f0cf5b0b29df219aa7174fc3c710844182e3bfdbde8ee8647  src/cloud_edge_robot_arm/repositories/event_autonomy/memory.py
- 23ced98b1ed778ba951e65ecdf3d68593d4d38c584951f7bfa5f3531898e9d9c  src/cloud_edge_robot_arm/repositories/event_autonomy/protocol.py
- 3204ba036610ed3831a4b56493f6a4566346a7b9342cc366d38f24753f225526  src/cloud_edge_robot_arm/repositories/event_autonomy/sqlite.py
- 97f4f47d96beb1f64f9bb0be0182aa23069ba1ab0fed75f192ed87d6d5a52501  src/cloud_edge_robot_arm/repositories/event_autonomy/visual_bootstrap.py
- 71dfb0d49077baebe0a9e087206d87a5c9faf085fc2fdd4e32f3d3e800414bf6  src/cloud_edge_robot_arm/repositories/event_autonomy/visual_owner.py
- 1c2c2a8e2bbfa61ae196cfa2eb36e285a891e6f4420174e56d864d3cfc93d16c  src/cloud_edge_robot_arm/repositories/event_autonomy/visual_supervision.py
- ea82e2cc448f41608ba377f9bc439f3d16c3e4805ba68e156762cf43d0f68703  src/cloud_edge_robot_arm/repositories/event_autonomy/visual_verification.py
- bc9d5a70086e3226191a81ce62e7153b54d87d157adea6f40729c79cb1b41395  src/cloud_edge_robot_arm/research/network.py
- b1fa45a96837072d7bcf8cec57d1a7ae01dceeabec0131503b6aee5ab27dd90b  src/cloud_edge_robot_arm/research/operational_time_v1.py
- 74f13e8decc791fcf05076ef5686a5cb83151b9dbad75c122f20f438f3f6bb3b  src/cloud_edge_robot_arm/research/pilot.py
- 494523dfc6995ab3c33565b1da615484b935e0ec4b01c64d13390d7ee84c410f  src/cloud_edge_robot_arm/research/pilot_worker.py
- eaf4b2936b06f96bfa84b53ac713d7724f468fa3987a7596341cb947e16bfcd7  src/cloud_edge_robot_arm/research/protocol.py
- 474edd2f17ab644565710beaadfd9e4fd6cfa519f7ce4762637fbbc42e496332  src/cloud_edge_robot_arm/research/raw_episode_v3.py
- 69cbfd55c37c9dfd675bd0ecbaf50d7b178c77f442cd8735ec59c5b1b2ce9c64  src/cloud_edge_robot_arm/simulation/mujoco/backend.py
- d85aa6eda7c9f658f2e3bb550c44b3462ebd65e290d5c7d9b79fa30639136e2f  src/cloud_edge_robot_arm/simulation/mujoco/camera.py
- e4e33ff48dc4092de56f2ae4b7a79a37b6879a596bda22e71e8451d2d2aab9b4  src/cloud_edge_robot_arm/simulation/mujoco/skill_robot.py
- 03db3633bd25f15fc746ebe8c45c282de43f1a9b2111983bac633b6ce59edf62  src/cloud_edge_robot_arm/simulation_runtime/sqlite_repository.py
- c45009beb3f32ad222fbc3df1de8ecd7166407cff8e6879120ff741950b86b4e  src/cloud_edge_robot_arm/simulation_runtime/worker.py
- 74bac4e1b2b0f11799240a88c55e1bfc6d18012f1a501cc9d3463947013548f4  src/cloud_edge_robot_arm/vision/action_evidence.py
- 5ed00556a369f04bb2272e068b9ef7fc305d77b0eb142c62fa7e0b5608bdc2a7  src/cloud_edge_robot_arm/vision/capture.py
- e6875ca57074df9dbc7bd235c17a66580ca3885aa6dd1e32ab4355b17a407a40  src/cloud_edge_robot_arm/vision/defaults.py
- 7f9e255b9d35dbec1226c60ea81f2c0b593225a4930c976bd8f17aa38e9b64f4  src/cloud_edge_robot_arm/vision/evaluation.py
- eef577b8d707a87113dd7efa909750cb3de17a9e2d2fa84cba73ef12ec707ef5  src/cloud_edge_robot_arm/vision/execution.py
- 1e7e22f27b19e87a6409d3b521ca2e5d944af967064e4c0e4c3ec9dc56279950  src/cloud_edge_robot_arm/vision/frozen_model.py
- 1908ec9dfde0c6255d0cb5f07d16cfd889b6f948f1225f1c20762996eaf4e1af  src/cloud_edge_robot_arm/vision/messages.py
- 4b54bef1d2b81b8c912329c5102b2599ad72f0821dcfc4df8fc78873add842e0  src/cloud_edge_robot_arm/vision/model_resolver.py
- 9e4eb325df202fc08b583eef4a90beba3ce6969f04850fb10d76510341b0509c  src/cloud_edge_robot_arm/vision/observations.py
- d38cf2c6fb578aa646b3dbc2d2865d952e56c4142d8951951edd82adb82dfaf0  src/cloud_edge_robot_arm/vision/online_intent.py
- d9c0383ab50d63d98d66fceee58a564163fe4c3f9ad87efade41e603984faaf5  src/cloud_edge_robot_arm/vision/operational_windows.py
- e2043dd40ee6bc23fb6138cafc6aa9c4e9f1a2c784d5b5f66d1940b3ad169b90  src/cloud_edge_robot_arm/vision/owner_registration.py
- 58e1821cf576cd1563b780a4d450da1a03b8e192272811c137e1e2ab21daeda6  src/cloud_edge_robot_arm/vision/planner.py
- 916811e0149906832c9dd73907d02c2713e0eb5036f0eb700f8582666e330f14  src/cloud_edge_robot_arm/vision/raw_recorder_v3.py
- 0d134caf57e32953c7f67f55855f6bd5261f8fb59820698c57c82047be448b96  src/cloud_edge_robot_arm/vision/role_models.py
- d6e6c7a42cc57a2ef0aa2e205c6499fe84244be53c8ca91241137265d2fc69dc  src/cloud_edge_robot_arm/vision/runtime_binding.py
- 0c452d542f91f82187f4abbf1dee5005c32229cc9c5a306f42e9e3cbba733d6e  src/cloud_edge_robot_arm/vision/task_semantics.py
- 4726f87207d271dfad133852677a50abdc9b267b7a8688742cc87c6869dbc0ae  src/cloud_edge_robot_arm/vision/top_grasp.py
- 1a34ac6aa012cd58ab9016387310ebea044169b05b59286f4c5a8c540d3c6afc  src/cloud_edge_robot_arm/vision/tracking.py
- de95ed7cdf6b960e00598cde4b4a157ba7276040cd9d60980b5348b063ff359b  src/cloud_edge_robot_arm/vision/worker_owner.py
- c5a2555670d6ce41348be50f62fcacfaa84ab41c3978236b1548a5d4aa6c5f87  src/cloud_edge_robot_arm/vision/worker_runtime.py
