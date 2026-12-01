# B0 名义角色探针初始场景的来源修正计划

gpt-6.2-astra · 2026-12-02

## 原始失败

read_historical_placements.py 完成前两项 G3 历史读取，在 role_probe_geometry 的 scripts/probe_rgbd_roles.py 字节比较处退出1，最终组合产物未写出。脱敏失败文件及旧脚本固定在清单。旧观察器误用了父计划 comparison_git_object 4dadac8，对照分支脚本 SHA256 为 36343558606df726e44301822b698e6c7213ad6f3bee1bfdba34ba72d29ad64a，真实角色回执绑定 2d82d3ef391e46c5009e4bf011c840a40f3b14879361106a9c26060b9e9a2463。

## 提交来源与限度

从 git log -- scripts/probe_rgbd_roles.py 追到 d05ea1e 的 Sol 迁移。根计划记录 3f1decfa（d05ea1e 的直接子提交），UTC 15:37:53；真实探针 15:49:52.678798 至 15:50:12.101143 UTC；下一直接子提交 64596ae 于15:56:51 UTC交付原公开回执。原角色报告 SHA256 7081c4ace9edd1b512a6b0f6c6d532ff1fb4840bb959f16245c51bb2e78301a3，公开摘要引用相同值。真实 cloud/edge/device SHA 合并后26路径全部在三个根树提交匹配；4dadac8 有10处不匹配。三个候选时间相邻根树的 config/models/backend/camera 亦逐字节一致。3f1decfa 为具体、有记录的运行基线；原报告未记录运行中的 HEAD 或完整工作树，其他两个字节等价不能反推实际唯一提交。config.py 另有父计划根输入 SHA；models/backend/camera 不在26项原回执内，其来源级别应记为根基线重建，不能标为原回执直接证明。

## 限定修改

仅更改研究观察器 role_probe_geometry 和派生输出来源字段；保留旧失败及原 SHA。对角色来源以冻结角色报告+父计划 baseline 为锚，在 git show <baseline>:<path> 读取实际固定字节。每个字段分别记录 raw-bound、父计划根输入、根树推导及未证项；用封存字节解析，禁止未经核验读取当前 XML 或直接导入当前 SimulatorConfig 作为历史语义。对 G3 的 comparison 分支保持其独立绑定，不能全局替换版本常量。只读式运行不得补采模型、渲染、积分或刷新有效期。Git 对象核对不能代替缺失的运行时测量。

## 静态重建

由原 probe_config 的 S01_NORMAL_STATIC、seed0、320×240、domain_randomization=False 和 capture session 自持 backend 的 __enter__ 溯至 SimulatorConfig.model_path、initialize、PhysicalScenarioConfig.scenario、reset/_set_free_body_pose 以及 scene.xml 中物体和区域的命名 box。核验 XML 无影响几何的 include/局部偏移或转换；验证初始化无额外模型覆盖。源码重建目标中心 [0.45,0,0.035] m、局部半尺寸 [0.035,0.035,0.035]；区域中心 [0.2,0.25,0.002] m、半尺寸 [0.08,0.08,0.002]。scenario 默认 target_region_pose.z=0.035，但该 reset 只覆写 object，区域几何应取实际固定 XML。用静态受限解析或显式断言固定源码语义；每个值给出处与等级。

## 原始帧与验收

四个不同 frame_id 的 observation 均为同一 S01 episode 2e69c99386b3400abd03f1413394c282、sim_time_s=0、physics_state_hash=26cba7ab529a8f5bb79077ef4daf612951ea331d0a452a138618bacac55c8155；每帧三次渲染 state hash 必须一致。原件无 physics_step 字段，无 qpos、geom_size 或直接测得中心。步0由 reset 清零、无积分的原路径和零模拟时间推断，不做实测字段写回。只给重建值 FROZEN_RESET_PATH + RAW_FRAME_STATE_IDENTITY 级别；若下游判据要求直接实测、依赖无法绑定、源码有歧义或原帧不符则标 UNKNOWN，不授予 B0 物理隔离。离线负对照应拒绝把 4dad 当角色源码、修改源哈希、错 episode/状态、混用区域 z、声称三项未绑定实现为直接回执。保留原失败与两个 G3 原版本结果，独立冷读新组合产物和源表，报告分层结果；不修改研究模型、原始实验、产品、TTL 或正式资格，新的失败再立 Astra 轮。

## 当前原件 SHA256

- `2dc783f7934c2a67a47aaeb471d0a0301178a7bb9d9927883dc291295c3f3d11`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-all-tests-sol62-entry-20261130/plan.json`
- `d15fa7c97848603428f43363151b28cfdacbd6fb555e471f2d0d30ca13c8f523`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-all-tests-sol62-entry-20261130/plan.md`
- `aabe9f867b36dabc5e4b8fc9ab26c380118c6c7b363d6ec4dc31c9115a210b1a`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-all-tests-sol62-entry-20261130/sol62-role-probe.public.json`
- `48461249b39dcd1ee9cf8d2615a994a06f0290303536270e09fe71be4c215e24`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-all-tests-sol62-entry-20261130/step-report.md`
- `4d3bafd13024b295cdcf1595ddac772bca5f413b4d3bbfdca1da748edba53a97`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-single-native-admission-20261202/plan.json`
- `8bba122f781a40bec50c8a006e8ae906f6b7489062b43863598d88d45b78c811`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-single-native-admission-20261202/read_historical_placements.py`
- `5b280c668f4555cb13091ab757bb5f4fe60851a30d8e56f5f17f3e7fb6be5d93`  `cache/research/proposal-all-tests-sol62-20261130/b0-g1-original-source-recovery-01/historical-role-baseline-assertion-01.json`
- `7081c4ace9edd1b512a6b0f6c6d532ff1fb4840bb959f16245c51bb2e78301a3`  `cache/research/proposal-all-tests-sol62-20261130/live-sol62-role-01/role-probe-report.json`
- `b748ba83c0fd6889330285f37356825c57a04a4771ca23db1b36c4437ff782ba`  `cache/research/proposal-all-tests-sol62-20261130/live-sol62-role-01/role-probe-report.sha256`
- `5f7313d0858e0612220f8d50a52cf41206cc24608ebd74883dbf71f4bf3b72ec`  `cache/research/proposal-all-tests-sol62-20261130/live-sol62-role-01/roles-frozen.json`
- `93982951bf6e9e2b0b0ca304af365233bcb09d42b048bdd66edab4fb9b6ec1cc`  `cache/research/proposal-all-tests-sol62-20261130/live-sol62-role-01/attempt-03/observation.json`
- `2ebf447eeb97605abedb15259afca0a83f20f2c7d686347dd423e350afbbf73c`  `cache/research/proposal-all-tests-sol62-20261130/live-sol62-role-01/attempt-02/observation.json`
- `db728c604463bc3f8980c31939f300b05ab842495553b21dfe1eebdbd2ed7ca0`  `cache/research/proposal-all-tests-sol62-20261130/live-sol62-role-01/attempt-01/observation.json`
- `189d1f353dbdf7bedb6b467b0b4c6cfd08681849bbd904b61bdf891aa33d28b8`  `cache/research/proposal-all-tests-sol62-20261130/live-sol62-role-01/attempt-00/observation.json`
- `cf1f7c353795eb800616e950083d435bf85cbe91e0e09c6edd1b8d1f86964a03`  `cache/research/proposal-all-tests-sol62-20261130/live-sol62-role-01/attempt-03/attempt.json`
- `8bcf89d9df4905e2b5a99c58f9a3e570cef3ef3cefdcc09860f1aa0451e59044`  `cache/research/proposal-all-tests-sol62-20261130/live-sol62-role-01/attempt-02/attempt.json`
- `2314faf8261202da474d5253d889efc77d11910179dc11a79bda7cb4eac815e2`  `cache/research/proposal-all-tests-sol62-20261130/live-sol62-role-01/attempt-01/attempt.json`
- `2710c2b7813fe194cb44d2bfdd4c20883ddb88c00fce296d809e30de96a31f13`  `cache/research/proposal-all-tests-sol62-20261130/live-sol62-role-01/attempt-00/attempt.json`
- `ece5dba5a710f63ba46bc99260ae768cec07c2773e7e0687bd2f55a4758f1d7b`  `src/cloud_edge_robot_arm/simulation/config.py`
- `35099db3aa50672ccc915431632fad464c62f5c64a47f393a02e560e848b26dc`  `src/cloud_edge_robot_arm/simulation/models.py`
- `498efa2b2947d70cce8e311aa57a77fbcb50a978db592f44cba8d0ac2f5aa7e0`  `src/cloud_edge_robot_arm/simulation/mujoco/backend.py`
- `d85aa6eda7c9f658f2e3bb550c44b3462ebd65e290d5c7d9b79fa30639136e2f`  `src/cloud_edge_robot_arm/simulation/mujoco/camera.py`
- `66a0e27047e530a141259f1d74155d404d71a4d7cae4520f7e0c87140dbe87e2`  `assets/robots/franka_panda/scene.xml`
- `a6d8f61e6c278a2b06ae9a6abdcbb9d17dcee73666aa6735ee6ad0a6653dab94`  `scripts/probe_rgbd_model.py`
- `2d82d3ef391e46c5009e4bf011c840a40f3b14879361106a9c26060b9e9a2463`  `scripts/probe_rgbd_roles.py`
- `c02f6966eeeef459cf9dd454b1658cece0768dc69f48f0e74184d394bbbec09e`  `src/cloud_edge_robot_arm/model_control/endpoint_security.py`
- `f41ac5606e0c363df7c6af8eb556b4e6a4e59143689f01b69b960d9873a871b7`  `src/cloud_edge_robot_arm/model_control/service.py`
- `f8121afbed70cb1ed8fa182c0b5595c54e12b88989c591878ac9987d8fe7ec7b`  `src/cloud_edge_robot_arm/vision/capture.py`
- `e6875ca57074df9dbc7bd235c17a66580ca3885aa6dd1e32ab4355b17a407a40`  `src/cloud_edge_robot_arm/vision/defaults.py`
- `1e7e22f27b19e87a6409d3b521ca2e5d944af967064e4c0e4c3ec9dc56279950`  `src/cloud_edge_robot_arm/vision/frozen_model.py`
- `f60868e4db77ac103d94d2b18b769612ae19b54bed60f79fbfe5a2846c5e30a3`  `src/cloud_edge_robot_arm/vision/messages.py`
- `4b54bef1d2b81b8c912329c5102b2599ad72f0821dcfc4df8fc78873add842e0`  `src/cloud_edge_robot_arm/vision/model_resolver.py`
- `1114e6b2de4107ae516f12f8972fcb3b6f71eae7ae5a45bf93adfeb4aa673bb8`  `src/cloud_edge_robot_arm/vision/observations.py`
- `5053232556f66f4e9f0eb85aa8c26ddfc8638a4cf05b2f104ee568ac55448977`  `src/cloud_edge_robot_arm/vision/planner.py`
- `0d134caf57e32953c7f67f55855f6bd5261f8fb59820698c57c82047be448b96`  `src/cloud_edge_robot_arm/vision/role_models.py`
- `f8777a605a97f907ceb6e15e690367af572931350a456e35660b1e5ef96767e6`  `src/cloud_edge_robot_arm/vision/task_semantics.py`
- `4726f87207d271dfad133852677a50abdc9b267b7a8688742cc87c6869dbc0ae`  `src/cloud_edge_robot_arm/vision/top_grasp.py`
- `cb46973249c6bc122b45c33bdcf5ba92a3caa84682f174d9f3dff84f47dc3f39`  `src/cloud_edge_robot_arm/edge/evidence/conditions.py`
- `25553a2957d78fbf78c55cb57b4dd90da5095dbebcc68705e885933317e73e42`  `src/cloud_edge_robot_arm/edge/evidence/models.py`
- `cb71ee7c8e05bdb751b34ce6be17c0c7fa29d7cd20fa557b240592d426552674`  `src/cloud_edge_robot_arm/edge/evidence/validator.py`
- `9e38a56ba3c4cfe80b8cb17f9deb39917b342c3b7658ea3c88c2f1c31ce37a12`  `src/cloud_edge_robot_arm/edge/recovery/verification_router.py`
- `e2afac8c9f2e06270b9975562842d56177d2aa9ed05b833f0126f64951156cf9`  `src/cloud_edge_robot_arm/edge/safety/shield.py`
- `a122df9e5e4edba513a96abeed46b3b1d9f3dff13a51df5d56cfd63388591edc`  `src/cloud_edge_robot_arm/vision/action_evidence.py`
- `7f9e255b9d35dbec1226c60ea81f2c0b593225a4930c976bd8f17aa38e9b64f4`  `src/cloud_edge_robot_arm/vision/evaluation.py`
- `69f2c1b7dabc0106697eb656bff67da331d4b5386433ae62b9f4f9ff094189f0`  `src/cloud_edge_robot_arm/vision/execution.py`
- `d38cf2c6fb578aa646b3dbc2d2865d952e56c4142d8951951edd82adb82dfaf0`  `src/cloud_edge_robot_arm/vision/online_intent.py`
- `d6e6c7a42cc57a2ef0aa2e205c6499fe84244be53c8ca91241137265d2fc69dc`  `src/cloud_edge_robot_arm/vision/runtime_binding.py`
- `1a34ac6aa012cd58ab9016387310ebea044169b05b59286f4c5a8c540d3c6afc`  `src/cloud_edge_robot_arm/vision/tracking.py`

四个提交的每个 Git 文件摘要、26个实际绑定路径见同目录 plan.json。
