# B0 逐案来源发布与正式审计

基线 `e405642e715c56438a40679d8f0bb19ced11315a`。

## 入口归属

984585 direct executor 的首拒为 assignment.json，stage audit 首拒为 summary.json，v3 _trace 报 reset-terminal contract missing。实际 run_pilot_stage 在 executor 前写 assignment，随后写 case-result；run_ced_pilot 在 publish_final_costs 后重发逐案行及 results。完整工厂的结构断点是 _audit_ced_case 固定读取 context.json/v2。984585 可读 391 个积分及对应控制，尾控制392未用、五采集、两保护命令、零技能、目标区外、MODEL_REQUEST_FAILED。旧原件不补写。

## 第一项可合并交付

在 research/pilot.py 提取每案 assignment 写入与最终行发布的既有逻辑，让完整 stage 和隔离单例使用同一写法、时序、异常与序列化。在 scripts/run_rgbd_pilot.py 全部 ledgers 结算且结果表落盘后，由新 case_source 模块发布显式版本 ced.pilot-case-source.v1。逐案绑定完整 assignment 摘要、最终行精确字节、role bundle、policy、episode、源清单、job/run/attempt/lease/worker、原图或部分图及 hashes、费用/wire、终态及缺证原因。共享 worker-runtime 必须一致封存、按精确 owner/episode 分案；在库未闭合时保留 pending。原子发表，重复同字节幂等，异字节拒覆盖。允许第一提交仅交付可验证 source coverage、正式结果 unavailable。

## 审计分派

freeze_evidence._audit_ced_case 先保留共同 assignment、REAL_RUNTIME 和 settled row 验证。按明确的案级契约版本分派；无新声明走原 v2，新声明损坏或未知不得回退。独立 inspect_case_source 只读重算完整归属与覆盖；第一提交对部分来源明确拒正式验收。preplan v1 原 eligibility 只允许 development；不拿单侧件编造 v2、不以目录空推断未采用、不自动准入 UNBOUND/INCOMPLETE。

## 解锁完整物理来源

下一提交在 owner 建立后、reset 前预登记 B0 版本源。复用 recorder 的真实 RESET、ACTUATOR_PRE、PHYSICS_POST、接受 COMMAND、原采集和结束状态；按 operation/目的/步/场景/episode 联接全部单调区间及终态同一步 latch，不额外积分或延迟停机。无采用须独立核 SQLite/bootstrap/plan/dispatch 无采用及保护终态；采用须有真实提交和原动作区间、前后视觉/时钟。可复用 v4 验证核心；G3 CAPTURE_ONLY 标识不能代替 B0 所有权。原 v2 全部约束须有逐项测试，包括 reset、120步 settle 后评价起点、actuator/未用尾控制、每步 physical-evidence/稳定性及安全重算、实际策略/指令、帧 checksum、真实角色请求图像和原始字节、每笔响应与费用、wall duration、在线完成与物理成功的合取。完整 case 资格仅在全部证据成立后接回原 stage。

## 软件 RED/GREEN

测试完整 stage 的 assignment 在 executor 调用时已经存在及结算前后行的区别，用真实 builder 和显式 SOFTWARE_ONLY 夹具证明现行缺少新契约。另用生产格式和隔离 SQLite 真 owner 测 no-plan/采用、取消、迟回、错 role/attempt、同库跨案交换、丢步/错控制、修改终态、费用未结、路径逃逸、声明损坏、legacy v2 正反和混合版本。stage_source_paths 归档新读取/采集模块，按代核对源码。重跑 test_ced_pilot_stages、test_pilot_preplan_originals 与新契约测试，两独立冷进程验证跨行绑定与原件哈希。

## 一笔真实 Sol 开发验证

本机正常入口先通过正负控和安全终态。预注册一个未用、几何排重的开发案例，使用同一逐案写入/结算函数、_RoleBoundPilotExecutor、共享账本与真实 transport；不能启动整套 selection 作单例。核实际 15/5/13 指纹、活动加密 profile、固定模型和端点、批准的出站预览。若角色源变更，先独立正常 1 cold + 3 warm 再认证，最多四个 POST、在途一、无重试。已有同代有效则直接复核。单例限一次真正 PLANNER POST、无重试，额外请求需另行准入；保留原 10s 云、5s 本地、1:1 WAIT 及120s worker。资源吞吐或新鲜度不足时封存真实失败，不推断采用。逐笔保存请求响应 SHA/字节、费用来源、tokens、真实时序及结算，费率未知标未知。两次独立冷读；本次计划没有发起调用。

## 正式门

正式 selection 固定六池排除、120组配对 0.5/1/2/5 秒共480案、12层、共享运行的逐案 owner 与实际账本；所有分配、失败、缺证及费用必须可还原。foundation 仍依赖相同 pools/role 的已接受 selection；power 保持独立 INITIAL/方法资格。新单例、旧 984583/984585 与 G3 来源均不回填分母。新根因、来源漂移、真实资源或权限不足时停相关阶段。

## 元数据与发送边界

三次独立元数据对照保留原审计器，分别实拒缺 assignment.json、case-result.json、context.json。固定 984585 的应用层发送一笔 30461 B；_post 在 NetworkInjector.begin 前已登记 CostLedger.sent_at，真实 provider POST 为零。单独核应用序列化/注入链路字节与实际 provider POST、响应及收费凭证；sent_at 不能推出远端接收或计费。控制覆盖注入前取消、注入后未出站、HTTP 无响应、真实应答各状态。

## 输入 SHA256

- `7d977bf5e51cd113ecff3fc9660eac2d9cee73d09825e918ba0acad039872ccf`  `/tmp/bigsmall-b0-preplan-evidence.0dUAtx/isolated/scripts/run_rgbd_pilot.py`
- `2d82d3ef391e46c5009e4bf011c840a40f3b14879361106a9c26060b9e9a2463`  `/tmp/bigsmall-b0-preplan-evidence.0dUAtx/isolated/scripts/probe_rgbd_roles.py`
- `74f13e8decc791fcf05076ef5686a5cb83151b9dbad75c122f20f438f3f6bb3b`  `/tmp/bigsmall-b0-preplan-evidence.0dUAtx/isolated/src/cloud_edge_robot_arm/research/pilot.py`
- `8a8ba65680c129eb85675f8839b6b986e43f358378bc7612780e84c22d028115`  `/tmp/bigsmall-b0-preplan-evidence.0dUAtx/isolated/src/cloud_edge_robot_arm/research/pilot_worker.py`
- `bc356e95951705e7a734431f0dfbf2a06a0aa0be310090c4fbcf328446913a99`  `/tmp/bigsmall-b0-preplan-evidence.0dUAtx/isolated/src/cloud_edge_robot_arm/research/freeze_evidence.py`
- `aba69e8815a9e4873b6cd5b1a8fffe1cdc8c3a5004b9f498559ea6a5cada9154`  `/tmp/bigsmall-b0-preplan-evidence.0dUAtx/isolated/src/cloud_edge_robot_arm/research/protocol_evidence.py`
- `716c8cdc18e1da9fe456d3d65cce23d374e0f38052b03aa9dc8f0b8324d05bf0`  `/tmp/bigsmall-b0-preplan-evidence.0dUAtx/isolated/src/cloud_edge_robot_arm/vision/raw_recorder_v3.py`
- `c1572023c77c0bc7ca5fb6553b2fb8d6084ebe4f879fa29b52be05541f0cc4cf`  `/tmp/bigsmall-b0-preplan-evidence.0dUAtx/isolated/src/cloud_edge_robot_arm/research/pilot_preplan_originals.py`
- `474edd2f17ab644565710beaadfd9e4fd6cfa519f7ce4762637fbbc42e496332`  `/tmp/bigsmall-b0-preplan-evidence.0dUAtx/isolated/src/cloud_edge_robot_arm/research/raw_episode_v3.py`
- `0643bb7e110431d3e023acb21d08583e48b8b25defe0c1e4402be9424ac4b770`  `/tmp/bigsmall-b0-preplan-evidence.0dUAtx/isolated/src/cloud_edge_robot_arm/research/raw_episode_v4.py`
- `2078ecc15abe49de6d01e099d5904a41e88154ab2930110d55ebb7d9ce36354b`  `/tmp/bigsmall-b0-preplan-evidence.0dUAtx/isolated/src/cloud_edge_robot_arm/research/workbench_v4_terminal.py`
- `726bd915f9eff65d205c0ccc85870332736b7fa1f812b5c0ecc321bd564f8d6d`  `/tmp/bigsmall-b0-preplan-evidence.0dUAtx/isolated/tests/test_ced_pilot_stages.py`
- `81c0e169685fb188f67334df206ad56342ed981b66e96b5dd0e63537baeeaf9e`  `/tmp/bigsmall-b0-preplan-evidence.0dUAtx/isolated/tests/test_pilot_preplan_originals.py`
- `f3350dea7e4a28be9ee72b7a226d12f91df4d90ef88a6070f62e0477b304f31a`  `/tmp/bigsmall-b0-preplan-evidence.0dUAtx/isolated/configs/research/ced_selection.yaml`
- `b9d4821b427ddb0a528396d4385fe836b23f0efc355b8b05915928fec4ab8694`  `/tmp/bigsmall-b0-admission-contrast.pW6Hy3/entry.stdout`
- `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855`  `/tmp/bigsmall-b0-admission-contrast.pW6Hy3/entry.stderr`
- `d7a4a3902b3ba2294de39db02596b0d2a941123892bbf442bf97599faf3ef86b`  `cache/research/proposal-all-tests-sol62-20261130/b0-preplan-original-physics-20261205/native/worker/case/preplan-original-physics-v1/partial.json`
- `fab71bef8703f3dc12fd9cf34538bed2f4b6a105c29c3371b59d74ff3b3e84ae`  `cache/research/proposal-all-tests-sol62-20261130/b0-preplan-original-physics-20261205/native/worker/case/preplan-original-physics-v1/registration.json`
- `c53c94fa27b5afa37714ac521a1ca70b29200aaef6ea4b3ee51b27a784a646bd`  `cache/research/proposal-all-tests-sol62-20261130/b0-preplan-original-physics-20261205/native/worker/case/preplan-original-physics-v1/manifest.json`
- `cfff0f95dae0133ca8f0e8494cb4ace1aa9364ec54989bfec858b881834dbe6b`  `cache/research/proposal-all-tests-sol62-20261130/b0-preplan-original-physics-20261205/native/worker/case/preplan-original-physics-v1/terminal.json`
- `0b06fb74b3cfc022915ab781b9d14b50900cba5b3e42de621eab864f72105883`  `cache/research/proposal-all-tests-sol62-20261130/b0-preplan-original-physics-20261205/native/worker/case/preplan-original-physics-v1/operations.jsonl`
- `5236247f2a8f0a808c0f53b70bc2a3aa093485988ec7c6f38eb6f23dd4069b4c`  `cache/research/proposal-all-tests-sol62-20261130/b0-preplan-original-physics-20261205/native/worker/case/raw_episode_v3/raw-artifacts.json`
- `e93e1617f8754566bf47327dac4ffb242b99f8e678f5d56131e934618f23b3fc`  `cache/research/proposal-all-tests-sol62-20261130/b0-preplan-original-physics-20261205/native/worker/case/raw_episode_v3/allocation-ledger.json`
- `a3d9be9029e2a90f8280050e5d0fbd648f9070f18570c326112da712143f5a82`  `cache/research/proposal-all-tests-sol62-20261130/b0-preplan-original-physics-20261205/native/worker/case/wire-index.json`
- `47eb7a132cf68f2821e3f696cf4a98a8590271db632d9223771dbf7b32b8e158`  `cache/research/proposal-all-tests-sol62-20261130/b0-preplan-original-physics-20261205/native/worker/case/costs.json`
- `6ab3abcc1fd5e3c5e06f513f32cd448ed121ef0ea8ecbceab762e40a5c9dcabd`  `cache/research/proposal-all-tests-sol62-20261130/b0-preplan-original-physics-20261205/native/worker/case/pilot-worker-source.json`
- `57a1ac05be2d14ebbf030102e5c72365d84047d4cc19dabdee9fe192ad94d92d`  `cache/research/proposal-all-tests-sol62-20261130/b0-preplan-original-physics-20261205/native/worker/case/episode.json`
- `cbfc75377bc591f9df95ad8bbd96d0096cf992fcbb35d5ee9fc224798771674b`  `cache/research/proposal-all-tests-sol62-20261130/b0-preplan-original-physics-20261205/native/worker/case/physical-evidence.json`
- `32c1c9522f96871d093a68b6721e68067d5be832275662242e0b33ed86acba75`  `cache/research/proposal-all-tests-sol62-20261130/b0-preplan-original-physics-20261205/native/worker/case/physical-outcome.json`
- `db5a7a509969698f7b209fe21e48f6759669385d332ca7c04ce9acec934339d0`  `cache/research/proposal-all-tests-sol62-20261130/b0-preplan-original-physics-20261205/native/worker/case/policy.json`
- `1f958e58feed0cabb74c245a3c821d78ab9c4239093cbb6e6813e89beecaed3c`  `cache/research/proposal-all-tests-sol62-20261130/b0-preplan-original-physics-20261205/native/worker-preflight-a.json`
- `1f958e58feed0cabb74c245a3c821d78ab9c4239093cbb6e6813e89beecaed3c`  `cache/research/proposal-all-tests-sol62-20261130/b0-preplan-original-physics-20261205/native/worker-preflight-b.json`
- `5be5a10cbfe5f2035771410e0020c49beafb2247eb787ac9ce5cc524bf75be97`  `cache/research/proposal-all-tests-sol62-20261130/b0-preplan-original-physics-20261205/native/worker.claim.json`
- `9a271f2a916b0b6ee6cecb2426f0b3206ef074578be55d9bc94f6f3fe3ab86aa`  `cache/research/proposal-all-tests-sol62-20261130/b0-preplan-original-physics-20261205/native/run.exit`
- `94de3db6fc8ed96fd34fc575acdfa5b469f59fb97ab3c97b7a05a8032ee8ad7b`  `cache/research/proposal-all-tests-sol62-20261130/g3-workbench-v4-live-sol62-20261205/readback/verified-a.json`
- `94de3db6fc8ed96fd34fc575acdfa5b469f59fb97ab3c97b7a05a8032ee8ad7b`  `cache/research/proposal-all-tests-sol62-20261130/g3-workbench-v4-live-sol62-20261205/readback/verified-b.json`
- `a5a61a13b8d7c917eb2885e0228d0c197e7fd0043eb0e20d10839298b624285a`  `cache/research/proposal-all-tests-sol62-20261130/plan-wait-sol62-worker-984583/verification.json`
- `0663bf2029b1e2b1959db5b37128f2da8cc9f7944f3023b9a635dd451374f743`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-preplan-original-physics-20261205/plan.json`
- `78357b49c7d0bb01da7b380a25cdbe818364daf9c780c4e9ae7cdf731efb7483`  `/tmp/bigsmall-b0-admission-contrast.pW6Hy3/metadata-contrast.stdout`
