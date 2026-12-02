# G3 r593 单视角被动积分采集入口

GPT-6.2 Astra · 0af6b095b191102cd7ad2e4c937585c5d7ada1c0

## 本轮授权及选择

只注册独立研究采集入口，一个 r593 新开发 episode，一次正常 reset 后用当前 MuJoCoPhysicsBackend.step 进行固定初始目标下的被动等待。当前 backend 每步 _apply_control 都可能计算重力补偿并写 ctrl；必须测量并报告真实控制值，零外部命令不等于零力矩、零身体漂移或启动过 skill_robot/轨迹控制器。该路线不创建 owner/job/lease，不调用 pilot、NativeCalibrationSource、模型、物理硬件或技能；现有动作入口拒绝保持。两份原回执 SHA d2ba6dbd…、每对449项和四次 gripper 检查仅作模型来源先验。

## 真实 reset 的已知差异

注册开发 schema r593.passive-wait.v1，绑定原配方和实际 overlay hash、ID7/0.075m、已选顶视(0.4,0.08,1.35)、原尺寸/K/变换、当前 controller/backend 及 fetch 代码。实际 _set_free_body_pose 总把 object 自由关节 quaternion 设为 [1,0,0,0]，PhysicalScenarioConfig 无 yaw 字段。因此显式预登记此单槽为同视角、同 xyz=(0.431,0.006,0.035)、同 0.08kg/0.8摩擦、正常 reset 后 yaw=0 的新开发条件；旧0.11rad静态对照只作来源，不宣称重复。用当前正式配置 class 指明 r593 源 model_path，桥接已验 overlay 作 model_xml；camera 和 gripper 由实际已加载 model/data 再读，检查 reset 后 pose/time、pid/episode、目标及关节/指尖、噪声0.001m和固定 seed。绝不覆盖 reset 后的 qpos/ctrl、goto 或绕开安全。若任务要求精确复现旧 yaw，此路线在 step0 停并记录原因，不能偷偷写状态。

## 设计与可执行时间窗

实现研究专用 passive_collection.py 的 register/check/run/verify，独占共享 renderer 锁，单进程/单 episode，0云，0外部动作，至少1GiB可用且输出硬上限512MiB；用当前 MuJoCo 版本/工作区来源，隔离目录。register 后 prereg sha 与不可覆写 started claim 相互绑定；先用软件负控验证错误资产、协议冒充、步数、传感与时钟。run 示例 timeout 150s .venv/bin/python "$ROUND/passive_collection.py" run --registration "$NEW/registration.json" --out "$NEW/session"。正常 initialize/reset 一次，取得 step0 current_physics_observation/get_sensor_frame，确保当场硬安全、真实 calibration 和注册姿态；P0 marker 若未观察到，仍可安全完成纯时基实验并报告光学 UNKNOWN，不调整姿态重试。之后从 monotonic 起点按1/240s 的绝对节拍推进，step observer 实测逐步墙时间，逐步注册而不在批末补时。本轮固定每步用正常 step(1)、到各步预定时间才调用（无补赶：一旦明显落后如累计1个帧周期即保留时间偏差并逐步推进，不连续突发补步），每个step(1)的自动传感刷新计入成本。记录准确 p50/p95/max lag 和绝对时长，不把慢于1:1视为原生实时门通过。必须实际1200个 mj_step、dt=1/240、sim_delta=5s（浮点容差1e-9）、wall monotonic≥5s；无任何提前计步，真实步数不足或墙时上限则 INCOMPLETE。严禁通过 sleep 代替积分、改dt或把5s sim 视作业务TTL认证。

## 传感、硬安全与停止

注册原 observe_physics_steps 与 observe_actuator_steps，step0 + 1200份连续真实 physics，1200份每步前 actuator，保留按 byte/hash 绑定的全部最小安全字段。传感每步正常刷新；预登记每60步和step0固定共21帧完整RGB-D，方法输入仅原 optical数据与登记，无 oracle。episode/帧ID/UTC/monotonic、步序、sim域及相机/资产来源联合封存，不能仅首末推中间。逐个快照用原 sample_physical_observation、CompletionCriteria 和原 unsafe contacts/limit/velocity/workspace/self collision，核对 e-stop 与所有数值、相邻质量/速度/末位漂移，命令记录必须空。每步检查场景无目标运动、初始 setpoint 不变；若违规、缺失、第三方命令、磁盘/时限等立即停止积分、shutdown，保留已经推进的最后一步，不恢复、不实发 stop 之外的额外命令；如紧急停止实际被调用单独记录，不能计零命令通过。报告运动实测与逐步事件，不把被动称静止，未预注册静止公差不颁发静止 PASS。

## 验收与边界

两次独立冷读原件，重算 episode唯一性、state/actuator 逐步对应、5s 双时域、21个原帧/检测结果（包括所有 UNKNOWN）、每阶段覆盖、源码和封存输出。负控含缺/重复/调换步、伪造时间或仅端点、换帧/视角/marker、非空动作列表、对照轨迹并非当前模型、字节篡改及企图将此 receipt 输入 app index/正式门；应拒绝。输出仅 DEVELOPMENT_PASSIVE_COLLECTION_COMPLETE/INCOMPLETE，标示 controller低层实际更新、技能0、运动误差界/有效期/APP owner未证、正式分母0。本轮先交付可验证时标及原件，非后续动态轨迹许可；任一前置不可满足则保留具体阻断与真实计数。

## 输入 SHA256

- d2ba6dbd63edc482ec0b636071d60785180fc223e39b91607d3b4bf850a11af2  cache/research/proposal-all-tests-sol62-20261130/g3-marked-family-recipe-bridge-01/cold-a.json
- d2ba6dbd63edc482ec0b636071d60785180fc223e39b91607d3b4bf850a11af2  cache/research/proposal-all-tests-sol62-20261130/g3-marked-family-recipe-bridge-01/cold-b.json
- 0491245333ac2ac4c51658ce54fd8e8822d7deafa4632e015434568498139e50  cache/research/proposal-all-tests-sol62-20261130/g3-marked-family-recipe-bridge-01/recipe.json
- 05cea9e1bb7ec1dd6af5daeef580b905864a168ad3fe7942a0845d07175d1220  cache/research/proposal-all-tests-sol62-20261130/g3-marked-family-recipe-bridge-01/negative.json
- 7ae7f49d498c7fd691dd5627db8c88acb43c91142d2e028a6cd7dc42ef6a7a9c  artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-g3-marked-family-recipe-bridge-20261202/recipe_bridge.py
- 55e5f265e20bcce4478c7d19b9a6fb8642720e4f597c8bb6ba4cb6f7246b59ad  artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-g3-marked-family-recipe-bridge-20261202/plan.json
- 885dca457eb086ff099900ab3f32b181f621cf04b4b65d18faf2beb504b1f24d  cache/research/proposal-all-tests-sol62-20261130/g3-marked-static-calibration-01/cold-a.json
- 498efa2b2947d70cce8e311aa57a77fbcb50a978db592f44cba8d0ac2f5aa7e0  src/cloud_edge_robot_arm/simulation/mujoco/backend.py
- d85aa6eda7c9f658f2e3bb550c44b3462ebd65e290d5c7d9b79fa30639136e2f  src/cloud_edge_robot_arm/simulation/mujoco/camera.py
- a0b5891a70752400dcf0dea0cbe837476114148000b9eb345c27fe468860af50  src/cloud_edge_robot_arm/simulation/mujoco/episode_evaluator.py
- 6b42700d5a26eca331d332eb23319f56baa35721680e75d73d9232e2031a23e6  src/cloud_edge_robot_arm/simulation/mujoco/motion_controller.py
- 35099db3aa50672ccc915431632fad464c62f5c64a47f393a02e560e848b26dc  src/cloud_edge_robot_arm/simulation/models.py
- 1114e6b2de4107ae516f12f8972fcb3b6f71eae7ae5a45bf93adfeb4aa673bb8  src/cloud_edge_robot_arm/vision/observations.py
- 68f9e6e0675a4b6ccdead896bd767c685fd53357591ab1fdf4d71d124c72264f  src/cloud_edge_robot_arm/vision/pose_markers.py
- a707ac74d5e668b57a5a7883154a2e9b83d3d1695f1fbe42f7681f5c03d35fff  src/cloud_edge_robot_arm/vision/native_calibration.py
- 48468d8f7b00b75a794b2579f604f39cebb69d38dccdced6b8f3f7ebec96b6a2  src/cloud_edge_robot_arm/research/native_calibration_collection.py
- 494523dfc6995ab3c33565b1da615484b935e0ec4b01c64d13390d7ee84c410f  src/cloud_edge_robot_arm/research/pilot_worker.py
- 1e95054dc74e1c8ff51042290450b5e01e7410dd653870c553f056892efca140  /tmp/bigsmall-g3-source-IDgFt5/assets/robots/franka_panda/scene_pose_marker_side_y_plus_75mm_r593.xml
