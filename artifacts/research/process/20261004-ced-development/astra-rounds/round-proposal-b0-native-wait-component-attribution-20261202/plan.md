# 原生 WAIT 批次的分量归因

gpt-6.2-astra · 2026-12-02

## 现场与限界

已通过的新标准 nominal 四次原始回执继续有效：3108 tokens，179196发送/4328接收字节，零动作，bundle 8ab6347fb9aca0d8f00b7eb5afa6b90a5a6249ca4d2f4e1b39e71daa47a82565。独立 fixture seed984566 的唯一 32 步从120到152，32 次观察器检查完成，9.856542099 s 超出 32/240=0.133333333 s 预算约73.9倍。4825份既有物理对比、零命令/零云，无第二批、无 future/付费 B0。不得复用984562、984566或把诊断当成新角色/B0成绩。

## 第一步：先只读分段

原 run_native_throughput 在 collect(snapshot) 内先采离线物理样本，再跑 monitor_physics_state，最后追加 monotonic_ns；只有完成标记，不是 check_active 的入口/出口。以 native-timing 原整数 ns 计算首标记1.114615501 s、后续31个标记间隔中位249.989864 ms（246.326848–279.072608 ms）、末标记至批返回0.967613921 s，验证首+31差+尾=总时长；这三个可量分段都混有其他工作。用原 ledger 配对 operation_id 和 phase，按物理步、注册边界区分 setup/settle/WAIT/capture。全程618行=304 CONTROL、304 PHYSICS、8 CAPTURE、2 RESET（按通知行计，不能视为618次操作）；逐行没有墙钟时间。observer_overhead_ns=477536936 是整轮 operation observer 计数，非单批 check_active 或全部观察器耗时；source_binding UNBOUND、continuous_motion NOT_CERTIFIED、utc_mapping UNAVAILABLE，不能把累计量直接从9.8565 s中扣除。冷读两次，输出可界定的真实区间、不可分解项和原文件摘要。

## 静态归属图

_advance_wait_steps 的首尾各有 _VisualEpisode.check_active 和 assert_owned_plan_wait；中间 backend.step 执行控制/执行 guard、actuator observation、mj_step、接触读回、构造快照、collect 的 sample_physical_observation 和 monitor_physics_state、_capture_completed_physics_step；批尾 _update_sensor_frame/可能的真实相机采集、返回，再做后置源校验。逐步 _VisualEpisode.check_active 另取 runtime.episode_id、robot.get_state、runtime.check_active 和 public verification_state；仅对子调用 Runtime.check_active 的旧23.4ms不能覆盖整个路径。列出各 bootstrap 属性实际读取次数、每次 source 校验/读取的53源、真实 lease/owner/verification 与监督 poll 是否满足启动条件，列明被调用与可能调用，禁止凭静态图声称现场各分量次数。

## 第二步：原字节无模型对照

优先使用已关闭原 events.sqlite/jobs.sqlite 的只读一致副本，检查 WAL，核对 input SHA；当前末态 visual_bootstraps 有一个 revision=3、length(payload_json)=1086921 的行、visual_owner_publications=0。终态体积不能证明运行中所有 revision 同大小；从原运行若有历史版本/快照分别列出，禁止伪造活 lease、重新授权或更新原库。只读量化 sqlite 单行取出（原 indexed columns）、纯 JSON decode、VisualBootstrapRecord.from_json、definition/record digest/一致性断言、原 get_visual_bootstrap 完整纯读取与真实文件清单 pin 的耗时，采用原库和同 schema 软件 fixture 代表的有效小行作为两个数据点；小行值须由合法原工厂产生，分别记录长度、状态、媒体字段是否存在及大小，不输出图像或正文。分层独立计时包含重叠，禁止加总成分解；可用单次完整调用的同线程嵌套独占计时做交叉校验。每组预先固定1次初始化+8次记录，AB/BA次序交替，保存首次/中位/最小最大、CPU及单调墙钟和空壳底噪；串行安排在 codec 性能测量等 CPU/SQLite 窗口释放之后。若两组合法且大行完整版中位≥小行2倍且差值≥4.167ms，并在两个独立进程重现，只记录“该数据形状增加离线重读耗时”；反之记未达阈值。独立读回原字节不把 live 过期/已释放状态改为可执行。若分量能解释合理软件机制但无法决定原批中谁占时最多，应明确未知。

## 第三步：必要时一次新分量 fixture

仅在前两步完成后仍有至少两种不可区分的主要候选（读取、捕获/观察器、物理等），冻结剩余可证伪问题和计时点，方可登记一次新无模型 native。候选从984567递增，沿用原几何区间规则、六池及所有开发/故障源，新增984566实际复位的几何、984562及期间新增来源；选择首个完全排重者，另建专属0700目录、一次真实reset/120步常规settle、有效原 bundle/53份源码和真实 SQLite job/lease/attempt/plan WAIT claim。零云、零技能、零硬件。仅一批8个实际 WAIT 步（足以区分首/中/尾），无下一批、不启动被测 ready 或模型；外部60s含清理，原120s、5s帧、10s云回复门和1:1策略均保持。不得跳过 source hash/安全检查或故意关闭 raw recorder、禁相机、换空库、加速模拟来制造差值。codec测量及其他独占任务完全结束才启动。前置或原守卫拒绝即停止，总命令必须为零。

## 新fixture的观测与判定

仅研究启动器透传原调用，先用无动作纯软件夹具检查嵌套记账、空壳开销与异常透传，禁止替换返回值或把任何原 guard 移出采集；不在热路径写文件/散列大 payload。按线程/进入退出堆栈记 monotonic_ns、thread_time_ns、调用数；以 disjoint leaf+self 分组为 lease/SQLite取行+反序列化/摘要、角色源指纹文件读取、其他 runtime 核验、物理与控制（可测就单列 mj_step）、RGB-D 与 backend capture/深度转换、raw recorder/逐步快照与离线采样、边界开销和未归类时间。后台/其他线程以时间线另报，不跨线程相加。首尾固定 guard 与批内8步分开；记录实际 bootstrap 字节与行 revision（不额外在每步读库）、采集调用及像素大小。验证完整原调用不被绕过、每项成功/异常和8步/守卫数/零命令。已归类独占总时长须≤批墙钟，残差/未归类或测量开销≥总时长10%时不宣称精确占比；若某项独占超过完整批的50%且至少6/8步次序一致，可称“该新fixture首要成本”。其它情况报告实测层级及不可区分项；不外推成为旧984566的精确耗时分解。判定实时门仍为 dt=1/240 s，不将一次性能剖析作为付费 B0 门通过。

## 交付和终止

只交新研究脚本、派生计时/证据表与冷读报告、原始失败保留。计划阶段禁止测试、修改产品、MuJoCo 和模型。优先完成不竞争的只读阶段；可在没有新原生 fixture 的情况下交付来源边界。出现新的前置失败或产品修改需求另立 Astra。已完成 nominal 无需重发；正式480、P6D/离线200与正式验收不变。

## 输入 SHA256

- `afa2f8c3211c5f294c4e9c117bc8ee76506e10087160627100bc11b2c396beec`  `AGENTS.md`
- `a17e0be7f22729eef7272a6f82fb7e9009a3dedd84bd5984852b6ecb1762995d`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-postfix-native-throughput-admission-20261202/plan.json`
- `77b24e5f4cb2c1e12630e65c6f524daa5a60c7aaadc1c70bfbbef41c8bb1e096`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-postfix-native-throughput-admission-20261202/run_native_throughput.py`
- `d4e87cc42f74c5f8456632e086045935ffd498fb148d6ceec4a4b8a934d719b7`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-postfix-native-throughput-admission-20261202/run_nominal_role.py`
- `78a1b43aa91883472acb80159b6d3df4251d4513d5cbcac2570bbe0a9dce96d9`  `cache/research/proposal-all-tests-sol62-20261130/b0-postfix-native-wait-01/native-timing.json`
- `233f52a820015aa7ac78507b7544ae108f6f1311b27824e37873aab912219b41`  `cache/research/proposal-all-tests-sol62-20261130/b0-postfix-native-wait-01/registration.json`
- `af48f0b6e10c071380112e61ca4c06b9635e45b4a8dd0b47c884f7f914ef6c58`  `cache/research/proposal-all-tests-sol62-20261130/b0-postfix-native-wait-01/worker-source.json`
- `4dc8ca8adebbaf661167d2a8623f4f28a0e8ab4b6ac6d8254a11ea3e573bd046`  `cache/research/proposal-all-tests-sol62-20261130/b0-postfix-native-wait-01/native-started.json`
- `9a271f2a916b0b6ee6cecb2426f0b3206ef074578be55d9bc94f6f3fe3ab86aa`  `cache/research/proposal-all-tests-sol62-20261130/b0-postfix-native-wait-01/native.exit`
- `fdfe6eb85029082b8e3184f2d840db5c9479c48134be41328bef81b892f1e147`  `cache/research/proposal-all-tests-sol62-20261130/b0-postfix-native-wait-01/native.stdout`
- `aa0b9fe58a039e7eb9689f555b9417db07c18d863e8719a9e89c3e86bb0b6d71`  `cache/research/proposal-all-tests-sol62-20261130/b0-postfix-native-wait-01/worker-runtime/pilot-run-2b5215a9125143b1bc6490afecc4b39b/events.sqlite`
- `8ea9e8ae0d1d6dd1df876658648fa582cb190f95c68169613ecf2ce043bb73d8`  `cache/research/proposal-all-tests-sol62-20261130/b0-postfix-native-wait-01/worker-runtime/pilot-run-2b5215a9125143b1bc6490afecc4b39b/jobs.sqlite`
- `84a20d18a631720c12993d91623e388fa50e06bdb561e1448438b0e5bf55e2df`  `cache/research/proposal-all-tests-sol62-20261130/b0-postfix-native-wait-01/case/raw_episode_v3/raw-artifacts.json`
- `654bdf6393afb4dddbd336e8d6e208a7adf7d7ca33ba738cb9051993f54f5011`  `cache/research/proposal-all-tests-sol62-20261130/b0-postfix-native-wait-01/case/raw_episode_v3/allocation-ledger.json`
- `89dc6745461ae087c3c81f290346edb8d0e2444950474ead96c565f7a0553405`  `cache/research/proposal-all-tests-sol62-20261130/b0-postfix-native-wait-01/case/raw_episode_v3/frames/acquisition-1/source-frame.json`
- `7e70b7aa217a209354775d5c0ed8bf7330a28791c4857a83feafc678a92a9ad4`  `cache/research/proposal-all-tests-sol62-20261130/b0-postfix-native-wait-01/case/raw_episode_v3/frames/acquisition-4/source-frame.json`
- `7e70b7aa217a209354775d5c0ed8bf7330a28791c4857a83feafc678a92a9ad4`  `cache/research/proposal-all-tests-sol62-20261130/b0-postfix-native-wait-01/case/raw_episode_v3/frames/acquisition-3/source-frame.json`
- `93060ffbac37e5cdd11c160db11b11a04442f78833e532fb4ad2b1b7ed960813`  `cache/research/proposal-all-tests-sol62-20261130/b0-postfix-native-wait-01/case/raw_episode_v3/frames/acquisition-2/source-frame.json`
- `3c6e57f47cbad44e3ef6cb27c038f8a528a7d7b2b1f9c4fbbb1f31dbc8ac2fde`  `cache/research/proposal-all-tests-sol62-20261130/b0-postfix-native-wait-01/case/raw_episode_v3/frames/acquisition-5/source-frame.json`
- `5fb2b120e5041e37e7ca5fe32f06c5b7c831d5ca02de890fc9af635ea1f5ef2b`  `cache/research/proposal-all-tests-sol62-20261130/b0-postfix-native-wait-01/case/policy.json`
- `e5d45bf420b98ef6500d3b2764091e1d43f53e63499018476a03c830a3320745`  `cache/research/proposal-all-tests-sol62-20261130/b0-postfix-native-wait-01/case/perturbation.json`
- `37517e5f3dc66819f61f5a7bb8ace1921282415f10551d2defa5c3eb0985b570`  `cache/research/proposal-all-tests-sol62-20261130/b0-postfix-native-wait-01/case/fault-events.json`
- `37517e5f3dc66819f61f5a7bb8ace1921282415f10551d2defa5c3eb0985b570`  `cache/research/proposal-all-tests-sol62-20261130/b0-postfix-native-wait-01/case/commands.json`
- `af48f0b6e10c071380112e61ca4c06b9635e45b4a8dd0b47c884f7f914ef6c58`  `cache/research/proposal-all-tests-sol62-20261130/b0-postfix-native-wait-01/case/pilot-worker-source.json`
- `376c785c597d64d1eeb674f1f2766b5ba655699f9d1e7dd4758a38600181a2a9`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-active-snapshot-wait-accounting-20261202/verification.public.json`
- `e0556227df7643293bf0fd9dc835b0477a3c38a539df7306d55a3ab09078ea0a`  `src/cloud_edge_robot_arm/repositories/event_autonomy/sqlite.py`
- `6285530f111e810c009b2ff2a8000872445c4deaab88a81d01ed82276621845e`  `src/cloud_edge_robot_arm/repositories/event_autonomy/visual_bootstrap.py`
- `81dd1d02e4b264adba731eec07d6921042f933b795af4e68726e29f03b7ee3e2`  `src/cloud_edge_robot_arm/research/pilot_worker.py`
- `abe6f84ff6dcfacc3ae36168db178e5819e7deb76a234b2feba41bef2b455ed4`  `src/cloud_edge_robot_arm/research/clock.py`
- `77ceeecfe3b3133c5ec36bbc3a7b60ad53b24cd35ced2cbdd8cce26b6d565c80`  `src/cloud_edge_robot_arm/vision/worker_runtime.py`
- `4eabd3bf9cdf15b3942c4a740781a95c22ea684f410853c853d0336952d7a303`  `src/cloud_edge_robot_arm/vision/raw_recorder_v3.py`
- `3926212b616503724ce59d548ab67d69454808548eb381f491d33580e7a555e9`  `src/cloud_edge_robot_arm/vision/execution.py`
- `d6e6c7a42cc57a2ef0aa2e205c6499fe84244be53c8ca91241137265d2fc69dc`  `src/cloud_edge_robot_arm/vision/runtime_binding.py`
- `498efa2b2947d70cce8e311aa57a77fbcb50a978db592f44cba8d0ac2f5aa7e0`  `src/cloud_edge_robot_arm/simulation/mujoco/backend.py`
- `d85aa6eda7c9f658f2e3bb550c44b3462ebd65e290d5c7d9b79fa30639136e2f`  `src/cloud_edge_robot_arm/simulation/mujoco/camera.py`
