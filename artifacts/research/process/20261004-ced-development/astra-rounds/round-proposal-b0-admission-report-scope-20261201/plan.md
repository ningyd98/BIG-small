# B0 角色范围双层断言修复计划

gpt-6.2-astra · 2026-12-01

## 原始失败

首次无 HTTP 进程在原 plan.json 的84项输入核验及 verify_role_probe_evidence 返回 available 后，由 check_probe 的复合断言退出1。首次输出目录已建立且为空，未到达六池 dry 或活动配置的后续分支。保留首次日志、原脚本字节及初次目录。

## 根因与事实

生产 reader 的返回 envelope 是 ced.role-probe-reader.v1，其 scope 为 NOMINAL_PROBE_ONLY；report 是冻结原件的深复制，再重建 attempts/capture/bundle_hash。原始 report.acceptance_scope 字面值为 nominal cloud RGB-D planning probe only，原报告无顶层 scope，生产者 scripts/probe_rgbd_roles.py 也写同一描述。原始报告 SHA256 7081c4ace9edd1b512a6b0f6c6d532ff1fb4840bb959f16245c51bb2e78301a3，bundle_hash 为 86c2f45c8973df15fec628be9690d1bcdafe3e056c497ed011dd9292d5013874，与观察器常量一致。失败由观察器跨层比较两个不同约定的值引起。

## 限定修复

只改研究观察器 check_probe 的字段断言，将两个来源的契约同时精确核对：verified.schema_version == ced.role-probe-reader.v1、available is True、errors == []、scope == NOMINAL_PROBE_ONLY、physical_acceptance 和 edge_acceptance 均 is False；report.acceptance_scope == nominal cloud RGB-D planning probe only、report.bundle_hash == BUNDLE_HASH、report 的 dispatch/physical_acceptance/edge_acceptance 均 is False，4个真实尝试。严格检查不做宽松归一化、可选字段跳过或多值 fallback。保留 report 返回给原下游。可在新轮存旧脚本的原字节备份或使用新轮修正版并明确让 PLAN 指向原84项清单；不得无意将本轮观察器自身哈希当作原84项输入。

## 其他形态静查

原件的 bundle 有 cloud_snapshot、edge_provider_id/hash、device_pipeline_hash；edge_snapshot 有 request_config_hash；request_settings 有 config_version、image_size、generation_parameters；另有 device_source_hashes、edge_policy 和四条 attempts。确认这些派生引用可定位不代表当前活动 profile 绑定已通过。原 envelope 无 dispatch，须于 report 层核验。仅本轮 scope 混用获准修复；其它不匹配保存真实错误，按新根因另立计划。

## 操作与前置

以原解释器、相同仓库根和固定输入执行，不使用 python -O。先以独立只读负对照分别改变 envelope scope、原文 scope、物理标志或 bundle_hash，均须被观察器拒绝，原生产验证器和原始报告不得修改。保留 sys.addaudithook 的网络拒绝，禁止 HTTP/物理动作。两条独立命令使用全新0700目录及单独日志：check_admission.py <新dry目录>；check_admission.py <新profile目录> --active-profile-only。前者校验六池与480条未执行分配，后者通过原加密 service 仅做本地绑定、禁止发出请求；单支失败仍完成独立分支。仅记录脱敏字段、状态、退出码与 SHA，不读取或输出凭据、原始 DB 或错误正文。

## 验收边界

原84项输入、原角色报告及重建 bundle 校验一致；两层限定范围及原拒绝标志均成立。分别交付 dry 的六池、12层、120组×4、480 NOT_EXECUTED/请求0/无胜出周期，及活动模型绑定的真实通过或有据失败。无 HTTP 的角色探针复算不是新模型请求。仅在角色与 dry 两支均通过时宣称本次核验成功，缺少正式来源或资源的授权边界仍按原 B0 计划，禁止将开发机会或正式 selection 晋级。保存报告汇入阶段记录。本轮计划仅独立修复观察器，不动产品、研究政策或角色原件。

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
- `3f04a2e5ee80f806ea4597ca410af9028e0042be571f5f4cd0ece6b0c148cfb5`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-sol62-selection-admission-20261201/plan.md`
- `8352370072c3f49b1ae0fc8dba0bb9961b37c9757a20f01b7c4b95cf864cdd5e`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-sol62-selection-admission-20261201/plan.json`
- `0dc6bdd97a3d60782f694891a439966c5e9c847eebcfe6f5004d0fd2f6c3a5ec`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-sol62-selection-admission-20261201/check_admission.py`
- `db2b1716ed9f7b5f167e1f709c6ec816fd2fe389ae0ab362ba72440265a6d151`  `cache/research/proposal-all-tests-sol62-20261130/b0-admission-dry-01.txt`
