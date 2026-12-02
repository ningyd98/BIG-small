# G4 教师前缀执行器观测补充计划

制定模型 gpt-6.2-astra。

两次真实 CPU llvmpipe 运行均达 LIFT 后第 3300 步。3301 物理行、五个显式 RGB-D 边界一致；隐式教师捕获 1453→0，故障到前缀 23.149→4.139 秒，LIFT 15.305→0.364 秒。两份 actuators.json 均为 []，原比较器把两个空数组判为一致；执行器及完整命令等价性尚未验证。

诊断在 apply_scene 之前安装回调，_prepare 重建/关闭后端时 _actuator_observer 被清空。原 _collect_physical 在场景应用后注册；正常每次 mj_step 前以当前 sim_time 和 total_physics_steps+1 发出一个 ActuatorStepObservation。

只修改诊断探针和比较器，独立准备既定负例。保留 02 原始文件、源码摘要、进程结果和初步提速记录。复核输入摘要后使用新的私有输出前缀与新进程。禁止改产品源码、旧 ledger 或已消耗记录。

apply_scene 返回后保存唯一稳定回调引用并进入 backend.observe_actuator_steps，包围原 120 settle、原 TARGET_MOTION 步进及真正 run_teacher_episode 至既定 AFTER_CAPTURE。核对回调身份及 episode 在 settle 前后、真实 fault 完成、教师检查点与退出 scope 前一致，退出后释放。按原样保存每行所有字段，退出会话前保存完整 backend.command_records，和既有 actions 的 command_seq_start/end 对照。不得人工回填。

比较器先验要求每侧 3300 个执行器行，step 严格 1..3300，所有行对应唯一 live episode，每步的 pre 时间匹配真实步开始，以实际物理观察时序和原始证据核验；3301 物理行保留教师入口重复观察的既有语义。比较完整执行器目标、控制、关节、重力、手指、增益、范围等确定性值以及全量顺序。命令非空且序列、动作区间、步、控制参数、结果及 episode 引用全部相符；原始 ID/UTC 时间保留，独立生成标识仅作一一映射，时间按既定顺序与引用校验。两个空数组、截短、同值重复、缺步、乱序和单字段篡改均须导致比较失败，可用临时派生副本测试。

使用同一冻结实际导入源、原锁、相同真实软件 EGL 和 recovery-0002 场景/参数，两次独立重置、原 1800/60s BOOTTIME 限制、原 360/361 时序与 LIFT 后终点。仅独立诊断，零 ledger 分配；不再运行已消耗的独立或 canonical 正式案例。先 baseline 后 candidate，保存逐步输入、命令及全部原始读回。

只有两侧全部非空正向计数、顺序、逐字段、原五个显式图像边界、物理及动作/时序证据与既定提速条件均通过，才恢复前轮后续准入评估。负例可独立准备。出现新根因先保存证据交新轮 Astra；本轮不批准生产修改或正式验收。

## 输入 SHA256

- `b80b81cd050e5e9cae25e7e02ed806711722510394330adace7b1899f7a0d5d3` cache/research/proposal-all-tests-sol62-20261130/g4-offline-teacher-capture-cadence-02/baseline.argv
- `3c35616b2ce9f05a35b1bfb412d6f1efdf14674c5521aae24a95eb4e878557f4` cache/research/proposal-all-tests-sol62-20261130/g4-offline-teacher-capture-cadence-02/baseline.stdout
- `b9f5ee6d1d64e6e3fab7a2d7dcb7bab5a7f24a2a0495a224851949e62dbb4ac4` cache/research/proposal-all-tests-sol62-20261130/g4-offline-teacher-capture-cadence-02/comparison.json
- `9a271f2a916b0b6ee6cecb2426f0b3206ef074578be55d9bc94f6f3fe3ab86aa` cache/research/proposal-all-tests-sol62-20261130/g4-offline-teacher-capture-cadence-02/comparison.exit
- `9a271f2a916b0b6ee6cecb2426f0b3206ef074578be55d9bc94f6f3fe3ab86aa` cache/research/proposal-all-tests-sol62-20261130/g4-offline-teacher-capture-cadence-02/candidate.exit
- `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` cache/research/proposal-all-tests-sol62-20261130/g4-offline-teacher-capture-cadence-02/comparison.stderr
- `9a271f2a916b0b6ee6cecb2426f0b3206ef074578be55d9bc94f6f3fe3ab86aa` cache/research/proposal-all-tests-sol62-20261130/g4-offline-teacher-capture-cadence-02/baseline.exit
- `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` cache/research/proposal-all-tests-sol62-20261130/g4-offline-teacher-capture-cadence-02/candidate.stderr
- `ac0bf99093aa039a161b905dedcd400778184535e70968c86c46d96f27ac124a` cache/research/proposal-all-tests-sol62-20261130/g4-offline-teacher-capture-cadence-02/candidate.stdout
- `7eae1cfefbed1bcbc37bbd36b27a211a88b0c065fa5f974d56616459a9ecabe8` cache/research/proposal-all-tests-sol62-20261130/g4-offline-teacher-capture-cadence-02/candidate.argv
- `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` cache/research/proposal-all-tests-sol62-20261130/g4-offline-teacher-capture-cadence-02/baseline.stderr
- `bc93d8c0997108e6166f3b079f7030af5babeb55a8bff152d30e3b5ec45cf415` cache/research/proposal-all-tests-sol62-20261130/g4-offline-teacher-capture-cadence-02/candidate/physics.json
- `37517e5f3dc66819f61f5a7bb8ace1921282415f10551d2defa5c3eb0985b570` cache/research/proposal-all-tests-sol62-20261130/g4-offline-teacher-capture-cadence-02/candidate/actuators.json
- `2704d53896550d75d2cfa5c0f7a5c994f1b4f502dd2af46b363f950af69bda5a` cache/research/proposal-all-tests-sol62-20261130/g4-offline-teacher-capture-cadence-02/candidate/trace.json
- `f817cb65bf0f0af90c7921deddf8173281d977d0b1b00bfcc66244641eb2886f` cache/research/proposal-all-tests-sol62-20261130/g4-offline-teacher-capture-cadence-02/baseline/physics.json
- `37517e5f3dc66819f61f5a7bb8ace1921282415f10551d2defa5c3eb0985b570` cache/research/proposal-all-tests-sol62-20261130/g4-offline-teacher-capture-cadence-02/baseline/actuators.json
- `f594f49fd68dec0c29aac8d03c3100aaf655a9a8c6e3ab368fee6c0efbae1817` cache/research/proposal-all-tests-sol62-20261130/g4-offline-teacher-capture-cadence-02/baseline/trace.json
- `092e6060c842eb718bbe7164fb4ddffbf599403a3802ae02950c62209aea66de` artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-g4-offline-teacher-capture-cadence-20261202/plan.json
- `e023e713313649dc5508d66b0426255fa8bca7ddd6b1b01748c9215bedc0f6e1` artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-g4-offline-teacher-capture-cadence-20261202/probe_teacher.py
- `7229058c10f580e80d70ee2c9ebeeff3d8f829f54cd1590e219f1faa40e2ca21` artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-g4-offline-teacher-capture-cadence-20261202/compare_prefix.py
- `ecd0394be14275b0f61d7d90a336ebcacd004c1a7d8d2da4a8021664af0ff8f4` artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-g4-teacher-probe-renderer-initialization-20261202/plan.json
- `2b132003bfa467f30feb9916ed617d9a30ff66b340f7cd45df144ee4d9bbebe2` cache/research/proposal-all-tests-sol62-20261130/g4-native-independent-development-20261202-01/runtime-expanded.sha256.json
- `e66288fda1867d64eb21ef07d166d25417e3f96dd0667b50ab91db293a50435b` cache/research/proposal-all-tests-sol62-20261130/g4-native-independent-development-20261202-01/v1/pools.json
- `8ec1f2583cfc439b8f4097d42231497d8d76d36ab37289402848ee5cbbc3afc1` cache/research/proposal-all-tests-sol62-20261130/g4-native-independent-development-20261202-01/v1/schedules.json
- `c5413bc03436cc876194b4e0bd4fdb7889eb9c4ef18b5fd09049d2522ee4a11d` cache/research/proposal-all-tests-sol62-20261130/g4-native-independent-development-20261202-01/preflight-live.stdout
- `74f405dd26a96bee86d3f4cf7bb9bdb847877667ff40d57bb2f55a1f49eca2c7` cache/research/proposal-all-tests-sol62-20261130/g4-native-independent-development-20261202-01/runtime/src/cloud_edge_robot_arm/simulation/mujoco/backend.py
- `2199dacce74d62ae8d434110eef466d0136898005c9559581568873f74d7606e` cache/research/proposal-all-tests-sol62-20261130/g4-native-independent-development-20261202-01/runtime/src/cloud_edge_robot_arm/simulation/models.py
- `29c06a773555e6709c5c77c0f665aa3e618939ffa511413a51756018dd078823` cache/research/proposal-all-tests-sol62-20261130/g4-native-independent-development-20261202-01/runtime/src/cloud_edge_robot_arm/research/protocol_generation.py
- `2b868e844a4f104aba4cf70af97955115db131ee75669bab574adaf527420363` cache/research/proposal-all-tests-sol62-20261130/g4-native-independent-development-20261202-01/runtime/src/cloud_edge_robot_arm/datasets/rgbd/capture.py
- `6fa519758f71dcd11aa0ea1e4c86e64605edf18aac57aeb7a60d92c01666c07e` cache/research/proposal-all-tests-sol62-20261130/g4-native-independent-development-20261202-01/runtime/src/cloud_edge_robot_arm/datasets/rgbd/teacher.py
