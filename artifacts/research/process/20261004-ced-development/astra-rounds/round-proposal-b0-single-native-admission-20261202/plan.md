# B0 独立开发槽的实际场景与传输准入

gpt-6.2-astra · 2026-12-02

## 现状与问题

70658805b233d079b14c3e3201651e4a01e32d10 的无 HTTP 角色核验和六池 dry 已通过。活动模型 gpt-6.2-sol，实际冻结 bundle 86c2f45c8973df15fec628be9690d1bcdafe3e056c497ed011dd9292d5013874；正式120组×4仍全未执行。准入回执明确近期开发物理隔离、资源预算和单槽实际发送限额未证。本轮仅允许研究专用检查/守卫，产品、原测试、权限与正式分母保持原样。

## 来源资格

建立逐个物理摆放账本。全量六池 SceneSpec、历史排除库存、三个数据集/两旧 pilot、近期真实开发均纳入。G1 fit-a/b 追溯对应 runtime build、实际 reset、几何资产、handoffs/summary；历史 target 是动作目标，不能当方块中心。历史计划索引中本地缺失路径见下；按原 SHA 搜索原字节或绑定经验证等价原件，无法复原时明确 UNKNOWN。G3 两批 P/N 的 allocation、reset-observed、camera-setup 和 truth.geometry/physics 以及历史八个 nominal/translated 机会逐项核对。G4 两臂 initial + physics[0] 提供中心、投影半尺寸、目标区；以 fault/commands 分开登记位移后的物理状态，投影半径勿误作未旋转三轴 geom_size。S01 四份名义 role observation 有标定/状态哈希，没有完整几何，绑定原脚本真实 MuJoCoCaptureSession 默认 reset、准确的 XML/include 与 backend 覆盖。报告每条可信字段、坐标系、米制单位、时间步和实际原件 SHA；仅有 seed、组名、图像或相机不同不证明物理隔离。

## 预注册候选

固定 research.protocol.build_scene_pools 的非 OOD DatasetConfig 原参数和资产，按 datasets.rgbd.scene_sampler.sample_scene(config, seed) 从981302递增，到首个合格候选，最多10000项；每项记录拒绝源与原因。固定正常静态层、5 s B0、原正常网络日程与零运动/污染。先将每个历史来源还原到首个实际 reset 的目标世界 XY、内禀 box 三轴半尺寸、目的区位置与半尺寸；解开 XML 局部位姿、方向及后端 reset 覆盖。候选端用 compile_pilot_scene 生成真实 XML 与 PhysicalScenarioConfig，以同一几何约定解码，必要时离线静态编译/前向，无积分。对比事先按原量化精度、标定与变换误差固定的可信区间；每对至少一项实际物理坐标或尺寸区间有严格分离，保存字段、最近邻及差值。禁止凭浮点尾差、色彩、相机或落稳 z 差异放行。缺三轴记录时可用其他有依据的不相同字段证明；任何既不能排重也无可核证替代的来源即阻塞。此标准仅证明原摆放不同，不宣称统计独立。并核查组 ID。全部通过后固定唯一 case、角色、scene_hash、原场景字段与一份开发 assignment，不复用正式组。

## HTTP真实边界

RGBDPlannerAdapter._post 验证官方 Sol model/route，建立 request，先 raw REQUEST 观察和 CostLedger、网络注入，再 build_opener(ProxyHandler({}),_NoSolRedirect()).open；_get 独立建 opener。raw REQUEST 或 ledger 记账不能当实际发送。仅在一个专用进程内、正常 _RoleBoundPilotExecutor 和 worker 入口外安装共享线程安全的预算守卫。原 _post 之前只给原官方调用发一次不可重用许可，所有 planner 副本/监督线程/超时回调共享，最多2次保留、在途1，非阻塞拒绝重入。实际 opener 与更低 HTTP request 发送边界校验同一许可、POST、HTTPS api.openai.com:443/v1/chat/completions、原模型和 route；每许可每层最多一次，禁 GET/其他 opener/代理/重定向/旁路，保留原 _NoSolRedirect 与 TLS。许可覆盖响应/异常清理，失败不退款；未持有许可的迟到线程不准发送。分别报告保留/实际发送入口/有响应，关联原 REQUEST/RESPONSE 与 cost ID，不把注入丢包、拒绝或超时当已被供应商接收。单进程排他 started、禁止重启补发。

## 离线对照

用合成凭据，在真实 _post、原固定 opener、原 observer/ledger/网络注入上运行离线测试，只在最后出站层提供可控成功、异常、延迟应答，安装禁止外网的独立审计。矩阵覆盖连续2次及第三次、两个并发、超时后迟到、同许可第二发送、复制 planner/监督、错模型/端点/HTTP方法、GET、代理、重定向和注入前丢包。记录负例拒绝层、实际发送计数和最大同时在途，独立重算；任何不能约束的通路即阻塞。离线测试不使用活动密钥，不调用真实模型。验证 worker 的真实 lease、open attempt、heartbeat/CAS、角色和原生动作权限，保持 advance_physics_during_wait=True；真实 PerturbedCapture 对原清洁帧按冻结配方处理一次，保留原帧、扰动和关联。不允许伪注入授权或绕过 SafetyShield。

## 资源与时序

实跑前核对实际 CPU/GPU/renderer、内存/磁盘/锁、待用路径与 F20 计时收尾凭证及在运行进程。F20 未释放，仅做不竞争的静查。估算120 s worker 内原帧/轨迹/DB/WAL及冷读副本上界，预留至少2 GiB，运行监控实际存储、CPU/GPU/RSS、状态、墙钟，若不够则不发。一个独立 episode、120 s worker，含清理300 s，实际付费 POST≤2、并发≤1。须证实施守卫不会更改模型、网络日程和原 worker 时序语义。既有 G4/角色用量只能作估算参照，未知费用写 null。

## 真实执行与保守出口

在所有静态和离线对照通过、F20 时序环境释放后才启动一次新的正常模拟 worker。先 freeze 成本门和唯一 allocation；以原加密 service 绑定已授权的实际 GPT‑6.2 Sol，不需再次询问支付额度。真实 reset/120步 settle 后且首个 HTTP 前，以同一 episode 的不扰动只读物理证据核对已选目标与目的区实际 pose/尺寸、asset 及物理分离判据；无命令、无额外积分/传感器随机数改变。若失败即阻止付费、保留唯一槽的真实终态。仍遵守宿主执行权限。成功或失败均封存原始 wire、模型、费用账本、实际出站/响应/超时、等待期间物理推进、lease/Shield/在线验证、原始轨迹与独立物理读回。仅报告一次开发结果；不能开放正式B0、选择周期或替代 P6D/固定机会/200组离线证明。保留原件及不确定性，禁止补跑；新根因独立 Astra 轮。

## 原索引路径缺件

- `experiments/results/g1-training-endwing-execution-recipes-20261130/builds/59772a83e91693b82529b3f650a93b039f5b0f86f5616b096e202444e92e3c62/runtime-source/artifacts/research/process/20261004-ced-development/astra-rounds/round-g1-training-visual-reference-update-20261130/entry_v2.py`（旧索引 SHA256 `eaef1cac147e14aa841346ec036e535376c1ce5ce80f9e58a137db329907ffbd`）
- `experiments/results/g1-skill-handoff-20261125/physical-capture-01/fit-a/handoffs.json`（旧索引 SHA256 `0b12a725fe83a8ed08fc5c2f970ac1cb7077fc895c291cbca65889924a53d64d`）
- `experiments/results/g1-skill-handoff-20261125/physical-capture-01/fit-a/summary.json`（旧索引 SHA256 `93e9caee6621b8185710525a13e86c920da8c01ef159ce973df1b3471ca81586`）
- `experiments/results/g1-skill-handoff-20261125/physical-capture-01/fit-b/handoffs.json`（旧索引 SHA256 `089fc2aad251dc292d7ec94c221cf374e2c163d98e15afcdd106a38cb8b987fc`）
- `experiments/results/g1-skill-handoff-20261125/physical-capture-01/fit-b/summary.json`（旧索引 SHA256 `b1bcd4c2437eb1f41f6edc98b11c076afa79e5f01c43dc43cfe0be2d4c1e214a`）

## 已核对输入 SHA256

- `8352370072c3f49b1ae0fc8dba0bb9961b37c9757a20f01b7c4b95cf864cdd5e`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-sol62-selection-admission-20261201/plan.json`
- `fdf586aeb356ef40d6f0c4499b75a3c5d659e1d9037fe18b854f7d6b7eaa6604`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-admission-report-scope-20261201/check_admission.py`
- `0e4dc3631b1cc5b6de4d820a9a745d4bbb0d079cc6900db55c374d009720e14f`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-admission-local-vault-20261201/plan.json`
- `1224b0d6feb55a215a629b24fd523ea598450dd9b598ff63bfc5f3146c7f86c7`  `cache/research/proposal-all-tests-sol62-20261130/b0-admission-profile-02/verification.json`
- `287f3e66ed66970907103153f09e43a0b4681576e2e768d78ece540f48ff8bed`  `cache/research/proposal-all-tests-sol62-20261130/b0-admission-dry-02/verification.json`
- `c661274e459c55ec70c20dffd770614478c5900ed6f0dcb187f1bcf388007afb`  `cache/research/proposal-all-tests-sol62-20261130/b0-admission-dry-02/historical-source-groups.json`
- `e86ac4858fffb0040301c38a0481da7261bece6070e3531cfe9fc2e863c10618`  `cache/research/proposal-all-tests-sol62-20261130/b0-admission-dry-02/selection-dry/pools.json`
- `cc71697c12858a75105e5fd9bc4ca46438de8ec9548bfa34e902531414f18e2a`  `cache/research/proposal-all-tests-sol62-20261130/b0-admission-dry-02/derived-role-bound-assignments.json`
- `f09d4fce583327576a3017a3dc23d01e9a19791fa6e3fe547fd999d239de18df`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-g1-continuous-target-shape-20261201/plan.json`
- `ff95f26c0b183b5f2f7b0c1b8d46e72180199df140b6a7eb15afb80a7b084344`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-g1-continuous-target-shape-20261201/result.json`
- `139ad18c5d2311912edd65b3877479477a7b664b7941b90bfa125a66cc913da9`  `cache/research/proposal-all-tests-sol62-20261130/g4-pair-live-sol62-02/pair.json`
- `7081c4ace9edd1b512a6b0f6c6d532ff1fb4840bb959f16245c51bb2e78301a3`  `cache/research/proposal-all-tests-sol62-20261130/live-sol62-role-01/role-probe-report.json`
- `93982951bf6e9e2b0b0ca304af365233bcb09d42b048bdd66edab4fb9b6ec1cc`  `cache/research/proposal-all-tests-sol62-20261130/live-sol62-role-01/attempt-03/observation.json`
- `2ebf447eeb97605abedb15259afca0a83f20f2c7d686347dd423e350afbbf73c`  `cache/research/proposal-all-tests-sol62-20261130/live-sol62-role-01/attempt-02/observation.json`
- `db728c604463bc3f8980c31939f300b05ab842495553b21dfe1eebdbd2ed7ca0`  `cache/research/proposal-all-tests-sol62-20261130/live-sol62-role-01/attempt-01/observation.json`
- `189d1f353dbdf7bedb6b467b0b4c6cfd08681849bbd904b61bdf891aa33d28b8`  `cache/research/proposal-all-tests-sol62-20261130/live-sol62-role-01/attempt-00/observation.json`
- `986689a146d396b2fb70d64033d5bc25aa0e743f39137ede77d42e3258df2979`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-pytest-f20-runtime-mode-20261201/plan.json`
- `a68ccbd60201891fd7141fd511ba46a87fa46fcb7c5b304d54fb80c4874eaf15`  `cache/research/proposal-all-tests-sol62-20261130/g3-common-method-development-01/assigned/P/native/reset-observed.json`
- `37517e5f3dc66819f61f5a7bb8ace1921282415f10551d2defa5c3eb0985b570`  `cache/research/proposal-all-tests-sol62-20261130/g3-common-method-development-01/assigned/P/native/camera-setup.json`
- `8b440643abc4de5c8e746ec772e9a7c6de392c3ab4d8e855067614704ab04f43`  `cache/research/proposal-all-tests-sol62-20261130/g3-common-method-development-01/assigned/P/truth/data.json`
- `3161a48df19fc16154df76f4dfe4a6b8c5f8e5e82e01eb9aff13412f92b94ec1`  `cache/research/proposal-all-tests-sol62-20261130/g3-common-method-development-01/assigned/P/capture-seal.json`
- `0522cf9496caaedc742f4fc43d6efe9371ffa664698708ea78cb3cf20385cec8`  `cache/research/proposal-all-tests-sol62-20261130/g3-common-method-development-01/assigned/N/native/reset-observed.json`
- `37517e5f3dc66819f61f5a7bb8ace1921282415f10551d2defa5c3eb0985b570`  `cache/research/proposal-all-tests-sol62-20261130/g3-common-method-development-01/assigned/N/native/camera-setup.json`
- `4e9f1b121bcbbb220c2f9fc943de5879ea6cc53fa621297ceb3d955b7e828dff`  `cache/research/proposal-all-tests-sol62-20261130/g3-common-method-development-01/assigned/N/truth/data.json`
- `6ce52ced2beb8e7fe7ad04ccfe3f443a2fc64b61919dab71f78e138293183471`  `cache/research/proposal-all-tests-sol62-20261130/g3-common-method-development-01/assigned/N/capture-seal.json`
- `34a13aef0e090ecb1e71862926c2af5e4c1991f93bc1e9d9fe93696713d5064c`  `cache/research/proposal-all-tests-sol62-20261130/g3-translated-method-development-01/assigned/P/native/reset-observed.json`
- `469190204c3c9fedf5ad24a017443521bdbbe983325b62a0ba59391ef9f796e7`  `cache/research/proposal-all-tests-sol62-20261130/g3-translated-method-development-01/assigned/P/native/camera-setup.json`
- `c928bc6074fe9e0aa6df361663d93ba5b2e27829bbcad7b96ea60c8e29af43a0`  `cache/research/proposal-all-tests-sol62-20261130/g3-translated-method-development-01/assigned/P/truth/data.json`
- `a2d0846480cc8bce798a0e6378141bf587258a860629034d7c4d4f88d15036bd`  `cache/research/proposal-all-tests-sol62-20261130/g3-translated-method-development-01/assigned/P/capture-seal.json`
- `787f29d8bb4ce4e1488118281d6e2ae88d6651128131ce79d9e273752ad19e20`  `cache/research/proposal-all-tests-sol62-20261130/g3-translated-method-development-01/assigned/N/native/reset-observed.json`
- `3d9ddefa37505bab3fe4b86287c261cb574324e5c669f8c65229e9eeaa45e757`  `cache/research/proposal-all-tests-sol62-20261130/g3-translated-method-development-01/assigned/N/native/camera-setup.json`
- `ac2df71c0192d0e9a77d5b9f7c7dfdca86e10d3de6fc3567ce78a21da06ec94a`  `cache/research/proposal-all-tests-sol62-20261130/g3-translated-method-development-01/assigned/N/truth/data.json`
- `e676b7460b119d5cfd9039b7c273c06b874c294e17d0bad8f495002be5cf416f`  `cache/research/proposal-all-tests-sol62-20261130/g3-translated-method-development-01/assigned/N/capture-seal.json`
- `f105e0cf5a2d6125ec836ac794ba89db96a1dda8ced576fdf80d6498efdf364c`  `cache/research/proposal-all-tests-sol62-20261130/g4-pair-live-sol62-02/LOCAL/physics.json`
- `11aa836f3ab46a0a645299dd8268235670afcbe0df98a345918e3e467cdf28fe`  `cache/research/proposal-all-tests-sol62-20261130/g4-pair-live-sol62-02/LOCAL/commands.json`
- `47657a0bb73265c801460f7fbf3250f1b19d9bba61b7732e01886d8a7771fc71`  `cache/research/proposal-all-tests-sol62-20261130/g4-pair-live-sol62-02/LOCAL/faults.json`
- `0442bba5df79aa38056b0d6521f3a4f49e05c9aa390587ff65f0d2bfa003790f`  `cache/research/proposal-all-tests-sol62-20261130/g4-pair-live-sol62-02/LOCAL/initial/observation.json`
- `448e39efbeb44ebfecf44535a3adda77636f09c861b29536cf251440d1fb577a`  `cache/research/proposal-all-tests-sol62-20261130/g4-pair-live-sol62-02/FULL_REMAINING/physics.json`
- `72e49a995fae9f6ddcb3c9d1e591f43d277ef83e1ff9d73e074630accd9cd94a`  `cache/research/proposal-all-tests-sol62-20261130/g4-pair-live-sol62-02/FULL_REMAINING/commands.json`
- `47657a0bb73265c801460f7fbf3250f1b19d9bba61b7732e01886d8a7771fc71`  `cache/research/proposal-all-tests-sol62-20261130/g4-pair-live-sol62-02/FULL_REMAINING/faults.json`
- `846e04fc2e7ac967ac5ad3c0a60edbee863eb1119e039ec96208eba4085e1f98`  `cache/research/proposal-all-tests-sol62-20261130/g4-pair-live-sol62-02/FULL_REMAINING/initial/observation.json`
- `eaf4b2936b06f96bfa84b53ac713d7724f468fa3987a7596341cb947e16bfcd7`  `src/cloud_edge_robot_arm/research/protocol.py`
- `74f13e8decc791fcf05076ef5686a5cb83151b9dbad75c122f20f438f3f6bb3b`  `src/cloud_edge_robot_arm/research/pilot.py`
- `81dd1d02e4b264adba731eec07d6921042f933b795af4e68726e29f03b7ee3e2`  `src/cloud_edge_robot_arm/research/pilot_worker.py`
- `64a92563c79f0ae04c07eec974213d28676518a062c08ccfde349afba840edd9`  `src/cloud_edge_robot_arm/research/cost_ledger.py`
- `5053232556f66f4e9f0eb85aa8c26ddfc8638a4cf05b2f104ee568ac55448977`  `src/cloud_edge_robot_arm/vision/planner.py`
- `f8121afbed70cb1ed8fa182c0b5595c54e12b88989c591878ac9987d8fe7ec7b`  `src/cloud_edge_robot_arm/vision/capture.py`
- `1114e6b2de4107ae516f12f8972fcb3b6f71eae7ae5a45bf93adfeb4aa673bb8`  `src/cloud_edge_robot_arm/vision/observations.py`
- `69f2c1b7dabc0106697eb656bff67da331d4b5386433ae62b9f4f9ff094189f0`  `src/cloud_edge_robot_arm/vision/execution.py`
- `7c1ad5a70c65b5b20be6552dc04fbfbb4ce4aa5ecb39bf965ceb23dab98ccb3c`  `src/cloud_edge_robot_arm/vision/worker_runtime.py`
- `0d134caf57e32953c7f67f55855f6bd5261f8fb59820698c57c82047be448b96`  `src/cloud_edge_robot_arm/vision/role_models.py`
- `d6e6c7a42cc57a2ef0aa2e205c6499fe84244be53c8ca91241137265d2fc69dc`  `src/cloud_edge_robot_arm/vision/runtime_binding.py`
- `7c05f53e92898bf4ef5cfa62d38b08782a6620edf0cb96edf5a91ababa89e2de`  `src/cloud_edge_robot_arm/datasets/rgbd/scene_sampler.py`
- `dba68e874a0b6b128beed39a8b416449d982a6a13bd16ac8c084486788246738`  `src/cloud_edge_robot_arm/datasets/rgbd/models.py`
- `498efa2b2947d70cce8e311aa57a77fbcb50a978db592f44cba8d0ac2f5aa7e0`  `src/cloud_edge_robot_arm/simulation/mujoco/backend.py`
- `ece5dba5a710f63ba46bc99260ae768cec07c2773e7e0687bd2f55a4758f1d7b`  `src/cloud_edge_robot_arm/simulation/config.py`
- `afa2f8c3211c5f294c4e9c117bc8ee76506e10087160627100bc11b2c396beec`  `AGENTS.md`
- `7d977bf5e51cd113ecff3fc9660eac2d9cee73d09825e918ba0acad039872ccf`  `scripts/run_rgbd_pilot.py`
- `2d82d3ef391e46c5009e4bf011c840a40f3b14879361106a9c26060b9e9a2463`  `scripts/probe_rgbd_roles.py`
- `f3350dea7e4a28be9ee72b7a226d12f91df4d90ef88a6070f62e0477b304f31a`  `configs/research/ced_selection.yaml`
- `9ec3f29c9a8c60b7206a55c531b64023b893a9d006975e1efb8b50856cbd8bb8`  `configs/research/ced_roles.yaml`
- `e3eb4c6b6b6c4b98cd168aab38033713aa938f5226e2684ab4ada556542e2287`  `configs/research/ced_exclusions.yaml`
- `66a0e27047e530a141259f1d74155d404d71a4d7cae4520f7e0c87140dbe87e2`  `assets/robots/franka_panda/scene.xml`
- `183c7e64aca750a3f9f4626e29721e4676dd69ebc12c81e02a6d822f915c726c`  `docs/开题报告_集成电路工程_20261024.md`
