# G4 教师诊断的渲染器初始化与故障步观测

制定模型 gpt-6.2-astra。本轮仅制定计划。

baseline.exit=1，probe_teacher.py 第228行读取 None._renderer，故障注入、教师调用和 candidate 均未开始。第一次进程在 settle 前退出。

apply_scene 通过 _prepare 重建模型并关闭旧相机；缓存中有 RGB 无法证明相机仍有效。默认真实 settle 返回时 _update_sensor_frame 已按当前模型创建相机并采集。另有诊断断言混淆了故障完成事件记录步与真实步结束。

只在新的诊断副本调整初始化观测、断言和输出字段。保留旧探针、失败目录、冻结运行源、原始场景及 ledger 字节。

移除 settle 前旧帧非空作为就绪判据；在原有 observe_physics_steps 里的唯一 backend.step(steps=config["settle_steps"]) 返回后、读取 fault_start 和注入之前核对 live camera、当前帧 RGB/depth、episode_id 与 backend._episode_id、sim_time_s 与 get_sim_time()，使该相机的现有 GL context current，保留软件 EGL renderer 检查。不得新增采集、物理步、睡眠或伪造 renderer。

维持原 fault loop 与方向。TARGET_MOTION_FINISHED 在 mj_step 前记录，当前 step(1) 仍正常结束。保留并分别断言 finish.physics_step=360、backend.total_physics_steps=361，且差为一，写出两个值。原实测首例为 120/360/361，本诊断冻结第 2 例同一时长/步长、真实方向 -1。

复核以下 19 个输入摘要和上轮 plan.json 的来源约束，独立空输出目录、原 frozen runtime 的工作目录与实际导入、CPU EGL 软件渲染器、原双锁、固定 recovery-0002、原 BOOTTIME 1800/60s、无 provider。保留旧 argv 及失败字节，先静态复核 capture/recorder 类型和序列化，再实际 baseline，成功后 candidate。

两个进程均需证明 settle 后的实际 renderer 与当前 RGB-D 帧、正确故障时序、第四动作 LIFT 的 AFTER_CAPTURE 边界与清理。严格依上轮等价性、负例及后续阶段条件推进。若出现新的源接口、断言或实际失败，保存原始执行和 traceback，停止关联修复并交下一轮 Astra。单纯重启或前缀通过不构成正式 T5。

## 输入与 SHA256

- `092e6060c842eb718bbe7164fb4ddffbf599403a3802ae02950c62209aea66de` artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-g4-offline-teacher-capture-cadence-20261202/plan.json
- `390cc5d133eac6ddef0c923527ee07a8365b0ebf5dc1d26d4c9af4f272d63ccc` artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-g4-offline-teacher-capture-cadence-20261202/probe_teacher.py
- `ca1cb1afc7d1b9e6cd75937ba6b226e37080657d3896a8cedfd1b65f7d98493f` cache/research/proposal-all-tests-sol62-20261130/g4-offline-teacher-capture-cadence-01/baseline.argv
- `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` cache/research/proposal-all-tests-sol62-20261130/g4-offline-teacher-capture-cadence-01/baseline.stdout
- `97ee205bef47a38f4c2c05dd99abf979053429f44301ce20acbc5450d799338d` cache/research/proposal-all-tests-sol62-20261130/g4-offline-teacher-capture-cadence-01/baseline.stderr
- `4355a46b19d348dc2f57c046f8ef63d4538ebb936000f3c9ee954a27460dd865` cache/research/proposal-all-tests-sol62-20261130/g4-offline-teacher-capture-cadence-01/baseline.exit
- `e66288fda1867d64eb21ef07d166d25417e3f96dd0667b50ab91db293a50435b` cache/research/proposal-all-tests-sol62-20261130/g4-native-independent-development-20261202-01/v1/pools.json
- `8ec1f2583cfc439b8f4097d42231497d8d76d36ab37289402848ee5cbbc3afc1` cache/research/proposal-all-tests-sol62-20261130/g4-native-independent-development-20261202-01/v1/schedules.json
- `c5413bc03436cc876194b4e0bd4fdb7889eb9c4ef18b5fd09049d2522ee4a11d` cache/research/proposal-all-tests-sol62-20261130/g4-native-independent-development-20261202-01/preflight-live.stdout
- `9b8084ce68ae2b6126b0a6a93375d583d516a690235ed0ed784e98a2c3d7c5dc` cache/research/proposal-all-tests-sol62-20261130/g4-native-independent-development-20261202-01/raw-attempt-1/raw-fault-events.json
- `d8af6304c260a5054838fa0b9643fe08e07f08358bc0d71130c723175b29a6d1` cache/research/proposal-all-tests-sol62-20261130/g4-native-independent-development-20261202-01/raw-attempt-1/physical-terminal.json
- `2b132003bfa467f30feb9916ed617d9a30ff66b340f7cd45df144ee4d9bbebe2` cache/research/proposal-all-tests-sol62-20261130/g4-native-independent-development-20261202-01/runtime-expanded.sha256.json
- `29c06a773555e6709c5c77c0f665aa3e618939ffa511413a51756018dd078823` cache/research/proposal-all-tests-sol62-20261130/g4-native-independent-development-20261202-01/runtime/src/cloud_edge_robot_arm/research/protocol_generation.py
- `74f405dd26a96bee86d3f4cf7bb9bdb847877667ff40d57bb2f55a1f49eca2c7` cache/research/proposal-all-tests-sol62-20261130/g4-native-independent-development-20261202-01/runtime/src/cloud_edge_robot_arm/simulation/mujoco/backend.py
- `af1d6659ea616b112326582a956fc2a929644a9a74af5d35538fcb897fffe4b2` cache/research/proposal-all-tests-sol62-20261130/g4-native-independent-development-20261202-01/runtime/src/cloud_edge_robot_arm/simulation/mujoco/camera.py
- `2b868e844a4f104aba4cf70af97955115db131ee75669bab574adaf527420363` cache/research/proposal-all-tests-sol62-20261130/g4-native-independent-development-20261202-01/runtime/src/cloud_edge_robot_arm/datasets/rgbd/capture.py
- `6fa519758f71dcd11aa0ea1e4c86e64605edf18aac57aeb7a60d92c01666c07e` cache/research/proposal-all-tests-sol62-20261130/g4-native-independent-development-20261202-01/runtime/src/cloud_edge_robot_arm/datasets/rgbd/teacher.py
- `12424f34802d1b08c32624c423e3f113760b26ad6302736df17e968b9216e5a7` cache/research/proposal-all-tests-sol62-20261130/g4-native-independent-development-20261202-01/runtime/src/cloud_edge_robot_arm/vision/capture.py
- `2199dacce74d62ae8d434110eef466d0136898005c9559581568873f74d7606e` cache/research/proposal-all-tests-sol62-20261130/g4-native-independent-development-20261202-01/runtime/src/cloud_edge_robot_arm/simulation/models.py
