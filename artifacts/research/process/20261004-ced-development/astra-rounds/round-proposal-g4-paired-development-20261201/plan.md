# G4 单对开发实验计划

gpt-6.2-astra，2026-12-01。基线 `921a64ae6b200becf90eb0798deb14464de324b0`。

从一次云监督恢复推进到同一登记故障下局部窗口与完整剩余窗口的两臂开发对照。严格正式链的 Sol 接入与现实动作证据目前缺失。

## 起点与已有证据

- 3f1decfa 的真实单例 S01/31 中一次 Sol CONTINUE、云观测年龄 5.823578 s、本地顶视 RGB-D 和七次 SafetyShield 技能成功。独立 4775 个连续样本，末态 (0.205205,0.255634,0.034971) m、完整放稳 2.1625 s，未做两种修复方法。provider 原件摘要 44307/1350 B、730 输入/162 输出 tokens、模型 gpt-6.2-sol，实际货币金额未计。
- R07 首组 teacher 的旧原始复算记录一次登记 TARGET_MOTION，20 mm/s、1 s、+Y，实际位移 19.102003 mm，7048 物理状态、9 教师动作、独立 SUCCESS。此记录证明该扰动在其原场景可恢复，不是本开发 fixture 的先验成功。
- role_visual_repair.py.validate 对 model_name 要求含 max；ACTUAL_SOURCE 又要求每步冻结 preconditions、success_conditions、action_evidence 和当前校准。历史 fixture 的 make_step 未填这些条件，通用 _inputs_valid 对原始维修观测在请求前/返回后均要求 5 s。未发现可直接用 6.2 串起正式替换、提交与物理执行的现成入口。
- authorized_window(context, full_remaining) 与 build_visual_repair 的扩窗、ReplanMergeValidator 和原 SafetySkillExecutor 均已有实现。原角色配置的 edge.dispatch=false、local_recover_enabled=false、NOT_ACCEPTED 是正式边界。

同一原生扰动使原抓取定位证据失效。使用端侧实测重新取得红块中心后，局部窗口能保留与该位置无数据依赖的目标区步骤；B4 要求重新给出所有剩余步骤。两臂能否收到及时、正确的云回复并放置成功由实跑决定。

## 实施范围与运行前提

- 优先用本轮目录的单一 run_pair.py（或单一 scripts/run_g4_paired_development.py）与独立读回脚本/检验文件；旧 runner 只读复用。允许必要的本轮开发封装与定向测试，阶段摘要和明确路径交付。
- 开发接入保留正式 Max/source-proof/ledger/计时门控原样。新入口调用既有 Sol 传输、VisualRepairIntent 严格 schema、真实窗口计算和 merge 验证，共用回合适配器及其本地执行准入。显式登记 development_only；未进入角色 ACTUAL_SOURCE、ReplanApplyService/CAS 时如实列出，仅报告开发作用域比较，不称为正式 B4 已验收。
- 执行前复核原始输入散列。固定开发 ID，不占用 R07/正式 recovery 池；建立独立私有 raw、两个独立 MuJoCo episode、单一已选版本和实测 profile 元数据。相同场景 XML、seed、相机、技能、物理 dt、相同云源和采样配置，唯一处理变量为 full_remaining，臂次按事先写好的固定顺序 LOCAL→FULL_REMAINING。
- 授权限开发仿真动作和用户允许的 GPT-6.2 Sol 付费调用，硬件始终禁用。每臂最多 1 次推理，共最多 2 次，在途最多 1；官方路由、active 同一 profile、reasoning_effort low、max_completion_tokens 4096，保留实际 usage、字节、延迟和有来源的费用或 null。前臂返回无效仍可进行已登记的另一臂；无再试或择优补样。
- 先于付费完成两臂软件 EGL 真实 reset/故障、离线合法和拒绝线路预检。若源输入、故障位移或不同窗口未复现，停在实测缺口，不调用云。私有 wire 只记录安全检查通过的请求/返回正文，无认证头。

## 一对受控实跑

- [ ] 预登记 1 配对 × 2 臂。共用 S01_NORMAL_STATIC、31、outboard v3 ID7 45 mm、640×480 顶视，现有 profile 缩放 320×240。复用既有七步技能/固定高度/末端控制。两边都用各自真实故障前帧登记红块位置；在首次 MOVE_ABOVE 前、120 settle 物理步后，以 backend.inject_fault(TARGET_MOTION, speed_m_s=.02,duration_s=1.,direction_y=+1.) 注入一次。持位并逐步采样，保存 START/FINISH、source frame 和 physics trace，在线用新 OpenCV 位置相对旧观测的偏差达 5 mm 判原抓取证据失效；离线按登记规则另行核验完整区间和有符号位移 ≥5 mm。不得广播仿真真值或使用固定 20 mm 位移猜测姿态。
- [ ] 用真实缺陷产生 LocalReplanningRequest、当前 ExecutionCheckpoint、整份原七步契约和可追溯 StepDependency。运动次序和夹持条件独立于几何数据依赖。预登记 red target 失效只直接影响需抓取侧定位的步骤，目标区/释放依赖仍保持实时夹持/目标区约束；依赖传播由真实 find_repair_window/authorized_window 决定。预检两臂 LOCAL 的正确非空真子集和 B4 全部七个剩余 ID，保存替换/保留 ID 和依赖理由。若实现不能证明局部可区别，报告窗口等同，不制造虚假差异。
- [ ] 两臂均在真实可恢复 hold（七轴绝对 qvel ≤0.02 rad/s 持续 ≥0.1 模拟秒）后捕获本臂新帧。使用同一已冻结 6.2 planner 的官方 transport、同一开发重规划 schema，绑定实际故障、阈值、任务、版本、帧、允许窗口和可见的语义 ID。调用 role_visual_repair._request_visual_json 或等价的既有适配函数；云在严格 VisualRepairIntent 中逐 ID 给出替换意图与目标/目的像素，保持技能；请求中真正附完整 schema。两臂的提示模板、校验、预算和支付设置完全相同，除了授权步骤列表与个体来源身份，禁止用 supervision CONTINUE 模拟重规划。保留精确 raw wire，逐臂重算 hash、解码两图、模型、角色/步骤、usage、身份及像素对应。
- [ ] 云帧到初次采纳最多 10 s，本地重新拍摄帧最多 5 s；置信来源、真实性与标定逐帧重验。两条路线共同的本地几何须核验 ID7 并从外置 100 mm 偏置扣回物体中心，与红块轮廓/深度相符（沿用 5 mm 误差容差），绿色区域和放置固定点同样复核。现场被移动的物体中心用观测值；原固定 PICK_XY 仅用于故障前登记。结合当前安全工作区/高度及云像素经官方坐标换算后与对应实测红块/绿区的归属，生成替换。不得无条件忽略云点或用原目标自动补全错误点。对无空间参数的动作保持原接口及先决条件，只允许预定义替换。先把真实 pending 候选合回完整合同，用 ReplanMergeValidator 验证版本递增、已完成步骤保留及受限技能。用同一现有 SafetySkillExecutor 做逐步前/后安全检查、执行、停稳和失败收束。
- [ ] 保持现场控制门限、独立全物理步 sample 和终局评分。保留同一 episode 的允许/拒绝/超时，以及每一条上云窗口 ID、实际下发 step ID、GRASP/PLACE/RELEASE 次数与物理完成时刻；已完成不可逆步骤重提交须逐事件审计。此设计在初始故障时无已完成不可逆前缀，明确真实重提交暴露边界；另做离线已完成 GRASP 重提的拒绝负例，独立标记、不可计入实跑分子。真实发而未决、过期/错身份/禁行、异常和安全失败都保存，不补发，不换 seed。
- [ ] 从故障开始 monotonic wall 记 t0，另记故障结束、停稳、云发/收、局部验证、各技能、首次独立物理成功终态。60 s 截止取自研究 Rcap；两臂一致，超时/失败按 60 s 惩罚，保存实际耗时和独立模拟时间，不把序列化/后处理时间充当终态时间，若运行中无法在截止前完成应安全 hold 并记录。对独立终态计算全物体包含、释放、双侧脱离与稳定时长。输出两行明细、同对差值、云 ledger/命令去重、原件大小/SHA 和完整率。仅作单对开发描述，不推导中位改善、成功率或正式 G4 达标。

## 验收

- 软件预检覆盖完整/局部窗差异、云绑定/像素错误、不可逆重提、已失效的新帧、10 s/5 s 门限、一次调用限制与缺少原件均 fail-closed；原有 tests/test_visual_repair_builder.py、tests/test_role_visual_repair.py、tests/test_verified_recovery_lifecycle.py 回归通过。
- 实跑成功执行开发对照要求两臂各独立采样、同物理输入和故障、入组一致性可复算。两个后故障 capture 的 RGB/深度像素内容散列应相同或有预登记的数值一致性依据；episode、时间戳和 request ID 各自独立。若任一缺 raw 或无真实提案，分别记不可评级或真实拒绝，保留花费并说明缺哪一步。开发结束前独立从 raw 重算，不使用 producer 的布尔字段证明结果。
- 目录内 step-report 与阶段摘要分列软件、真实开发两臂、正式研究。正式恢复分母固定 200，既有正式资格、角色冻结和机会/教师账本不变，本轮对正式新增计数为 0。在 Git 只交付经核实代码、脱敏日志摘要和报告，按原分支规则提交推送、核对三方 SHA。

云返回无效或超时、像素落在标记或背景、低于扰动位移、遮挡、抓取接触失败、Safety 拒绝与终态未放置均为可能结果；保留，禁止调整门限或补样。协议/代码新根因须另起 Astra 计划。

## 原始输入 SHA256

| 路径 | SHA256 |
|---|---|
| `AGENTS.md` | `afa2f8c3211c5f294c4e9c117bc8ee76506e10087160627100bc11b2c396beec` |
| `docs/plan.md` | `5aa974919b547799b7824a75d16f2dfa505a07ce347ea626981fe266d5bbbca3` |
| `docs/superpowers/plans/2026-11-08-proposal-roborsi-development-update.md` | `bd6033d4787ab1e2c938db43974639a1e16af734bffaa522453226ea460a1a89` |
| `docs/superpowers/specs/2026-10-04-cloud-edge-device-research-design.md` | `dae788ab850288de1a524de37e21391e1e026b62375eaf06c798b8c87d49e0c1` |
| `configs/research/recovery_faults.yaml` | `fbe896fe5cbb5746b1abf500c59f3e6b490f65f32d89ecf2c2bdf662c59b8c44` |
| `configs/research/ced_roles.yaml` | `9ec3f29c9a8c60b7206a55c531b64023b893a9d006975e1efb8b50856cbd8bb8` |
| `assets/robots/franka_panda/scene_pose_marker_outboard_v3.xml` | `ddc34b13d8df403f3fdeeab94be75ca988541f2eac0a3e534704f68200c39a23` |
| `src/cloud_edge_robot_arm/research/protocol_evidence.py` | `aba69e8815a9e4873b6cd5b1a8fffe1cdc8c3a5004b9f498559ea6a5cada9154` |
| `src/cloud_edge_robot_arm/simulation/mujoco/backend.py` | `498efa2b2947d70cce8e311aa57a77fbcb50a978db592f44cba8d0ac2f5aa7e0` |
| `src/cloud_edge_robot_arm/simulation/mujoco/skill_robot.py` | `e4e33ff48dc4092de56f2ae4b7a79a37b6879a596bda22e71e8451d2d2aab9b4` |
| `src/cloud_edge_robot_arm/simulation/mujoco/episode_evaluator.py` | `a0b5891a70752400dcf0dea0cbe837476114148000b9eb345c27fe468860af50` |
| `src/cloud_edge_robot_arm/vision/planner.py` | `5053232556f66f4e9f0eb85aa8c26ddfc8638a4cf05b2f104ee568ac55448977` |
| `src/cloud_edge_robot_arm/vision/messages.py` | `f60868e4db77ac103d94d2b18b769612ae19b54bed60f79fbfe5a2846c5e30a3` |
| `src/cloud_edge_robot_arm/vision/model_resolver.py` | `4b54bef1d2b81b8c912329c5102b2599ad72f0821dcfc4df8fc78873add842e0` |
| `src/cloud_edge_robot_arm/vision/role_models.py` | `0d134caf57e32953c7f67f55855f6bd5261f8fb59820698c57c82047be448b96` |
| `src/cloud_edge_robot_arm/vision/pose_markers.py` | `68f9e6e0675a4b6ccdead896bd767c685fd53357591ab1fdf4d71d124c72264f` |
| `src/cloud_edge_robot_arm/cloud/replanning/role_visual_adapter.py` | `8e70c3d2bb65e326d97d1cc9bda1f147806f12a3b76be6e4bed5588faaefe204` |
| `src/cloud_edge_robot_arm/cloud/replanning/role_visual_repair.py` | `6d51ac23443cc678b713c1959a3d8d51650a5acc8ee09db2892a05034d377e82` |
| `src/cloud_edge_robot_arm/cloud/replanning/visual_repair.py` | `9efb6fc7fc8e3cceafcfe42b8b96e89c4ccdfc116f8126e70e52840732a526a7` |
| `src/cloud_edge_robot_arm/cloud/replanning/visual_dependencies.py` | `0353ef7e41e7ac70e5e3daec6abe0938679a7a0c3d14c9ac2375b59c8152ec3c` |
| `src/cloud_edge_robot_arm/cloud/replanning/merge.py` | `34a9b52b77343cbe7dc7d9bd667dbe00fb3d03317bf85f5ee274d2af2df1a80c` |
| `src/cloud_edge_robot_arm/cloud/replanning/apply_service.py` | `b81ba3e947af390fbf86003187bdbaac328cebfc06998bbd279ebd8b7facf81d` |
| `src/cloud_edge_robot_arm/edge/recovery/lifecycle.py` | `f6300a0eda3ecbfce77f9888ac1a71108b273880e05cb8368ad8a196c3ab9c92` |
| `src/cloud_edge_robot_arm/edge/safety/safety_skill_executor.py` | `c006be4dce8a3762d495634991513bd596aafbef363d9a96effd37deab671333` |
| `tests/test_role_visual_repair.py` | `b71030524d166c5b9eb09b2b6ef491d845fed5a5d39b365b986da1691d37abc5` |
| `tests/test_visual_repair_builder.py` | `757d82afdbc37d67a11d8fb97b4b2e891067bb1a8fcaa8c202ca8b894ad3382f` |
| `tests/test_verified_recovery_lifecycle.py` | `de2f505b8d00df2e7c512b828c26c7d30f5741e48041581da4dd0a1230b5badb` |
| `artifacts/research/process/20261004-ced-development/astra-rounds/round-one-live-cloud-recovery-sol62-ttl10-20261130/run_recovery.py` | `2f9244aa5a03e8c0e874d78d85da22d2a62c563696679134861ed68cd5a6ac37` |
| `artifacts/research/process/20261004-ced-development/astra-rounds/round-one-live-cloud-recovery-sol62-ttl10-20261130/independent-verification.json` | `5108180030c53daf6dca1eebad3ffaa80c38a78cf147f55a3bc17892568ff9fe` |
| `artifacts/research/process/20261004-ced-development/astra-rounds/round-one-live-cloud-recovery-sol62-ttl10-20261130/live/result.json` | `23c8ad049cdf91bf6402c25f8b7beca8d39190f3368628e64bd3381f69cf0c51` |
| `artifacts/research/process/20261004-ced-development/astra-rounds/round-one-live-cloud-recovery-sol62-ttl10-20261130/live/wire.json` | `1246778b2c1e01dcedc7e14d18aa775113790b38e4a7ca6b8a00e8863e584a81` |
| `artifacts/research/process/20261004-ced-development/astra-rounds/round-one-live-cloud-recovery-sol62-ttl10-20261130/step-report.md` | `96ce629aab924bb7e9584188bbda2217dd54936367401f39d8a3f19ce4825857` |
| `artifacts/research/process/20261004-ced-development/astra-repair-execution/R07/actual-first-attempt/independent-actual-review.json` | `8105478dded6fac57a02798c9ccbe3fb91a4d2a6fa6995382fb2d175f806c2f3` |
| `artifacts/research/process/20261004-ced-development/astra-repair-execution/R07/actual-first-attempt/report.md` | `caca553d8e6ca30f060436d6bffd05c2a544cb372df2b4cad9e97c0709b88ad3` |
