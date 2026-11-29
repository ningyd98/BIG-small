# G4 v3 运行语义复核与实际停止条件

规划模型 gpt-6.2-astra。基线 815f18c60c3439c777aa5f12b40f41197f3600ce。

## 登记与现有失败证据

815f18c6 的 v3 锁定32项，v2 原23项，12项有变化、8个新增XML及1个新增reader。首个失败是静态语义判断：真实教师无视觉伺服仍向三段持件运动安装状态保护。旧控制器成功时一次 hold；新包装 finally 再写真实 hold 命令。step(chunk) 分解为多个 step(1)，LIFT 后半秒亦拆为单步。每次 backend.step 返回都会 _update_sensor_frame；登记开启 RGB 和深度，且无 session 的 hold 未进入 sensor_capture_on_demand。即使双侧接触始终成立且最终步数相同，这也改变传感更新及命令轨。0002 的 apply_scene 明确将 _sensor_noise_std_m 设为0.0，camera._capture 只在非零噪声时抽样；额外缓存采样不抽取此深度噪声 RNG。已证的是采样调用/时序差异及潜在 wall 成本，不推断图像深度变化或实际延迟。已有新增保护不可绕过，原始冻结0001仅作背景。本轮没有测试结果、真实0002或任何新失败实验。

## 阶段 A：冻结双侧输入、导入与场景

分别以 v2/v3 原 source-archive 的字节作为比较对象；每侧在独立进程使用受审的隔离源码根，记录实际模块 __file__ 和文件SHA。档案不是完整 Python 安装：补充依赖须标明来源、核其语义和 SHA，禁止两个进程导入同一份已修改实现。特别核新 native_action_timing/visual_servo/clearance_control/clearance 导入（辅助绑定见JSON），检查顶层副作用及默认 inactive 路径；若影响生效却未被源锁覆盖，实际停止。复核 scene.group_id/seed、asset_family_hash、原 scene.xml 和其依赖、无新增XML实际参与。逐项执行下表，不把未激活的变体当作替代。

## 阶段 B：零物理 CPU 对照

使用真实两代 MuJoCoSkillRobot/MotionController.move_tcp、backend.step 编排及 T5 的原入口；只替换最底层 mj_step、渲染器 capture、IK/传感器输入/BOOTTIME 等：记录调用，不初始化后端、不载入物理、不曝光、不取真实租约。CPU 假设备仅更新测试的显式计数与既定状态序列。以相同关节/末端误差/接触/原参数测试：到位成功、跨一个以上 chunk 的普通运动、LIFT hold、途中丢接触、拒绝和超时。按顺序比命令 ordinal、时刻、原始目标/测量、每次 step 参数、更新次数和位置、显式捕获与缓存分列、validity/动作终态和单步图像/RNG请求。给出旧/新首个分歧、保留两侧完整CPU事件及摘要。对照未绑定保护的普通动作作为正控，故意修改 chunk/额外 HOLD/改变深度源作为负控。严禁把未变条件的轨迹、等价终点、旧0001接触完整或 nominal 最大步数视作运行时代价等价。

## 阶段 C：验收与硬停止

分项可记相同、仅已授权的计时/存证差异、实质不同、证据不足及未触达；分类须有来源/CPU原件。当前判定 BLOCKED_FOR_ACTUAL。任一持件命令/保护、调度或传感更新差异成立、依赖继承未闭合、设备与采样语义不可证，立即禁止真实试次，保留可独立完成的CPU项。不得放宽原安全条件、关闭守护、变更控制器、重置随机状态、归一化额外命令，也不得改 v2/v3 归档。若要接受不同实验语义或设计修复，交用户判定研究边界及 Astra 新计划并冻结独立版本；本计划不批准修复、更换协议、用0002校准或进行 A/B 实跑。

## 将来单独执行切片（只有全部条件已满足）

仅由 root 核实已消除或另行审定所有实质差异、CPU独审、冻结合同与导入来源、相同软件栈和主线程 CLOCK_BOOTTIME/进程/时钟命名空间、无活动 alarm、全局无其它 renderer 用户、能独占原主目录 producer/renderer.lock、磁盘余量≥10 GiB、保留预算2 GiB、操作1800s和注入起计wall严格<60s及原仿真≤60s；确认原账本仅0001 attempt1 PROVEN、唯一0002未消费、输出全新无链接且预审 hash 一致。再次明确实际放行后仅准原 CLI execute_recovery_once 单次0002 attempt1；允许一次开发分配/单次采集会话，失败/中断即冻结，不重试、不换路径、不分配 attempt2。出现源/配置/身份/预算/lease不符在分配前停，已分配则保留首败与所有可得原件，独立双证据严格准入。正式、独立正式评分、硬件、网络、商业均0。本轮规划及CPU审查实际调用始终0。

## 交付

仅在新轮封存后续只读比对、CPU驱动与日志、每项 before/after SHA、条件/计数/首差与步骤报告，核原件未改。规划仅落 plan.md/json；CPU 开发子集逐项独审与分段交付。真实研究不据本轮模拟计数作结论。

## 0002 冻结输入及将来唯一路径

```json
{
  "v2_protocol": "/home/ningyd/文档/ChatGPT/BIGsmall/artifacts/research/process/20261004-ced-development/astra-repair-execution/R07/producer/duration-fix/successor/protocol",
  "v3_protocol": "/home/ningyd/文档/ChatGPT/BIGsmall/cache/worktrees/harness-candidate-v10-phase2-20261121/artifacts/research/process/20261004-ced-development/astra-repair-execution/R07/producer/recovery-wall/protocol",
  "v3_protocol_hash": "acd437d2a2611a1aea3f79103e9d13b455ad36e3725606972f3ce890a7b4b6b0",
  "runtime_config": {
    "camera_height": 240,
    "camera_width": 320,
    "domain_randomization": false,
    "model_path": "assets/robots/franka_panda/scene.xml",
    "physics_dt_s": 0.0041666667,
    "render_depth": true,
    "render_rgb": true
  },
  "settle_steps": 120,
  "fault": {
    "fault_type": "TARGET_MOTION",
    "parameters": {
      "direction_y": -1.0,
      "duration_s": 1.0,
      "speed_m_s": 0.02
    }
  },
  "frozen_scene": {
    "asset_family_hash": "66a0e27047e530a141259f1d74155d404d71a4d7cae4520f7e0c87140dbe87e2",
    "group_id": "g-e7760c0571002fbfd01518e894bf2ea4",
    "scene_parameters": {
      "camera": {
        "fovy": 45.0,
        "position": [
          0.35,
          0.0,
          1.4
        ],
        "quaternion": [
          1.0,
          0.0,
          0.0,
          0.0
        ]
      },
      "depth_noise_m": 0.0,
      "destination": {
        "half_size": [
          0.07,
          0.07,
          0.002
        ],
        "position": [
          0.2,
          0.25,
          0.002
        ],
        "rgba": [
          0.1,
          0.6,
          0.2,
          1.0
        ]
      },
      "distractors": [],
      "invalid_depth_fraction": 0.0,
      "light_intensity": 0.9248554078702902,
      "target": {
        "color_name": "blue",
        "friction": 0.5646414704926037,
        "half_size": [
          0.03678732469281443,
          0.03422324856728812,
          0.033566660513760664
        ],
        "mass_kg": 0.08988053111586254,
        "position": [
          0.4226330330384742,
          0.0333297544189116,
          0.041566660513760664
        ],
        "rgba": [
          0.08,
          0.2,
          0.9,
          1.0
        ]
      }
    },
    "schema_version": "rgbd.dataset.v1",
    "seed": 2026103269
  },
  "future_development_only": {
    "assignment": "recovery-0002",
    "attempt": 1,
    "output": "/home/ningyd/文档/ChatGPT/BIGsmall/cache/worktrees/harness-candidate-v10-phase2-20261121/artifacts/research/process/20261004-ced-development/astra-repair-execution/R07/producer/recovery-wall/raw/recovery-0002/attempt-1",
    "allocation": "/home/ningyd/文档/ChatGPT/BIGsmall/artifacts/research/process/20261004-ced-development/astra-repair-execution/R07/producer/protocol-final/allocations/recovery-0002-attempt-1.json",
    "lock": "/home/ningyd/文档/ChatGPT/BIGsmall/artifacts/research/process/20261004-ced-development/astra-repair-execution/R07/producer/renderer.lock",
    "budgets": {
      "min_free_bytes": 10737418240,
      "rcap_s": 60.0,
      "retained_bytes": 2147483648,
      "wall_s": 1800.0
    },
    "actual_authorized_now": false,
    "maximum_future_attempts_after_independent_release": 1,
    "retries": 0,
    "formal": 0,
    "hardware": 0,
    "provider_calls": 0
  }
}
```

## 21 项逐文件检查

- `assets/robots/franka_panda/scene_g1_development_dual_id7_minusx130_id8_plusx130_end_wings_v1.xml`：枚举锁定的新增 XML；验证本例使用原 scene.xml 的绝对解析与资产族SHA，不命中此变体或其 include/自动发现/模型选择；不得载入渲染。 V2 `无`，V3 `35f50ef8d18a13828541226552678b8ac3fcff4d597794957332f65eb623e1b6`。

- `assets/robots/franka_panda/scene_g1_development_dual_id7_y100_id8_x100_low_bracket_v2.xml`：枚举锁定的新增 XML；验证本例使用原 scene.xml 的绝对解析与资产族SHA，不命中此变体或其 include/自动发现/模型选择；不得载入渲染。 V2 `无`，V3 `a0bf24bdf2c7142e9aaeebdaf5dec02255bf06885dde0e2e56f009aaf89f9803`。

- `assets/robots/franka_panda/scene_g1_development_dual_id7_y100_id8_x100_v1.xml`：枚举锁定的新增 XML；验证本例使用原 scene.xml 的绝对解析与资产族SHA，不命中此变体或其 include/自动发现/模型选择；不得载入渲染。 V2 `无`，V3 `5c8e97f5dd17cf719d579d1badeab85de2e8f52dd14f6be0ef5dd2ff28159e66`。

- `assets/robots/franka_panda/scene_g1_development_dual_id7_y115_id8_x115_low_bracket_v3.xml`：枚举锁定的新增 XML；验证本例使用原 scene.xml 的绝对解析与资产族SHA，不命中此变体或其 include/自动发现/模型选择；不得载入渲染。 V2 `无`，V3 `47aae36ececab0d6bedd055a976fd74ce895e85a9827e1d0689afa6e3c3f8715`。

- `assets/robots/franka_panda/scene_g1_development_dual_id7_y130_id8_x130_low_bracket_v3.xml`：枚举锁定的新增 XML；验证本例使用原 scene.xml 的绝对解析与资产族SHA，不命中此变体或其 include/自动发现/模型选择；不得载入渲染。 V2 `无`，V3 `14a1a9fc2d2993fa28fbb873e25d1e9672c07b7433b3cb9ad27f07434c75efbe`。

- `assets/robots/franka_panda/scene_pose_marker_outboard_75mm_r579.xml`：枚举锁定的新增 XML；验证本例使用原 scene.xml 的绝对解析与资产族SHA，不命中此变体或其 include/自动发现/模型选择；不得载入渲染。 V2 `无`，V3 `bc7a40dc3cfcb843154375feb1c0689749f1376be32da3d9aef0bb96472a18bd`。

- `assets/robots/franka_panda/scene_pose_marker_side_y_plus_75mm_component_v1.xml`：枚举锁定的新增 XML；验证本例使用原 scene.xml 的绝对解析与资产族SHA，不命中此变体或其 include/自动发现/模型选择；不得载入渲染。 V2 `无`，V3 `18049666e288ce3992d44e8a520ee5b4101a4fa89dc825bcd75f78e408a198f0`。

- `assets/robots/franka_panda/scene_pose_marker_side_y_plus_75mm_r593.xml`：枚举锁定的新增 XML；验证本例使用原 scene.xml 的绝对解析与资产族SHA，不命中此变体或其 include/自动发现/模型选择；不得载入渲染。 V2 `无`，V3 `1e95054dc74e1c8ff51042290450b5e01e7410dd653870c553f056892efca140`。

- `scripts/generate_rgbd_protocol_evidence.py`：核旧 prepare/execute 分派与固定参数；v3 在预审 hash 后才进入既有单次 allocation；仅调用 CLI 默认 preflight，测试执行分支使用临时账本和设备 fail sentinel。 V2 `f887cf186d18fb1f662fa6afb0cb9cab29969a1568601e1e3ddd83500ba097b1`，V3 `5596a380df0f027702815d1541b6dfd5c9a64e419d83573b13c6f86ec72cbd2a`。

- `src/cloud_edge_robot_arm/contracts/models.py`：核新增 optional metadata 及 serializer；以实际 T5 嵌套 ActionResult/Task 模型比对字段、序列化、无 metadata 时缺省和摘要；注明哪些类不经本例调用。 V2 `75dedc466273ba1f02301de9880b3db533265e27c5de5c2576c7fa3859f36516`，V3 `d9b3888fca6bb46c62326c9bf5fd49cf4c646ce21cf29994315107bf41d79464`。

- `src/cloud_edge_robot_arm/datasets/rgbd/teacher.py`：完整九动作、初帧及逐动作采图、actuator/physics/action 观察顺序；检查新增四 wall 边界只提供计时/拒绝；持久化前缀并核末帧、半开区间和无重复。 V2 `a7150e980ff0bcf901128701cfce2dd7569263158d5716bd311473975179a033`，V3 `3244d7d14ccda8654f926abee83dc1ac9559db7aeca4ef7909a4ed131b36d3e9`。

- `src/cloud_edge_robot_arm/research/protocol_generation.py`：新租约、D计数、1800秒外层与60秒故障时钟、操作预算和双读回是已批准计时变化；核原 settle/fault 参数与 T5 参数、早拒/失败行为，不能将控制变化归入计时改造。 V2 `7038a6d2ff76ae14e83dc5f91028b912c2fd6e25fe1de78f14e6a21e00025d3f`，V3 `6e7a3a2406389b7fa6e096e07829d8e31097529cb1d19652d8bfbd89714f20f2`。

- `src/cloud_edge_robot_arm/research/recovery_wall_readback.py`：新增独立计时/物理回执 reader；只读取落盘原件，CPU 不能产生实际权威，缺原件/两侧不同/历史0001缺 wall 均留拒绝。 V2 `无`，V3 `7c773c25680c0bc47600c51251fda79173ebf729a9f3606661c72f5485890cd2`。

- `src/cloud_edge_robot_arm/simulation/config.py`：冻结 config 缺 depth_source，v3 默认 DEDICATED；比较旧/新模型实际解析、control_dt、节拍、噪声等全部有效默认及序列化，不擅自开启 COLOR_BUFFER。 V2 `ece5dba5a710f63ba46bc99260ae768cec07c2773e7e0687bd2f55a4758f1d7b`，V3 `1e39d88a06176f1cd1d533cc9369c6f74756773e11faf069aa9b7a7fd705c849`。

- `src/cloud_edge_robot_arm/simulation/models.py`：原场景无显式 object_yaw_rad，v3 默认 0.0 且有限；核目标、台面、工件姿态、质心/四元数与 PhysicalFault kwargs 不变。 V2 `35099db3aa50672ccc915431632fad464c62f5c64a47f393a02e560e848b26dc`，V3 `2199dacce74d62ae8d434110eef466d0136898005c9559581568873f74d7606e`。

- `src/cloud_edge_robot_arm/simulation/mujoco/backend.py`：核零 yaw 旧姿态与 scene reset、故障同步 START、控制施力/步进/actuator PRE→physics POST、无绑定 guard/step-capture 与默认每次 step 返回的 _update_sensor_frame；比较缓存采图次数、时刻、hold 目标/命令及状态读取影响。 V2 `b7b6026b1173448de826e53253ae74f92b6b70ea46a404e10054c5cd451a62a6`，V3 `120869db03b009b919c550c01d2b9803e9203523148484d24bb99403edf0e843`。

- `src/cloud_edge_robot_arm/simulation/mujoco/camera.py`：原 320×240 dedicated depth 与 color/instance 三 pass；比较相同固定数组的轴深、掩码、实例、噪声 RNG 调用/后态与 calibration_id；区分缓存 capture 与显式三pass，0002 在 apply_scene 后噪声为0；用 fail-if-called 噪声替身核实该 RNG 不抽样，不将缓存调用数解释为深度变化。 V2 `d85aa6eda7c9f658f2e3bb550c44b3462ebd65e290d5c7d9b79fa30639136e2f`，V3 `c40ebd8e408fdb90305f3e0e081700e5b3a405a5a4e949641fc6fd9058135514`。

- `src/cloud_edge_robot_arm/simulation/mujoco/motion_controller.py`：旧成功路径已经 hold_current_joints；v3 的非空 guard 在 _move_tcp 成功持位后 finally 再 hold，异常也可触发。以真实方法固定 IK/误差/设备返回，测单次成功、两次迭代、丢接触、超时/异常的 hold 次数、joint_target、step批次、下个动作前控制与命令seq；不可合并同值命令。 V2 `6b42700d5a26eca331d332eb23319f56baa35721680e75d73d9232e2031a23e6`，V3 `9f1179a16aa3ef035c5eb452a900ff221050105455d058c2e3316d664f70307b`。

- `src/cloud_edge_robot_arm/simulation/mujoco/skill_robot.py`：T5 无 visual_servo 仍给 LIFT/MOVE_TO_REGION/PLACE 传 guard；LIFT 0.5秒持位从 step(chunk≤5) 改逐步 step(1) 并前后查状态；受控注入连续双侧与单步丢接触分别比较终态、额外制停及中断点。无 session 不等于无保护或无有效改变。 V2 `e4e33ff48dc4092de56f2ae4b7a79a37b6879a596bda22e71e8451d2d2aab9b4`，V3 `fb2b5179d76cdc438c67f6447e450b495eba569bfbfefad4d38bb299ff82820c`。

- `src/cloud_edge_robot_arm/vision/capture.py`：原 SceneSpec 如何传入 capture.apply_scene；默认 PNG 压缩参数6、原宽高、原 capture 入口与当前 teacher 直接 _capture 各自分开；查 timing wrapper 有无激活。 V2 `f8121afbed70cb1ed8fa182c0b5595c54e12b88989c591878ac9987d8fe7ec7b`，V3 `12424f34802d1b08c32624c423e3f113760b26ad6302736df17e968b9216e5a7`。

- `src/cloud_edge_robot_arm/vision/observations.py`：用固定 RGB、float32 depth、无效深度、mask、实例及时间身份比较通道解码、压缩字节、checksum、calibration、缓存命中/无命中；假测试仅证明固定输入的转换，不认证真实 GPU 成像。 V2 `1114e6b2de4107ae516f12f8972fcb3b6f71eae7ae5a45bf93adfeb4aa673bb8`，V3 `42e3c2b6a00c1e48db15da8e79ccda4af72eb6a1262d000e68c674eaa5261b4a`。

## 关联输入 SHA256

- `2a5223db82aa9f2afe507d62c54053bfdbe6e21627e91fd4cc195ba066351dbd`  `artifacts/research/process/20261004-ced-development/astra-repair-execution/R07/producer/recovery-wall/protocol/generation.json`
- `9a4f804aef2b9ff77b16dfe1114649ae0d8693aaa848f850680d97e6527e888c`  `artifacts/research/process/20261004-ced-development/astra-repair-execution/R07/producer/duration-fix/successor/protocol/generation.json`
- `5dd08d0e57660c49044b321820d5ee83d52e6f1c026c494bbaae85eb31fe93db`  `artifacts/research/process/20261004-ced-development/astra-rounds/round57-recovery-wall/plan.md`
- `5b5f47a9f455e3731e58e14092252cadda4f97369aee2a167ccc3d354a9a8450`  `artifacts/research/process/20261004-ced-development/astra-rounds/round57-recovery-wall/plan.json`
- `348cadbac3ef9d92368e47dd0169d826f6ce84980555b94f54c73c7b09022a5f`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-g4-recovery-v3-integration-20261129/plan.json`
- `1d0941c8575017f31d0cf6d4b2d5b11324b513a7b843c16516cc2030f6d6166c`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-g4-recovery-v3-integration-20261129/freeze-preflight.json`
- `a9dccc6a3f2e8027822e8fe6eea69106e686d72ec7c90fea13c556a38df59949`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-g4-recovery-v3-integration-20261129/freeze-readback.public.json`
- `03b2d58ba30c3d50c853627b3515dde6210386dc80e47e163640bbb05af975d6`  `artifacts/research/process/20261004-ced-development/astra-repair-execution/R07/producer/protocol-final/allocations/recovery-0001-attempt-1.json`
- `9e0dc35d98acd8ed4bc3e152793fde6eeeccfa8afc79474e19538453b6facc4a`  `artifacts/research/process/20261004-ced-development/astra-repair-execution/R07/producer/raw/recovery-0001/attempt-1/result.json`
- `bae77cea6044679ecf6480a3b6bf784ed4d967a3b9cd89f70f58ea54fc01b432`  `src/cloud_edge_robot_arm/research/native_action_timing.py`
- `71218ee666b8b90772cc9e3a03bab93c45c57d3ae6017c8ec734e9dd3fb13ff8`  `src/cloud_edge_robot_arm/simulation/mujoco/visual_servo.py`
- `e65a6e9dd89435c663658b9248a4a4e7cccf1e03c8c5b121181cd17d4d678494`  `src/cloud_edge_robot_arm/simulation/mujoco/clearance_control.py`
- `5511752d24cffff055635046d2a7ca9d454ab4ba09e2039a6f03426d64cd6f52`  `src/cloud_edge_robot_arm/edge/safety/clearance.py`
- `2b868e844a4f104aba4cf70af97955115db131ee75669bab574adaf527420363`  `src/cloud_edge_robot_arm/datasets/rgbd/capture.py`
