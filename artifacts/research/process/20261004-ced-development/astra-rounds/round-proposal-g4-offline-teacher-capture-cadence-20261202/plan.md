# G4 离线教师 RGB-D 采样节奏验证计划

制定模型 gpt-6.2-astra。当前仅为计划。

独立开发首例第六次调度时 60s BOOTTIME 超时，4358 个状态，4357 个执行器行，已完成五个动作；LIFT 窗口上界 22.012076927s，未产生独立 T5 结果。

离线教师在动作边界显式采集；若严格限定读者与零噪声，逐步 RGB/depth 刷新可能是可消除的墙钟开销，等价性和整例表现有待真实测量。

原始真实超时为既有失败；预声明的负例拒绝和共同诊断停止为预期。其他失败须先生成下一轮 Astra 计划。

主树 dfa3c50f41fd458734b1de233e27d948af1918d5，嵌套源 4dadac8ccb51a09a3236ae146c1c128f137e0057。

## 1. 复核输入和可达读取

在独立导出目录逐字节复核所列摘要、Git 树和实际导入。对照旧 v3 source-archive、扩展运行清单及新增依赖，登记每个差异。沿 _collect_physical → plain MuJoCoSkillRobot → run_teacher_episode → 各技能、运动控制、hold、_dwell 和显式 _capture 核对每次 step 返回值及缓存帧的所有消费者，包括故障、观察器、action/checkpoint、清理和 recorder。核对相机 RNG、初始帧、场景有效噪声、sensor scope 和 execution guard 生命周期。禁止通过试调会关闭受保护执行的 context 来探测资格。任何未知读取或未能证明适用即维持默认路径。

## 2. 固定现场和比较终点

从已冻结独立池按原顺序选第 2 个符合历史、几何排除条件的样本作纯诊断；保存 case 身份、种子、完整配置、选择序和 SHA。排除原独立首例和所有 canonical/historical，禁止按表现换例。单独诊断命名空间不调用分配/执行入口、不写既有 ledger；以后将该物理样本加入排除集。两个独立进程同 CPU EGL 软件渲染器、同资源和独占锁、同种子各自真实 reset、原 settle 和 TARGET_MOTION→完成，再分别以默认/已有 context 运行真正教师。固定两侧终点为 LIFT 后第一次显式 post-capture 完成（第四个已返回动作的 recorder 帧写入后，在 AFTER_CAPTURE 检查点抛出预声明 sentinel；在 context 外捕获，核对无末尾额外图像且默认状态恢复），逐侧保持真实 BOOTTIME 整体 1800s、故障开始 60s，以及原物理与空间预算。若任一侧未达终点，只报告共同前缀和失败，无资格进入修改。

## 3. 锁定等价判据和时间证据

采集只读诊断轨迹，区分 renderer RGB、depth、显式 capture、隐式刷新、成功退出刷新，记录 BOOTTIME、分动作区间、调用次数及 LIFT 耗时。按同一真实物理步对齐全部动作、故障、命令、执行器请求、接触、qpos/qvel、完整状态、RNG 状态、sim time 和 observer 顺序。每次显式捕获记录有序步号、RGB/depth 的 dtype/shape/字节摘要及标定、相机参数、物体状态和 recorder 内容。要求确定性内容逐项完全一致；仅独立生成的 UUID/真实时间按首次出现双射和引用一致性/单调性比较，保留原值。禁止屏蔽物理、深度或状态差异。两侧均证明末尾清理与 scope 恢复。前缀人为终止单列，不充当成功退出测试。

## 4. 负例与准入

以全新后端测试自然正常 scope 退出一次真实最终更新、抛出异常/真实限时中断退出不额外更新、默认渲染恢复。覆盖嵌套、带非零场景或有效传感噪声、缺失初始缓存、消费 step 返回值/robot.observe、视觉伺服、训练/在线、guard 已用、meter 与 observer 生命周期，生产选择分支必须保持原语义；保留实际 v3 wall owner 和每步仪表，不能把它等同于其他 meter 并取消。先验证二者能共存，否则停。任何误启用、额外渲染、顺序改变、守卫副作用或新根因即保留失败，转新轮。

## 5. 限定实施与回归

仅当完整前缀等价、负例通过且候选实际前缀总时间及 LIFT 时间均减少，并且教师期间逐步隐式刷新次数确实减少时，才在独立导出的 G4 _collect_physical 内围绕唯一 run_teacher_episode 调用采用已有 context。准入限定于本轮可证明的独立开发 G4 offline T5、确切普通机器人/相机及零噪声、初始帧、无受限 lifecycle/竞争 scope/额外消费者；其余默认。不得修改共享 backend、teacher、控制器、相机、动作和预算。若无法在调用点可靠限界，停止实施。增加窄回归，执行真实 CPU EGL 与相关既有 protocol/teacher、dispatch、wall readback 测试并保存原始输出、diff、命令和 SHA。通过时间判据仅授权一次试验，不预言完整恢复。

## 6. 单次独立真实运行

仅在上述条件通过后，从完整修订源码和测试、实际导入与资产清单依照正常 v1/v2/v3 prepare 新建独立 namespace；保持 v3 审核来源、预算/验证器、proof 链和生产入口约束，逐项校验新 archive 对应实际运行字节，禁止覆盖旧 SHA、强制绕过固定摘要、自签替代所需审批或修改旧源。若正常准备无法接受变更，留在 CPU 开发验证，交新轮。执行前冻结整池和顺序，重新排除全部历史与规范场景、前次独立案例、诊断样本及其池和云对照几何，验证真实 renderer/CPU/独占锁、磁盘、无 provider/网络、wall owner 和预算。取第一个合法固定行，仅分配一次，真实故障开始后 60s BOOTTIME/整次 1800s，保留终态、失败、T5、原始帧、物理和执行器序列、完整时钟及动作清单，独立读回重复验证。无同例重试、无失败补跑。

## 7. 核验与交付

分别列出开发诊断/回归、单次独立真实结果、正式验收状态。未产生完整 T5 proof 的结局记录为对应失败或未验证。前缀、单样本提速和独立开发成功均不能关闭正式研究门。复核 canonical 仍 2/200、0003 v4 仅 prepare 及前次独立记录逐字节不变。步骤报告汇入阶段总结；按交付边界提交、推送并核对三方 SHA，完整批量 raw 仅依既有边界管理。

## 输入文件与 SHA256

- `29c06a773555e6709c5c77c0f665aa3e618939ffa511413a51756018dd078823`  `cache/worktrees/harness-candidate-v10-phase2-20261121/src/cloud_edge_robot_arm/research/protocol_generation.py`
- `7c773c25680c0bc47600c51251fda79173ebf729a9f3606661c72f5485890cd2`  `cache/worktrees/harness-candidate-v10-phase2-20261121/src/cloud_edge_robot_arm/research/recovery_wall_readback.py`
- `6fa519758f71dcd11aa0ea1e4c86e64605edf18aac57aeb7a60d92c01666c07e`  `cache/worktrees/harness-candidate-v10-phase2-20261121/src/cloud_edge_robot_arm/datasets/rgbd/teacher.py`
- `2b868e844a4f104aba4cf70af97955115db131ee75669bab574adaf527420363`  `cache/worktrees/harness-candidate-v10-phase2-20261121/src/cloud_edge_robot_arm/datasets/rgbd/capture.py`
- `74f405dd26a96bee86d3f4cf7bb9bdb847877667ff40d57bb2f55a1f49eca2c7`  `cache/worktrees/harness-candidate-v10-phase2-20261121/src/cloud_edge_robot_arm/simulation/mujoco/backend.py`
- `af1d6659ea616b112326582a956fc2a929644a9a74af5d35538fcb897fffe4b2`  `cache/worktrees/harness-candidate-v10-phase2-20261121/src/cloud_edge_robot_arm/simulation/mujoco/camera.py`
- `447bab05a8d70f8515e96e7752e05ea5d587bbf7f8a10e2be504531eae51d5b4`  `cache/worktrees/harness-candidate-v10-phase2-20261121/src/cloud_edge_robot_arm/simulation/mujoco/skill_robot.py`
- `9f1179a16aa3ef035c5eb452a900ff221050105455d058c2e3316d664f70307b`  `cache/worktrees/harness-candidate-v10-phase2-20261121/src/cloud_edge_robot_arm/simulation/mujoco/motion_controller.py`
- `29c06a773555e6709c5c77c0f665aa3e618939ffa511413a51756018dd078823`  `cache/research/proposal-all-tests-sol62-20261130/g4-native-independent-development-20261202-01/runtime/src/cloud_edge_robot_arm/research/protocol_generation.py`
- `7c773c25680c0bc47600c51251fda79173ebf729a9f3606661c72f5485890cd2`  `cache/research/proposal-all-tests-sol62-20261130/g4-native-independent-development-20261202-01/runtime/src/cloud_edge_robot_arm/research/recovery_wall_readback.py`
- `6fa519758f71dcd11aa0ea1e4c86e64605edf18aac57aeb7a60d92c01666c07e`  `cache/research/proposal-all-tests-sol62-20261130/g4-native-independent-development-20261202-01/runtime/src/cloud_edge_robot_arm/datasets/rgbd/teacher.py`
- `2b868e844a4f104aba4cf70af97955115db131ee75669bab574adaf527420363`  `cache/research/proposal-all-tests-sol62-20261130/g4-native-independent-development-20261202-01/runtime/src/cloud_edge_robot_arm/datasets/rgbd/capture.py`
- `74f405dd26a96bee86d3f4cf7bb9bdb847877667ff40d57bb2f55a1f49eca2c7`  `cache/research/proposal-all-tests-sol62-20261130/g4-native-independent-development-20261202-01/runtime/src/cloud_edge_robot_arm/simulation/mujoco/backend.py`
- `af1d6659ea616b112326582a956fc2a929644a9a74af5d35538fcb897fffe4b2`  `cache/research/proposal-all-tests-sol62-20261130/g4-native-independent-development-20261202-01/runtime/src/cloud_edge_robot_arm/simulation/mujoco/camera.py`
- `447bab05a8d70f8515e96e7752e05ea5d587bbf7f8a10e2be504531eae51d5b4`  `cache/research/proposal-all-tests-sol62-20261130/g4-native-independent-development-20261202-01/runtime/src/cloud_edge_robot_arm/simulation/mujoco/skill_robot.py`
- `9f1179a16aa3ef035c5eb452a900ff221050105455d058c2e3316d664f70307b`  `cache/research/proposal-all-tests-sol62-20261130/g4-native-independent-development-20261202-01/runtime/src/cloud_edge_robot_arm/simulation/mujoco/motion_controller.py`
- `5596a380df0f027702815d1541b6dfd5c9a64e419d83573b13c6f86ec72cbd2a`  `cache/research/proposal-all-tests-sol62-20261130/g4-native-independent-development-20261202-01/v3-archive-inputs-01/source-archive/scripts/generate_rgbd_protocol_evidence.py`
- `7eb9f09b882840c6a9bdc8533436ec8d555eb243ed0959b300cb34a4b7a5f08e`  `cache/research/proposal-all-tests-sol62-20261130/g4-native-independent-development-20261202-01/v3-archive-inputs-01/source-archive/tests/test_recovery_dispatch_journal.py`
- `1cae2453566eba7173e14b0f6f2deb94500edd02d16f19b615db43784305c5d5`  `cache/research/proposal-all-tests-sol62-20261130/g4-native-independent-development-20261202-01/v3-archive-inputs-01/source-archive/tests/test_recovery_wall_readback.py`
- `637250ab79a6f83f0e45b76afcebedf414e02e6c4fc6274cd06503267af10b85`  `cache/research/proposal-all-tests-sol62-20261130/g4-native-independent-development-20261202-01/v3-archive-inputs-01/source-archive/tests/test_protocol_generation_sources.py`
- `2199dacce74d62ae8d434110eef466d0136898005c9559581568873f74d7606e`  `cache/research/proposal-all-tests-sol62-20261130/g4-native-independent-development-20261202-01/v3-archive-inputs-01/source-archive/src/cloud_edge_robot_arm/simulation/models.py`
- `1e39d88a06176f1cd1d533cc9369c6f74756773e11faf069aa9b7a7fd705c849`  `cache/research/proposal-all-tests-sol62-20261130/g4-native-independent-development-20261202-01/v3-archive-inputs-01/source-archive/src/cloud_edge_robot_arm/simulation/config.py`
- `f488086f82b32156a68409760ab6407b69bf2ddda0434524971143bfb8711f01`  `cache/research/proposal-all-tests-sol62-20261130/g4-native-independent-development-20261202-01/v3-archive-inputs-01/source-archive/src/cloud_edge_robot_arm/edge/robot_adapter.py`
- `7c773c25680c0bc47600c51251fda79173ebf729a9f3606661c72f5485890cd2`  `cache/research/proposal-all-tests-sol62-20261130/g4-native-independent-development-20261202-01/v3-archive-inputs-01/source-archive/src/cloud_edge_robot_arm/research/recovery_wall_readback.py`
- `29c06a773555e6709c5c77c0f665aa3e618939ffa511413a51756018dd078823`  `cache/research/proposal-all-tests-sol62-20261130/g4-native-independent-development-20261202-01/v3-archive-inputs-01/source-archive/src/cloud_edge_robot_arm/research/protocol_generation.py`
- `aba69e8815a9e4873b6cd5b1a8fffe1cdc8c3a5004b9f498559ea6a5cada9154`  `cache/research/proposal-all-tests-sol62-20261130/g4-native-independent-development-20261202-01/v3-archive-inputs-01/source-archive/src/cloud_edge_robot_arm/research/protocol_evidence.py`
- `eaf4b2936b06f96bfa84b53ac713d7724f468fa3987a7596341cb947e16bfcd7`  `cache/research/proposal-all-tests-sol62-20261130/g4-native-independent-development-20261202-01/v3-archive-inputs-01/source-archive/src/cloud_edge_robot_arm/research/protocol.py`
- `5911ca0b73d89417bb393e334da1541b889e7566353b679134441f66b5e1415e`  `cache/research/proposal-all-tests-sol62-20261130/g4-native-independent-development-20261202-01/v3-archive-inputs-01/source-archive/src/cloud_edge_robot_arm/research/recovery_dispatch_readback.py`
- `12424f34802d1b08c32624c423e3f113760b26ad6302736df17e968b9216e5a7`  `cache/research/proposal-all-tests-sol62-20261130/g4-native-independent-development-20261202-01/v3-archive-inputs-01/source-archive/src/cloud_edge_robot_arm/vision/capture.py`
- `42e3c2b6a00c1e48db15da8e79ccda4af72eb6a1262d000e68c674eaa5261b4a`  `cache/research/proposal-all-tests-sol62-20261130/g4-native-independent-development-20261202-01/v3-archive-inputs-01/source-archive/src/cloud_edge_robot_arm/vision/observations.py`
- `d9b3888fca6bb46c62326c9bf5fd49cf4c646ce21cf29994315107bf41d79464`  `cache/research/proposal-all-tests-sol62-20261130/g4-native-independent-development-20261202-01/v3-archive-inputs-01/source-archive/src/cloud_edge_robot_arm/contracts/models.py`
- `9f1179a16aa3ef035c5eb452a900ff221050105455d058c2e3316d664f70307b`  `cache/research/proposal-all-tests-sol62-20261130/g4-native-independent-development-20261202-01/v3-archive-inputs-01/source-archive/src/cloud_edge_robot_arm/simulation/mujoco/motion_controller.py`
- `447bab05a8d70f8515e96e7752e05ea5d587bbf7f8a10e2be504531eae51d5b4`  `cache/research/proposal-all-tests-sol62-20261130/g4-native-independent-development-20261202-01/v3-archive-inputs-01/source-archive/src/cloud_edge_robot_arm/simulation/mujoco/skill_robot.py`
- `a0b5891a70752400dcf0dea0cbe837476114148000b9eb345c27fe468860af50`  `cache/research/proposal-all-tests-sol62-20261130/g4-native-independent-development-20261202-01/v3-archive-inputs-01/source-archive/src/cloud_edge_robot_arm/simulation/mujoco/episode_evaluator.py`
- `af1d6659ea616b112326582a956fc2a929644a9a74af5d35538fcb897fffe4b2`  `cache/research/proposal-all-tests-sol62-20261130/g4-native-independent-development-20261202-01/v3-archive-inputs-01/source-archive/src/cloud_edge_robot_arm/simulation/mujoco/camera.py`
- `74f405dd26a96bee86d3f4cf7bb9bdb847877667ff40d57bb2f55a1f49eca2c7`  `cache/research/proposal-all-tests-sol62-20261130/g4-native-independent-development-20261202-01/v3-archive-inputs-01/source-archive/src/cloud_edge_robot_arm/simulation/mujoco/backend.py`
- `7c05f53e92898bf4ef5cfa62d38b08782a6620edf0cb96edf5a91ababa89e2de`  `cache/research/proposal-all-tests-sol62-20261130/g4-native-independent-development-20261202-01/v3-archive-inputs-01/source-archive/src/cloud_edge_robot_arm/datasets/rgbd/scene_sampler.py`
- `dba68e874a0b6b128beed39a8b416449d982a6a13bd16ac8c084486788246738`  `cache/research/proposal-all-tests-sol62-20261130/g4-native-independent-development-20261202-01/v3-archive-inputs-01/source-archive/src/cloud_edge_robot_arm/datasets/rgbd/models.py`
- `2b868e844a4f104aba4cf70af97955115db131ee75669bab574adaf527420363`  `cache/research/proposal-all-tests-sol62-20261130/g4-native-independent-development-20261202-01/v3-archive-inputs-01/source-archive/src/cloud_edge_robot_arm/datasets/rgbd/capture.py`
- `6fa519758f71dcd11aa0ea1e4c86e64605edf18aac57aeb7a60d92c01666c07e`  `cache/research/proposal-all-tests-sol62-20261130/g4-native-independent-development-20261202-01/v3-archive-inputs-01/source-archive/src/cloud_edge_robot_arm/datasets/rgbd/teacher.py`
- `2b132003bfa467f30feb9916ed617d9a30ff66b340f7cd45df144ee4d9bbebe2`  `cache/research/proposal-all-tests-sol62-20261130/g4-native-independent-development-20261202-01/runtime-expanded.sha256.json`
- `8b80262e02cb40b4858421b07b980d7643ca207f7f3d402ba97bd30272db137e`  `cache/research/proposal-all-tests-sol62-20261130/g4-native-independent-development-20261202-01/runtime.sha256.json`
- `de034d2c67bcc98b5bba4947f89ab97fd3268c047c606725161f31e6c7a3961c`  `cache/research/proposal-all-tests-sol62-20261130/g4-native-independent-development-20261202-01/independent-readback.json`
- `de034d2c67bcc98b5bba4947f89ab97fd3268c047c606725161f31e6c7a3961c`  `cache/research/proposal-all-tests-sol62-20261130/g4-native-independent-development-20261202-01/independent-readback-repeat.json`
- `9ac46e4d924973b1b7c6cff39c1107d42d20c94169f5657cf619a8230a1269ce`  `cache/research/proposal-all-tests-sol62-20261130/g4-native-independent-development-20261202-01/selection-audit.json`
- `824a4320f024f16d8147148fd4b4247ae029325d02d83e5990f08443ebf5d984`  `cache/research/proposal-all-tests-sol62-20261130/g4-native-independent-development-20261202-01/history-catalog.json`
- `4d75fd891ae7d3bc3af6749f335bf184aee35e328d1b10cad6a33b64ce238c93`  `cache/research/proposal-all-tests-sol62-20261130/g4-native-independent-development-20261202-01/cloud-pair-geometry-exclusion.json`
- `5c6f93b2e21b2b8a773ee6d99eaca5d66704a80eeecab3789b2592368ade96d6`  `cache/research/proposal-all-tests-sol62-20261130/g4-native-independent-development-20261202-01/canonical-protocol-before.json`
- `e66288fda1867d64eb21ef07d166d25417e3f96dd0667b50ab91db293a50435b`  `cache/research/proposal-all-tests-sol62-20261130/g4-native-independent-development-20261202-01/v1/pools.json`
- `8ec1f2583cfc439b8f4097d42231497d8d76d36ab37289402848ee5cbbc3afc1`  `cache/research/proposal-all-tests-sol62-20261130/g4-native-independent-development-20261202-01/v1/schedules.json`
- `84f88ec84f288c1f9be91d5fe8a47df075235e10b6633e40dc485f64ab1c58d3`  `cache/research/proposal-all-tests-sol62-20261130/g4-native-independent-development-20261202-01/v1/budgets.json`
- `a6e3be8fea7a46ecd91792f30e9f7d03dafc4dac514e0634b89474589a9a4959`  `cache/research/proposal-all-tests-sol62-20261130/g4-native-independent-development-20261202-01/v1/recipe.json`
- `e44953e5f3032b5b850a6feac276669ec74113b64d5f5cf5a9af1835cfd8bd83`  `cache/research/proposal-all-tests-sol62-20261130/g4-native-independent-development-20261202-01/v1/generation.json`
- `6de8982d0618f2b16b3b47fe9b1cf50f1eb57dbe1cf9b87f2352600530102581`  `cache/research/proposal-all-tests-sol62-20261130/g4-native-independent-development-20261202-01/v3-archive-inputs-01/generation.json`
- `c98473d7ad6522bbc561b7a63ef9e186ddf69564acfcd0e5bb38f82d96c881e5`  `cache/research/proposal-all-tests-sol62-20261130/g4-native-independent-development-20261202-01/raw-attempt-1/teacher-dispatch-02-begin.json`
- `6263c86ef9857a80c06b79d2a507d703c51009419c7ad0823ed2a153b37c4f15`  `cache/research/proposal-all-tests-sol62-20261130/g4-native-independent-development-20261202-01/raw-attempt-1/teacher-dispatch-03-begin.json`
- `4c9b78273ea4d9b48cb38eddb83f1b21608d6d99cf63fb4dbc2a13a3e6659eb6`  `cache/research/proposal-all-tests-sol62-20261130/g4-native-independent-development-20261202-01/raw-attempt-1/teacher-dispatch-06-begin.json`
- `43a4fae5718bcb639e642de6f12f7aa1766d6f66311a7c855f25b86ae21525b5`  `cache/research/proposal-all-tests-sol62-20261130/g4-native-independent-development-20261202-01/raw-attempt-1/raw-step-journal.jsonl`
- `b7b0ade93985971e948125705020a3d3b287e8d8088c9e3fa7fc2d7741640a55`  `cache/research/proposal-all-tests-sol62-20261130/g4-native-independent-development-20261202-01/raw-attempt-1/raw-actuators.jsonl`
- `8043edc5ce35e258a659fd528f114ff7f55d323976dfff7131d3288e1eb5fe9a`  `cache/research/proposal-all-tests-sol62-20261130/g4-native-independent-development-20261202-01/raw-attempt-1/execution-plan.json`
- `713bfe712f1fd4ee716d731f8bcd8a7ca5ddfd2c933083dac80964041658d651`  `cache/research/proposal-all-tests-sol62-20261130/g4-native-independent-development-20261202-01/raw-attempt-1/wall-terminal.json`
- `37517e5f3dc66819f61f5a7bb8ace1921282415f10551d2defa5c3eb0985b570`  `cache/research/proposal-all-tests-sol62-20261130/g4-native-independent-development-20261202-01/raw-attempt-1/teacher-unframed-actions.json`
- `9b8084ce68ae2b6126b0a6a93375d583d516a690235ed0ed784e98a2c3d7c5dc`  `cache/research/proposal-all-tests-sol62-20261130/g4-native-independent-development-20261202-01/raw-attempt-1/raw-fault-events.json`
- `d8af6304c260a5054838fa0b9643fe08e07f08358bc0d71130c723175b29a6d1`  `cache/research/proposal-all-tests-sol62-20261130/g4-native-independent-development-20261202-01/raw-attempt-1/physical-terminal.json`
- `468f365b44feb506f7f17388eb162ab5413c038e01b94fa421bb3ed03e4c40ce`  `cache/research/proposal-all-tests-sol62-20261130/g4-native-independent-development-20261202-01/raw-attempt-1/wall-start.json`
- `676714b559fb4b02d86705f7c6d8e58f8f70d1fd454af35c0c7cf1bf111a241d`  `cache/research/proposal-all-tests-sol62-20261130/g4-native-independent-development-20261202-01/raw-attempt-1/teacher-frames.json`
- `f13c9b834889baa0911af6fb3fe14f52f50475ca081a7f9d32818bc8d469719e`  `cache/research/proposal-all-tests-sol62-20261130/g4-native-independent-development-20261202-01/raw-attempt-1/action-events.json`
- `33eb47244f2636eed91dc6a94e0159cc43dcbb9e0d88f26a9924961557b2c6be`  `cache/research/proposal-all-tests-sol62-20261130/g4-native-independent-development-20261202-01/raw-attempt-1/backend-commands.json`
- `8aadb4d68a170bb32f1268fe357ce4b2a3ca1d4d6c017cb808f607df9bdabc18`  `cache/research/proposal-all-tests-sol62-20261130/g4-native-independent-development-20261202-01/raw-attempt-1/teacher-dispatch-02-end.json`
- `a5bf18d648d56c52084148fb675e130e16a61bad65d600cbeb1330454b4445c3`  `cache/research/proposal-all-tests-sol62-20261130/g4-native-independent-development-20261202-01/raw-attempt-1/teacher-dispatch-06-end.json`
- `c2e6cd1cd61f3d9d4e4293d044b652851969397320928c3406351669e55920df`  `cache/research/proposal-all-tests-sol62-20261130/g4-native-independent-development-20261202-01/raw-attempt-1/teacher-dispatch-01-begin.json`
- `643a047cea738a50c579c869d6598d3bcd17b246ec3d2d188293b1979918c755`  `cache/research/proposal-all-tests-sol62-20261130/g4-native-independent-development-20261202-01/raw-attempt-1/teacher-dispatch-03-end.json`
- `1e3cd9b46252986462f75edbc01e164a72be09af3f7f77675bd72b2c3cbb90c8`  `cache/research/proposal-all-tests-sol62-20261130/g4-native-independent-development-20261202-01/raw-attempt-1/result.json`
- `f7a63782044aa8867a244559685e09ea8d225d534bb6786d48a699986be05383`  `cache/research/proposal-all-tests-sol62-20261130/g4-native-independent-development-20261202-01/raw-attempt-1/teacher-dispatch-04-end.json`
- `d2c963af91337d9b87a52cb90964baca9c4dd470c9438a95fd5677cdb457b3cd`  `cache/research/proposal-all-tests-sol62-20261130/g4-native-independent-development-20261202-01/raw-attempt-1/raw-wall-checks.jsonl`
- `095ff212913f4c21be47285523cdf2b9282928f1ed18c22d27446af72ac19a4b`  `cache/research/proposal-all-tests-sol62-20261130/g4-native-independent-development-20261202-01/raw-attempt-1/teacher-dispatch-05-end.json`
- `c4063398cea595bd4a37fb83e8188a3f454f4f8d27ef9bb5869dd8a078639372`  `cache/research/proposal-all-tests-sol62-20261130/g4-native-independent-development-20261202-01/raw-attempt-1/teacher-dispatch-04-begin.json`
- `7379c3c3962da09901183f9641d256a090d2343e00b5f5a012fd63d7372c1333`  `cache/research/proposal-all-tests-sol62-20261130/g4-native-independent-development-20261202-01/raw-attempt-1/teacher-dispatch-05-begin.json`
- `99cabd07d7322180cf385a208aa0f7e1b8bdfcdec6f79c28daa4c8d5b2d7710d`  `cache/research/proposal-all-tests-sol62-20261130/g4-native-independent-development-20261202-01/raw-attempt-1/raw-observations.jsonl`
- `e21cf4e45b4958562a1e28e2162df628d58ef18bffa1dc2273d32abe6d96236d`  `cache/research/proposal-all-tests-sol62-20261130/g4-native-independent-development-20261202-01/raw-attempt-1/teacher-dispatch-01-end.json`
