# G3 带标记资产族静止 RGB-D 开发校验

GPT-6.2 Astra · dea3c78cc63eafc5d835d03323b564a852ca08a9

## 本轮开发问题

在当前 OpenCV 和相机代码、历史明示标记几何、同一顶视光学和固定机械姿态下，实际 RGB-D 能否识别 ID7 并在无标记对照正确给 UNKNOWN？两个 cold 原件字节一致，证明默认资产无 marker、marked family 被旧 compiler 拒绝；机械 XML 子树一致但控制源码不同。4 个真实 Sol nominal 已完成，本轮无新角色请求。静止数据只检验给定视角的识别和几何一致性，不证明当前控制器动态性能、5s/10s 门、抓取标定或动作资格。

## 固定两组、输入与预算

P 使用原始 r593 XML 1e95054d…，N 固定使用已匹配机械子树的无标记 scene.xml 66a0e270…，不再选择其他遮挡或错误位置，二者共用同一离线开发状态。使用已封存的旧 P reset 真实 qpos/目标姿态、相机(0.4,0.08,1.35)、quat(1,0,0,0)，以原 K=(257.34083046114705,257.34083046114705,159.5,119.5)、320×240、原光轴约定和 calibration_version 11612b15350b3a41 核验；实际使用 optical z，世界变换为对角(1,-1,-1)加平移。由固定 K 反算并核对 fovy，不沿用其他 SceneSpec 的45°。一开始就从历史相机/相同 reset 数据获取完整 qpos、qvel、ctrl/act 和 source/provenance；若某项不可复原则按预注册明示的共同零速/初始 ctrl 的静态模型状态登记为新开发姿态，不能宣称历史逐字重演。每组独立进程、每组一次 RGB-D+只供 scorer 的同帧 instance render；固定同一 RNG 构造及历史登记 noise_std/seed，从原 noise witness 核对，不按效果选帧。P 或 N 失败也保留，禁止第三槽。

## 物理与感知分离

实现研究专用静态 launcher；不使用任何 pilot/job/worker/控制或运动入口。用当前冻结 camera，mjModel/MjData 载入已验 SHA 的实际 XML，再以已登记的静态相机/姿态设置并 mj_forward（只前向、无积分），记录当前有效模型/相机参数、原始 XML 与运行时覆盖；不得伪称纯渲染配置是已获准 pilot 资产。两组真实 qpos、qvel、ctrl、act、time 和步数在捕获前后严格一致；command=job=cloud=mj_step=0，验证独占和 renderer 释放。当前所选控制器只做版本清单/无调用证明，禁止切换到历史 servo 来让 P 通过。当前源目录优先，隔离环境显式记录 MuJoCo/OpenCV/numpy、EGL、导入路径及 ABI。不给方法端 segmentation、物体位姿、真值或上一组识别；当前 detect_pose_marker 使用明确登记 PoseMarkerRegistration(7,0.075,marked_sha)，两组均用同一预期登记做盲解码，N 资产差异只供评价，不能因 asset gate 提早拒绝而冒充未检测。

## 原阈值与独立冷读

严格沿当前 detect_pose_marker：DICT_4X4_50、errorCorrectionRate=0、唯一 ID7；四角均在 [1,width-2)、[1,height-2) 内，四边最小≥8像素，四角及中心各3×3 optical-z 全有限正值，取中位深度；四条边距0.075m相对误差各≤30%，四角及中心平面残差各≤0.002m，不退回默认0.0525m，不用历史不同解码器替代。P 期望 OBSERVED，N 应为 UNKNOWN 且记录真实 reason/observed IDs；P/ N 任一反例封存。独立 scorer 从封存 RGB PNG/float32 depth、intrinsics/extrinsics、marker 附着变换和独立实例几何重算角点顺序、尺度/残差、实际参考中心/法向/位姿差及标记是否可见，区分 decoder 失败和场景不符。用当前 XML 的 marker geom 真实坐标，不用 object 中心作为标记真值。仅上述已有阈值决定已有 sanity 判据；中心误差、角误差或运动界没有资格阈值则报告数值/UNKNOWN，不从单帧标定不确定界。

## 运行配方与止步

先在新轮实现 static_marker.py 的 prereg/render/score，核对两份冷回执和 pins、未占用 shared g3-native-renderer.lock、可用磁盘≥256MiB、环境禁 socket、EGL 软件渲染。用 .venv/bin/python "$ROUND/static_marker.py" prereg --out "$NEW/registration.json" 固定双槽；依次 timeout 90s .venv/bin/python "$ROUND/static_marker.py" render --registration "$NEW/registration.json" --slot P --out "$NEW/P" 与 --slot N --out "$NEW/N"，最大一 renderer、两次静止载入、每槽输出≤64MiB；一次无网络的源独立 score 再冷读比对。软件事先测已知合成 ID、换 asset/hash、尺寸、遮挡/空帧、相机或状态变更、目录覆写与泄漏拒绝，验收必须来自两份实际渲染而非软件图。进程 setup 故障后保留原件并停；不能改阈值补跑。

## 权限和后继

成功仅产出限定静态配方开发回执，内含两组全部输入/原帧/盲读/只读几何/进程及资源计数。真正 marked-family 抓取校准须经独立版本化 recipe/授权工厂、实际当前 loaded gripper 几何和控制器适配、跨姿态覆盖和误差/动力学证据，且需审定角色配置/源映射与资产关系。旧签名 profile、默认 compiler 和 execution 原 hash 检查、用户选择控制器、正式 FINAL 以及动作权限照原；新 nominal、静态 P/N 与正式样本分别统计。

## 输入 SHA256

- 0385d2d8804d6b837a81c366e844244a71b0aaab7faa817aeae4d024dbec3745  cache/research/proposal-all-tests-sol62-20261130/g3-marked-pilot-asset-admission-01/cold-a.json
- 0385d2d8804d6b837a81c366e844244a71b0aaab7faa817aeae4d024dbec3745  cache/research/proposal-all-tests-sol62-20261130/g3-marked-pilot-asset-admission-01/cold-b.json
- b718e84fa9fb1819c9ff5dcc37d33c42497255fe781b614fd1db4e838a9d7341  cache/research/proposal-all-tests-sol62-20261130/g3-live-nominal-01/supervisor/cold-a.json
- b718e84fa9fb1819c9ff5dcc37d33c42497255fe781b614fd1db4e838a9d7341  cache/research/proposal-all-tests-sol62-20261130/g3-live-nominal-01/supervisor/cold-b.json
- 66a0e27047e530a141259f1d74155d404d71a4d7cae4520f7e0c87140dbe87e2  cache/research/proposal-all-tests-sol62-20261130/g3-live-nominal-offline-01/candidate/assets/robots/franka_panda/scene.xml
- 1e95054dc74e1c8ff51042290450b5e01e7410dd653870c553f056892efca140  /tmp/bigsmall-g3-source-IDgFt5/assets/robots/franka_panda/scene_pose_marker_side_y_plus_75mm_r593.xml
- fa876ce35780fbf98f50aa493199b8e9020b347cd57575fe71ca3a06c117f4c7  /tmp/bigsmall-g3-source-IDgFt5/configs/research/native_operational_calibration_side_y_plus_75mm_r593.yaml
- 68f9e6e0675a4b6ccdead896bd767c685fd53357591ab1fdf4d71d124c72264f  cache/research/proposal-all-tests-sol62-20261130/g3-live-nominal-offline-01/candidate/src/cloud_edge_robot_arm/vision/pose_markers.py
- acd89f0044fa7df44c1384692eef55c61d6280377a36e20e2649336669dff139  /tmp/bigsmall-g3-source-IDgFt5/src/cloud_edge_robot_arm/vision/pose_markers.py
- 4726f87207d271dfad133852677a50abdc9b267b7a8688742cc87c6869dbc0ae  cache/research/proposal-all-tests-sol62-20261130/g3-live-nominal-offline-01/candidate/src/cloud_edge_robot_arm/vision/top_grasp.py
- d85aa6eda7c9f658f2e3bb550c44b3462ebd65e290d5c7d9b79fa30639136e2f  cache/research/proposal-all-tests-sol62-20261130/g3-live-nominal-offline-01/candidate/src/cloud_edge_robot_arm/simulation/mujoco/camera.py
- 1114e6b2de4107ae516f12f8972fcb3b6f71eae7ae5a45bf93adfeb4aa673bb8  cache/research/proposal-all-tests-sol62-20261130/g3-live-nominal-offline-01/candidate/src/cloud_edge_robot_arm/vision/observations.py
- 494523dfc6995ab3c33565b1da615484b935e0ec4b01c64d13390d7ee84c410f  cache/research/proposal-all-tests-sol62-20261130/g3-live-nominal-offline-01/candidate/src/cloud_edge_robot_arm/research/pilot_worker.py
- dad3574557a08a3a45e698c78a25023070d413c444aae10c786efb72a2b4a352  cache/research/proposal-all-tests-sol62-20261130/g3-live-nominal-offline-01/candidate/src/cloud_edge_robot_arm/vision/execution.py
- 34a13aef0e090ecb1e71862926c2af5e4c1991f93bc1e9d9fe93696713d5064c  cache/research/proposal-all-tests-sol62-20261130/g3-translated-method-development-01/assigned/P/native/reset-observed.json
- 469190204c3c9fedf5ad24a017443521bdbbe983325b62a0ba59391ef9f796e7  cache/research/proposal-all-tests-sol62-20261130/g3-translated-method-development-01/assigned/P/native/camera-setup.json
- 0dda8f08e9a27c3be0a21dafcc127e53b22f4d478058fec6a988093982d716b6  cache/research/proposal-all-tests-sol62-20261130/g3-translated-method-development-01/assigned/P/native/noise-witness.json
- 912d1751abd6cfc07ca58610d0bacea02188c51346e24a4226dd5ea28755a8c1  cache/research/proposal-all-tests-sol62-20261130/g3-translated-method-development-01/stationary/verification.json
- 23d618d2ce51486098ccaa8357533f2f7809a517d58b392b5ff8a71478ec7b66  artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-g3-marked-pilot-asset-admission-20261202/read_asset_admission.py
- 4120979e0cce5558526f8f4d0dcc5f831eb7eac8c983ec4a9e935837a420b3b4  artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-g3-translated-marker-pair-20261201/translated_pair.py
