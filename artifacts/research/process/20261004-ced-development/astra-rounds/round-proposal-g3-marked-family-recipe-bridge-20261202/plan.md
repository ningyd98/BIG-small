# G3 带标记资产族的版本化配方与加载几何核验

GPT-6.2 Astra · 0af6b095b191102cd7ad2e4c937585c5d7ada1c0

## 具体判断

0af6b095 的独立静止读回一致，已测 P 为 ID7 OBSERVED、N 为 UNKNOWN，中心误差约0.545mm、平面残差约0.372mm。批准本轮做独立开发的配方验真与加载后几何对照；当前不能合法开始多姿态控制运动。历史机械 XML 的一致性、单姿态光学可见性和当前控制器在运动中的误差，是三个独立命题。本轮交付必须包含一次真正的当前 MuJoCo 编译模型对照及被拒绝的真实入口条件，不能只再读静态结果。

## 三个独立权限边界

PilotWorkerAttempt 固定默认 SimulatorConfig，compile_pilot_scene 读 model_path 字节并要求 scene.asset_family_hash 等于它，随后按场景重写相机；execution 还比较 calibration_asset_sha256(mujoco_upright_box_v2) 与实际 model_path，再用 matches_calibrated_gripper 检查已加载几何。v2 映射只允许66a0e270…基底。原 operational _protocol 同时验证固定配置内容 digest 5752ed89…、MARKED_SHA ddc34b13… 和 BASE_SHA，不能换成 r593。NativeCalibrationSource 构造器关闭，from_application 要求 exact RoleRuntimeBinding、真实应用根、device_source_hashes 含 APPLICATION_INDEX_PATH 并复验该映射；当前 configs/research/native_calibration_sources.json 缺失。即便有 index，还须 registry/catalog 真实路径、SHA、独立发布者、完整原件/分组、required_native_source_paths 包含硬编码 outboard_v3 _ASSET，并由 reconstruct_registered_calibration 重算，revalidate 会重建。现有 role nominal 不能授予此权限。此链为内容绑定，并无可任意重签的开发私钥；不得生成假 APP_OWNED publisher 或补 index。

## 可实施的新配方与验证器

在本轮研究目录实现单独严格 schema，例如 g3.marked-family.recipe-development.v1，只输出 DEVELOPMENT_RECIPE_VERIFIED / REJECTED、execution_admitted=false、dynamic_bounds=null。offline 预登记只写一次含 base 原始 SHA、r593原字节 SHA、来源/相对路径、仅允许的37个光学 geom 及其 ID7/字典/0.075m/父体/材质、当前已选 controller/skill_robot 和相机/读取器源码 hash、320×240与静态原相机变换、实际 P/N 两份 raw/归档绑定、限定的场景 overlay 规则和环境版本。拒绝目录逸出、符号链接、重复 JSON 键、非有限数、未登记字段、变更后的相机/标记/role/controller；候选只生成 provenance digest，不能被 NativeCalibrationSource 或 pilot 接受。软件开发可信根为固定提交+预先登记的实际 hash；若以后要求密码学签名，只能由真实项目发行方按其已有授权签发，本轮不创设 signer。

## 新证据：当前加载模型与相机编译

双独立进程、共享 renderer 锁、无网络/无 job/无技能/无 mj_step。用当前普通 MuJoCo API 编译 base 与 r593 两份真实原始 MJCF；当前 matches_calibrated_gripper 分别输出实际布尔并标为局部几何检查。按对象名称和归属比较编译后的 body_mass/inertia/ipos/iquat、joint qpos0/range/axes、geom type/size/pos/quat/mass影响/接触位、site TCP、actuator trnid 对应命名目标与 gain/bias/ctrlrange、timestep/gravity 等；不能以 body 或 geom index 直接相等为证。检查新增37 geom 精确预登记，无机械碰撞/惯性差异；浮点项目先用原函数已用1e-9绝对误差，枚举/身份严格相等，报告 max diff 和字段。建立 development-only scene overlay 编译双份：同一冻结 assignment 只加载其允许的摆放与真实历史顶视，不改变 arm/gripper。用输出模型实际 cam_xpos/xmat/fovy 和 K 重算原变换；若原 pilot 的真实 SceneSpec 相机不同则明确列差异，不能覆盖正式 assignment。缺正式 r593 SceneSpec 不妨碍这份局部开发对照。再用原 compiler 正常调用验证 foreign family 拒绝，用真实不含 index 的 nominal binding 调真实 from_application（如无法获得当前合法绑定即记入口未运行），不得 mock 对象。top_grasp SHA guard 可直接重算，未实际走 execution 分支须明确。

## 负控、命令与资源

新增研究脚本 recipe_bridge.py 的 freeze、inspect、verify 三个子命令及软件 tests，只在新目录落盘。例：timeout 90s .venv/bin/python "$ROUND/recipe_bridge.py" inspect --recipe "$NEW/recipe.json" --out "$NEW/cold-a.json"，再用新进程/新目的 cold-b。先审查全路径/磁盘≥256MiB、无竞争、零付费、CPU单进程；两个读回允许各编译相同2个原模型和2个受控 overlay，不渲染/不积分。测换普通 outboard、100mm冒充、替换控制器、调 actuator gain、改 finger joint/相机、改 P/N 原件/删 group、对象重排、伪 index/任意自签 JSON 等：至少一组只改 XML 机械字段并重算普通 checksum 的负控，要由冻结根或加载对照拒绝；单靠“两个 self-hash 相等”不计。保留原默认编译/完整 source拒绝、两组无时间字段的规范化比较结果、进程计数/输入摘要。

## 后续权限和真实动态要求

两次软件/编译读回仅签收开发配方和标记静态能力，不授予切换 pilot 模型、执行 pose sweep 或发起云请求。启动不同姿态/条件的真实 current controller 前，需版本化且可验的 collection-only 入口接受 exact r593 family、校准相机与当前 controller，真实运维所有者/审定来源授权及 scene/role 绑定，可执行适用范围和拒绝路径，完整独立分组/采样/安全/时限/失败保留，再经单独计划预登记姿态范围与停止准则。不能以 fit/holdout 同源重复、两静态帧或同一 XML 的数值位置替代运动过程真实原件；不得改变5/10秒、绑定 base 签名，或把未授权 collector 调用记录为原生。后续如无真实发行/采集授权，保持动态 UNKNOWN，正式0。

## 输入 SHA256

- 885dca457eb086ff099900ab3f32b181f621cf04b4b65d18faf2beb504b1f24d  cache/research/proposal-all-tests-sol62-20261130/g3-marked-static-calibration-01/cold-a.json
- 885dca457eb086ff099900ab3f32b181f621cf04b4b65d18faf2beb504b1f24d  cache/research/proposal-all-tests-sol62-20261130/g3-marked-static-calibration-01/cold-b.json
- e84a59c24c34e6222dcbb3912ae6c1031d1a4015f1e807f28346997240bf31fd  cache/research/proposal-all-tests-sol62-20261130/g3-marked-static-calibration-01/registration.json
- 6bf1680597bfc367847665af617a482daee3e40c0c4342bd01b94cb1354d04c8  cache/research/proposal-all-tests-sol62-20261130/g3-marked-static-calibration-01/P/reference.json
- 384af53f616fd5cb087794645bf8e9afeea75b88a7e119d20f8b3f7b4d64d88c  cache/research/proposal-all-tests-sol62-20261130/g3-marked-static-calibration-01/N/reference.json
- 8a61a906430b977ed9eac12daee29b1371670a204d55789b630f5b4940d9150c  artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-g3-marked-family-static-calibration-20261202/static_marker.py
- 885dca457eb086ff099900ab3f32b181f621cf04b4b65d18faf2beb504b1f24d  artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-g3-marked-family-static-calibration-20261202/optical-pair.public.json
- a707ac74d5e668b57a5a7883154a2e9b83d3d1695f1fbe42f7681f5c03d35fff  src/cloud_edge_robot_arm/vision/native_calibration.py
- 4726f87207d271dfad133852677a50abdc9b267b7a8688742cc87c6869dbc0ae  src/cloud_edge_robot_arm/vision/top_grasp.py
- dad3574557a08a3a45e698c78a25023070d413c444aae10c786efb72a2b4a352  src/cloud_edge_robot_arm/vision/execution.py
- d6e6c7a42cc57a2ef0aa2e205c6499fe84244be53c8ca91241137265d2fc69dc  src/cloud_edge_robot_arm/vision/runtime_binding.py
- 494523dfc6995ab3c33565b1da615484b935e0ec4b01c64d13390d7ee84c410f  src/cloud_edge_robot_arm/research/pilot_worker.py
- 9c1c43eb02af33518b08172311e7a31438c0c51a636a2a4ff750032437c5f1ff  src/cloud_edge_robot_arm/research/native_collection_grounding.py
- 84d287c423c8de6eaafa09987445a59d74f81307cccbd5cb6a0c023b65018843  src/cloud_edge_robot_arm/research/native_geometry_calibration.py
- 48468d8f7b00b75a794b2579f604f39cebb69d38dccdced6b8f3f7ebec96b6a2  src/cloud_edge_robot_arm/research/native_calibration_collection.py
- e4e33ff48dc4092de56f2ae4b7a79a37b6879a596bda22e71e8451d2d2aab9b4  src/cloud_edge_robot_arm/simulation/mujoco/skill_robot.py
- 6b42700d5a26eca331d332eb23319f56baa35721680e75d73d9232e2031a23e6  src/cloud_edge_robot_arm/simulation/mujoco/motion_controller.py
- 9ec3f29c9a8c60b7206a55c531b64023b893a9d006975e1efb8b50856cbd8bb8  configs/research/ced_roles.yaml
- fe0b6c417eefce9fcec46392489369d8e9b07e23a29ae9f905aed1d16549a120  configs/research/native_operational_calibration.yaml
- 66a0e27047e530a141259f1d74155d404d71a4d7cae4520f7e0c87140dbe87e2  assets/robots/franka_panda/scene.xml
- ddc34b13d8df403f3fdeeab94be75ca988541f2eac0a3e534704f68200c39a23  assets/robots/franka_panda/scene_pose_marker_outboard_v3.xml
- 1e95054dc74e1c8ff51042290450b5e01e7410dd653870c553f056892efca140  /tmp/bigsmall-g3-source-IDgFt5/assets/robots/franka_panda/scene_pose_marker_side_y_plus_75mm_r593.xml
- fa876ce35780fbf98f50aa493199b8e9020b347cd57575fe71ca3a06c117f4c7  /tmp/bigsmall-g3-source-IDgFt5/configs/research/native_operational_calibration_side_y_plus_75mm_r593.yaml
- 0385d2d8804d6b837a81c366e844244a71b0aaab7faa817aeae4d024dbec3745  cache/research/proposal-all-tests-sol62-20261130/g3-marked-pilot-asset-admission-01/cold-a.json
