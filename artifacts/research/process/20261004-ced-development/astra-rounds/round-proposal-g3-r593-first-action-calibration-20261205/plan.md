# r593 首个独立 MOVE_ABOVE 教师采集窗

## 首槽交付

03b5b4d8dc386e66f5f33607a10847ee00114d8b 已独立证实普通队列同次 reset 的 ID7、404 像素与真 yaw；seed 1871159307 已消费。使用相同受管 r593 75mm、顶视、校准夹爪和控制器，另开 TEACHER_COLLECTION 模拟槽。唯一可发命令为首个视觉接地 MOVE_ABOVE 的原技能命令序列。目标是实际安全位移、真实控制器返回和完整动作窗；放置和在线准入仍 UNKNOWN。

## 版本与所有权

新增固定配置 configs/research/native_r593_move_above_teacher_v1.json 及独立 protocol/action-window reader。原 CLI 仅按受管配置摘要或可完全重建的 schema 分派。保留 NativeCollectionApplication 精确工厂/私有 issuer 和 registry，封闭地选择 legacy 或单动作配方，拒绝调用者注入列表、回调、姿态、输出伪 owner。新版本 build_collection_contract 只签 MOVE_ABOVE，删除任何向后执行第2项的能力；不向旧八步合约伪造名义 RELEASE/PLACE。保留同库 single live worker/job/lease/attempt、不可重放 claim、取消/期限、源树与 capture token、PRE/POST shield 和 session 逐步 check_active。代码中的角色标签不能单独授予运动；检查精确受管应用发行该版本、真实 binding 与权限，不能满足则仅 prepare 并留下拒因。

## 登记

固定九个 assignment、独立采样规范/随机化与物理祖先映射、真实 reset 姿态和相机扰动范围、pool/排除旧 seed 与已用源；有共同场景祖先必须登记关联，单改 seed 不足证明独立。若目前固定姿态只能证明一个几何祖先，其他八份为未释放预留；不可声明已构成有效九组，分组及以后独立性须在观测结果前冻结。仅首槽 RELEASED，失败即消费，保留分母。重新计算并绑定新源、r593 原 XML 和编译 XML、真实模型/相机/marker变换、控制参数、协议与执行地时钟。源代变化重新冻结，再准入；不调用云，不使用 G1 签名。

## 真实动作入口

应用按新配方 initialize(config, model_xml=recipe.model_xml)，同一 backend、借用 session、recorder 在前，正常 reset(recipe.scenario(seed))，重核 reset 资产/夹爪/marker/几何与已注册读数。开机120真实 settle 并保留每步 frame；从当次 RGB-D 和实际 proprioception 生成 PRE 目标与绑定，不可从 reset 预设、真值或固定目标造指令。记录原 tracker/marker 的质量及5秒时效、工作空间、当前关节/可达性、碰撞/速度/夹爪/硬限、owner 和原 shield 结论；实际 IK/控制器拒绝即停。不因估计不确定放宽 PRE，显式审计 teacher 条件的已有 UNKNOWN 例外，只能精确既有语义或更严。执行 _run_registered_horizon→recorder.execute_attempt→真实 executor/controller，一次派发；只在真实成功返回后沿 owner 保持既有目标至完整 H。拒绝无动作、静态保持冒充到达；读回 PRE/目标/命令/关节及 TCP 轨迹、原 completion 判据、终点误差及 POST。严禁事后改 pose 或从 GT 反向给控制器。

## 时窗与发布

从 action_horizons()[0] 复算8秒、1/240 秒 ×1920 S步；120 settle +1920，总2040积分（前置/后置观测零额外步）。记录 PRE/H/POST 每个真实步、连续相邻 RGB-D/实例采集 sim gap≤0.005s、三pass同状态、原 BEGIN/END、真实命令与控制回执、受理/返回/终止、真实 UTC/单调及不确定度。绑定 frame/action/source/lease 和协议的原文件哈希。将 PRE 之前的真实观测窗口、dispatch→控制器返回及到 H 末的完整未来轨迹、H 末 POST 显式索引，区分模拟时距、真实墙钟与帧新鲜度。任何消费者要求 H 之后额外未来窗，必须预登记且实际采录；没有即 UNKNOWN。观测完成不能签出通用未来墙钟上界。首次物料作为单动作版本 CALIBRATION_ONLY 独立发布，旧全八步 reader、v3/v4 原图和正式 registry 不消费此单组。后续八个独立组同规范各自实际运行和双读后，再由另行认证的发行者核九组、相机/控制域和所需未来窗，才可讨论 protected MOVE 或 placement。

## 验证与准入

RED：当前原 CLI 对新配置拒绝；直接给旧 read_protocol/工厂改几何或首槽拒绝。GREEN：新配置仅发布一个 slot，双冷读取重建；无效 assignment、重复 claim、变源/时钟/marker、错 lease、取消、危险或不可达、假 dispatch、零位移、缺帧/缺末步/缺 POST、调换 owner 或以 release 代替动作结果均拒。真实 SQLite 私有软件负控及既有 R439 suites 回归；小型模拟前置检验同源编译与正常 reset、PRE和合法/拒绝双路径，不冒领登记槽。实跑前在私有目录/禁外网无硬件环境获取同机 renderer 锁，查32GiB真实空闲、16GiB raw、8GiB RSS、1800s wall、单次和申请的渲染预算。独立计量单步原件、估算完整2040并在线硬限；容量或时限不满足不发令。安全停机、超时、丢标、无位移或断窗原样 partial；零替补。

## 命令与结果

新版本到位后用项目 .venv/bin/python scripts/collect_native_calibration.py --prepare-only --config configs/research/native_r593_move_above_teacher_v1.json --output "$PROTOCOL"；两个独立读取者重算 protocol 且无 claims。随后同入口 --collect-once --protocol "$PROTOCOL" --assignment-id "$FIRST" --output "$FRESH_OUT"，FIRST 只能取冻结释放 ID。再由两个独立进程各运行 --verify --protocol "$PROTOCOL" --output "$FRESH_VERIFY"（每次新目录），逐项复核原账本、身份、轨迹、原时窗和其他八组未运行，拒绝以汇总计数补空窗。首槽成功仅获单组 MOVE_ABOVE 动作原件，旧 R439 槽及 G1 原发布无变更。

## 输入 SHA256

- 59c91c6e3d7333b38fc41b22c81fb89262b80a58cf9a7f125afb6f2284ea2af5  /tmp/bigsmall-g3-r593-workbench.yn6Rro/cold-a.json
- 59c91c6e3d7333b38fc41b22c81fb89262b80a58cf9a7f125afb6f2284ea2af5  /tmp/bigsmall-g3-r593-workbench.yn6Rro/cold-b.json
- 4144be0d0b411d094e07c0e383c4f049f783a343a1e322ac2190a917c7ea3d33  /tmp/bigsmall-g3-r593-workbench.yn6Rro/execution.json
- 297c4b062369cf02f5a433bcafda75fabafcbbd5f66c9fbeea715b81b2229258  /tmp/bigsmall-g3-r593-workbench.yn6Rro/originals.sha256
- fac7eb3e63058ccc31f4fe52bdeeda0b716551bb7bfdfff378201553b5207ac0  /tmp/bigsmall-g3-r593-workbench.yn6Rro/application/phase11_1/runtime/sim-478ef1b00f4b/rgbd-attempts/lease-fb72b900b62147d1/r593-reset.json
- 701ce402b8d3504035c8f299bf7c8c0a91c013eaab99ac1fbb4caf48c7dce758  artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-g3-v4-registered-calibration-and-protected-admission-20261205/plan.json
- cea44e5c4d3161b5bcf6c9e82618324f335f22dda644915a52ee6ba5a0579992  artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-g3-r593-first-teacher-entry-20261205/plan.json
- 3243f3999cafd30b70618ecf1cae57c3a5fdae56279abf5d73bfdcd1eb275cb6  03b5b4d8:scripts/collect_native_calibration.py
- fe0b6c417eefce9fcec46392489369d8e9b07e23a29ae9f905aed1d16549a120  03b5b4d8:configs/research/native_operational_calibration.yaml
- bca0eb7c8b565f5c2040451f505c6b6f94879d3ffb5dbfe211f24f4cb169e5d1  03b5b4d8:configs/research/r593_teacher_reset.json
- 1e95054dc74e1c8ff51042290450b5e01e7410dd653870c553f056892efca140  03b5b4d8:assets/robots/franka_panda/scene_pose_marker_side_y_plus_75mm_r593.xml
- b8c489faccbc1de21e33541b886d3b5183f0f4a158a195410dd2a84fe3fbc1c3  03b5b4d8:src/cloud_edge_robot_arm/research/r593_reset_recipe.py
- 48468d8f7b00b75a794b2579f604f39cebb69d38dccdced6b8f3f7ebec96b6a2  03b5b4d8:src/cloud_edge_robot_arm/research/native_calibration_collection.py
- b670996d36826e3ad303459dd55b89f67f6c6f52a4b4e67392eacde2ee916d0e  03b5b4d8:src/cloud_edge_robot_arm/research/native_collection_application.py
- 9c1c43eb02af33518b08172311e7a31438c0c51a636a2a4ff750032437c5f1ff  03b5b4d8:src/cloud_edge_robot_arm/research/native_collection_grounding.py
- 9db611d7685948629e740f165f20347016a92fa9b908f961bb790a7d23387324  03b5b4d8:src/cloud_edge_robot_arm/research/native_full_horizon_recorder.py
- f8923c54649957391e0d56b3ce18fe8f1b0bb05a75e3896178bee1cd8116b8d9  03b5b4d8:src/cloud_edge_robot_arm/research/native_full_horizon_originals.py
- 90f0d1d2d44aa4c3acb9b52a14e9245cad76e573bfae95990cfb0993ece020c1  03b5b4d8:src/cloud_edge_robot_arm/research/native_completion_horizon_originals.py
- 1f8f5422846ba768167d40463e11cb7a556370faa393488669b679209d542925  03b5b4d8:src/cloud_edge_robot_arm/simulation/mujoco/native_horizon.py
- 02af682c04d1b7dafbaca887a0e84c3ecdb202e6f4b0b96a68838d5bb4cae934  03b5b4d8:src/cloud_edge_robot_arm/vision/native_completion_horizon.py
- a707ac74d5e668b57a5a7883154a2e9b83d3d1695f1fbe42f7681f5c03d35fff  03b5b4d8:src/cloud_edge_robot_arm/vision/native_calibration.py
- 42528a56aa9edab01563d1e481bd06382e412f35f2e4c9e8f4783fe028ec6f75  03b5b4d8:src/cloud_edge_robot_arm/vision/native_completion.py
- c45009beb3f32ad222fbc3df1de8ecd7166407cff8e6879120ff741950b86b4e  03b5b4d8:src/cloud_edge_robot_arm/simulation_runtime/worker.py
