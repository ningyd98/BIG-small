# G3 标记资产与先导工作器的校准准入

GPT-6.2 Astra · 5487935bf48082802dd5cb41bd7de196b42106ce

## 准入结论

5487935b 的 PilotWorkerAttempt 构造 SimulatorConfig 未传 model_path，compile_pilot_scene 首先读取默认 scene.xml，并将其 SHA 与 SceneSpec.asset_family_hash 比对。当前默认文件没有历史可见 marker；新的 nominal 审计只证明订立角色/模型的能力。execution 的独立检查读取 config.model_path 与 top_grasp.calibration_asset_sha256(snapshot.grasp_profile) 比对，并检查加载后实际 gripper 几何。mujoco_upright_box_v2 绑定 66a0e27047e530a141259f1d74155d404d71a4d7cae4520f7e0c87140dbe87e2；历史 r593 资产 1e95054dc74e1c8ff51042290450b5e01e7410dd653870c553f056892efca140。该 r593 文件不在当前导出，当前 outboard_v3 等其他资产不能凭名称代替。历史配方刻意分别记 marked_asset 与 grasp_profile_base_asset，并没有授予当前 worker 识别两哈希为同一资产的权力。当前受限动作准入拒绝，应让角色探针自行完成并分别保存终态，不启动新 job/动作或额外云请求。

## 只读选择与反证回执

用候选、独立冻结树和当前角色配置三份来源，先核对 manifest/git blob 与实际字节，解析 XML 不加载 MuJoCo，不实例化 PilotWorkerAttempt（其构造可分配运行文件）。记录实际默认路径、profile->SHA、当前 marker/camera 元素、编译器所取 assignment/camera 和执行检查行。对两行选择矩阵输出正常默认 SHA 通过但 required marker 不满足、r593 marker 满足但 family/profile 来源不匹配。允许以已给真实资产字节与原 compile_pilot_scene 调纯函数仅测 family mismatch，传选定现有真实 SceneSpec 且保留其原 family，预期原 ValueError；绝不把纯静态 digest 比较冒称运行过后端或 execution gate。不能在不构建 backend 的前提直接证明 matches_calibrated_gripper 的实际结果就记 NOT_OBSERVED。区分正常工作区测试 side effects；新 evidencia 文件含 code origin、条件、expected/observed、SHA 及全程零 job/reset/命令/HTTP。负控交换候选路径、同名异字节、老角色和缺少有效拍摄校准，验证拒绝原因；只读冷审计两遍、新目的、不覆盖原件。

## 核对控制和光学

两 XML 的 rgbd 静态声明均 pos=(0.35,0,1.4)、quat=(1,0,0,0)、fovy=50，各有九个 actuator；相同数量不足以证明同一控制器。逐项规范化比较 arm/gripper body 树、joint/轴/范围、inertia、collision、actuator transmission/gain/bias/ctrlrange、timestep、visual servo 与 controller 源、标记附着 link/位置/方向、ID7边长75mm、几何惯性及碰撞影响。比较 nominal 与 r593 calibration 真实边界、marker 识别算法/字典和模型适用期限。尤其历史 P/N 的 camera-setup 正常记录实际平移到 [0.4,0.08,1.35]；当前 compile_pilot_scene 用每行 SceneSpec 覆写 pos/quat/fovy。要求记录真实最终 camera-to-world/intrinsics、分辨率、光学深度、marker 尺度和可见性后才能判断复用；两个 XML 静态相同不够。任一未证明字段在矩阵明确 UNKNOWN，无运动。

## 下一阶段边界

如要让当前 pilot 用已选 marker，另立版本化 scene-family/recipe 和实测标定轮，需真实校准负责人/既有权威工厂可验的基底资产—标记派生资产—生效相机—完整已加载几何与控制器—源 manifest/role/new profile 绑定、只读家族校验、静止光学校准和正常原门反证；提交独立新协议后方可评估是否重做 nominal 和单次开发动作。不修改现有 profile 映射、硬编码 SHA、配置/场景 metadata 或锁以让判断通过；不把旧 alternate 的照相位置或历史光学支持映射为当前实际测量。历史 /tmp 冻结毕业流程由其自己的配方和源范围运行，可单独只读验证既有开发资料，未来如获原资格可独立登记其历史范围试次，但不计当前产品路线或 T8a MOVE_TCP。两个层级及当前 nominal 的四请求/零动作独立记录，无新增正式计数。

## 输入 SHA256

- 9f3c21d3789c87af0c574440838635b9784ed30dbc491a563c3330c281e73516  cache/research/proposal-all-tests-sol62-20261130/g3-live-nominal-offline-01/candidate-envelope.json
- 0899deac6bd70cafd9e42325158e137a508f36ca4686fef5f38d685518144d6d  cache/research/proposal-all-tests-sol62-20261130/g3-live-nominal-offline-01/asset-01-devices.json
- 66a0e27047e530a141259f1d74155d404d71a4d7cae4520f7e0c87140dbe87e2  cache/research/proposal-all-tests-sol62-20261130/g3-live-nominal-offline-01/candidate/assets/robots/franka_panda/scene.xml
- ddc34b13d8df403f3fdeeab94be75ca988541f2eac0a3e534704f68200c39a23  cache/research/proposal-all-tests-sol62-20261130/g3-live-nominal-offline-01/candidate/assets/robots/franka_panda/scene_pose_marker_outboard_v3.xml
- 1e95054dc74e1c8ff51042290450b5e01e7410dd653870c553f056892efca140  /tmp/bigsmall-g3-source-IDgFt5/assets/robots/franka_panda/scene_pose_marker_side_y_plus_75mm_r593.xml
- fa876ce35780fbf98f50aa493199b8e9020b347cd57575fe71ca3a06c117f4c7  /tmp/bigsmall-g3-source-IDgFt5/configs/research/native_operational_calibration_side_y_plus_75mm_r593.yaml
- 1482be485388758aa4ebc37ee8152a950ccc69ca444da2d24288ca8858c2ea35  /tmp/bigsmall-g3-source-IDgFt5/scripts/graduation/dynamic_vision.py
- e9ea9e7af72fca15b124083da4fa738d2b9c5ad12a419c07a14e762a62616162  /tmp/bigsmall-g3-source-IDgFt5/scripts/graduation/proposal_translated_cases.py
- 4726f87207d271dfad133852677a50abdc9b267b7a8688742cc87c6869dbc0ae  cache/research/proposal-all-tests-sol62-20261130/g3-live-nominal-offline-01/candidate/src/cloud_edge_robot_arm/vision/top_grasp.py
- dad3574557a08a3a45e698c78a25023070d413c444aae10c786efb72a2b4a352  cache/research/proposal-all-tests-sol62-20261130/g3-live-nominal-offline-01/candidate/src/cloud_edge_robot_arm/vision/execution.py
- 494523dfc6995ab3c33565b1da615484b935e0ec4b01c64d13390d7ee84c410f  cache/research/proposal-all-tests-sol62-20261130/g3-live-nominal-offline-01/candidate/src/cloud_edge_robot_arm/research/pilot_worker.py
- 68f9e6e0675a4b6ccdead896bd767c685fd53357591ab1fdf4d71d124c72264f  cache/research/proposal-all-tests-sol62-20261130/g3-live-nominal-offline-01/candidate/src/cloud_edge_robot_arm/vision/pose_markers.py
- 9ec3f29c9a8c60b7206a55c531b64023b893a9d006975e1efb8b50856cbd8bb8  cache/research/proposal-all-tests-sol62-20261130/g3-live-nominal-offline-01/candidate/configs/research/ced_roles.yaml
- fe0b6c417eefce9fcec46392489369d8e9b07e23a29ae9f905aed1d16549a120  cache/research/proposal-all-tests-sol62-20261130/g3-live-nominal-offline-01/candidate/configs/research/native_operational_calibration.yaml
- 469190204c3c9fedf5ad24a017443521bdbbe983325b62a0ba59391ef9f796e7  cache/research/proposal-all-tests-sol62-20261130/g3-translated-method-development-01/assigned/P/native/camera-setup.json
- 3d9ddefa37505bab3fe4b86287c261cb574324e5c669f8c65229e9eeaa45e757  cache/research/proposal-all-tests-sol62-20261130/g3-translated-method-development-01/assigned/N/native/camera-setup.json
- 23d425da500c3bf65af1962181cb4264db627d679c1bd3db8b8e4dc6d009d1e9  cache/research/proposal-all-tests-sol62-20261130/g3-translated-method-development-01/assigned/P.allocation.json
- e98ef3a701207ee42e6f1c55bfbbbeb4facfdf35fb9a1c0d4bcf652792233283  cache/research/proposal-all-tests-sol62-20261130/g3-common-method-development-01/runtime-tree-manifest.json
- 547e0ba856fbc5f7fb8ec0bfa40e0f5e06be1ac14344e181555df9545cfec57c  cache/research/proposal-all-tests-sol62-20261130/g3-common-method-preflight-01/isolated-catalog.json
- c3738df5bc4f2f864124f13954466c16ce2c08f496a0569a10ed65a0794cd2a1  artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-g3-translated-marker-pair-20261201/verification.public.json
- c2c75c049b74ada1c296f03b149c3c4188382bf5b5ad2bcebeba90933e420add  artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-g3-native-commit-live-role-20261202/plan.json
