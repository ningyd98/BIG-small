# B0 受管源路径检查的性能对照

基线 `35f5ecad7bdb369b4a39c4db9522e6adee00e024`。

## 现场与基线

淘汰减少一次初始化的作业库版本：健康旧库退役前只有原版补迁移行/索引；坏旧库原版已拒绝，而候选可采用换入的健康库。生产源取 inputs.json.production_source_root；job-read 试验树含被拒候选，不作基线。保留全部作业/租约校验。四个原生案登记55源，AB/BA各32次裸中位6.731/6.671ms；55 fresh open/read/hash约1.68–1.71ms，457次 symlink 约1.19ms、56次 resolve 约1.61/1.56ms；未分类2.73–2.79ms含父级和探针，探针扰动0.67–0.70ms，不预支收益。

## 本轮同义候选

隔离树仅改 pin_worker_source_inventory 内纯词法构造。预量 _plain_worker_sources、PurePosixPath、join/parents 与剩余 Python；第一次碰到每个父目录时，递归或迭代构造其不可变词法祖先后缀，与本次调用中此前处理的更高层路径共享后缀。旧直接 parent 元组缓存两对仅一对过门，不重跑相同候选作为新证据。每个成员仍按原顺序新查叶与所有祖先 is_symlink、is_file、resolve/containment、按原时点 fresh read/hash，根词法检查在 resolve 之前，不能预验后面成员改变首拒。仅在已验证路径/异常相同才复用已构造 relative 做 join。不缓存 inode、元数据结果、已打开FD、字节、哈希或跨调用路径图；不把不同目录的同 basename 混为一项。

## 等价 RED/GREEN

在同深宽、同55成员的独立真实树，用现行源/各候选实际字节绑定。比较逐文件、每个祖先、root与叶检查顺序、调用数及首个异常。独立writer在 symlink 检查前后、resolve后/read前屏障原位更改同长同mtime内容、替换叶与真实父目录、换成指向原数据的软链、root rename及ABA。检查原路径新开的最终实体；两个观测点之间原本不可见的ABA记未知，不宣称全时检测。错required、词法别名、缺路径、不同父下同名、两处同时坏的首拒、FIFO/目录/特殊文件（有界夹具）、普通文件读错均与原实现对照。能通过同一时序才进入性能比较。

## 收益与原生门

独立真实软件进程同布局交错AB/BA、各32次，无包装计时为主，另行记录探针开销。报告两对分布、每次源检查节省及在真实 WAIT 每步调用数上的效应，不能把单次函数节省冒称整步节省。两对皆超实测扰动且 WAIT 无退化、按旧门每对整步改善至少4.167ms，才准原同配方原生对照；不满足即封存。用984587冻结回复无网、软件EGL独占锁、每臂新真实owner/lease、120 settle及120s、同物理状态首8步和全部实际 WAIT 原分母。核物理步、停止、安全、首次可见及交付、原1:1与5/10s、零普通技能；双独立冷读和原件篡改拒绝。仅在真实角色资格重新绑定后谈新开发调用，本轮无外呼。

## 另案发布方式

历史私有只读tmpfs证实宿主writer不能改隔离副本，未给生产逐项读取的替代授权。若改为发布物身份，必须新版本和登记：核可信发布者/实际完整代码依赖闭包与角色、唯一私有挂载、进程读视图与导入来源，排除可写别名、外来FD、叠挂与namespace逃逸；用独立writer、不同root/世代、同名替换、更新/撤销/重启负控，保留每次真实owner、取消、到期及上游源约束。相同inode不保证内容不变，哈希不是签发。任何不足均不得为现行方法跳过55项。

## 输入 SHA256

- `2d3419909ae43e929deef99461a654b50d720d70f967151ba3901df29369032f`  `/tmp/bigsmall-b0-wait-job-read.bGDfIs/verified-control.json`
- `da8668a83e8f41324516a3d4c90b02eb4fa66ae60ccff3b1d54410cc39a45732`  `/tmp/bigsmall-b0-wait-job-read.bGDfIs/verified-candidate.json`
- `e1d400444a56fdcdf95269fe36444da3b601403f1f5fc3cfefe2c5e84629c5cc`  `/tmp/bigsmall-b0-wait-job-read.bGDfIs/source-probe/inputs.json`
- `b0c367eec4c54ade0c3ef76cb0c71956afba9a7a4d28ac4016db89f12c45fa7f`  `/tmp/bigsmall-b0-wait-job-read.bGDfIs/source-probe/AB.json`
- `47553d746f24ab57fdbb4faf52c1cf41fe66c8efcae5d4faeeaecfc7e7a826ff`  `/tmp/bigsmall-b0-wait-job-read.bGDfIs/source-probe/BA.json`
- `666a712ee276398fdb35002cc3ca46836a40d0e014ea5022e77e97ca1cc36e0e`  `/tmp/bigsmall-b0-wait-job-read.bGDfIs/source-probe/source-controls.json`
- `818a7998d68dcc79078ff54a065899cde28b3b053ba07c94b7eef3e0a7993464`  `/tmp/bigsmall-b0-wait-job-read.bGDfIs/source-probe/measure_source.py`
- `9311e36d7983ee14d12504af3881072d5f9899cd9a619df89945fdeffd3017ea`  `/tmp/bigsmall-b0-wait-job-read.bGDfIs/source-probe/source-controls.py`
- `47b5fe6708c1c87070391c870c7f3dd8a0dc9bc7bc03278fafa51f7b1229277f`  `/tmp/bigsmall-b0-wait-attribution.cagVJa/cold-forward.json`
- `47b5fe6708c1c87070391c870c7f3dd8a0dc9bc7bc03278fafa51f7b1229277f`  `/tmp/bigsmall-b0-wait-attribution.cagVJa/cold-reverse.json`
- `3efdae1d9e9b46efb57529cea2bbc384bbe89c61be87dab773b325c8d4d8c9cd`  `/tmp/bigsmall-b0-wait-attribution.cagVJa/native_with_probe.py`
- `6782506166c7582ed7bec6bf388c78c21100ef6a91951cac68d85f004a3497f0`  `/tmp/bigsmall-b0-wait-attribution.cagVJa/run-lane.sh`
- `66a0e27047e530a141259f1d74155d404d71a4d7cae4520f7e0c87140dbe87e2`  `/tmp/bigsmall-b0-wait-attribution.cagVJa/source/assets/robots/franka_panda/scene.xml`
- `2c6c8443747ba5f324d045879cf04362f62c62be9f0a00f9a68e7906dd95fb1e`  `/tmp/bigsmall-b0-wait-attribution.cagVJa/source/scripts/probe_rgbd_model.py`
- `2d82d3ef391e46c5009e4bf011c840a40f3b14879361106a9c26060b9e9a2463`  `/tmp/bigsmall-b0-wait-attribution.cagVJa/source/scripts/probe_rgbd_roles.py`
- `5f843697993fef7b19a0f1c188556ed246eb1655dbec22a13e8ca1c9c9b7fd9f`  `/tmp/bigsmall-b0-wait-attribution.cagVJa/source/scripts/run_rgbd_pilot.py`
- `2b868e844a4f104aba4cf70af97955115db131ee75669bab574adaf527420363`  `/tmp/bigsmall-b0-wait-attribution.cagVJa/source/src/cloud_edge_robot_arm/datasets/rgbd/capture.py`
- `dba68e874a0b6b128beed39a8b416449d982a6a13bd16ac8c084486788246738`  `/tmp/bigsmall-b0-wait-attribution.cagVJa/source/src/cloud_edge_robot_arm/datasets/rgbd/models.py`
- `cb46973249c6bc122b45c33bdcf5ba92a3caa84682f174d9f3dff84f47dc3f39`  `/tmp/bigsmall-b0-wait-attribution.cagVJa/source/src/cloud_edge_robot_arm/edge/evidence/conditions.py`
- `25553a2957d78fbf78c55cb57b4dd90da5095dbebcc68705e885933317e73e42`  `/tmp/bigsmall-b0-wait-attribution.cagVJa/source/src/cloud_edge_robot_arm/edge/evidence/models.py`
- `cb71ee7c8e05bdb751b34ce6be17c0c7fa29d7cd20fa557b240592d426552674`  `/tmp/bigsmall-b0-wait-attribution.cagVJa/source/src/cloud_edge_robot_arm/edge/evidence/validator.py`
- `9e38a56ba3c4cfe80b8cb17f9deb39917b342c3b7658ea3c88c2f1c31ce37a12`  `/tmp/bigsmall-b0-wait-attribution.cagVJa/source/src/cloud_edge_robot_arm/edge/recovery/verification_router.py`
- `d0ecfd4a5616b5404524554224280376e3f2dc56670417ce05e35c82aa648bc2`  `/tmp/bigsmall-b0-wait-attribution.cagVJa/source/src/cloud_edge_robot_arm/edge/runtime/skill_executor.py`
- `e2afac8c9f2e06270b9975562842d56177d2aa9ed05b833f0126f64951156cf9`  `/tmp/bigsmall-b0-wait-attribution.cagVJa/source/src/cloud_edge_robot_arm/edge/safety/shield.py`
- `c02f6966eeeef459cf9dd454b1658cece0768dc69f48f0e74184d394bbbec09e`  `/tmp/bigsmall-b0-wait-attribution.cagVJa/source/src/cloud_edge_robot_arm/model_control/endpoint_security.py`
- `f41ac5606e0c363df7c6af8eb556b4e6a4e59143689f01b69b960d9873a871b7`  `/tmp/bigsmall-b0-wait-attribution.cagVJa/source/src/cloud_edge_robot_arm/model_control/service.py`
- `eada5b4ef32ba37f0cf5b0b29df219aa7174fc3c710844182e3bfdbde8ee8647`  `/tmp/bigsmall-b0-wait-attribution.cagVJa/source/src/cloud_edge_robot_arm/repositories/event_autonomy/memory.py`
- `23ced98b1ed778ba951e65ecdf3d68593d4d38c584951f7bfa5f3531898e9d9c`  `/tmp/bigsmall-b0-wait-attribution.cagVJa/source/src/cloud_edge_robot_arm/repositories/event_autonomy/protocol.py`
- `3204ba036610ed3831a4b56493f6a4566346a7b9342cc366d38f24753f225526`  `/tmp/bigsmall-b0-wait-attribution.cagVJa/source/src/cloud_edge_robot_arm/repositories/event_autonomy/sqlite.py`
- `97f4f47d96beb1f64f9bb0be0182aa23069ba1ab0fed75f192ed87d6d5a52501`  `/tmp/bigsmall-b0-wait-attribution.cagVJa/source/src/cloud_edge_robot_arm/repositories/event_autonomy/visual_bootstrap.py`
- `2033d8d00634dc441a5d3bfbe797207d79dbfcbcf754312c84c7dd5028ef09ba`  `/tmp/bigsmall-b0-wait-attribution.cagVJa/source/src/cloud_edge_robot_arm/repositories/event_autonomy/visual_capture_only.py`
- `71dfb0d49077baebe0a9e087206d87a5c9faf085fc2fdd4e32f3d3e800414bf6`  `/tmp/bigsmall-b0-wait-attribution.cagVJa/source/src/cloud_edge_robot_arm/repositories/event_autonomy/visual_owner.py`
- `1c2c2a8e2bbfa61ae196cfa2eb36e285a891e6f4420174e56d864d3cfc93d16c`  `/tmp/bigsmall-b0-wait-attribution.cagVJa/source/src/cloud_edge_robot_arm/repositories/event_autonomy/visual_supervision.py`
- `ea82e2cc448f41608ba377f9bc439f3d16c3e4805ba68e156762cf43d0f68703`  `/tmp/bigsmall-b0-wait-attribution.cagVJa/source/src/cloud_edge_robot_arm/repositories/event_autonomy/visual_verification.py`
- `bc9d5a70086e3226191a81ce62e7153b54d87d157adea6f40729c79cb1b41395`  `/tmp/bigsmall-b0-wait-attribution.cagVJa/source/src/cloud_edge_robot_arm/research/network.py`
- `b1fa45a96837072d7bcf8cec57d1a7ae01dceeabec0131503b6aee5ab27dd90b`  `/tmp/bigsmall-b0-wait-attribution.cagVJa/source/src/cloud_edge_robot_arm/research/operational_time_v1.py`
- `b59302bfa4d2fcd54383ed653a638106b733ec4fe02689511f7ac4d13fd9f77e`  `/tmp/bigsmall-b0-wait-attribution.cagVJa/source/src/cloud_edge_robot_arm/research/pilot.py`
- `c1572023c77c0bc7ca5fb6553b2fb8d6084ebe4f879fa29b52be05541f0cc4cf`  `/tmp/bigsmall-b0-wait-attribution.cagVJa/source/src/cloud_edge_robot_arm/research/pilot_preplan_originals.py`
- `e766114f4242528575f83c4c23effeb377b3869ca258cd6b18cf7b613de77320`  `/tmp/bigsmall-b0-wait-attribution.cagVJa/source/src/cloud_edge_robot_arm/research/pilot_worker.py`
- `eaf4b2936b06f96bfa84b53ac713d7724f468fa3987a7596341cb947e16bfcd7`  `/tmp/bigsmall-b0-wait-attribution.cagVJa/source/src/cloud_edge_robot_arm/research/protocol.py`
- `474edd2f17ab644565710beaadfd9e4fd6cfa519f7ce4762637fbbc42e496332`  `/tmp/bigsmall-b0-wait-attribution.cagVJa/source/src/cloud_edge_robot_arm/research/raw_episode_v3.py`
- `69cbfd55c37c9dfd675bd0ecbaf50d7b178c77f442cd8735ec59c5b1b2ce9c64`  `/tmp/bigsmall-b0-wait-attribution.cagVJa/source/src/cloud_edge_robot_arm/simulation/mujoco/backend.py`
- `d85aa6eda7c9f658f2e3bb550c44b3462ebd65e290d5c7d9b79fa30639136e2f`  `/tmp/bigsmall-b0-wait-attribution.cagVJa/source/src/cloud_edge_robot_arm/simulation/mujoco/camera.py`
- `e4e33ff48dc4092de56f2ae4b7a79a37b6879a596bda22e71e8451d2d2aab9b4`  `/tmp/bigsmall-b0-wait-attribution.cagVJa/source/src/cloud_edge_robot_arm/simulation/mujoco/skill_robot.py`
- `03db3633bd25f15fc746ebe8c45c282de43f1a9b2111983bac633b6ce59edf62`  `/tmp/bigsmall-b0-wait-attribution.cagVJa/source/src/cloud_edge_robot_arm/simulation_runtime/sqlite_repository.py`
- `c45009beb3f32ad222fbc3df1de8ecd7166407cff8e6879120ff741950b86b4e`  `/tmp/bigsmall-b0-wait-attribution.cagVJa/source/src/cloud_edge_robot_arm/simulation_runtime/worker.py`
- `74bac4e1b2b0f11799240a88c55e1bfc6d18012f1a501cc9d3463947013548f4`  `/tmp/bigsmall-b0-wait-attribution.cagVJa/source/src/cloud_edge_robot_arm/vision/action_evidence.py`
- `5ed00556a369f04bb2272e068b9ef7fc305d77b0eb142c62fa7e0b5608bdc2a7`  `/tmp/bigsmall-b0-wait-attribution.cagVJa/source/src/cloud_edge_robot_arm/vision/capture.py`
- `e6875ca57074df9dbc7bd235c17a66580ca3885aa6dd1e32ab4355b17a407a40`  `/tmp/bigsmall-b0-wait-attribution.cagVJa/source/src/cloud_edge_robot_arm/vision/defaults.py`
- `7f9e255b9d35dbec1226c60ea81f2c0b593225a4930c976bd8f17aa38e9b64f4`  `/tmp/bigsmall-b0-wait-attribution.cagVJa/source/src/cloud_edge_robot_arm/vision/evaluation.py`
- `a311743beb405c8bf3ff406e48084ebc1754b388c6c7639ff00517753d36116b`  `/tmp/bigsmall-b0-wait-attribution.cagVJa/source/src/cloud_edge_robot_arm/vision/execution.py`
- `1e7e22f27b19e87a6409d3b521ca2e5d944af967064e4c0e4c3ec9dc56279950`  `/tmp/bigsmall-b0-wait-attribution.cagVJa/source/src/cloud_edge_robot_arm/vision/frozen_model.py`
- `1908ec9dfde0c6255d0cb5f07d16cfd889b6f948f1225f1c20762996eaf4e1af`  `/tmp/bigsmall-b0-wait-attribution.cagVJa/source/src/cloud_edge_robot_arm/vision/messages.py`
- `4b54bef1d2b81b8c912329c5102b2599ad72f0821dcfc4df8fc78873add842e0`  `/tmp/bigsmall-b0-wait-attribution.cagVJa/source/src/cloud_edge_robot_arm/vision/model_resolver.py`
- `9e4eb325df202fc08b583eef4a90beba3ce6969f04850fb10d76510341b0509c`  `/tmp/bigsmall-b0-wait-attribution.cagVJa/source/src/cloud_edge_robot_arm/vision/observations.py`
- `d38cf2c6fb578aa646b3dbc2d2865d952e56c4142d8951951edd82adb82dfaf0`  `/tmp/bigsmall-b0-wait-attribution.cagVJa/source/src/cloud_edge_robot_arm/vision/online_intent.py`
- `d9c0383ab50d63d98d66fceee58a564163fe4c3f9ad87efade41e603984faaf5`  `/tmp/bigsmall-b0-wait-attribution.cagVJa/source/src/cloud_edge_robot_arm/vision/operational_windows.py`
- `e2043dd40ee6bc23fb6138cafc6aa9c4e9f1a2c784d5b5f66d1940b3ad169b90`  `/tmp/bigsmall-b0-wait-attribution.cagVJa/source/src/cloud_edge_robot_arm/vision/owner_registration.py`
- `58e1821cf576cd1563b780a4d450da1a03b8e192272811c137e1e2ab21daeda6`  `/tmp/bigsmall-b0-wait-attribution.cagVJa/source/src/cloud_edge_robot_arm/vision/planner.py`
- `716c8cdc18e1da9fe456d3d65cce23d374e0f38052b03aa9dc8f0b8324d05bf0`  `/tmp/bigsmall-b0-wait-attribution.cagVJa/source/src/cloud_edge_robot_arm/vision/raw_recorder_v3.py`
- `0d134caf57e32953c7f67f55855f6bd5261f8fb59820698c57c82047be448b96`  `/tmp/bigsmall-b0-wait-attribution.cagVJa/source/src/cloud_edge_robot_arm/vision/role_models.py`
- `d6e6c7a42cc57a2ef0aa2e205c6499fe84244be53c8ca91241137265d2fc69dc`  `/tmp/bigsmall-b0-wait-attribution.cagVJa/source/src/cloud_edge_robot_arm/vision/runtime_binding.py`
- `0c452d542f91f82187f4abbf1dee5005c32229cc9c5a306f42e9e3cbba733d6e`  `/tmp/bigsmall-b0-wait-attribution.cagVJa/source/src/cloud_edge_robot_arm/vision/task_semantics.py`
- `4726f87207d271dfad133852677a50abdc9b267b7a8688742cc87c6869dbc0ae`  `/tmp/bigsmall-b0-wait-attribution.cagVJa/source/src/cloud_edge_robot_arm/vision/top_grasp.py`
- `1a34ac6aa012cd58ab9016387310ebea044169b05b59286f4c5a8c540d3c6afc`  `/tmp/bigsmall-b0-wait-attribution.cagVJa/source/src/cloud_edge_robot_arm/vision/tracking.py`
- `de95ed7cdf6b960e00598cde4b4a157ba7276040cd9d60980b5348b063ff359b`  `/tmp/bigsmall-b0-wait-attribution.cagVJa/source/src/cloud_edge_robot_arm/vision/worker_owner.py`
- `f0157cd2b17835726677a5b4209a941267cc5748357bfdb7d6ee0b6f05590029`  `/tmp/bigsmall-b0-wait-attribution.cagVJa/source/src/cloud_edge_robot_arm/vision/worker_runtime.py`
- `ed8ece3a8bb018ab856009d52e06dbce5c8772f745b9c88620f587cfe1333063`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-fresh-wait-job-read-20261205/plan.json`
- `d51d96ba449b3654bdcadd5c3ae5158721aa524e06c94cead507d7cd5068b2d7`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-private-release-source-20261205/plan.json`
- `5a649e7dcc58df36cd21f14c2373c927d3294d2c032657a15a974634e8156a68`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-private-release-source-20261205/verification.public.json`
- `267beaedde0366646c2993e264800ee0183b6cb53097fd872beab816109c430a`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-private-release-source-20261205/step-report.md`
- `dbf4c3d3959538087eaf33afce4ae75e9138388dd089660eb148fcec441dd6ed`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-private-release-namespace-receipt-20261205/plan.json`
- `f3b20c3f11b140b61641923ffabbc8b5d9b890157f60278d451b0e1f5d8fccb6`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-worker-ancestor-reuse-20261202/plan.json`
- `6638b1ad1eaf9d76f2264559935786538658863c0e61e6926bdfe4b6e0e85f8a`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-worker-ancestor-reuse-20261202/step-report.md`
- `2b7062bbb6df6d96436aafbff10ea8ed514067062a54012a3014323ea5a64a46`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-source-fresh-read-20261202/plan.json`
- `580c3487e3a0da6c4657fc0caca11cdc47514a7263a675b9fbc9a109ccc090e1`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-source-fresh-read-20261202/step-report.md`
