# RGB-D 生产来源变化后的开发标记注册

GPT-6.2 Astra · f002d403bc7f06a74a3e879e428c3129ce994634

## 实际差异与影响

238项通过、45项失败、283项完整终态。两模块固定 v2 YAML 外层 SHA d009cd6b… 验证通过，真实 loader 随后从 root 读6个文件；仅 observations.py 由1114e6b2…变为9e4eb325…，其余5个逐字相同。v1 当前还另有 marker_association.py 代码代差异。load_marker_registration 在载入时验 registry SHA 与 sources_valid，replay_marker_target_development 再检查 sources_valid。现行 v2 路径/SHA 直接写在 tests/test_marker_association.py 与 tests/test_marker_extent_integration.py；P5 marker_cpu_inputs 在 tests/test_operational_windows.py:30 直接把冻结 registration.json 以当前 root 交给同一 loader，故其旧 CPU 测试也受影响，不能忽视或全局替换历史引用。P5 的 legacy_codec 历史源码路径与该 helper 是两条路径。

## 新版本原件及消费者

新建 configs/research/ced_marker_registration_v3.yaml，保持 schema marker.object.registration.v1、DEVELOPMENT_ONLY、6项来源及 ID7/0.045m color_v2 全部既有几何与光学阈值。只改 registration_id 到明确 v3、registration_source_hashes 中唯一 observations.py SHA。独立生成/审查字节并固定新 YAML SHA，调用者从独立预登记常量取得；禁止运行时从待校验文件现算 expected。两模块当前开发测试使用 v3 固定路径与新 SHA；保留 v1/v2 SHA和前代结构差分测试，将原 v2 当前应成功断言移到基线匹配树，在当前树明确应拒绝 v2，再增加 v2→v3 仅两项变更、正确树成功/错误树拒绝的断言。绝不修改旧 yaml、旧报告、旧 registry JSON 或 loader/validator、固有来源检查。

## P5 单独派生范围

原 P5 fixture 三文件与来源声明均冻结。只为跨代运行的 CPU 测试新增 tests/fixtures/p5_marker_source_v2/{registration.json,provenance.json}；沿既有独立 fixture 生成契约记录父v1 artifact+SHA、当前六项 SHA、唯一来源差异、新CPU registration_id、旧原始帧与 gzip 的真实相对路径/SHA、五个允许的运行时 CPU 标识重绑定字段；直接重用 v1 同份 gzip，避免重复像素。把 marker_cpu_inputs 明确指向 v2 metadata 与硬编码审定 registry SHA，校验限定范围。不得继续声称相对于最初 v1 yaml 仅 marker_association 一项变化：分清从原 yaml 到 v1 fixture、从 v1 fixture 到 v2 的两段差分。P5 只能证软件时钟窗口与故障拒绝，不能自封 owner。若 P5 实施需修改身份或注册算法，暂停 P5 另立轮，不阻断两开发模块独立核验。

## BASE/NEXT 因果与光学

从 git f1d7647d 或父轮已冻结 BASE 导出完整6来源及认证路径，NEXT 为2012d36b 正常产品；先逐文件证明唯一代码变量是 observations.py。用真正 loader 在两个源根读取 v2/旧P5，BASE成功、NEXT拒绝；把新v3/新P5一份相同字节置于各自隔离根，BASE拒绝、NEXT通过。两边禁止符号链接/路径逸出，错 registry SHA、错 asset、改任一6源、ID/大小/quiet layout 临时替换均需拒绝或由独立审定策略捕获，不能声称外层自签 hash 授权。对同一历史 640 静止与遮挡原帧在两个正确绑定下盲重算，像素、mask、OpenCV输出、实测几何及接受/UNKNOWN一致；只允许因注册 identity/source 引起的摘要或衍生上下文差异，列具体字段。另预登记一次当前树新零步同 color_v2 45mm 资产的静止 RGB-D 和无标记对照，与原 capture_actual_640.py 来源核对实际相机覆盖、EGL上下文和固定采样，只用真实 RGB-D 盲判、实例几何给独立 scorer；若旧采集器实有 settle/控制步骤，改用经证明同姿态的零步静态导出并记录差异，不冒称历史复现。不开硬件/付费，无正式校准/运动。旧 G3 r593 同为ID7却是75mm不同资产/相机，其历史真值和硬件600步回执不用于45mm顺延认证。

## 回归与角色准入

先两 marker 模块及 P5 helper 实际调用的全部参数化节点（从测试源码及 collect-only 获得），随后重跑原18模块全部283个原nodeid，继承已证 rootless loopback、重新枚举软件设备、llvmpipe 指纹/真实采帧、禁外网与付费；若为注册新增测试，另外列新增分母，不删或改名原节点。保存 nodeid→JUnit 终态，两冷读含原始45失败。新配置及测试/CPU fixture 不属于已认证的15/5/13角色源；独立用原报告验证 cloud/edge/device 的全部字节与 current bundle c52d3d19…一致，生产 observations.py 保持9e4eb325…，无需重发 GPT 请求。若真实源或探针配置意外变化，先停止并按独立资格判断。验收报告给出跨代矩阵、真实光学及全部回归、官方/物理新增均0，保留所有历史冻结原件。

## 输入 SHA256

- 9e9d0036109aabc679bb2dff9240c66f3929737039a104fb57409775d8dadfa9  cache/research/proposal-all-tests-sol62-20261130/rgbd-vector-mask-production-01/loopback-egl-02/regression/all/collected.json
- a293138fb3dde37d8ad976b07d0cba0cc2d0b05adfdebdb4ef19cb2bfc2c20a3  cache/research/proposal-all-tests-sol62-20261130/rgbd-vector-mask-production-01/loopback-egl-02/regression/all/expected-nodeids.txt
- dedad48d268dd50bea6915d89a71acded738084790aa6c806d2a0973dd1d4d76  cache/research/proposal-all-tests-sol62-20261130/rgbd-vector-mask-production-01/loopback-egl-02/regression/all/junit.xml
- 384ebf4b440d4f44b749646221a8885b0d9179c00aafacbd797d544e09497c58  cache/research/proposal-all-tests-sol62-20261130/rgbd-vector-mask-production-01/loopback-egl-02/regression/all/phases.jsonl
- bdc5aa21055c37b825adc1228e39beb6352c860b1286a9b7759aa0ab4147987c  cache/research/proposal-all-tests-sol62-20261130/rgbd-vector-mask-production-01/loopback-egl-02/regression/all/start.json
- e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855  cache/research/proposal-all-tests-sol62-20261130/rgbd-vector-mask-production-01/loopback-egl-02/regression/all/stderr
- f46649c0569a60954e163eaa2311b20de9f029ebffb7699c66f098d89be9bba5  cache/research/proposal-all-tests-sol62-20261130/rgbd-vector-mask-production-01/loopback-egl-02/regression/all/stdout
- 331dd85020eaf7c911e3417ee78f7ff17a0d1257e2a5c310696fc702d1c3f16f  cache/research/proposal-all-tests-sol62-20261130/rgbd-vector-mask-production-01/loopback-egl-02/regression/all/terminal.json
- 913fb648a915866f5a6903d011ba51c6b4ff5c9f3a923b3684a0316482858fb8  cache/research/proposal-all-tests-sol62-20261130/rgbd-vector-mask-production-01/loopback-egl-02/preflight.json
- 276dd41441905bcdad691dda6c814d45a53e5faa2a1d398b9014f764b94352a2  cache/research/proposal-all-tests-sol62-20261130/rgbd-vector-mask-production-01/loopback-egl-02/camera.json
- f2faf0fea4c538d40b7690f40a152194189a1dc9c0a49895f6887bb61b12e915  cache/research/proposal-all-tests-sol62-20261130/rgbd-vector-mask-production-01/nominal/probe/role-probe-report.json
- 9ec3f29c9a8c60b7206a55c531b64023b893a9d006975e1efb8b50856cbd8bb8  configs/research/ced_roles.yaml
- d009cd6b06b1a429b6c67429c6d4da4c8ea9c4bc0e5f50a81cab237e1d54f8e9  configs/research/ced_marker_registration_v2.yaml
- 209a133c05d5b98f940bf9467133ea24120cbb946083dbbb80309cc022172605  configs/research/ced_marker_registration_v1.yaml
- 2ba368bb5150becd1c021fe52495f3c59bd155f862502ec590b2ecd3a57899e4  assets/robots/franka_panda/scene_pose_marker_color_v2.xml
- 3fb8c53681b5140c121f45c4d378fbe6b3b5ba5d7daee09fef696cf38bf8238a  src/cloud_edge_robot_arm/vision/marker_association.py
- 9e4eb325df202fc08b583eef4a90beba3ce6969f04850fb10d76510341b0509c  src/cloud_edge_robot_arm/vision/observations.py
- d38cf2c6fb578aa646b3dbc2d2865d952e56c4142d8951951edd82adb82dfaf0  src/cloud_edge_robot_arm/vision/online_intent.py
- b1e1be9ea6bae24c43f0eeb5aadbc200444b6126a2993329080ea7c42d142a62  src/cloud_edge_robot_arm/vision/pose_marker_assets.py
- 68f9e6e0675a4b6ccdead896bd767c685fd53357591ab1fdf4d71d124c72264f  src/cloud_edge_robot_arm/vision/pose_markers.py
- 21bf6d3787eca744af20c205469b8c56c51b46cd14e53068f12d7dbf1f251fca  tests/fixtures/p5_marker_source_v1/observation-full.json.gz
- 414a5d0f733d61a5010844d85f8fd9075b208c6453eaad778ff866f845adc15a  tests/fixtures/p5_marker_source_v1/provenance.json
- 3e9cf0c1d44116cec83d913e003b53ec8157d09acf36164078825ae6c836c5bc  tests/fixtures/p5_marker_source_v1/registration.json
- 6ff82e2e5822a62abc9c3de8b9947b215fac2d24ceb216135c7ba4a4ed552203  tests/test_operational_windows.py
- 32b6c7b4f34da6ad55f965e4912b7d875023ee20826c0d86d6d6191f67091875  tests/test_marker_association.py
- 3fcd734614d0ff6b28c18e32d222b929e0c5c9f9edc3ca63cdd49222ac4f00b6  tests/test_marker_extent_integration.py
- 490a2c08f0dc588318762a9a4bbed2ba798e193424d879944853ab72029b799b  artifacts/research/process/20261004-ced-development/t7b-pose-marker-color/capture_actual_640.py
- c4067a0cdf272f93afc69d7d33d805ed6290808e3b0ccdc735c8ad60213b12df  artifacts/research/process/20261004-ced-development/t7b-pose-marker-color/actual-capture-640/frame/observation-full.json
- 5b467094c1b83c21d78e13d8db3313960d63d40133930702f8f4fdd9545b2c56  artifacts/research/process/20261004-ced-development/t7b-pose-marker-motion-development/attempt-1/frames/INITIAL_SETTLED/observation-full.json
- 9a8919c9a0b9bd90396aea3eb2359b3ede0b94193947cf09e7730bcb1c4e87ef  artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-g3-renderer-realtime-discrimination-20261203/hardware-motion.public.json
- 885dca457eb086ff099900ab3f32b181f621cf04b4b65d18faf2beb504b1f24d  artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-g3-marked-family-static-calibration-20261202/optical-pair.public.json
- a58250799ff4a76c9623e1700bc118b0b023208360d162ce72d4418c7eb80293  artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-rgbd-vector-mask-loopback-regression-20261203/plan.json
