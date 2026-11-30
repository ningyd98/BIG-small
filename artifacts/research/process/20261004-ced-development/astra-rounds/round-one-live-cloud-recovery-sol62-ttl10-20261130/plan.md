# 单次 GPT-6.2 Sol 云恢复复验计划

gpt-6.2-astra，2026-11-30。研发基线 `d05ea1e3298e2398ad571970f44ea343654c5f81`。

## 问题与原始证据

1. 用户将上一轮单次开发恢复演示的云意见有效期从 5 秒改为 10 秒，要求以新一轮真实云调用和 MuJoCo 物理轨迹判定执行或拒绝以及最终落点。

2. 已冻结的 episode 23d5088a57784c49a7d3f7d16b6f007b，注入 SCENE_MISSING 后停稳，一次 gpt-6.2-sol 成功回包、两图、44431 / 1378 字节、906 tokens、CONTINUE。本地新帧复核通过，原停止帧到裁决时 5.368453 秒，超过 5.0 秒导致 DISCARD / CLOUD_REPLY_EXPIRED，零技能派发。337 个物理样本，末位 (0.45, 约 0, 0.0349713) m，目标 (0.20, 0.25) m，整物在目标区为假。

## 根因与范围

1. 上一轮 runner 中 MAX_CLOUD_AGE=5.0 同时用于 decide_supervision 和 validate_fixture_rgbd。直接改共享常量会连带放宽本地帧。沿用原始计时起点 request_context.captured_at，包括网络、编解码与本地再次取帧。云 TTL 是第一次恢复动作的准入期限。其余动作沿用合同与每步重新检查。

2. 在本轮目录复制上一轮 run_recovery.py 后编辑，仅适配该入口。分别命名并记录云建议 10.0 s、本地新帧 5.0 s，均含端点且拒绝负年龄。仍由实际 decide_supervision 检查回复身份、episode、版本、步骤和时间。记录原始收发耗时及裁决年龄；若本地几何复核或写盘导致年龄越界，进入第一步派发门前再用原 context 与真实时钟判定，过期不得启动恢复动作。

3. vision/execution.py 的通用研究执行器调用 maximum_age_s=5；vision/operational_windows.py 在有 operational owner 时还对年龄设 min(_FIVE_NS, …) 上限。此独立同步入口没有 operational owner。保留两处和 worker/已冻结协议的现有取值、原轮各文件与数据库；保持原合同、模型、控制器、安全和物理评分。提交范围限新轮运行器、检查、计划、脱敏证据、步骤总结。

## 实际运行前置条件

1. 校验下表输入及 HEAD，核对前轮已明确完成及计费记录。在新输出和私有 0700 目录运行，不覆盖既有尝试。.venv/bin/python、PYTHONPATH=src:.、MUJOCO_GL=egl、cv2.aruco、顶视同态 RGB 和米制深度、真实 MuJoCo 初始化和独立物理观测可用。无显示器可用 Mesa 软件 EGL；可限定单线程 CPU/BLAS/Mesa，记录实际环境及短预检耗时。场景 S01_NORMAL_STATIC、seed 31、640×480、outboard v3 ID7 与标定不变。

2. 实际发包前取用原 profile-4f24f5330ad644ad，检查启用、secret_present、allow_paid、官方地址与 /v1/chat/completions、gpt-6.2-sol、low / 4096，原同步监督消息、两图及完整 schema。仅本轮一次新推理，不重试、不回退；无明确接收收据时记录未闭环。保持秘密与旧/新原始正文、本机全量帧和物理样本私有。

3. MuJoCo motion_controller 每个控制块约 5 个物理步调用 backend.step，每次返回前默认刷新缓存 RGB-D。软件 EGL 上潜在墙钟耗时与云 TTL 相互独立。SafetyShield 的 STEP_TIMEOUT 按单步实际单调时钟计算，抓/放 1000 ms、位移 10000 ms；任务 watchdog 与合同有效期 120 s，场景与遥测默认 5000 ms。计时器和所有规则沿用。

4. 编排器的现场预检报告：其他计算进程正在使用 GPU，可用显存 488 MiB。使用 CPU EGL、LP_NUM_THREADS=4、640×480 时，20 个各 5 物理步的空闲控制块耗时 0.7817 s（约 39 ms/块），一次显式采集 0.1416 s。保持其他工作负载正常；这组数值为预检测量，不能外推实际技能成功。

## 实施与验证

1. 先重算输入摘要。用实际前轮严格 decision/context 在固定历史裁决时刻重放，断言原 5 秒拒绝 5.368453 秒为 RED，并在本轮配置下该年龄返回 CONTINUE。用固定软件时钟检查年龄等于 10 秒可继续、10 秒多 1 微秒舍弃、未来时间/错误绑定拒绝。离线不发云且恢复运动派发为零。单测本地帧大于 5 秒仍被拒绝；保留 invalid/no-receipt/身份不符与本地拒绝分支。上一轮 expired fixture 的 6 秒改为确实超过 10 秒的输入。

2. 运行本轮入口离线正/负控制，观测实际新 RGB-D、本地复核、拒绝或 offline dispatch guard、完整物理终态及零派发。可用隔离场景做有界的每控制块耗时和显式 RGB-D 捕获预检，区分物理步、实际墙钟与渲染开销。运行现有 tests/test_visual_supervision.py 等相应回归。保留预期 RED 和真实结果。

3. 对这一路径可复用 t7b-pose-marker-motion-development/run_once.py 的进程内、仅该 backend 实例的显式采集方式，控制渲染成本。条件是核实七技能不存在缓存图读取、所有 scene/安全复核均调用真实 capture、每物理步样本仍连续；阻止 get_sensor_frame / robot.observe 读取缓存，计数被省去的隐式刷新和显式帧，并恢复原绑定。所有显式初始、停止、现场复核、每一次安全提供器请求和最终帧必须保留采集。预检应验证同 episode 不同 frame、RGB/深度/几何有效、完整物理步和零运动。无法证实等价则保留默认刷新。此项不修改公用 backend、控制器、dt、超时、传感器时间戳或安全策略。 优先默认采集节奏。在实跑前用预检选定并记录采集方式，预计缓存开销妨碍原墙钟预算时，可据此启用已批准的边界显式采集。

4. 独立新 episode：注入一次缺场景、确认首次动作零派发、测得停稳（关节最大速度 ≤0.02 rad/s 持续 ≥0.1 模拟秒）、采集停止帧、一次真实调用、重新取帧检查本体及 OpenCV ID7/红物/绿区。仅在绑定有效及时 CONTINUE、本地通过且逐步 SafetySkillExecutor 放行时依序运行原七技能。其他建议或失败记录本地原因与实际已派发动作数、首个失败，以及安全审计；发生部分执行时保留先前真实运动。终态始终持位采样并评分。

5. 重读同一 episode 原始连续 physics.json、commands.json、审计和最终帧，独立核验最终中心、整个物块包含、夹持/释放、举升、稳定、碰撞与默认 evaluate_episode 结果。写步骤与阶段摘要，记录本轮实付调用数和前轮结果。新根因或计划外失败保存原证据，涉及修复再制 Astra 计划；预期的拒绝是本轮有效观测。仅将经校验的新轮文件按路径提交推送，核对三处 SHA。

## 验收边界

1. 软件通过以离线门槛、身份和不派发断言为据；现场闭环需要实际云回执、真实停止与重采集、本地执行或明确拒绝，以及完整独立仿真终态。放置成功单列，须满足原物理判据；明确报告部分执行或未到达以及原因。不能用历史重算代替实跑，不能将网络延迟或预期的安全拒绝写成落置成功。

2. 单一 MuJoCo 开发 episode，formal_accepted=false。没有实体机械臂测试、正式研究批量验收或全量远端复现证据。

## 固定输入 SHA256

| 文件 | SHA256 |
|---|---|
| `AGENTS.md` | `afa2f8c3211c5f294c4e9c117bc8ee76506e10087160627100bc11b2c396beec` |
| `artifacts/research/process/20261004-ced-development/astra-rounds/round-one-live-cloud-recovery-sol62-reply-20261130/plan.json` | `a0afff1b7a011f987798c4af0e56231f5d76ecf7188e92b30159bc439952af70` |
| `artifacts/research/process/20261004-ced-development/astra-rounds/round-one-live-cloud-recovery-sol62-reply-20261130/run_recovery.py` | `8b9dbb0af21c5fcf431f98fb5facea2e8f26dd472d36ca4238aef9d4f50fb9d2` |
| `artifacts/research/process/20261004-ced-development/astra-rounds/round-one-live-cloud-recovery-sol62-reply-20261130/step-report.md` | `9ac0123b9f5f22b9a2fc2b11351762d93655cc7351bf51c0a791c4fef950f37e` |
| `artifacts/research/process/20261004-ced-development/astra-rounds/round-one-live-cloud-recovery-sol62-reply-20261130/live/result.json` | `3d6361beeb10e66fe38d1fa8692a6cf47007bc9b1955f0ec874d39f096560d06` |
| `artifacts/research/process/20261004-ced-development/astra-rounds/round-one-live-cloud-recovery-sol62-reply-20261130/live/events.json` | `fdd86b04e3f14b2ef399ddc8a45685b69f72b8f7033f124c1ab77bb01006f104` |
| `artifacts/research/process/20261004-ced-development/astra-rounds/round-one-live-cloud-recovery-sol62-reply-20261130/live/request-context.json` | `692278fa4227c2c6aa0646fb3c82f618241baaad63467f8f3ac2bb8f97ce3a62` |
| `artifacts/research/process/20261004-ced-development/astra-rounds/round-one-live-cloud-recovery-sol62-reply-20261130/live/wire.json` | `6c709081eaced15826591ed89113cbdcd78c78287a0e30401fa54da823fdd3bf` |
| `artifacts/research/process/20261004-ced-development/astra-rounds/round-one-live-cloud-recovery-sol62-reply-20261130/live/safety.json` | `0bf93612beab8cad3506dce67cd517e5d5be911126fd1a0c886c1bf726996a3e` |
| `artifacts/research/process/20261004-ced-development/astra-rounds/round-one-live-cloud-recovery-sol62-reply-20261130/independent-verification.json` | `98d64222033e92ba66ae87abd8bbd27dc0672000a976ff20409b42e9951b1e27` |
| `cache/research/cloud-recovery-20261130/reply-live-raw/cloud-request.body` | `2cd5ffbb78e3872ceed0ec46d59fe9e37980ed226020deda82156056c4e4a2fa` |
| `cache/research/cloud-recovery-20261130/reply-live-raw/cloud-response.body` | `36e8de5ee11df67a73fc9ac6e9d11c60a0347029f0440aece44d3ea12c78559e` |
| `cache/research/cloud-recovery-20261130/reply-live-raw/commands.json` | `bdbbe6f9c7832934a57064bd6d8a9ede3410e2c7da7eec7a9e6b6b06ae0df3b3` |
| `cache/research/cloud-recovery-20261130/reply-live-raw/physics.json` | `4351ba15bd1d00229bf12e9f2919e43713de28fa39f505f75674a46bfd4de74e` |
| `src/cloud_edge_robot_arm/vision/supervision.py` | `0f2d9343b4e69305af14072b78ce54e3f088212a8de85e2f9ec65998a015de61` |
| `src/cloud_edge_robot_arm/vision/operational_windows.py` | `1d4a55e578d35f56247439348cef31aca48b2aaf38d04968c1b45766369dda5e` |
| `src/cloud_edge_robot_arm/vision/execution.py` | `69f2c1b7dabc0106697eb656bff67da331d4b5386433ae62b9f4f9ff094189f0` |
| `src/cloud_edge_robot_arm/vision/planner.py` | `5053232556f66f4e9f0eb85aa8c26ddfc8638a4cf05b2f104ee568ac55448977` |
| `src/cloud_edge_robot_arm/vision/capture.py` | `f8121afbed70cb1ed8fa182c0b5595c54e12b88989c591878ac9987d8fe7ec7b` |
| `src/cloud_edge_robot_arm/simulation/mujoco/backend.py` | `498efa2b2947d70cce8e311aa57a77fbcb50a978db592f44cba8d0ac2f5aa7e0` |
| `src/cloud_edge_robot_arm/simulation/mujoco/motion_controller.py` | `6b42700d5a26eca331d332eb23319f56baa35721680e75d73d9232e2031a23e6` |
| `src/cloud_edge_robot_arm/simulation/mujoco/skill_robot.py` | `e4e33ff48dc4092de56f2ae4b7a79a37b6879a596bda22e71e8451d2d2aab9b4` |
| `src/cloud_edge_robot_arm/simulation/mujoco/episode_evaluator.py` | `a0b5891a70752400dcf0dea0cbe837476114148000b9eb345c27fe468860af50` |
| `src/cloud_edge_robot_arm/edge/safety/safety_skill_executor.py` | `c006be4dce8a3762d495634991513bd596aafbef363d9a96effd37deab671333` |
| `src/cloud_edge_robot_arm/edge/safety/rules.py` | `5a65bf3de6c357c40c950121d43d8234b8f0851b410e7f73b2332a8da2be47d9` |
| `src/cloud_edge_robot_arm/edge/safety/models.py` | `6f3734c6385fbd77f7e0bb6bb056fff185e134973d064456ff6975f038c071eb` |
| `src/cloud_edge_robot_arm/simulation/config.py` | `ece5dba5a710f63ba46bc99260ae768cec07c2773e7e0687bd2f55a4758f1d7b` |
| `artifacts/research/process/20261004-ced-development/t7b-pose-marker-motion-development/run_once.py` | `b6c348669e03f0d0c40e286ca5692758ba2f4381ba459b60afbb152a8c98f77d` |
| `assets/robots/franka_panda/scene_pose_marker_outboard_v3.xml` | `ddc34b13d8df403f3fdeeab94be75ca988541f2eac0a3e534704f68200c39a23` |
| `tests/test_visual_supervision.py` | `fd809404fd8d21f96b298c0268af52ce05f4345920bc43c30b0d1d519e0dd70a` |
| `artifacts/research/process/20261004-ced-development/t7b-visible-marker-next/run_once.py` | `0be482d8f649ea7e9a0ce4710c92f63cf008a2bae3a654cb83ce79e6f43190f7` |
