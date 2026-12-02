# B0 单批八步原生分量计时预注册

gpt-6.2-astra · 2026-12-02

## 依据与问题

HEAD 48ab8e9587b5ec6e90c64b482fd6500e21ecc02a。原生984566首批32步9.856542099s，逐步完成标记没有子调用时间。两次冷读对同一末态1086921B记录的完整读取为45.443/45.526ms，软件合法10308B记录为5.048/5.069ms；严格反序列化43.500/42.222ms、4.414/4.329ms。53份角色及worker来源校验7.579/7.566ms。这些测量已证明记录形状影响离线读取成本；没有本次运行中每步调用次数、当时revision/字节与独占耗时。原计划阶段3适用于回答“一个新原生fixture中，执行完整检查/持久化、物理、渲染与记录哪一项占主要时间”。一次8步足以界定该fixture上的份额或给出未决，不足以证明每个B0或倒推原984566。

## 实施界面

仅在新研究目录编写薄 launcher 和只读 observer，调用冻结 run_native_throughput 的 registered_sources、bind_offline_role、assignment、episode_boundary、run_pilot_visual_worker/真实 PerturbedCapture，沿用注册/运行两阶段。在上述研究 launcher 已实际使用的 diagnose_episode 内，保留真实 recapture→reserve_plan→_worker_plan_wait_claim 及原 supervisor、collect、sample_physical_observation、monitor_physics_state。仅将原3×32循环和后续future传输测试替为恰一次 _advance_wait_steps(8)，在它的原入口前开始、返回或异常时结束计时；拆分 SETTLE 和已完成采样后的封存期。维护原 native 已安装的 step/actuator/operation observer；不可替换注册回调、调换职责、调用额外相机、在热循环打开额外SQLite连接或清除守卫。正常绑定、源文件读取、WAIT ownership、心跳、raw recording、网络/模型禁止钩子同原入口。包装若作用于函数身份验证或注册授权，先通过纯软件样本证明兼容；不可观察项归入上层/未归类。

## 夹具与资源

先等 G3 长 CLI 和 codec 性能任务完成且独占资源已释放，以实际进程/退出回执确认；可先做轻量静态准备。沿原比较规则在独立输出根 b0-native-wait-eight-step-profile-01 创建唯一 registration，先取原registered_sources的4825对象，再加入984566实际settle几何和group及后继真实使用来源，报告最少4826份比较。独立读回 sample_scene 从984567顺序、最多10000候选，严格同一分离阈值与最近邻及 XML hash，冻结后才 reset；已用984562、984566均排除。一个scene/episode、一次reset、固定120步settle、诊断最多8 WAIT，外层60s，worker120s，原5s帧/10s回复/1:1均照原。单进程、CPU软件EGL按原设定、独立 jobs/events DB、零云/技能/任务动作；确认原所有guard执行。未成功完成仍消耗该次新fixture。禁止为凑满8步再次启动。

## 先做纯软件对照

冻结 wrapper 安装/恢复清单、父子职责归属规则与端点。标准库模拟嵌套调用、递归、异常透传、多线程并行、回调返入、时钟单调、计时器被关闭后原绑定还原，验证一段wall仅分配一次。以合成SQLite小行及已关闭原大行副本校验 wrapper 保留 return、拒绝、strict replay 与 hash，结果与原 getter 一致；不能在真实热路径附加第二次 getter。使用继承原当时规范的源集，测时钟读/空wrapper/内存append开销并保留简单无包装对照，禁止渲染或付费。若包装改变identity或合法结果则暂停，不能通过改生产保护绕过。按原始来源字符串/数值做标签，不将一条媒体载荷复制到跟踪日志。

## 嵌套计时

按线程保存单调wall、thread CPU、调用深度、scope、步号及异常，每个直接子调用时长只从直接父级扣一次。每个栈帧用inclusive与self标记，非叶帧的self保留，不能只统计无子调用的帧。分组①实际lease/owner和claim/publication查询；②bootstrap SQL取行、VisualBootstrapRecord.from_json/from_payload、history _derive/_promote及canonical/digest、索引一致性；③pin_worker_source_inventory角色/文件复核；④控制、物理推进/接触与构造状态（绑定无法低扰动剖分的mj_step标明宽边界）；⑤RGB-D相机/缓存及批尾 _update_sensor_frame；⑥原raw recorder通知、离线采样和monitor未分摊部分；⑦剩余/不可归类。按原栈将 monitor 内的lease/SQL计到实际叶组，避免整段双计。只从原本经过的 row 参数/返回读取长度或revision，如探针本身需再次编码大字符串则不采该字段。不同步/线程单列，不能用CPU时间当wall。保留第1步前、8步逐步区间和最后标记至批返回，全部self+未归类与主线程批时长闭合；参与主线程以外的工作作为旁证。

## 判定与止步

一次新fixture记录真实8步/8个monitor、各组调用计数、命令0/云0，所有begin/end调用、已完成步数与原生总计数一致。若未分类或估计仪器开销任一≥批墙钟10%，不声称精确占比；某组独占批墙钟>50%且在至少6/8个逐步区间均为最大分量，才标为此fixture首要成本。若主要集中于前后边界，只报告边界瓶颈与其量，不强分摊到8步。若无主要组、证据不全、达到任一时间/动作/授权边界，封存当前结果结束。4.167ms/步仅作原有实时预算对照，本次仪器化剖析不能充当新的B0准入。48ab8e95 的已通过 nominal 保留并避免重发。

## 独立可回退的软件研究支线

不需要等待原生主导项归因即可在独立研究脚本中检验“大行单次严格解码是否有可避免的重复转换”。逐次真实取行+原始全历史重演和全部8列身份/摘要比对作为基线；第一步只用原合法大/小行做只读逐层静态/计时分析，与8步剖析串行避免竞争。可对当前调用内部已严格验证过的不可变值设计临时候选：例如在单次getter内复用该次已经构建的规范化视图以核对多个索引字段，前提是能逐字证明同一输入、完整history replay、_plain、canonical、record/definition digest和全部拒绝不变。每个调用每次仍重新取原SQL行并严格验证，禁止跨调用缓存、信任旧rev/旁路旧检查、预先信任摘要或保留可变引用。只做独立可删除的软件对照，按完全相同的历史有效记录/畸形记录、原字段、哈希、失败类型、并发提交与换行身份验证。若不能证等价，或测量无两次独立收益，即丢弃候选。软件对照即使成功，产品采纳仍另立Astra修复轮，真实吞吐及B0新槽仍各自待证。

## 输入 SHA256

- `afa2f8c3211c5f294c4e9c117bc8ee76506e10087160627100bc11b2c396beec`  `AGENTS.md`
- `fc12e49a60cc6e56bae0dbf90896ef9a0d06c47306b1cf9552bfa79382d86f39`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-native-wait-component-attribution-20261202/plan.json`
- `6cd589fe1a9df1d5c23b838aece380db493ab20d48bc547c89a8c5da99539287`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-native-wait-component-attribution-20261202/step-report.md`
- `aaef0c592aab2aa35e4bcac1b8c428745e5393071b3b18f79a147147c015fdf0`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-native-wait-component-attribution-20261202/wait-components.public.json`
- `edf2661f5bdaa19b56ac0e7d80a48a8d913deb88cb449d8ed9d2537e29c4c43b`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-native-wait-component-attribution-20261202/measure_original_wait.py`
- `77b24e5f4cb2c1e12630e65c6f524daa5a60c7aaadc1c70bfbbef41c8bb1e096`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-postfix-native-throughput-admission-20261202/run_native_throughput.py`
- `a17e0be7f22729eef7272a6f82fb7e9009a3dedd84bd5984852b6ecb1762995d`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-postfix-native-throughput-admission-20261202/plan.json`
- `cdabaffc588083bd6fe83e9746dbcd02166572f71eaa4e96a3c7c921132c6f4b`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-postfix-native-throughput-admission-20261202/native-throughput.public.json`
- `59e2b35c039148bac303f9481ec1d3d51779b6dfe2671235e8d54699c5770984`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-postfix-native-throughput-admission-20261202/nominal-role.public.json`
- `233f52a820015aa7ac78507b7544ae108f6f1311b27824e37873aab912219b41`  `cache/research/proposal-all-tests-sol62-20261130/b0-postfix-native-wait-01/registration.json`
- `78a1b43aa91883472acb80159b6d3df4251d4513d5cbcac2570bbe0a9dce96d9`  `cache/research/proposal-all-tests-sol62-20261130/b0-postfix-native-wait-01/native-timing.json`
- `af48f0b6e10c071380112e61ca4c06b9635e45b4a8dd0b47c884f7f914ef6c58`  `cache/research/proposal-all-tests-sol62-20261130/b0-postfix-native-wait-01/worker-source.json`
- `654bdf6393afb4dddbd336e8d6e208a7adf7d7ca33ba738cb9051993f54f5011`  `cache/research/proposal-all-tests-sol62-20261130/b0-postfix-native-wait-01/case/raw_episode_v3/allocation-ledger.json`
- `aa0b9fe58a039e7eb9689f555b9417db07c18d863e8719a9e89c3e86bb0b6d71`  `cache/research/proposal-all-tests-sol62-20261130/b0-postfix-native-wait-01/worker-runtime/pilot-run-2b5215a9125143b1bc6490afecc4b39b/events.sqlite`
- `8ea9e8ae0d1d6dd1df876658648fa582cb190f95c68169613ecf2ce043bb73d8`  `cache/research/proposal-all-tests-sol62-20261130/b0-postfix-native-wait-01/worker-runtime/pilot-run-2b5215a9125143b1bc6490afecc4b39b/jobs.sqlite`
- `102765d26df5e979402b02821ce0c16a15a0df3f1c923fd73b28293b15545b8e`  `cache/research/proposal-all-tests-sol62-20261130/b0-wait-components-fixture-close-01/result.json`
- `afeafe4ed33d4ffd72a6b7c10e29b6a9873c81bb0e99b856edc1fb84cc0d42cf`  `cache/research/proposal-all-tests-sol62-20261130/b0-wait-components-fixture-close-02/result.json`
- `cac737118e5827da4dc1805b0bba191da1fcd360a6b9d9da7f7dae6c3d1299a9`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-single-native-admission-20261202/placement-comparison-policy.json`
- `64995a5170cad715a89305b4349e30db2ace3361f725439e82b197f424fb2fdc`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-single-native-admission-20261202/compare_static_placements.py`
- `77ceeecfe3b3133c5ec36bbc3a7b60ad53b24cd35ced2cbdd8cce26b6d565c80`  `src/cloud_edge_robot_arm/vision/worker_runtime.py`
- `3926212b616503724ce59d548ab67d69454808548eb381f491d33580e7a555e9`  `src/cloud_edge_robot_arm/vision/execution.py`
- `4eabd3bf9cdf15b3942c4a740781a95c22ea684f410853c853d0336952d7a303`  `src/cloud_edge_robot_arm/vision/raw_recorder_v3.py`
- `498efa2b2947d70cce8e311aa57a77fbcb50a978db592f44cba8d0ac2f5aa7e0`  `src/cloud_edge_robot_arm/simulation/mujoco/backend.py`
- `d85aa6eda7c9f658f2e3bb550c44b3462ebd65e290d5c7d9b79fa30639136e2f`  `src/cloud_edge_robot_arm/simulation/mujoco/camera.py`
- `e0556227df7643293bf0fd9dc835b0477a3c38a539df7306d55a3ab09078ea0a`  `src/cloud_edge_robot_arm/repositories/event_autonomy/sqlite.py`
- `6285530f111e810c009b2ff2a8000872445c4deaab88a81d01ed82276621845e`  `src/cloud_edge_robot_arm/repositories/event_autonomy/visual_bootstrap.py`
- `81dd1d02e4b264adba731eec07d6921042f933b795af4e68726e29f03b7ee3e2`  `src/cloud_edge_robot_arm/research/pilot_worker.py`
- `abe6f84ff6dcfacc3ae36168db178e5819e7deb76a234b2feba41bef2b455ed4`  `src/cloud_edge_robot_arm/research/clock.py`
