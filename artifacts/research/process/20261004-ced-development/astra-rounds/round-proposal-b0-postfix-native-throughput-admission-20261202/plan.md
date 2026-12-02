# B0 修复后独立原生吞吐与新角色准入

gpt-6.2-astra · 2026-12-02

## 问题与来源差异

在 ed81a77c9f27a6e092d34970b44481967ccbcfc1 对真实报告逐文件比较：云15项及边缘5项全部一致，端侧13项仅 vision/execution.py 由69f2c1b7dabc0106697eb656bff67da331d4b5386433ae62b9f4f9ff094189f0 变为3926212b616503724ce59d548ab67d69454808548eb381f491d33580e7a555e9。旧 device hash da0d277a28d7ad49152e503533071105980ffaa9ac7c4994315f6516d182a381，新派生 7a2f4dd3ee589defe994616751d480ee86aedbd55f5dee652bf6bd7ab42f56fd，旧 bundle 86c2f45c8973df15fec628be9690d1bcdafe3e056c497ed011dd9292d5013874，按相同云端快照和边缘来源派生 8ab6347fb9aca0d8f00b7eb5afa6b90a5a6249ca4d2f4e1b39e71daa47a82565。旧4次 wire 及 seed984562 的一条有效774-token响应仍证明当时的模型/协议，不能作新 bundle 的真实回执。clock.py、worker_runtime.py 另属整个 worker 的来源清单，执行前必须完整重建核验。上列新 hash 是按冻结算法推导的候选值；实际活动 profile 的版本、endpoint、生成参数、source、资产还需无 HTTP 复核。

## 最短路径与当前判断

软件两个 SQLite fixture 单次原 check_active 各23.583/23.441ms，中位约为4.167ms物理步墙钟的5.66/5.63倍，且尚未含物理积分。现有证据足以暂缓新的 B0 动作槽；它们不是所有 native 步耗时的严格下界，亦不能断言所有响应均会超过120 s。同步 WAIT 期间收到结果后仍可推进并重验；旧帧在适配器返回时已8.981971 s，超出原本地5 s，用户10 s云回复有效期是另一时钟。保持这两个原门、B0 5 s周期、120 s worker 与一比一推进。无 HTTP 源与资源复核后，按11月8日路线图工作包1的独立准入原则，标准无动作 nominal 角色刷新和无模型吞吐验证可各自推进；使用共享渲染/时序资源时串行，优先安排 nominal，不相互等待 PASS。两者均通过且具备新鲜度余量后才有新的 B0 动作机会。

## 离线准备与场景排重

固定原比较精度规则与全部历史4824项实际比较来源，补录旧槽984562 的实际reset/尺寸、之后任何新开发摆放及正式/先导/训练/故障全部互斥来源。由984563起按原 sample_scene 与 compile_pilot_scene 逐 seed 选择首个通过原几何区间分离规则者，冻结为单独的诊断 fixture；不取先前失败槽。后续若有付费机会，另选严格排重的首个后续 seed，包含本次无模型 fixture 的实际摆放，绝不共用 episode/seed/输出。先做静态 XML/资产/源完整性核验，未知即止。无模型性能运行只使用清楚标记的本地派生 current runtime binding，拿不同角色的旧回执拼接为新 role-probe 属不合格。原 API 仅在验证真实探针处要求 probe；如果无法在保持硬权限下做独立性能测量，记录 BLOCKED，不伪造正式 probe 或正在执行的 claim。

## 一次无模型 native 准入

与其他 CPU/SQLite/GPU/时钟窗口错开；独占运行、无外网、禁模型构造发送、无硬件、无技能。新临时 DB 和原 job/lease/open attempt，用原已验证的正常角色/源校验、原有 bootstrap 与现场 worker guard、真实本地 MuJoCo/顶视 RGB-D。一次复位，120步常规落稳记录另列；原生状态/尺寸匹配冻结 fixture、零命令。发 HTTP 前的时段可用独立软件探针直接持有真实登记的 plan WAIT claim，使用原 worker 的 _advance_wait_steps、每步 observer 和模拟钟；测试用无动作本地定时 future 只作为就绪信号，绝不可传入动作或驱动 plan adoption。必须证明非 local/UTC 与原槽相同、每物理步运行原 check_active（含那53项当前版本源码、真实SQLite及硬安全），不得用快速裸 backend.step 代替。设外部60 s墙钟含清理、单次复位、WAIT阶段最多240步、一次机会，已有原任务120 s的超时不可延长；更短的外部测量上限只用于及早结束诊断。遇guard拒绝立即结束，不为测量继续积分或放宽角色/时限。先冻结阈值与需要的正常入口；若现有接口做不到这些边界，只输出未准入、另轮补齐观测。

## 性能与时效判定

按单调时钟实测三个连续32步完整 WAIT 批，记录每步/每批墙钟、实际步差、原始 WAIT 记账、源核验次数、lease/epoch、动作数及相机帧实际 UTC。优先用非阻塞内存序列写入时间戳，离线落盘；另记 setup/settle。可证伪门为三个批次分别墙钟不超过32/240 s、实际步数/计数对应，要求每批能在原1:1预算内完成。第一个慢批就记录本 fixture 未获余量，停止该吞吐 fixture 与后续 B0 动作开槽；独立 nominal 角色刷新仍按自身合约执行；拒绝不等同普遍不可能。固定批只测正常被保护推进的实际吞吐。若门通过，在同一 fixture 内另以原 bounded_model_call + ExperimentClock 对无动作、0.25 s 后就绪的进程内函数检验真实 WAIT 交付；全程相同 guard/无 HTTP，记录就绪→交付与物理时间债，无超时、异常、越界或未计账。前述批次合计96步，剩余最多144步，达到总上限即停。真实延迟不可用这次0.25 s代替。再以隔离物理时钟观察的 capture→最早可发送的原始耗时、旧四次/单槽真实网络耗时和实测交付余量，分别计算5 s本地帧与10 s云回复窗口；标明是预测，二者的起点/实际检查时刻按源码分别登记。至少存在一条实际角色响应延迟情境使保守开销相加仍在两原窗口内，才具有开发尝试价值，绝不保证本次一定通过。若首次批超时，明确下一工作是分量取证/另轮优化真实guard和持久化读取，禁止改TTL、跳核验或因已有付费授权直接重发 B0 动作槽。

## 独立标准 nominal 角色刷新

现行旧角色门已因端侧 execution 指纹漂移拒绝，保留该结果。按独立角色任务立即可安排，先核对原 run_ced_pilot/RoleRuntimeBinding.validate/verify_role_probe_evidence：旧回执绑定旧device，当前正式接口没有仅替换 device 的重绑定路径。走标准 run_probe 的 S01 seed0 已有注册名义校准（它是角色探针，不占也不替代B0新候选），固定活动加密 GPT-6.2 Sol profile、cold1+warm3；最多4次实际付费 POST、单在途、无附加重试，单次沿用冻结 provider timeout，启动至停止发送的总墙钟上限120 s，超时保留未发槽，不延长预算或换模型，保留失败/未执行槽和真实报告，无动作。原探针合约本身要求至少4真实回执，不能只发一次或修改旧文件。逐请求独立校验原帧/原始wire/返回模型/用量及原时限，冷读核验 available、新 bundle、边缘/物理 acceptance=false。可先在不产生模型请求的情况下清点活动模型公开设置、原4个回执的实际 token/应用字节与量级；如已有可核验当期价目，则按输入/输出分别给本次估价并注明来源日期，无法确定价格则金额 null，不凭估算冒充账单。仅使用脱敏字段与 has_secret 布尔结果，不打印凭据/请求授权头或错误正文。独立记录原场景 reset、采集、零任务动作/技能分派及原报告 physical_acceptance=false。离线先证请求预算包含所有底层发送及关闭旁路；不允许缓存旧响应或导出密钥。若有不等价/失败或付费预算累计到顶即止。

## 单独的新B0机会及限额

仅在以上各项通过后封存实际新组及本轮新 role receipt、精确场景/资产、全部成本与性能门，有效时检查原生首帧/落稳几何；原 _RoleBoundPilotExecutor/worker、PerturbedCapture、OpenCV、SafetyShield、新真实租约、原传输双层守卫，零重试，最多一次新B0 episode、实际POST≤2且并发1；worker 120 s、含清理300 s、存储至少2GiB并核实估算足够。两类付费合计上限6 POST；使用用户现有付费授权，按工具权限执行。各阶段启动前独立冻结输出，健康失败/超时/零动作/UNKNOWN 均留存。以 wire/ledger、WAIT单调时间/UTC/原生步、业务原发布边界、在线效果及离线物理读回裁定。真实窗口用本次源时间，过期保留拒绝。上一槽984562不得重跑或改标。软件基准、无模型实测、角色能力及真实B0开发四种证据单列。

## 下游约束与结束

本轮无产品更改；计划阶段不启动任何程序试次、模型或测试。这个局部链可验证有无工作机会；正式B0选择仍需此前路线的 P7/P8/P6D 动作来源/标定与 Memory/SQLite 正常正链验收、固定机会、200组离线可恢复性证明及独立资源/统计来源。两者任一未达，正式120组×4周期的480条继续未执行。200组离线资格不同于正式G4恢复200组；合格B0后才有另120基础先导/INITIAL、METHOD后再有互斥功效先导。用户模型授权不替代实验条件；本计划外故障须保留并另立 Astra 轮。

## 输入 SHA256

- `afa2f8c3211c5f294c4e9c117bc8ee76506e10087160627100bc11b2c396beec`  `AGENTS.md`
- `7081c4ace9edd1b512a6b0f6c6d532ff1fb4840bb959f16245c51bb2e78301a3`  `cache/research/proposal-all-tests-sol62-20261130/live-sol62-role-01/role-probe-report.json`
- `addefeefb9f627ebc2e4be46e466eb7bf7d8bcb7bdcd7be5b0c7b7b1afddf37b`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-active-snapshot-wait-accounting-20261202/plan.json`
- `376c785c597d64d1eeb674f1f2766b5ba655699f9d1e7dd4758a38600181a2a9`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-active-snapshot-wait-accounting-20261202/verification.public.json`
- `f8915696aee7cdf596c3874028a07e93c34d51fe8143605614d05aec4105df29`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-active-snapshot-wait-accounting-20261202/step-report.md`
- `9f88638690f36343b5c044e86e4f027adc38226d6fc3b54c944545d93c7077a8`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-active-snapshot-wait-accounting-20261202/measure_source_check.py`
- `4d3bafd13024b295cdcf1595ddac772bca5f413b4d3bbfdca1da748edba53a97`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-single-native-admission-20261202/plan.json`
- `3d6b2c7ef921e90567c45c17531501455fee4374ecbaa3db8a4acc1ac3b54e1f`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-single-native-admission-20261202/native-run.public.json`
- `cac737118e5827da4dc1805b0bba191da1fcd360a6b9d9da7f7dae6c3d1299a9`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-single-native-admission-20261202/placement-comparison-policy.json`
- `d39ff2eeb5ad15612a65fe7225c510c5d5fef556ff01ec5d6e5abafe66c651ff`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-single-native-admission-20261202/placement-readback.public.json`
- `0f2b10522a4400a827b9aded74c6d4b8d39bc5efc7964a052b0944da592ccba4`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-single-native-admission-20261202/static-candidate.public.json`
- `64995a5170cad715a89305b4349e30db2ace3361f725439e82b197f424fb2fdc`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-single-native-admission-20261202/compare_static_placements.py`
- `986761774ef931b39ed59baf03b314102836d2b2bc276a9bc1ade538db45745b`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-single-native-admission-20261202/sol-request-budget-candidate.py`
- `6776daad38893ede5540f92b14b3d875a123788f78c055016ad3a40059001236`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-single-native-admission-20261202/run_single_native.py`
- `7446fb1af8f5a1695102662c845dfcc594b2b67f35b0bcc2953c0d8314805966`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-single-native-admission-20261202/read_single_native.py`
- `6aceb9efc826138260d5af6be06095ef3cfa82e9afde955e47978b71db20b204`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-single-native-admission-20261202/transport-offline.public.json`
- `c21353ecf6722d6f301790721e1348928cc7958af8cc9f4c19915d01dbbb750a`  `cache/research/proposal-all-tests-sol62-20261130/b0-g1-original-source-recovery-01/single-native-01/assignment.json`
- `6251ecaf2adbf7fc5daf92a8f4d4a9138b14ff21b75a2cf3788310354fd98364`  `cache/research/proposal-all-tests-sol62-20261130/b0-g1-original-source-recovery-01/single-native-01/native-reset-recheck.json`
- `a632ec779ba7cffdcd8f1a1c536f0eb32a781845aefc491c67da7cfbf8ed4295`  `cache/research/proposal-all-tests-sol62-20261130/b0-g1-original-source-recovery-01/single-native-01/source-hashes.json`
- `c6d40cab43faced7fd5796ea0742a52e8988bd5f2b4777269d05237a17b0879c`  `cache/research/proposal-all-tests-sol62-20261130/b0-g1-original-source-recovery-01/single-native-01.independent.json`
- `d6120062f8d5b45f91e805e69417962f04417b6c4212009840b47de79de6a9bb`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-single-native-worker-timeout-readback-20261202/readback.public.json`
- `9052f927904971ee95dd43b606ff98774dec0490426b6abd2b10822da1ba74c1`  `cache/research/proposal-all-tests-sol62-20261130/b0-active-snapshot-wait-accounting-01/measure-green.json`
- `0edbaa4bf17ba5ad0ece783414db202d716c1a221343e76efe99a88002846a7d`  `cache/research/proposal-all-tests-sol62-20261130/b0-active-snapshot-wait-accounting-01/measure-red.json`
- `1224b0d6feb55a215a629b24fd523ea598450dd9b598ff63bfc5f3146c7f86c7`  `cache/research/proposal-all-tests-sol62-20261130/b0-admission-profile-02/verification.json`
- `287f3e66ed66970907103153f09e43a0b4681576e2e768d78ece540f48ff8bed`  `cache/research/proposal-all-tests-sol62-20261130/b0-admission-dry-02/verification.json`
- `e86ac4858fffb0040301c38a0481da7261bece6070e3531cfe9fc2e863c10618`  `cache/research/proposal-all-tests-sol62-20261130/selection-dry/pools.json`
- `9372baf6ca172fc0c3496b2fa8e7c222cfbe9f15542fdca4d959a2ffd94d4377`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-nominal-role-reset-provenance-20261202/verification.public.json`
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
- `3926212b616503724ce59d548ab67d69454808548eb381f491d33580e7a555e9`  `src/cloud_edge_robot_arm/vision/execution.py`
- `d38cf2c6fb578aa646b3dbc2d2865d952e56c4142d8951951edd82adb82dfaf0`  `src/cloud_edge_robot_arm/vision/online_intent.py`
- `d6e6c7a42cc57a2ef0aa2e205c6499fe84244be53c8ca91241137265d2fc69dc`  `src/cloud_edge_robot_arm/vision/runtime_binding.py`
- `1a34ac6aa012cd58ab9016387310ebea044169b05b59286f4c5a8c540d3c6afc`  `src/cloud_edge_robot_arm/vision/tracking.py`
- `7d977bf5e51cd113ecff3fc9660eac2d9cee73d09825e918ba0acad039872ccf`  `scripts/run_rgbd_pilot.py`
- `9ec3f29c9a8c60b7206a55c531b64023b893a9d006975e1efb8b50856cbd8bb8`  `configs/research/ced_roles.yaml`
- `f3350dea7e4a28be9ee72b7a226d12f91df4d90ef88a6070f62e0477b304f31a`  `configs/research/ced_selection.yaml`
- `bc356e95951705e7a734431f0dfbf2a06a0aa0be310090c4fbcf328446913a99`  `src/cloud_edge_robot_arm/research/freeze_evidence.py`
- `81dd1d02e4b264adba731eec07d6921042f933b795af4e68726e29f03b7ee3e2`  `src/cloud_edge_robot_arm/research/pilot_worker.py`
- `abe6f84ff6dcfacc3ae36168db178e5819e7deb76a234b2feba41bef2b455ed4`  `src/cloud_edge_robot_arm/research/clock.py`
- `77ceeecfe3b3133c5ec36bbc3a7b60ad53b24cd35ced2cbdd8cce26b6d565c80`  `src/cloud_edge_robot_arm/vision/worker_runtime.py`
- `8c798d07e91deb051c447458b619fc6cd3377385148efaa451ba524d4133c299`  `src/cloud_edge_robot_arm/vision/request_control.py`
- `183c7e64aca750a3f9f4626e29721e4676dd69ebc12c81e02a6d822f915c726c`  `docs/开题报告_集成电路工程_20261024.md`
- `a71f8e7c98646a6a130b768c7497c6a0c1d5f569ae62e9cf398d38d3672beb05`  `docs/superpowers/plans/2026-10-22-post-opening-development-plan.md`
- `bd6033d4787ab1e2c938db43974639a1e16af734bffaa522453226ea460a1a89`  `docs/superpowers/plans/2026-11-08-proposal-roborsi-development-update.md`
