# RGB-D 深度掩膜向量校验接入生产入口

GPT-6.2 Astra · f1d7647dcb9328efb02ee58ce958c0f3e83a27be

## 生产来源和发布决策

当前 HEAD f1d7647d 的 observations.py 与旧 A 逐字相同（1114e6b2…）；旧 B 为4b34e24c…，git apply --check 已通过。对根工作树正常生产 src/cloud_edge_robot_arm/vision/observations.py 应用已冻结 isolated-candidate.patch，精确到 RGBDObservation.validate_pair 中一段；完成后整个文件必须等于旧 B SHA。没有发现只能留在隔离树的发布限制。保留所有公共入口/schema/类型、PNG与深度编码、1280×720上限、验证/异常先后、掩膜及checksum 原始字节，不改配置、依赖或 controller、role语义。先保留可检出的父版本，再提交该产品文件和验证证据；热路径资格与正式门分别报告。

## 语义与回归

按 little-endian <u4 读取未经改写的 depth，检查 magnitude>=0x7f800000 或负且非零，拒绝 NaN/infinity 与负有限，+0/-0均合法mask0，正次正规数合法mask1。只在 exc.name == "numpy" 的 ModuleNotFoundError 时用原 struct/math 路径；损坏的 NumPy/内部缺包必须照实报错。不能全局强依赖 NumPy，也不能使用缓存、绕开真实 from_sensor_frame/model_validate。用当前主树两独立解释器证明 import origin；重新执行65,551位型、大小端字节、最大/超限、非法encoding/长度/depth/mask/calibration/checksum多错先后，3原帧在 wire、有效掩膜和录制回执的逐字对比。至少一个真实未装 NumPy 的现有 base-only 环境跑完整正常入口；若缺环境，使用本机已批准离线依赖构建隔离最小venv，不冒称 import hook 是基础安装，另做缺 numpy 子依赖负控。真实覆盖 tests/test_rgbd_observations.py、test_rgbd_messages.py、test_rgbd_top_grasp.py、test_opencv_target_evidence.py、test_pose_marker_evidence.py、test_visual_raw_recorder_transform.py、test_raw_episode_v3.py、test_rgbd_dataset_integrity.py、test_fixed_opportunity_replay.py；先静查标记/条目，真实仿真和需凭据项走相应授权窗口。用 collect-only 固定约5191个历史节点对应的当前实际数、软件允许列表及逐项排除理由。资源允许跑完整现有软件集合；若长节点独占则按文件/入口分批，明确哪些通过、哪些尚未运行，不用历史通过顶替本次。单核 A/B、B/A 原 endpoint 重跑，两对每次均净省≥4.167ms且原 CPU/p90 门保持，公布真实绝对值。

## 冻结树兼容策略

在修改根源码前导出两个独立干净路径，BASE 从 f1d7647d git archive，NEXT 从已验证的新产品 commit 导出。历史研究脚本某些 ROOT 或 __file__.parents 回到实际 repo，必须枚举 transitive imports/read/open，保留旧脚本/计划/原始数据不变。旧断言只在 BASE/其原始 frozen tree 核旧摘要，旧向量树B按其真实generation核验；在当前产品写小型新 wrapper 显式传 base_root/current_root/raw_root 与来源清单、验证 CWD/模块 __file__/sys.path，无回退 repo-live；若历史断言依赖硬编码 root，用新版本审计入口分别核实际字节，不篡改旧钉以变绿。提前生成不可覆写两个清单与新产品git blob/整树SHA。若旧硬编码污染环境或输入不符即停并另立轮。

## 真实角色重认证

已对照应用前当前生产与上一 G3 正常名义报告 5463cb9e…：云15、边5、端13项分别全部匹配。因此拟应用后首要真实负控固定为该 G3 报告，预期端侧唯一差异 observations.py，旧 G3 execution.py 继续匹配；不能拿旧 B0 不同 execution.py 的拒绝冒充这个单变量对照。observations.py 是 ced_roles.device.source_paths 第一项。对当前旧正式使用的 G3 nominal、旧 B0 向量探针分别逐项比较云、边、端源与当前完整bundle。设备源发生变化的旧 G3 绑定须由真实当前 source verifier 拒绝；离线未破损的旧历史报告归档仍可原代核验。旧向量报告若完整角色源偶然逐项一致则如实记录，不强制造假拒绝；绝不将隔离树旧四通更名为当前运行。按用户授权，准备当前实际活动 gpt-6.2-sol 加密 profile，禁网预检密钥存在性、endpoint/配置/费用/输入预算/模型散列，禁输出或显式读取密文密钥；复用旧 fixed-endpoint/admission guard，测试 redirect/retry/并发/第五次拒绝。全局 paid/renderer lock 非阻塞与独占 claim，新目录；原标准 S01 reset 1冷3热，串行≤4真实 POST，不重试，单请求30s/总发送窗120s、指令/物理步0，产品10秒回复有效期照原。默认已认证 software EGL renderer，同宿主真实装配，设备/上下文实际匹配；不因 GPU 对照失败重复名义请求。封存原4个 attempt.json 内 cost_ledger、raw请求/回复、token/费用及真实时间、当前bundle/source，两个独立冷读 verify_role_probe_evidence；失败保留已消费额度及资格范围。

## G3 当前生产入口的实测

上一代 GPU 24.868s/2.5s，独立抽样 conversion_and_validation约16.879ms，PNG约3.679ms；计时嵌套不相加，旧软件12.549–13.167ms是不同测量不能预支。先在新NEXT树用原 host GPU 指纹/同设备实际 EGL_DEVICE_EXT/GL vendor 校验、取得全新 r593 320×240 RGB-D+实例、三pass状态hash，真实 MuJoCoCaptureSession→observation_from_sensor_frame→正常 Pydantic 入口，并独立证明执行模块 SHA、新可选 NumPy 及有效/无效样本语义；归档 raw/state/媒体/冷读，0云0命令，不能重放旧帧冒称新采集。先用原 cpu/硬件零步对照和带空探针的独立 profile，报告 PNG/validation/self CPU、端到端。若私有 launcher 可将全链 BASE 与 NEXT source cleanly 分开且原资源/安全/role条件均满足，则预登记唯一新seed 24120304（排重后固定），一次全新作业：600真实步/601完整RGB-D、同诊断几何祖先/控制、故障和安全、原512MiB、内113/外120秒、共用锁、标记与时限未变，冷评分两次，报告绝对墙时/p95/max及原 realtime 布尔。若真实GPU不能打开/源链缺项，固定宿主原因和已经完成的证据，停止该阶段，不用软件或同源旧试次替代。无论端到端是否达2.5s，不扩大正式G3/B0。

## 交付与回退

分别封存 product diff/commit、基线/候选 origin/sha、软件与 CPU-only/可选依赖、当前角色真实结果、GPU 新 raw 以及所有拒绝。任何计划外失败暂停该分支立新轮，独立证据可继续，旧角色/旧数据绝不重写。需回退时仅对新产品提交做显式可审计 revert，并令派生的现行角色资格复验，保留各代。

## 输入 SHA256

- 1114e6b2de4107ae516f12f8972fcb3b6f71eae7ae5a45bf93adfeb4aa673bb8  src/cloud_edge_robot_arm/vision/observations.py
- 42c9f8b171a72038bfd3c7ad16371580fed898f7b3a7ad730067a46ea4e50dbe  pyproject.toml
- 9ec3f29c9a8c60b7206a55c531b64023b893a9d006975e1efb8b50856cbd8bb8  configs/research/ced_roles.yaml
- 2d82d3ef391e46c5009e4bf011c840a40f3b14879361106a9c26060b9e9a2463  scripts/probe_rgbd_roles.py
- 333b1837cff77bdfce9344cf40f7617064570e1e3c08c881d6942316e9a250fe  tests/test_rgbd_observations.py
- f8121afbed70cb1ed8fa182c0b5595c54e12b88989c591878ac9987d8fe7ec7b  src/cloud_edge_robot_arm/vision/capture.py
- d85aa6eda7c9f658f2e3bb550c44b3462ebd65e290d5c7d9b79fa30639136e2f  src/cloud_edge_robot_arm/simulation/mujoco/camera.py
- 28b814d38dace18dd2295c4580aaf379d6296bf5771a08dbde16b2aeaaace34a  artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-recording-critical-path-20261202/isolated-candidate.patch
- f36a5ea4327c9f77fa3207a035a66b16afd9e8475f7eb50d999ca2eed2be2ce2  artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-recording-critical-path-20261202/bench_depth.py
- f3f6916a27f2382564bc47b94cb36c0f716e71fba89c8f63e7a206bda27b21a6  artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-recording-critical-path-20261202/readback.py
- 9956fa3de7cac105eb559da2916266cf5f974fda8104ca67525cbf59a6b7ffcb  artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-recording-critical-path-20261202/comparison.public.json
- 1114e6b2de4107ae516f12f8972fcb3b6f71eae7ae5a45bf93adfeb4aa673bb8  cache/research/proposal-all-tests-sol62-20261130/b0-recording-critical-path-01/A/src/cloud_edge_robot_arm/vision/observations.py
- 4b34e24c84cb1e088047d7e3a04defb116f8d1ab3b5ee876c7f7f768e8661166  cache/research/proposal-all-tests-sol62-20261130/b0-recording-critical-path-01/B/src/cloud_edge_robot_arm/vision/observations.py
- 195867a07720c11fda91dbbc199ff28cb9165aa70dae6f6b7a479fa88f7dfe99  cache/research/proposal-all-tests-sol62-20261130/b0-recording-critical-path-01/gate-a-argfix.json
- 6ed080e59283908cd91e3ea9a2a8d4b6a83bc9803e3b143e6d5a937d42529978  cache/research/proposal-all-tests-sol62-20261130/b0-recording-critical-path-01/gate-b-argfix.json
- 1a90e200f6344a1fbe9240441172fac1eb36574ccaccf707bc1d6d035679a4ba  cache/research/proposal-all-tests-sol62-20261130/b0-recording-critical-path-01/no-numpy.json
- 9956fa3de7cac105eb559da2916266cf5f974fda8104ca67525cbf59a6b7ffcb  cache/research/proposal-all-tests-sol62-20261130/b0-recording-critical-path-01/cold-a.json
- 9956fa3de7cac105eb559da2916266cf5f974fda8104ca67525cbf59a6b7ffcb  cache/research/proposal-all-tests-sol62-20261130/b0-recording-critical-path-01/cold-b.json
- 649dee54a7a7a80f97c7f8bd979170c6ba92912b9e090173b900f0ec6016178d  artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-vector-depth-role-requalification-20261202/run_vector_nominal.py
- ff1596ceadbee5caebfeefaccd564e60a44ca27b08913b53ae88062f3c5bca90  artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-vector-depth-role-requalification-20261202/check_vector_nominal_budget.py
- 7a91b499e1a5d14aa92df3899850cab9270a73dc4661bf7dd0e842e639dc9849  artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-vector-depth-role-requalification-20261202/read_vector_nominal.py
- 9b50b9fa38711d85a83668bee4eed89375b502d507c458f45aac24873294f322  cache/research/proposal-all-tests-sol62-20261130/live-sol62-role-vector-depth-01/probe/role-probe-report.json
- d765ffc693105231565ca9b100964d78c40590eb5b5dede52a9272edbcbfca91  cache/research/proposal-all-tests-sol62-20261130/live-sol62-role-vector-depth-01/supervisor/vector-cold-a.json
- 599221eb2289325445b74fbd30d38d2d8b898a2a711853b1d3e875b66cd005d8  cache/research/proposal-all-tests-sol62-20261130/g3-live-nominal-01/probe/role-probe-report.json
- 81a7eaa310fb940899f8eb35665a57146d3e6a3cb8848ed938b2f47c2330494c  cache/research/proposal-all-tests-sol62-20261130/b0-vector-depth-worker-admission-01/native-timing.json
- 3c09b97f97e2d43d556d8df239ae03df2a65b9a47152ee4ee13b5dc10bee10c9  artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-g3-renderer-realtime-discrimination-20261203/renderer_motion.py
- ccd3293e129abfdf5f3c0a7464dedd9587dcbab44db646c62da78507bbdaf216  artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-g3-renderer-realtime-discrimination-20261203/renderer_probe.py
- b405880c94510a4b0044abf4a817298ecd36b2a60fc9ebbc19a8c1c645661916  artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-g3-renderer-realtime-discrimination-20261203/profile_renderer.py
- 782f012437b3c71c5258ef993e671d98036fbc8cc16534483ab1e6a7d094f53b  artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-g3-renderer-realtime-discrimination-20261203/renderer-profile.public.json
- d6588d26def502968fb5b74a4008fde4e3bb00b18a4bebf339fc8081d2b0f469  cache/research/proposal-all-tests-sol62-20261130/g3-renderer-realtime-discrimination-01/hw-profile/profiling.json
- 0205a6dd898001d21a26983131360a6bb2d5fb873a18db25121e869e76299dbe  cache/research/proposal-all-tests-sol62-20261130/g3-renderer-realtime-discrimination-01/registration.json
- b85ced25758ea4b33438b4e9fb48184ebb33021375805e1d29b6c9964e9ab545  cache/research/proposal-all-tests-sol62-20261130/g3-renderer-realtime-discrimination-01/session/terminal.json
- 9a8919c9a0b9bd90396aea3eb2359b3ede0b94193947cf09e7730bcb1c4e87ef  cache/research/proposal-all-tests-sol62-20261130/g3-renderer-realtime-discrimination-01/cold-a.json
- 9a8919c9a0b9bd90396aea3eb2359b3ede0b94193947cf09e7730bcb1c4e87ef  cache/research/proposal-all-tests-sol62-20261130/g3-renderer-realtime-discrimination-01/cold-b.json
- 78428433f915bfa51dc8631f69210825cd9afff718281ca27b4a57d14335048d  cache/research/proposal-all-tests-sol62-20261130/g3-renderer-realtime-discrimination-01/zero-comparison.json
