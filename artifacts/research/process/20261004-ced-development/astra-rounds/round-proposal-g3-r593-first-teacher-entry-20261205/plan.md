# r593 首个应用登记入口与零步 reset 验收

## 首轮交付

实现一个由应用拥有的、可复用的 r593 reset-only 几何登记器，并从真实 Workbench 的普通 MUJOCO/RGBD/CAPTURE_ONLY 入队至一次零步 reset 和独立光学读回。交付代码和可重现的实际 source-bound 终态；这比重跑历史被动渲染多验证了正常 manifest、SQLite owner、真正装载资产和实际 worker 路径。不是 VISION_CLOSED_LOOP + initial_frame_refresh_policy。旧 CaptureOnly 未选配方时默认直接执行原路径。

## 固定资产与几何

将校验过的历史 r593 XML 原字节作为新的受管只读资产导入（SHA 1e95054dc74e1c8ff51042290450b5e01e7410dd653870c553f056892efca140），不运行 /tmp 历史生产器。新闭合 schema 例如 teacher.reset.recipe.r593.v1，唯一内置 ID，禁止自定义 XML、路径、变换或阈值。源 XML 的 rgbd 相机实际是 (0.35,0,1.4)；复用历史受限 overlay 后才是 (0.4,0.08,1.35)、quat=(1,0,0,0)、50°、320×240；初始物块 (0.431,0.006,0.035)、yaw=.11。严格绑定两种 XML SHA、实际编译输入、应用源代、controller 与引用的依赖、镜头内外参/轴约定。ID7、DICT_4X4_50、0.075m，注册器从唯一 object body 的 quiet geom 及有序图案重建 marker↔object 变换、轴/法向与尺度，校验附属体、接触禁用、目标与区域的几何来源，避免把 100mm quiet 背板当作75mm编码面。基准资产/夹爪几何/机械子树可按既有 bridge 逻辑比对；不同 controller 或独立抓取标定尚不能从此推出。

## 代码与权限

新增窄类型登记模块和一份冻结配置；在 simulation_workbench/models.py 严格限定既有 parameter_overrides 中的 recipe 只适用 SINGLE、S01、MUJOCO、RGBD、普通 CAPTURE_ONLY、单 seed。simulation_runtime/worker.py::_run_rgbd 于调用 capture_simulated_observation 前核真实当前行/manifest 与传入 draft，任一侧声明即双向核全参、commit/配置/assignment，任意错配早拒。vision/capture.py 保留旧签名兼容，新显式类型仅从登记器取得，走当前 backend.initialize(config,model_xml=固定衍生原件)→reset(注册 PhysicalScenarioConfig)→get_sensor_frame/必要一次同状态 capture_with_instances→shutdown。不得将 seed 默认 scenario 覆盖登记 pose；比较真实 loaded camera/geom 与 reset state，留 operation 账本及媒体原件。请求不能注入模拟器状态或 callback。独立评分用模拟器实例/真值，OpenCV 盲检测仅消费 RGB-D、相机和固定登记。输出附属 receipt schema、实际生效资产/配置/source hash、job/run/attempt/lease、reset episode、主机/模拟时序、帧/掩码/实例 byte hashes、step=0、command/fault=0、task_execution=NOT_RUN。

## 版本隔离

R439 geometry_registration/release_reference_registration 显式耦合 MARKED/BASE 和旧顶视、固定 nominal release，prepare/read_protocol 又重建固定源与唯一已消费槽。此轮不要参数替换 R439 常量，不发 allowlist 给动作、不更改旧 v3 注册或 from_application 的 owner 检查。新登记器返回 RESET_ONLY，旧 teacher --collect-once 与 native estimate 必须继续拒绝它。新的 protected/teacher 发行资格和源绑定在真正有动作前需要新授权及角色（若使用模型）；普通 CAPTURE_ONLY 在 planner 创建前返回，因此这一零动作本地测试不要求重新付费认证、teacher 签发或伪造 owner。

## RED / GREEN

先证旧入口未选择资产/未返回新 receipt（避免未知 override 被静默忽略误绿）。新增 tests/test_r593_teacher_reset_entry.py：合法配方与旧同名参数错 scope；draft/manifest 双侧删除或冲突、外部 path/XML、换码/大小/法向/相机/资产/扰动、错误 worker owner、重复租约、相机来源或三 pass hash 不一致均拒。源码无额外 step、指令、故障、planner 访问；禁云/真实硬件。验证旧 R439 protocol/read、旧 capture-only 与 v4 closed-loop 都能按原规则读取，旧不相干动作权限未改变。现有 r593 被动夹具和旧 21/21 仅作视觉/几何对照，不作本轮绿色。

## 一次实跑与后继门

通过前置后，固定新唯一 boot/job/seed（在同一登记锁下去重）、版本化配方与 0700 输出；沿既有 WorkbenchService.validate→create_run→排队/唯一 lease→SimulationWorker.poll_once，设 planner_factory 一旦触达即报错，独立 netns 禁外网，原 renderer 锁与同机软件 EGL 实测、120s wall、≤512MiB。实跑一次正例，锁住正常同步 reset step0 与完整 frame；用同帧遮盖 ID7 或错误 registration 作为离线负控并明确派生，用旧已注册真无标记 frame 另作辅助，禁止重复筛帧。两个新进程独立重算 raw、实际 job/lease、映射、marker 中心/平面/法向及先验既有静态阈值，不从单帧拟合新阈值；若真实 reset 不可见或几何不符，则留 UNKNOWN 并禁止下一阶段。成功后把同一登记器作为下一版本 teacher prepare 的确切输入；另行绑定 release-reference/完整动作未来窗、启动发布者、独立九组与第一个真实 MOVE_ABOVE。此叶不占九组分母，不改 G3 正式资格。

## 输入 SHA256

- `701ce402b8d3504035c8f299bf7c8c0a91c013eaab99ac1fbb4caf48c7dce758`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-g3-v4-registered-calibration-and-protected-admission-20261205/plan.json`
- `e5856b6dd7059bd88988c9ecb571cffba00cf311ed8179df235c5e2d6d1e64b8`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-g3-marked-family-collection-entry-20261202/passive_collection.py`
- `0c500b6c10339e794693bc610447a2bc60d6901b535c3b9c58e7afb28442df38`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-g3-marked-family-collection-entry-20261202/passive-collection.public.json`
- `0491245333ac2ac4c51658ce54fd8e8822d7deafa4632e015434568498139e50`  `cache/research/proposal-all-tests-sol62-20261130/g3-marked-family-recipe-bridge-01/recipe.json`
- `d2ba6dbd63edc482ec0b636071d60785180fc223e39b91607d3b4bf850a11af2`  `cache/research/proposal-all-tests-sol62-20261130/g3-marked-family-recipe-bridge-01/cold-a.json`
- `d2ba6dbd63edc482ec0b636071d60785180fc223e39b91607d3b4bf850a11af2`  `cache/research/proposal-all-tests-sol62-20261130/g3-marked-family-recipe-bridge-01/cold-b.json`
- `94de3db6fc8ed96fd34fc575acdfa5b469f59fb97ab3c97b7a05a8032ee8ad7b`  `cache/research/proposal-all-tests-sol62-20261130/g3-workbench-v4-live-sol62-20261205/readback/verified-a.json`
- `1e95054dc74e1c8ff51042290450b5e01e7410dd653870c553f056892efca140`  `/tmp/bigsmall-g3-source-IDgFt5/assets/robots/franka_panda/scene_pose_marker_side_y_plus_75mm_r593.xml`
- `7ae7f49d498c7fd691dd5627db8c88acb43c91142d2e028a6cd7dc42ef6a7a9c`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-g3-marked-family-recipe-bridge-20261202/recipe_bridge.py`
- `3243f3999cafd30b70618ecf1cae57c3a5fdae56279abf5d73bfdcd1eb275cb6`  `b9120f394b2f7fcf45266a852aaa5998369000ee:scripts/collect_native_calibration.py`
- `fe0b6c417eefce9fcec46392489369d8e9b07e23a29ae9f905aed1d16549a120`  `b9120f394b2f7fcf45266a852aaa5998369000ee:configs/research/native_operational_calibration.yaml`
- `9d5ccfe6c5461985bf6395d4a20e09bedc596c1e1869868774f07545ffff492a`  `b9120f394b2f7fcf45266a852aaa5998369000ee:configs/research/ced_marker_registration_v3.yaml`
- `66a0e27047e530a141259f1d74155d404d71a4d7cae4520f7e0c87140dbe87e2`  `b9120f394b2f7fcf45266a852aaa5998369000ee:assets/robots/franka_panda/scene.xml`
- `ddc34b13d8df403f3fdeeab94be75ca988541f2eac0a3e534704f68200c39a23`  `b9120f394b2f7fcf45266a852aaa5998369000ee:assets/robots/franka_panda/scene_pose_marker_outboard_v3.xml`
- `f8121afbed70cb1ed8fa182c0b5595c54e12b88989c591878ac9987d8fe7ec7b`  `b9120f394b2f7fcf45266a852aaa5998369000ee:src/cloud_edge_robot_arm/vision/capture.py`
- `68f9e6e0675a4b6ccdead896bd767c685fd53357591ab1fdf4d71d124c72264f`  `b9120f394b2f7fcf45266a852aaa5998369000ee:src/cloud_edge_robot_arm/vision/pose_markers.py`
- `4726f87207d271dfad133852677a50abdc9b267b7a8688742cc87c6869dbc0ae`  `b9120f394b2f7fcf45266a852aaa5998369000ee:src/cloud_edge_robot_arm/vision/top_grasp.py`
- `a707ac74d5e668b57a5a7883154a2e9b83d3d1695f1fbe42f7681f5c03d35fff`  `b9120f394b2f7fcf45266a852aaa5998369000ee:src/cloud_edge_robot_arm/vision/native_calibration.py`
- `dac4ffe750bb967642b04e70d4a290582ee3ed43c2a5d8d57528dd1f0182951b`  `b9120f394b2f7fcf45266a852aaa5998369000ee:src/cloud_edge_robot_arm/simulation_runtime/worker.py`
- `0b61d73ec37176fc65c1b664c4631c71145353e46cd794f46f39aa90301ec106`  `b9120f394b2f7fcf45266a852aaa5998369000ee:src/cloud_edge_robot_arm/simulation_workbench/models.py`
- `e9e58865abddf8fe2795cbbbe5b5e0377f8f3818fe0f39ad8222fefeb1214537`  `b9120f394b2f7fcf45266a852aaa5998369000ee:src/cloud_edge_robot_arm/simulation/mujoco/backend.py`
- `d85aa6eda7c9f658f2e3bb550c44b3462ebd65e290d5c7d9b79fa30639136e2f`  `b9120f394b2f7fcf45266a852aaa5998369000ee:src/cloud_edge_robot_arm/simulation/mujoco/camera.py`
- `6b42700d5a26eca331d332eb23319f56baa35721680e75d73d9232e2031a23e6`  `b9120f394b2f7fcf45266a852aaa5998369000ee:src/cloud_edge_robot_arm/simulation/mujoco/motion_controller.py`
- `e4e33ff48dc4092de56f2ae4b7a79a37b6879a596bda22e71e8451d2d2aab9b4`  `b9120f394b2f7fcf45266a852aaa5998369000ee:src/cloud_edge_robot_arm/simulation/mujoco/skill_robot.py`
- `9c1c43eb02af33518b08172311e7a31438c0c51a636a2a4ff750032437c5f1ff`  `b9120f394b2f7fcf45266a852aaa5998369000ee:src/cloud_edge_robot_arm/research/native_collection_grounding.py`
- `48468d8f7b00b75a794b2579f604f39cebb69d38dccdced6b8f3f7ebec96b6a2`  `b9120f394b2f7fcf45266a852aaa5998369000ee:src/cloud_edge_robot_arm/research/native_calibration_collection.py`
- `b670996d36826e3ad303459dd55b89f67f6c6f52a4b4e67392eacde2ee916d0e`  `b9120f394b2f7fcf45266a852aaa5998369000ee:src/cloud_edge_robot_arm/research/native_collection_application.py`
- `f8923c54649957391e0d56b3ce18fe8f1b0bb05a75e3896178bee1cd8116b8d9`  `b9120f394b2f7fcf45266a852aaa5998369000ee:src/cloud_edge_robot_arm/research/native_full_horizon_originals.py`
