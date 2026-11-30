# 单次 GPT-6.2 Sol 云端协助与放置核验计划

gpt-6.2-astra 于 2026-11-30 制定。上一版本目录 round-one-live-cloud-recovery-20261130 的原件已保留。基线 `de982ad3d2b11782aac803ecddc33ed776ae6775`。

实际走通一次失败停稳、云端求助、本地复核、执行或拒绝、核验最终放置。 云端模型切换为 GPT-6.2 Sol。

## 问题与证据

需要同一场景、同一机器人和一次真实 Sol 回复连起来的闭环证据。历史结果缺少这种连续性。 当前源只对 6.1 启用官方路由、原生推理参数和禁止重定向的保护，新选择需要同等绑定。

- T4 acceptance.json 的 grasp_without_contact 在 239 个物理步后返回 NO_GRASP_CONTACT，双指接触均为 0，物块仍在桌上。其同文件正例只用于参考技能顺序。T5 另有 20 条轨迹，其中 7 条获独立物理成功判定。
- 11 月 14 日变姿态档案记载 40 项中 29 项在动作前因视觉几何失败停机。11 月 16 日差距分析记载一个完整 worker 在 GRASP 后遇到 MIN_HEIGHT 的 LIFT 拒绝。二者均为历史报告，本轮不将这些缺陷设为待修项。
- R498 保存配置在 S01、seed 0 返回 HTTP 200 和十步计划。记录明确表明物理步、派发均未发生。run_fixed_pick_place 只用 mock，Phase 6 验证入口不提供本轮跨层实跑证据。
- 当前源码仅匹配 6.1，6.2 将落入普通 compatible 的 temperature/max_tokens 分支，研究角色选型会拒绝。父代理报告对 6.2 的鉴权模型元数据 GET 返回 200，迄今未向 6.2 发出本轮推理。

一次可恢复且可复现的本地输入失效可触发真实 hold。Sol 通过同一停止场景的顶视 RGB-D 建议是否继续既有技能。本地新帧、安全规则和控制器决定实际结果。标记分辨率、姿态、恢复后目标可执行性、回复时效、真实云端返回值均待运行确定。

## 范围和前提

本轮目录与既有 private raw 区容纳一次性运行器、受限原始数据、步骤/阶段报告。允许最小修改 vision/model_resolver.py、vision/planner.py、model_control/service.py、vision/role_models.py、当前 configs/research/ced_roles.yaml 的 cloud.model_family 及相应 tests/test_openai_sol_visual_migration.py 等直接测试。允许通过模型服务更新同一 active profile 的 model_name。沿用现有 OpenCV、标记、运动控制器、安全规则和正式研究准入，保留 6.1 历史支持和历史冻结字节。

- 复算 plan.json.inputs 所有原始字节的 SHA256，核对 Git 基线与脏工作树的任务相关输入。新建独立 episode/run ID 和输出路径。原始数据库、凭据、模型和批量 raw 依原有边界留存。
- 在实际运行环境验证 .venv/bin/python、MuJoCo、cv2.aruco 和 EGL 顶视 RGB/公制深度同步可用。软件 EGL 可用即可；项目的研究 GPU 门禁不用于此开发演示。主代理报告已测得软件 EGL 同步采集。使用现有标记和控制器。
- 主代理已验证 profile-4f24f5330ad644ad 的保存凭据、官方 https://api.openai.com 的 6.2 模型元数据返回 200。以既有凭据和服务更新活跃模型，仅绑定 gpt-6.2-sol，用一次 Chat Completions 视觉监管调用，reasoning_effort=low，max_completion_tokens=4096（按已核实保存预算），验证无重定向、重试或备用模型。响应官方模型文档见 https://developers.openai.com/api/docs/models/gpt-6.2-sol 。
- 父代理实测 S01 seed31、640×480、已选 outboard v3 ID7 45 mm 标记场景的真实顶视 RGB-D 能检出 ID7，标记 16 px，估计中心约 (0.550303, 0, 0.06978) m，尚无本轮运动或推理。使用此已验证固定 fixture 和适用注册物理几何。

## 实施步骤

- [ ] **1 为 6.2 添加并验证同等的正式 Sol 传输路径。** 先用定向 RED 检验 6.2 被错归为 legacy，随后保留 SOL_MODEL 历史含义，显式集合只接纳 6.1/6.2；覆盖 adapter 身份校验和禁止重定向、provider/endpoint/path、native completion 参数、模型保存与角色解析。当前 ced_roles.yaml 仅改选定的云端家族。当前默认值断言指向 6.2，旧模型的定向兼容性继续测试。运行 .venv/bin/python -m pytest -q tests/test_openai_sol_visual_migration.py tests/test_model_control_rgbd_snapshot.py tests/test_rgbd_role_models.py。保持历史冻结判据和研究调度不变。
- [ ] **2 切换实际激活配置并读取验证。** 再次核对 active ID、enabled、官方 origin/path、当前版本及凭据存在，运行 ModelControlService.update_profile(profile_id, model_name="gpt-6.2-sol")，仅需变更时调用；不传 api_key，沿用原始 profile ID。重新打开服务验证 active、同 endpoint/path、secret_present、持久化 model_name 和解析后模型/请求参数。保留脱敏收据。
- [ ] **3 锁定单次场景和演示协议。** 用 S01_NORMAL_STATIC、seed 31（T4 固定场景），已核实的 scene_pose_marker_outboard_v3.xml 外置 ID7 45 mm 资产、顶视 camera 和 MuJoCoSkillRobot；用 640×480 采集以满足 8 px 标记检测，云端模型仍使用其配置的缩放。创建唯一 backend 和 capture session，初次采样及每个物理步只读观察器全程连续。预先绑定对象 object、目标 target_region、原任务、步骤顺序、物理评分及停稳阈值。
- [ ] **4 在首次需要本地定位的动作前制造一次可恢复失败。** 向真实本地复核器提供一次明确标注的陈旧/无效观测（或复核器缺失输入），记真实拒绝原因、来源时间、期望当前 ID、动作数。也可按 T4 的已知 no-contact 方式产生真实本地失败，若选择此方式须在付费前固定并执行，控制器恢复须验证夹爪状态。仅注入一次，不伪造结果。当场调用 hold_current_joints()，保留缓冲清除和实际命令记录；真实机器人本体 qvel 每步采样，要求所有七个关节绝对速度 ≤0.02 rad/s 连续至少 0.1 模拟秒，最多观察 2 模拟秒。不得改写 qpos/速度达标。若实际急停锁存，保持锁存。
- [ ] **5 同一 episode 请求云端帮助。** 从停稳后的同一 backend 用 MuJoCoCaptureSession.capture() 取新 RGB-D，记录 ID、时标、SHA。构造 SupervisionContext，将原任务、真实失败原因、停稳已观测以及待恢复的确切技能置于 task_instruction/next_skill 中，填入真实版本和允许的本体字段。调用当前保存的 planner.supervise 一次，保存白名单模型元数据、请求/回复身份、耗时、候选建议及可获得的外层收据，不把实例蒙版或物理真值发送云端。云端四种回复由适配器严格解析。
- [ ] **6 本地重取现场，独立决定是否执行。** 用 decide_supervision 匹配回复中的 episode/observation/plan/state/step 和当前状态，采用现有非研究工人监督实现 5 s 有效期，不篡改时间。将 CONTINUE 视为对原步骤的建议，REPLAN、REOBSERVE、STOP、DISCARD、REJECT 均不执行该动作。重新采集本地 RGB-D，真实执行 OpenCV 标记、红物体与绿目标位置检查；本次 outboard v3 标记在局部 +x 方向外置 100 mm，核实注册资产和 marker-local 轴向，按观测姿态将外置偏置换算回物块中心，独立识别红色物块及绿色目标复核；允许采用 T4 预先声明的固定 fixture 技能端点，前提是本地 RGB-D 在事先声明的毫米级容差（建议水平 5 mm）内确认与对象/目标相符。显式记录依据与偏差，不从仿真真值反查控制坐标。物体和目标位姿由现场 RGB-D 与固定工具几何给出，离线真值不得进入控制。
- [ ] **7 执行获准技能或保留拒绝。** 新数据、速度/接触、身份、目标和状态均合格才通过原 SafetyShield 与带 SafetySkillExecutor 的同一意图/动作路径执行当前确定的 MOVE_ABOVE、APPROACH、GRASP、LIFT、MOVE_TO_REGION、PLACE、RELEASE。保留每一步安全判定及真实技能返回；沿用仓内既有约束与条件，必要时按 T4 的抬升驻留。拒绝或技能错误立即 hold，记录具体规则与动作边界。若为急停，不在本轮解除。可执行运动与否由实测决定。
- [ ] **8 独立核验并交付。** 同场景继续主动 hold/被动稳定观测至少 1 模拟秒，并保留逐步评估数据。CompletionCriteria(object_id="object",target_region_id="target_region") 默认阈值，用 sample_physical_observation、evaluate_episode/evaluate_evidence 评分。另列终端物体 XYZ、目标中心/边界、按物体半尺寸全包含、接触/夹爪、连续稳定时长、样本数/步号。将 raw 和派生报告区分。保留全部失败，核对事件顺序和拒绝后无被禁止的动作，按明确路径 commit/push，核对 local/upstream/remote SHA。

## 验收

- 离线验证一例有效回复、一个错误绑定或过期回复以及一个真实无效本地输入分支。覆盖安全拒绝后禁止派发的轨迹审计，可使用已有测试/专用回放；软件测试只作开发验证。 定向离线测试还需证明 6.1/6.2 均通过官方路由与原生参数，6.2 非官方路由、身份不符、重定向被拒。
- 同一次新实跑中按先后顺序证明真实本地失败、可测停稳、一次真实 Sol 回应、本地复核与处置、最终位置。云未响应、位置证据缺失、episode 不同、停稳未达标应记未完成；失败原件保留。模型建议继续并不能替代本地许可。 只有实际 6.2 请求和绑定返回可满足本轮，旧 6.1 证据仅作历史来源。
- 只有完整物理证据通过现有独立评分且最终全体处于目标内才可报放置成功。安全拒绝且证实原地/实际终态时可报闭环完成、放置未成功；同理若执行失败必须如实报告并标出已执行边界。任何结论均限定在该次 MuJoCo 开发演示。
- 正式研究、硬件、批量性能和模型成功率均不作认定。保持 R469 等正式阶段现有状态。

- 注入故障的拒绝、云提出停止或重新观察、超时/身份不符丢弃、单帧不合格、Shield 或技能安全拒绝、独立终态判负均保留为真实分支，不以修改阈值消除。
- 对于未授权网络/凭据异常，主流程保留失败并按可用审批/运行机制处理；已发出且状态不明的付费调用不重发。出现需修代码、需改范围的新根因先形成下一轮 Astra 计划。

## 输入摘要

| 输入路径 | SHA256 |
|---|---|
| `AGENTS.md` | `afa2f8c3211c5f294c4e9c117bc8ee76506e10087160627100bc11b2c396beec` |
| `scripts/run_fixed_pick_place.py` | `71a6d08f385d537c39ffd76227e8899761e4f248d9cd6e2f183155629dee509c` |
| `scripts/verify_phase6.py` | `d84891462e6914961871d0187dccb18e79d8893b0e50ac8b1d5864960c051815` |
| `scripts/verify_phase6_2.py` | `a8c3f22463c0e3903e43b854f027d2d07b93c33e01f38558e1a08fc0e3fa5c05` |
| `scripts/run_phase3_integrated_stale_telemetry.py` | `f643cfb023311d1fe9e14c85f1689471244f606ee94a00e8d9cb1532ee9c490b` |
| `scripts/verify_rgbd_physical_skills.py` | `993439e7b7636743911d9d5cf3fe3c3adf9d6bed3dbf3743599cfffc93095e6d` |
| `assets/robots/franka_panda/scene_pose_marker_outboard_v3.xml` | `ddc34b13d8df403f3fdeeab94be75ca988541f2eac0a3e534704f68200c39a23` |
| `configs/safety/default.yaml` | `7d077b4be440ade02bae7fde3d7c76b726250d3a51ab7a66f94eb3b18a2ecc27` |
| `src/cloud_edge_robot_arm/simulation_runtime/worker.py` | `65fc357b187eb621a928c3e610fe57c1bcf4696729cb082e331aad90d5637edd` |
| `src/cloud_edge_robot_arm/cloud/replanning/visual_repair.py` | `9efb6fc7fc8e3cceafcfe42b8b96e89c4ccdfc116f8126e70e52840732a526a7` |
| `src/cloud_edge_robot_arm/cloud/api/app.py` | `4b11a990ec82aa9fbc4c820adb65fde1e565cb2158011a34e670015d9e5d04c4` |
| `src/cloud_edge_robot_arm/model_control/service.py` | `4dfcc62648f5ed3c4096907621429dcd1f7879662d9ad0fa14060d05c1f5550e` |
| `src/cloud_edge_robot_arm/vision/model_resolver.py` | `e75a94929529a4537a980e33fa4645285baee85aaec0b5597b426c347cd41e04` |
| `src/cloud_edge_robot_arm/vision/planner.py` | `cc632036242004480e85ae6977cfa4e662ac512b71cd3303c38a0510c7c0b1c5` |
| `src/cloud_edge_robot_arm/vision/supervision.py` | `0f2d9343b4e69305af14072b78ce54e3f088212a8de85e2f9ec65998a015de61` |
| `src/cloud_edge_robot_arm/vision/execution.py` | `69f2c1b7dabc0106697eb656bff67da331d4b5386433ae62b9f4f9ff094189f0` |
| `src/cloud_edge_robot_arm/vision/capture.py` | `f8121afbed70cb1ed8fa182c0b5595c54e12b88989c591878ac9987d8fe7ec7b` |
| `src/cloud_edge_robot_arm/vision/pose_markers.py` | `68f9e6e0675a4b6ccdead896bd767c685fd53357591ab1fdf4d71d124c72264f` |
| `src/cloud_edge_robot_arm/edge/runtime/demo_contracts.py` | `ec934e6856d99f83e9fc0f7c2aae34253c7b5ced83de2ee75b7f21b2da7601b4` |
| `src/cloud_edge_robot_arm/edge/safety/safety_skill_executor.py` | `c006be4dce8a3762d495634991513bd596aafbef363d9a96effd37deab671333` |
| `src/cloud_edge_robot_arm/edge/safety/shield.py` | `e2afac8c9f2e06270b9975562842d56177d2aa9ed05b833f0126f64951156cf9` |
| `src/cloud_edge_robot_arm/edge/safety/rules.py` | `5a65bf3de6c357c40c950121d43d8234b8f0851b410e7f73b2332a8da2be47d9` |
| `src/cloud_edge_robot_arm/simulation/mujoco/backend.py` | `498efa2b2947d70cce8e311aa57a77fbcb50a978db592f44cba8d0ac2f5aa7e0` |
| `src/cloud_edge_robot_arm/simulation/mujoco/skill_robot.py` | `e4e33ff48dc4092de56f2ae4b7a79a37b6879a596bda22e71e8451d2d2aab9b4` |
| `src/cloud_edge_robot_arm/simulation/mujoco/motion_controller.py` | `6b42700d5a26eca331d332eb23319f56baa35721680e75d73d9232e2031a23e6` |
| `src/cloud_edge_robot_arm/simulation/mujoco/episode_evaluator.py` | `a0b5891a70752400dcf0dea0cbe837476114148000b9eb345c27fe468860af50` |
| `artifacts/research/process/20261004-ced-development/astra-rounds/round498-persisted-sol-real-rgbd-resume-20261109/step-report.md` | `3716b48b072599ed416826f7b3ae5b1011f57b449ac76895ed3cc394d93a9e49` |
| `artifacts/research/process/20261004-ced-development/astra-rounds/round498-persisted-sol-real-rgbd-resume-20261109/integration-result.json` | `f87617957ce6f4008073e1513836d22e46c56faf8ff03df0cab6d2d36809f68b` |
| `artifacts/research/process/20261003-t4-physical-skills-v2/acceptance.json` | `a5b6b0ef5d2932f421f0005f4c6d830577ddc56ab6aee8d214f4ca7337cc8654` |
| `artifacts/research/process/20261003-t5-teacher-validation.json` | `361fdbefdfb196982e8616de7a5f464eeb5f5996270762716b39ab07fc01ffa7` |
| `artifacts/research/process/20261114-contour-depth-failure-evidence/original-failure-manifest.md` | `499add74abd2983890bc0ade377ce1e9e22f5d8b0c7429619fa2696c4fa81afa` |
| `artifacts/research/process/20261116-continuous-visual-servo/gap-analysis.md` | `d5be4fdaff05d0f36a5194dbeee3c6b2eb80f2afe43537e44f2b42f4df0eacf8` |
| `artifacts/research/process/20261004-ced-development/astra-rounds/round-one-live-cloud-recovery-20261130/plan.md` | `72c160ff67e61a18d0e0f950aa753b55adac82432d127d4a63cfdb48285587ee` |
| `artifacts/research/process/20261004-ced-development/astra-rounds/round-one-live-cloud-recovery-20261130/plan.json` | `84383f0ad0938da544cd267621ff8672f6b861d90ff37fd3cf2f19139a33f624` |
| `assets/robots/franka_panda/scene_pose_marker_color_v2.xml` | `2ba368bb5150becd1c021fe52495f3c59bd155f862502ec590b2ecd3a57899e4` |
| `src/cloud_edge_robot_arm/vision/role_models.py` | `cfc28c29856be9cedcb0b8ca626d6e51e83cec8eaf2c0f637a03b71f757b81bf` |
| `configs/research/ced_roles.yaml` | `a8c21a58b28d7850e5d577027409e4e1db18be659219f33c2ed029fc06479e47` |
| `tests/test_openai_sol_visual_migration.py` | `3afd8434397f5b0b1147045231be11a073d012f782eb96f9c8e22f3c545c9a80` |
| `tests/test_rgbd_role_models.py` | `07a3ca1d8f0d9340cf7828817d474e08e07fd1196ba5cf7a90be91fc83619a9c` |
| `tests/test_model_control_rgbd_snapshot.py` | `18083c99f0368229644a0a418ab687a1c14af06bd4bdc71362e2ff379681cfed` |
