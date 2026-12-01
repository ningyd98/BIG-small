# B0 v2 选型准入与首个独立开发机会

gpt-6.2-astra · 2026-12-01

## 原始缺口与假设

ced_selection.yaml 的 role_probe=null。dry 保留 480 NOT_EXECUTED、selected_period_s=null。独立历史读回通过的四次真实 GPT‑6.2 Sol 双图请求共 3099 tokens，报告 7081c4ace9edd1b512a6b0f6c6d532ff1fb4840bb959f16245c51bb2e78301a3，角色 bundle 86c2f45c8973df15fec628be9690d1bcdafe3e056c497ed011dd9292d5013874；只证明指定来源可解析/落地。假设运行期覆盖 role_probe 和 pools_path 即可恢复模型与分配绑定；模型绑定、动作准入与资源可行性各自独立核验。

## 正式准入及授权

10月22日 Task 3→4 和11月8日工作包1→2要求 P7/P8/P6D 限定验收、来源稳定、完整正常动作正链（含 Memory/SQLite）、固定机会和 200 组离线可恢复性证明。收集对应正式接受记录、身份及 SHA；开发单例、G4 单故障双臂、两槽训练配方因生产签发公钥未登记的拒绝记录均不构成这些出口。训练签发是特定配方的限制，不能据此臆断一般 B0 禁止调用。当前材料未证明上述研究出口，正式筛选不启动。INITIAL 在合格 B0 与新基础先导之后；旧 INITIAL 全量预算阻塞不是启动单个开发机会的审批。配置 edge.dispatch=false、local_recover_enabled=false、NOT_ACCEPTED 要原样绑定，严禁放行未获授权的原生动作。允许付费的用户授权已具备。

## 无付费角色与来源核验

在无 HTTP、无物理积分环境调用 verify_role_probe_evidence(live-sol62-role-01)，复算四份原始请求、响应、像素、尺度和语义落地；记录各 slot SHA、返回模型/请求模型、实际端到端与用量，费用和纯推理时间未知写 null。用原先同一路径 SQLiteModelProfileRepository、create_secret_store(db)、ModelControlService，取活动 profile 的公开快照、enabled 和 has_secret 布尔值。在原 service 内部调用 resolve_cloud_role 构造 planner（禁止发送）；逐字段比对冻结 cloud snapshot、实际当前源码以及 edge/device 哈希和策略，组装 RoleRuntimeBinding.validate(planner)，核对 bundle.digest。只记录允许字段、配置版本/参数/图像尺寸、哈希、软件版本和 commit；不打开凭据文件或输出 key、headers、DB、密文、私有端点或任意错误正文。默认 v2 CLI 走 _EnvironmentProfileSecrets；应复用已有加密 service 注入 Python 入口，避免导出 key。任何漂移保留差异并停止依赖项，禁止改写旧角色回执。

## 分配与隔离核验

仅在新私有目录派生 config.yaml，继承 selection 所有键，role_probe 指向冻结原件，pools_path 指向已验证六池原件，其余字段逐项相等。以 _frozen_development_exclusions 和 _ced_pools 重算 ced_exclusions 的每条源、三个历史数据集、两份旧 pilot 分配；列出每源 SHA、组 ID 和跨源交集。补核角色探针及近期开发展示、G1/G3/G4 等真实使用的场景来源、seed/扰动，不能靠新组名前缀证明独立；缺失来源标未证。核对六池 120/120/120/2400/300/200（selection/foundation/power/formal/ood/recovery），组互斥，旧干运行 pool digest 180653d504596bde8062345452e946e3b655534cc6c0a81aca5f49165da88b8a。按实际 bundle 重建 120×4，新旧 role_bundle_hash 字段按实解释，每组四周期场景/seed/网络完全一致、十二层覆盖、方法分母480。只运行 execute=False 的新 dry；在禁止 HTTP 的独立进程复现 execute=True 的前置解析而不调用 run_pilot_stage 的执行循环。明确输出单独布尔项：绑定、隔离、正式来源、预算、开发可执行、正式可执行。

## 资源与成本

本轮计划读取时主机 16 个可见 CPU，卷可用 70,443,126,784 B；旧角色目录 3,405,750 B、selection dry 5,141,142 B、另一 G4 双臂运行目录 46,388,931 B，仅为参考。运行前重测磁盘/临时盘、内存、GPU/驱动/renderer、锁与 CPU 配额。串行单 worker、同一时间最多一个模型请求。单 case 超时配置120 s，480×120 s=16 h 是超时项合计，额外计入启动、落盘、超时清理与结算；六池生成不是采集。开发样本记录每项实际峰值 RSS/GPU、CPU、raw/数据库字节、网络时间、调用与 tokens。按分层成功/失败成本、独立原始文件及保留冷读副本推算 480 和另120的存储/工时/模型用量，列保守边界和可用余量；已知费用仅用可追溯账单/费率，缺费率不上报金额。完整预算不能由四次探针外推冒充实际成功路径。

## 可选单开发机会的边界

只在上述角色、隔离、原权限及单槽预算预检满足时，使用全新独立开发组（固定静态标称、原生既定 scene 生成器，seed 从 981302 起选首个与所有已用来源及六池物理身份不冲突者，保存筛选记录）、固定 B0 5 s、冻结网络日程、一次启动/零重试；该周期仅限定开发机会。复用 _RoleBoundPilotExecutor 及原 worker 正常路径，使用一个独立 assignment、独立输出和 worker DB，保留原绑定、Shield/lease/状态机。事先验证可在实际 HTTP 发送入口跨所有 planner/监督/重试/并发强制最多 2 次付费 POST、在途1，保持冻结模型和生成参数，触顶保留原始停止/未执行；若无可靠计数与强制截止则不发请求，另轮设计。最多1个 episode、120 s worker、300 s 含清理监督墙钟、私有空间预留 2 GiB 并监控；不把开发限额应用到正式比较。若原 authority 在发送前拒绝，应如实记录零调用，严禁改签、临时放权或绕过。不可用生产 selection 入口然后中途截断来制造一条开发数据。开发调用无需再询问付费授权。

## 开发读回与退出

保留预分配、开始/结算、完整私有 wire、实际响应模型、token/字节/延迟、模型和角色快照、源哈希、提示/上下文/经验版本、逐步动作/视觉帧、相关 worker DB 及 lease、物理轨迹、墙钟/模拟钟与等待时环境推进、连续安全记录、失败和超时。按现有 publish_final_costs、独立 wire/帧关联与冷读追账；记录实际 HTTP 次数与未结算，禁止据失败重跑。观察模型回复或 worker 返回不等于抓放成功：在线效果和离线物理均须证实抬升≥50 mm且≥0.5 s、目标内稳定≥1 s。单槽只报告可达/拒绝/未执行，不选周期、不并入六池。

## 完整选型与验收

正式准入满足后另行按冻结 config 使用 run_ced_pilot(stage=selection,execute=True,allow_paid=True,service=已验证实例,profile_id=实际绑定)；保留 480 个预分配，失败/停止/超时均入分母。先聚合原始证据再由 audit_ced_pilot_stage 独立核验；静态≥90%、整体≥80%、安全违规≤1%，只在合格候选中依总请求/平均墙钟/固定周期次序排名。无合格项为 NO_FEASIBLE_BASELINE，缺源或资源不足为 INCOMPLETE，不能用 CLI 返回值、声明成功或 choose_b0_period 软件诊断代替验收。独立新基础先导120、INITIAL、METHOD、功效先导和正式研究保持原顺序。计划内仅可产生阶段核验脚本/报告、私有证据和运行派生配置；不修改产品、既有测试、冻结原件或权限策略。计划外失败保留原始并进入下一 Astra 轮。

## 输入 SHA256

- `afa2f8c3211c5f294c4e9c117bc8ee76506e10087160627100bc11b2c396beec`  `AGENTS.md`
- `5aa974919b547799b7824a75d16f2dfa505a07ce347ea626981fe266d5bbbca3`  `docs/plan.md`
- `183c7e64aca750a3f9f4626e29721e4676dd69ebc12c81e02a6d822f915c726c`  `docs/开题报告_集成电路工程_20261024.md`
- `a71f8e7c98646a6a130b768c7497c6a0c1d5f569ae62e9cf398d38d3672beb05`  `docs/superpowers/plans/2026-10-22-post-opening-development-plan.md`
- `bd6033d4787ab1e2c938db43974639a1e16af734bffaa522453226ea460a1a89`  `docs/superpowers/plans/2026-11-08-proposal-roborsi-development-update.md`
- `f3350dea7e4a28be9ee72b7a226d12f91df4d90ef88a6070f62e0477b304f31a`  `configs/research/ced_selection.yaml`
- `9ec3f29c9a8c60b7206a55c531b64023b893a9d006975e1efb8b50856cbd8bb8`  `configs/research/ced_roles.yaml`
- `e3eb4c6b6b6c4b98cd168aab38033713aa938f5226e2684ab4ada556542e2287`  `configs/research/ced_exclusions.yaml`
- `7d977bf5e51cd113ecff3fc9660eac2d9cee73d09825e918ba0acad039872ccf`  `scripts/run_rgbd_pilot.py`
- `2d82d3ef391e46c5009e4bf011c840a40f3b14879361106a9c26060b9e9a2463`  `scripts/probe_rgbd_roles.py`
- `726bd915f9eff65d205c0ccc85870332736b7fa1f812b5c0ecc321bd564f8d6d`  `tests/test_ced_pilot_stages.py`
- `3e9529784447d3f04e53185f95f26145510a2b295969de236f65f757febbe51f`  `tests/test_ced_initial_freeze.py`
- `d15fa7c97848603428f43363151b28cfdacbd6fb555e471f2d0d30ca13c8f523`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-all-tests-sol62-entry-20261130/plan.md`
- `48461249b39dcd1ee9cf8d2615a994a06f0290303536270e09fe71be4c215e24`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-all-tests-sol62-entry-20261130/step-report.md`
- `aabe9f867b36dabc5e4b8fc9ab26c380118c6c7b363d6ec4dc31c9115a210b1a`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-all-tests-sol62-entry-20261130/sol62-role-probe.public.json`
- `8b8f4cd5e89dcb9f9e071ceb4c17e5395b48b83f337a416d35c9ac9ce24ba05e`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-all-tests-sol62-entry-20261130/pilot-dry-audit.public.json`
- `74f13e8decc791fcf05076ef5686a5cb83151b9dbad75c122f20f438f3f6bb3b`  `src/cloud_edge_robot_arm/research/pilot.py`
- `81dd1d02e4b264adba731eec07d6921042f933b795af4e68726e29f03b7ee3e2`  `src/cloud_edge_robot_arm/research/pilot_worker.py`
- `bc356e95951705e7a734431f0dfbf2a06a0aa0be310090c4fbcf328446913a99`  `src/cloud_edge_robot_arm/research/freeze_evidence.py`
- `aba69e8815a9e4873b6cd5b1a8fffe1cdc8c3a5004b9f498559ea6a5cada9154`  `src/cloud_edge_robot_arm/research/protocol_evidence.py`
- `64a92563c79f0ae04c07eec974213d28676518a062c08ccfde349afba840edd9`  `src/cloud_edge_robot_arm/research/cost_ledger.py`
- `0d134caf57e32953c7f67f55855f6bd5261f8fb59820698c57c82047be448b96`  `src/cloud_edge_robot_arm/vision/role_models.py`
- `d6e6c7a42cc57a2ef0aa2e205c6499fe84244be53c8ca91241137265d2fc69dc`  `src/cloud_edge_robot_arm/vision/runtime_binding.py`
- `f41ac5606e0c363df7c6af8eb556b4e6a4e59143689f01b69b960d9873a871b7`  `src/cloud_edge_robot_arm/model_control/service.py`
- `a29da1813f1c20905377f0d4b21ab2bd68ac129de676bd525665579ac00c8f6f`  `src/cloud_edge_robot_arm/model_control/sqlite_repository.py`
- `db0acaf78236766cfd091bf20f3df0a5dd348909071b74c1360b468414a172e3`  `src/cloud_edge_robot_arm/model_control/secret_store.py`
- `b0b9b9cf54062e8c852c25332c479e8baa6427fc5af213ef79e00ce4f18bacfc`  `src/cloud_edge_robot_arm/model_control/encrypted_secret_store.py`
- `a01b2eda9a37740e22ed718231052cd7f8f7ecd724a234ed4aeab3fea7ba94e3`  `cache/research/proposal-all-tests-sol62-20261130/initial-dry.txt`
- `35c04a00c6971dfe597f750de99ab0bf1e3f681958c19d60a3b59c12643b591d`  `cache/research/proposal-all-tests-sol62-20261130/live-sol62-role-01.independent.json`
- `5f7313d0858e0612220f8d50a52cf41206cc24608ebd74883dbf71f4bf3b72ec`  `cache/research/proposal-all-tests-sol62-20261130/live-sol62-role-01/roles-frozen.json`
- `7081c4ace9edd1b512a6b0f6c6d532ff1fb4840bb959f16245c51bb2e78301a3`  `cache/research/proposal-all-tests-sol62-20261130/live-sol62-role-01/role-probe-report.json`
- `b748ba83c0fd6889330285f37356825c57a04a4771ca23db1b36c4437ff782ba`  `cache/research/proposal-all-tests-sol62-20261130/live-sol62-role-01/role-probe-report.sha256`
- `92b225e17fa1a966a3ea0243ead8ac1d16284a2bd08f92345a104af8fa21b5db`  `cache/research/proposal-all-tests-sol62-20261130/live-sol62-role-01/attempt-03/valid_mask.u8`
- `a2138e65d309b1f3c5fecbfd59f327eeb216802ebac72ec52c716bab4ecae613`  `cache/research/proposal-all-tests-sol62-20261130/live-sol62-role-01/attempt-03/response.raw`
- `93982951bf6e9e2b0b0ca304af365233bcb09d42b048bdd66edab4fb9b6ec1cc`  `cache/research/proposal-all-tests-sol62-20261130/live-sol62-role-01/attempt-03/observation.json`
- `b001ba97b2853197cac9fda574a66d064e5b1ceda6de52c65a0742bf51e12333`  `cache/research/proposal-all-tests-sol62-20261130/live-sol62-role-01/attempt-03/depth.f32`
- `5daeefe6b9417b38b3e0cd27e7e96a817c1e4628b598e19802bda82e23de79fa`  `cache/research/proposal-all-tests-sol62-20261130/live-sol62-role-01/attempt-03/request.raw`
- `ed31b28d3210ce15211254a28d4dcb01c00e2b28e9634d67cf6dbdf3adfc43f2`  `cache/research/proposal-all-tests-sol62-20261130/live-sol62-role-01/attempt-03/request.json`
- `5024f5e1846f12be80f552c8b1419b0cdeac0e319c09d49916b9a727e23a5e4d`  `cache/research/proposal-all-tests-sol62-20261130/live-sol62-role-01/attempt-03/instance_geom_ids.i32`
- `aace9fa7b60d60da816b0aa9626aee6536183fae5b94e55b1041f50930f801fd`  `cache/research/proposal-all-tests-sol62-20261130/live-sol62-role-01/attempt-03/depth.png`
- `c1efbfd07be6320c50b00bc778dda415ec8a5189a28d463cf135718382d5ba43`  `cache/research/proposal-all-tests-sol62-20261130/live-sol62-role-01/attempt-03/rgb.png`
- `9d0fded0ffb4c1da5400efb436a7dd8315e53430ae6aa78e0bb25f21f5d2b7e2`  `cache/research/proposal-all-tests-sol62-20261130/live-sol62-role-01/attempt-03/response.json`
- `cf1f7c353795eb800616e950083d435bf85cbe91e0e09c6edd1b8d1f86964a03`  `cache/research/proposal-all-tests-sol62-20261130/live-sol62-role-01/attempt-03/attempt.json`
- `92b225e17fa1a966a3ea0243ead8ac1d16284a2bd08f92345a104af8fa21b5db`  `cache/research/proposal-all-tests-sol62-20261130/live-sol62-role-01/attempt-02/valid_mask.u8`
- `d4c82eab1749a196e339040d947141507dcd25f2805e055b7b76186422e9060f`  `cache/research/proposal-all-tests-sol62-20261130/live-sol62-role-01/attempt-02/response.raw`
- `2ebf447eeb97605abedb15259afca0a83f20f2c7d686347dd423e350afbbf73c`  `cache/research/proposal-all-tests-sol62-20261130/live-sol62-role-01/attempt-02/observation.json`
- `b9c9af0a7960076250e163821431e6c3560fcdb651e27e5ec4db85c9a5577e54`  `cache/research/proposal-all-tests-sol62-20261130/live-sol62-role-01/attempt-02/depth.f32`
- `08f289332ef302df74a74027f4aa5e7e092635d91dc0775b4f38dba987dc9dae`  `cache/research/proposal-all-tests-sol62-20261130/live-sol62-role-01/attempt-02/request.raw`
- `7a6360190a7a07311116d630b5b2524fde3991af1e66c6e9eef4622705afee79`  `cache/research/proposal-all-tests-sol62-20261130/live-sol62-role-01/attempt-02/request.json`
- `5024f5e1846f12be80f552c8b1419b0cdeac0e319c09d49916b9a727e23a5e4d`  `cache/research/proposal-all-tests-sol62-20261130/live-sol62-role-01/attempt-02/instance_geom_ids.i32`
- `2f593fa03e6461f1a10030e6736d95b624bc59b1ab2ec29627e53a63a212ad42`  `cache/research/proposal-all-tests-sol62-20261130/live-sol62-role-01/attempt-02/depth.png`
- `c1efbfd07be6320c50b00bc778dda415ec8a5189a28d463cf135718382d5ba43`  `cache/research/proposal-all-tests-sol62-20261130/live-sol62-role-01/attempt-02/rgb.png`
- `d8acd0a59b138b2ff57568c8e7472becbd22fc24821c464a1c8001aaf2e51ce9`  `cache/research/proposal-all-tests-sol62-20261130/live-sol62-role-01/attempt-02/response.json`
- `8bcf89d9df4905e2b5a99c58f9a3e570cef3ef3cefdcc09860f1aa0451e59044`  `cache/research/proposal-all-tests-sol62-20261130/live-sol62-role-01/attempt-02/attempt.json`
- `92b225e17fa1a966a3ea0243ead8ac1d16284a2bd08f92345a104af8fa21b5db`  `cache/research/proposal-all-tests-sol62-20261130/live-sol62-role-01/attempt-01/valid_mask.u8`
- `cd91ffa90d465d89298905d5c09fd1947f207a45162fb79f749a7bf01270ad78`  `cache/research/proposal-all-tests-sol62-20261130/live-sol62-role-01/attempt-01/response.raw`
- `db728c604463bc3f8980c31939f300b05ab842495553b21dfe1eebdbd2ed7ca0`  `cache/research/proposal-all-tests-sol62-20261130/live-sol62-role-01/attempt-01/observation.json`
- `e4ab83c3b87a905a78c563d4e13643850079444bfb56b52f04cb38fa8d966c57`  `cache/research/proposal-all-tests-sol62-20261130/live-sol62-role-01/attempt-01/depth.f32`
- `e09463f9eacc4ad0bb7ac087427f3cb1352d40ec7d25a00dc261a76d1b2a6c04`  `cache/research/proposal-all-tests-sol62-20261130/live-sol62-role-01/attempt-01/request.raw`
- `d1de75e0814b57a61bfe6988892b51f008da2dc5b4b68fc9590f39cf63f3f08d`  `cache/research/proposal-all-tests-sol62-20261130/live-sol62-role-01/attempt-01/request.json`
- `5024f5e1846f12be80f552c8b1419b0cdeac0e319c09d49916b9a727e23a5e4d`  `cache/research/proposal-all-tests-sol62-20261130/live-sol62-role-01/attempt-01/instance_geom_ids.i32`
- `3fdda46a755a1f718a46244bdf16b298dfcf86d6f4f6295c4fc8929a8a2ee16d`  `cache/research/proposal-all-tests-sol62-20261130/live-sol62-role-01/attempt-01/depth.png`
- `c1efbfd07be6320c50b00bc778dda415ec8a5189a28d463cf135718382d5ba43`  `cache/research/proposal-all-tests-sol62-20261130/live-sol62-role-01/attempt-01/rgb.png`
- `8133b222a79aa6090b1e2f53433817b54ec70dbeb0cedcc99ad38bdd47e85e8d`  `cache/research/proposal-all-tests-sol62-20261130/live-sol62-role-01/attempt-01/response.json`
- `2314faf8261202da474d5253d889efc77d11910179dc11a79bda7cb4eac815e2`  `cache/research/proposal-all-tests-sol62-20261130/live-sol62-role-01/attempt-01/attempt.json`
- `92b225e17fa1a966a3ea0243ead8ac1d16284a2bd08f92345a104af8fa21b5db`  `cache/research/proposal-all-tests-sol62-20261130/live-sol62-role-01/attempt-00/valid_mask.u8`
- `44e6a76cbcc9f3a761136847e15cb3072a56d335218393575180d8795b31eecf`  `cache/research/proposal-all-tests-sol62-20261130/live-sol62-role-01/attempt-00/response.raw`
- `189d1f353dbdf7bedb6b467b0b4c6cfd08681849bbd904b61bdf891aa33d28b8`  `cache/research/proposal-all-tests-sol62-20261130/live-sol62-role-01/attempt-00/observation.json`
- `3ee34e372197a9631b42c547a1ce245904e2cca5d4ce5a3d7ca3772336fc6e3d`  `cache/research/proposal-all-tests-sol62-20261130/live-sol62-role-01/attempt-00/depth.f32`
- `2bba1de94451900a37835a8e3aefc34abc74a47127cf506f4f8c5e2263c0aeb7`  `cache/research/proposal-all-tests-sol62-20261130/live-sol62-role-01/attempt-00/request.raw`
- `270d92e3a9e5c36334523984b9da24c5c41eb86e015eaea797de343daf55cf72`  `cache/research/proposal-all-tests-sol62-20261130/live-sol62-role-01/attempt-00/request.json`
- `5024f5e1846f12be80f552c8b1419b0cdeac0e319c09d49916b9a727e23a5e4d`  `cache/research/proposal-all-tests-sol62-20261130/live-sol62-role-01/attempt-00/instance_geom_ids.i32`
- `e18ef0f30655fe2e9f8474691fe6a8eaff6ede29019e86a2e5f35496f3f82c29`  `cache/research/proposal-all-tests-sol62-20261130/live-sol62-role-01/attempt-00/depth.png`
- `c1efbfd07be6320c50b00bc778dda415ec8a5189a28d463cf135718382d5ba43`  `cache/research/proposal-all-tests-sol62-20261130/live-sol62-role-01/attempt-00/rgb.png`
- `d589c8daa54fbc59db1e33789d0b5a7b19ae904dfb5fd82a0e34d70d0f5fe522`  `cache/research/proposal-all-tests-sol62-20261130/live-sol62-role-01/attempt-00/response.json`
- `2710c2b7813fe194cb44d2bfdd4c20883ddb88c00fce296d809e30de96a31f13`  `cache/research/proposal-all-tests-sol62-20261130/live-sol62-role-01/attempt-00/attempt.json`
- `17908a2e3dbead3c6353434fa0a453f6556f743796584d9b8f240a57db8a103f`  `cache/research/proposal-all-tests-sol62-20261130/selection-dry/assignments.json`
- `1f66ed025c69e461fed9df70ce82bee2ce940fdb58a251b2495b6d4d6e87db0c`  `cache/research/proposal-all-tests-sol62-20261130/selection-dry/results.json`
- `e86ac4858fffb0040301c38a0481da7261bece6070e3531cfe9fc2e863c10618`  `cache/research/proposal-all-tests-sol62-20261130/selection-dry/pools.json`
- `6228fe36797a0a7a9e54e25774862c11d62e93e35dd36a643d3fd4b18adda45b`  `cache/research/proposal-all-tests-sol62-20261130/selection-dry/selection-rule.json`
- `07eb82c9fd18fd03fefcf0d23c2ae3273088324d3f1418c4b5c8c386ff262812`  `cache/research/proposal-all-tests-sol62-20261130/selection-dry/summary.json`
- `f3350dea7e4a28be9ee72b7a226d12f91df4d90ef88a6070f62e0477b304f31a`  `cache/research/proposal-all-tests-sol62-20261130/selection-dry/config.yaml`
- `5292e37d34c1212aa4cb4434f218580ded9052240d50ac5186dce6593c116418`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-g1-worker-authority-receipt-20261201/step-report.md`
- `12043f670947ea09b6e2f9e04d4247a2c5f7402ec976f5d554594dc330aa66a7`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-g4-paired-development-20261201/step-report.md`
