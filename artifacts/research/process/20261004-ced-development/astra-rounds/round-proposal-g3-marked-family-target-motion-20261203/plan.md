# G3 r593 目标受控运动的原生 RGB-D 采集

GPT-6.2 Astra · 512f4a69593f579b63d7afd768dec2b6a6c00b79

## 独立开发工况与问题

冻结一个新的同族开发 episode，seed 24120301、独立 group/assignment/claim，从已证 r593 配方首次正常 reset，顶视[0.4,0.08,1.35]、320×240 原 K/外参、ID7/75mm、原控制和 default 1mm 深度噪声、yaw=0、0.08kg/摩擦0.8。记录同模型同摆放祖先，不能充当独立物理分组的正式统计。前次被动组实际1200步、21/21 OBSERVED、wall 21.413s、位移<0.11mm；旧4807逐帧历史及其既有 FAIL_OR_UNAVAILABLE 保持独立。本轮以单向真实扰动下的可见覆盖、分段误差与丢失为 T7b 可行性输入，不外推完整动作、连续速度界或正式有效期。

## 预登记原生时序

唯一一槽600步×1/240=2.5s：前60步0.25s基线，step60当帧冻结后在观察回调之外调用一次 backend.inject_fault(PhysicalFault(PhysicalFaultType.TARGET_MOTION,{"speed_m_s":0.03,"direction_y":1.0,"duration_s":1.5}))；接着360步施力，最后180步恢复。按真实 STARTED/FINISHED 的 pre-step 与 sim_time 分段，浮点截止可能前后错一 tick，记录而不改 ledger。速度0.03是目标并非硬性实测上界，理论受控位移0.045m；启动前以冻结 XML/静止真值审计物体扫掠体与桌面、机器臂、其他障碍及可见视锥，包含物体实际尺寸、历史深度/标记边界和预登记+Y安全余量至初始点+0.09m；无法证明安全走廊则不启动。不得置位/拖动刚体、改 qpos、强制速度或改摩擦追求通过。真实 _apply_target_motion 对 object_free +Y dof 写 qfrc_applied，限幅±2N、遇指尖接触或到期清力。按步保存实际施力值与目标速度、物体状态，原 fault_records 单独封存。

## 采集与隔离

复用原被动收集器的已验源/backend initialize/reset、step(1)、step0/逐步 safety、actuator observer、EGL 共享 flock、no-network、排他 started、零技能/机器人命令。不能沿用其 faults==[]，必须以严格有限状态机核实唯一 STARTED 及唯一 FINISHED，计划外事件单列。保存601份有序真值、600份 actuator、每步保持目标/ctrl/接触与 object_geom及安静标记中心/旋转、原UTC/monotonic/episode/time、真实物理状态hash。若 MuJoCo 派生 geom_xpos 对 post-integration qpos 存一拍差，先核验相机/实例实际使用的同一 data 与几何渲染阶段；可在离线副本以该 qpos 做 mj_forward 做差，不能改现场或跨拍配对。每步固定同步采样，含0和600，共601帧，连续模拟时间间隔1/240秒，每相邻间隔必须≤0.005s。使用当前 MuJoCoCaptureSession(config,backend=existing) 借用唯一已复位后端，调用 capture_with_instances 同一物理状态原生三 pass，校验三次状态hash一致、同一相机/K/时间，保存本次同一调用的RGB/float32 depth与独立实例、名称映射；不得把默认 step 内部的另一张噪声帧当同一捕获。固定当前后端 seed=24120301，按真实共享 RNG 消费顺序保存内部刷新/显式捕获次数及实现哈希，不替换 rng。在线方法隔离只见各帧RGBD+固定注册，返回 detect_pose_marker 原字段/UNKNOWN；实例、geom、qpos、故障时刻只给独立 scorer。

## 安全与资源停止

检查现有原硬安全/禁接触、关节/速度/工作区/断连/急停、目标离桌/越走廊、非预期机器人命令/故障；任一异常即停积分并保存真实完成数。记录自然接触桌面与禁止指尖接触的区别；早停不补帧、不替换试次。启动前用已有被动帧实测字节估算最高601份 RGB-D、601份实例（未压缩 int32 约176MiB）、逐步JSON和临时文件。采用无损紧凑原字节（PNG、little-endian f32 depth、原有效位/掩码、实例 int32 无损压缩及每帧复原 SHA），不重复保存大体积 base64 JSON；用被动原帧离线验证恢复后完整 observation checksum 一致，实算峰值并留余量，合计上限512MiB；预留≥1GiB，不足则不 claim。单 EGL 软件renderer 与测量进程，120s wall cap，进程内先于外部 timeout 预留清退，唯一槽；期满按失败保存。禁用真实硬件、网络、云、pilot、grasp、新owner和额外运动指令。sim 与 UTC/monotonic 独立，每帧保存渲染/排队墙时、实际步率和丢失；无实时门通过承诺。

## 运动误差与缺口

用每步 object_geom 实际位姿与预登记的 marker→object 固定刚体变换，独立重建 marker 参考中心/法向；沿用静态 quiet geom 原点参照并明确其与印刷面间几何偏置，不能把物块中心当标记中心。核对实例投影与检测四角/中心同一物体，部分遮挡或外点列出，不据真值修方法结果。逐帧 center world xyz 误差、平面切向/法向误差、法向夹角、真实/估计分段位移与相邻同为 OBSERVED 时的速度误差；分母含全部601个预登记索引和未采样/UNKNOWN，按三阶段列观测/缺失与连续丢失最长sim及wall间隙。报告 phase median/p95/max、沿+Y最大位移/末位移/实际速度峰值、净位移和相机像素位移；逐步真值另计光学帧间最大真实 excursion，不把插值当观测。预先定义有辨识力的软件开发条件：实际驱动段相对step60 正向位移≥20mm（基于设计45mm设下限，非产品阈值），具有至少3个不同驱动时点且跨越≥1s的真实OBSERVED配对，才报告驱动速度比较；不足仍发完整证据并标运动/可见性不足。几何检测原8px、3×3有效光学深度、尺度±30%、平面≤2mm 保留，此2mm绝非新的运动中心准确度合格线。T7b仅收到实测误差曲线、覆盖和局限，绝不签发分布/动作等级校准。

## 实际运行与验收

实现本轮脚本 target_motion.py register/run/decode/score；先做短软件 RED/负控：错 direction/speed/duration、额外故障、丢步/同名跨例、实例错帧、相机漂移、真值混入方法输入、目标位移不足、失去标记仍保留。通过后必须尝试一次正常原生 run，示例 timeout 120s .venv/bin/python "$ROUND/target_motion.py" run --registration "$NEW/registration.json" --out "$NEW/session"；在其前固化完整实现/环境/场景/source SHA、非空排除清单与新目录。方法进程只读 blind 原帧；两个独立冷读重算原 SHA、相机状态、三阶段、两次故障事件、检测和所有误差分母；独立核对 ctrl/机器人命令0，不得把外部扰动算作机器人派发。结果分别记 NATIVE_COMPLETE、INCOMPLETE 或未满足可辨识条件。原正式320×240、角色和 asset gate 仍拒绝；不运行 Sol。

## 输入 SHA256

- e5856b6dd7059bd88988c9ecb571cffba00cf311ed8179df235c5e2d6d1e64b8  artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-g3-marked-family-collection-entry-20261202/passive_collection.py
- 3e2fff844757abfc092592e3c925e9c66a778ef43b896118bd5b0c11cf41625c  artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-g3-marked-family-collection-entry-20261202/check_readback.py
- 0c500b6c10339e794693bc610447a2bc60d6901b535c3b9c58e7afb28442df38  artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-g3-marked-family-collection-entry-20261202/passive-collection.public.json
- 03823edb381fa2468f5cbbc8a44fcf4ce0051556e72c79db457c01695ef5ccb7  cache/research/proposal-all-tests-sol62-20261130/g3-marked-family-passive-collection-01/registration.json
- 0c500b6c10339e794693bc610447a2bc60d6901b535c3b9c58e7afb28442df38  cache/research/proposal-all-tests-sol62-20261130/g3-marked-family-passive-collection-01/cold-a.json
- 0c500b6c10339e794693bc610447a2bc60d6901b535c3b9c58e7afb28442df38  cache/research/proposal-all-tests-sol62-20261130/g3-marked-family-passive-collection-01/cold-b.json
- e030264d92b672da6ad6c217fabc7c8a84bb6f8f36cfbc2d0b34d5fa64e6dd18  cache/research/proposal-all-tests-sol62-20261130/g3-marked-family-passive-collection-01/session/terminal.json
- a7249665749c7331504c13afb73e8529dc9a056508a63d3c821907fbb6a601c6  cache/research/proposal-all-tests-sol62-20261130/g3-marked-family-passive-collection-01/session/physics.jsonl
- bac3aafcff4d254a20c9f4777f292d3ca359d52eeecad2b105bfee40f80424bf  cache/research/proposal-all-tests-sol62-20261130/g3-marked-family-passive-collection-01/session/actuators.jsonl
- ea8ceceac3b040b9f868c317e24bc7e8f05d4ac5f14da887db21e49f22531d2f  cache/research/proposal-all-tests-sol62-20261130/g3-marked-family-passive-collection-01/session/frames.jsonl
- 37517e5f3dc66819f61f5a7bb8ace1921282415f10551d2defa5c3eb0985b570  cache/research/proposal-all-tests-sol62-20261130/g3-marked-family-passive-collection-01/session/commands.json
- 37517e5f3dc66819f61f5a7bb8ace1921282415f10551d2defa5c3eb0985b570  cache/research/proposal-all-tests-sol62-20261130/g3-marked-family-passive-collection-01/session/fault-events.json
- 8a61a906430b977ed9eac12daee29b1371670a204d55789b630f5b4940d9150c  artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-g3-marked-family-static-calibration-20261202/static_marker.py
- 0491245333ac2ac4c51658ce54fd8e8822d7deafa4632e015434568498139e50  cache/research/proposal-all-tests-sol62-20261130/g3-marked-family-recipe-bridge-01/recipe.json
- d2ba6dbd63edc482ec0b636071d60785180fc223e39b91607d3b4bf850a11af2  cache/research/proposal-all-tests-sol62-20261130/g3-marked-family-recipe-bridge-01/cold-a.json
- 30abe4d29b8875386956e78edcd66db4e35d23937c75aafb24c8c9fe209e6559  artifacts/research/process/20261004-ced-development/astra-rounds/round62-marker-review-digest/plan.md
- 498efa2b2947d70cce8e311aa57a77fbcb50a978db592f44cba8d0ac2f5aa7e0  src/cloud_edge_robot_arm/simulation/mujoco/backend.py
- d85aa6eda7c9f658f2e3bb550c44b3462ebd65e290d5c7d9b79fa30639136e2f  src/cloud_edge_robot_arm/simulation/mujoco/camera.py
- a0b5891a70752400dcf0dea0cbe837476114148000b9eb345c27fe468860af50  src/cloud_edge_robot_arm/simulation/mujoco/episode_evaluator.py
- 35099db3aa50672ccc915431632fad464c62f5c64a47f393a02e560e848b26dc  src/cloud_edge_robot_arm/simulation/models.py
- 1114e6b2de4107ae516f12f8972fcb3b6f71eae7ae5a45bf93adfeb4aa673bb8  src/cloud_edge_robot_arm/vision/observations.py
- 68f9e6e0675a4b6ccdead896bd767c685fd53357591ab1fdf4d71d124c72264f  src/cloud_edge_robot_arm/vision/pose_markers.py
- 6b42700d5a26eca331d332eb23319f56baa35721680e75d73d9232e2031a23e6  src/cloud_edge_robot_arm/simulation/mujoco/motion_controller.py
- 1e95054dc74e1c8ff51042290450b5e01e7410dd653870c553f056892efca140  /tmp/bigsmall-g3-source-IDgFt5/assets/robots/franka_panda/scene_pose_marker_side_y_plus_75mm_r593.xml
- f8121afbed70cb1ed8fa182c0b5595c54e12b88989c591878ac9987d8fe7ec7b  src/cloud_edge_robot_arm/vision/capture.py
