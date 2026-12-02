# 当前 nominal 辅助账本读回复核

gpt-6.2-astra · 2026-12-02

## 已完成实测与首个失败

当前 nominal 报告 PASS，标准 verify_role_probe_evidence 已独立确认 available=true，bundle=8ab6347fb9aca0d8f00b7eb5afa6b90a5a6249ca4d2f4e1b39e71daa47a82565。4个实际 HTTP POST，最大在途1，零任务命令、零物理积分。辅助 read_nominal_role.py 首次读取 attempt-00/costs.json 时 FileNotFoundError；固定 supervisor/auxiliary-reader-first-failure.json 及旧脚本，辅助报告仍待补齐。源角色状态不因辅助读回失败而变化。

## 根因与修改边界

scripts/probe_rgbd_roles.py::_attempt 在每份 attempt.json 写 cost_ledger；freeze_evidence.py 的原读取器遵循该契约。四个 attempt-00 至 03 原件均含 cost_ledger.requests 与 summary。辅助读取器误套用 B0 case 的独立 costs.json 布局。仅更正现有辅助 reader 的账本来源与对应字段校验；保留原脚本哈希和失败，严禁新建假的 costs.json 或回写任何原件，不动产品、标准验证器、模型、付款或研究门槛。

## 实现与验收

严格按各槽固定路径读 attempt.json，核对 index/phase、wire SHA、报告同槽的 cost_ledger 及完整 summary；每槽恰好一份 SUCCESS 请求、请求 ID 跨槽唯一、发送/接收字节等于两份 raw 长度与 attempt 已存字段、transport permit 身份匹配。用原 response.raw 读取真实模型与 usage，保留金额 null；核验四帧与同槽 capture、零命令/步、无 edge/physical/formal credit，使用现有标准 verifier 读 raw 及 bundle。不得退回其他源、默认填0或略过缺失账本；其它计划外缺口保留原失败并另轮。

## 双冷读与后续边界

两个全新独立进程分别以相同冻结原件输入、不同新输出执行辅助 reader；禁止网络/模型/渲染，保存 argv、exit、输出 SHA 并验证同一报告逐字一致，核对原输入哈希前后不变。仅此两次离线冷读，无 API 重试或角色重采。若后续运行已授权的无模型32步 fixture，另用私有同级根目录 b0-postfix-native-throughput-01，预先确认尚不存在；原 probe、supervisor 及两份冷读文件留在独立命名空间，场景排重、资源与时序沿用原计划。

## 输入 SHA256

- `afa2f8c3211c5f294c4e9c117bc8ee76506e10087160627100bc11b2c396beec`  `AGENTS.md`
- `a17e0be7f22729eef7272a6f82fb7e9009a3dedd84bd5984852b6ecb1762995d`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-postfix-native-throughput-admission-20261202/plan.json`
- `e322093c3aec591a4ac728a9c1a772e415d1999cd07f4edbfed43e625ce316a8`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-postfix-native-throughput-admission-20261202/read_nominal_role.py`
- `d4e87cc42f74c5f8456632e086045935ffd498fb148d6ceec4a4b8a934d719b7`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-postfix-native-throughput-admission-20261202/run_nominal_role.py`
- `2d82d3ef391e46c5009e4bf011c840a40f3b14879361106a9c26060b9e9a2463`  `scripts/probe_rgbd_roles.py`
- `bc356e95951705e7a734431f0dfbf2a06a0aa0be310090c4fbcf328446913a99`  `src/cloud_edge_robot_arm/research/freeze_evidence.py`
- `9a271f2a916b0b6ee6cecb2426f0b3206ef074578be55d9bc94f6f3fe3ab86aa`  `cache/research/proposal-all-tests-sol62-20261130/live-sol62-role-postfix-01.exit`
- `0833384a6c93ca719568f438e1e561579d7a162c0706b9f513b6694c3d91e33e`  `cache/research/proposal-all-tests-sol62-20261130/live-sol62-role-postfix-01.stdout`
- `8ece4336663e9dcea6d103780309d936e786e46a9e62adf98b6fd19c62b1cdb0`  `cache/research/proposal-all-tests-sol62-20261130/live-sol62-role-postfix-01/supervisor/auxiliary-reader-first-failure.json`
- `d21b2b177aa9fc5ace8d1a46fc3d493ea56b8438b4246b6947a820014b0d9cbc`  `cache/research/proposal-all-tests-sol62-20261130/live-sol62-role-postfix-01/supervisor/started.json`
- `6b7b720233bd6c8968a9ba9e00d850c467d90b119cf0db3a776deed17381d3d1`  `cache/research/proposal-all-tests-sol62-20261130/live-sol62-role-postfix-01/supervisor/capture.jsonl`
- `fd344ae9b5ea7e6b5dc4627bef482000c5f54a0e7e60092c88b83a4c8e6b9f3f`  `cache/research/proposal-all-tests-sol62-20261130/live-sol62-role-postfix-01/supervisor/transport.jsonl`
- `acdac5f12981ede4f96ada8adeccac65946fddeba7bda1566c97e93f94e0da87`  `cache/research/proposal-all-tests-sol62-20261130/live-sol62-role-postfix-01/supervisor/transport-terminal.json`
- `527718920db1bdc20065161d08476d180503cd2292b6cdf8e1af7fe111899d3f`  `cache/research/proposal-all-tests-sol62-20261130/live-sol62-role-postfix-01/probe/roles-frozen.json`
- `0920e0b726774cd78d5e1e67f4c3d9c3f126f9be7ba74fa0a952f3889d9e37ec`  `cache/research/proposal-all-tests-sol62-20261130/live-sol62-role-postfix-01/probe/role-probe-report.json`
- `c39116534b86b0286fda4e2b800ce9062f2743e62394c32e7480005c60cf8ed6`  `cache/research/proposal-all-tests-sol62-20261130/live-sol62-role-postfix-01/probe/role-probe-report.sha256`
- `92b225e17fa1a966a3ea0243ead8ac1d16284a2bd08f92345a104af8fa21b5db`  `cache/research/proposal-all-tests-sol62-20261130/live-sol62-role-postfix-01/probe/attempt-03/valid_mask.u8`
- `3a3f8754e5db3a44e816723a42c49fdd835e5ebde19f5ca8ca30caa640213a03`  `cache/research/proposal-all-tests-sol62-20261130/live-sol62-role-postfix-01/probe/attempt-03/response.raw`
- `32ab68af2b139a08fb1095fac284aab263aa73d2912742c40445c456ee491eae`  `cache/research/proposal-all-tests-sol62-20261130/live-sol62-role-postfix-01/probe/attempt-03/observation.json`
- `b001ba97b2853197cac9fda574a66d064e5b1ceda6de52c65a0742bf51e12333`  `cache/research/proposal-all-tests-sol62-20261130/live-sol62-role-postfix-01/probe/attempt-03/depth.f32`
- `5daeefe6b9417b38b3e0cd27e7e96a817c1e4628b598e19802bda82e23de79fa`  `cache/research/proposal-all-tests-sol62-20261130/live-sol62-role-postfix-01/probe/attempt-03/request.raw`
- `ed31b28d3210ce15211254a28d4dcb01c00e2b28e9634d67cf6dbdf3adfc43f2`  `cache/research/proposal-all-tests-sol62-20261130/live-sol62-role-postfix-01/probe/attempt-03/request.json`
- `5024f5e1846f12be80f552c8b1419b0cdeac0e319c09d49916b9a727e23a5e4d`  `cache/research/proposal-all-tests-sol62-20261130/live-sol62-role-postfix-01/probe/attempt-03/instance_geom_ids.i32`
- `aace9fa7b60d60da816b0aa9626aee6536183fae5b94e55b1041f50930f801fd`  `cache/research/proposal-all-tests-sol62-20261130/live-sol62-role-postfix-01/probe/attempt-03/depth.png`
- `c1efbfd07be6320c50b00bc778dda415ec8a5189a28d463cf135718382d5ba43`  `cache/research/proposal-all-tests-sol62-20261130/live-sol62-role-postfix-01/probe/attempt-03/rgb.png`
- `b9d0ec487a7416503ad22e9a3b05c73f62f10a10a256dfe0da87835cad2e1ebd`  `cache/research/proposal-all-tests-sol62-20261130/live-sol62-role-postfix-01/probe/attempt-03/response.json`
- `fe88601137c32e17992a54725f4f4e815b3236b114e49ad40f38a653538ab84d`  `cache/research/proposal-all-tests-sol62-20261130/live-sol62-role-postfix-01/probe/attempt-03/attempt.json`
- `92b225e17fa1a966a3ea0243ead8ac1d16284a2bd08f92345a104af8fa21b5db`  `cache/research/proposal-all-tests-sol62-20261130/live-sol62-role-postfix-01/probe/attempt-02/valid_mask.u8`
- `7ba91c16e4569aff5baa185be152762dbcba87a4c9eab6efa85b6dcb350b9c9c`  `cache/research/proposal-all-tests-sol62-20261130/live-sol62-role-postfix-01/probe/attempt-02/response.raw`
- `a5dca606f612cb4b9af9ad77c5e065d9525b6114bd503b73dcf43e0679a6a8b3`  `cache/research/proposal-all-tests-sol62-20261130/live-sol62-role-postfix-01/probe/attempt-02/observation.json`
- `b9c9af0a7960076250e163821431e6c3560fcdb651e27e5ec4db85c9a5577e54`  `cache/research/proposal-all-tests-sol62-20261130/live-sol62-role-postfix-01/probe/attempt-02/depth.f32`
- `08f289332ef302df74a74027f4aa5e7e092635d91dc0775b4f38dba987dc9dae`  `cache/research/proposal-all-tests-sol62-20261130/live-sol62-role-postfix-01/probe/attempt-02/request.raw`
- `7a6360190a7a07311116d630b5b2524fde3991af1e66c6e9eef4622705afee79`  `cache/research/proposal-all-tests-sol62-20261130/live-sol62-role-postfix-01/probe/attempt-02/request.json`
- `5024f5e1846f12be80f552c8b1419b0cdeac0e319c09d49916b9a727e23a5e4d`  `cache/research/proposal-all-tests-sol62-20261130/live-sol62-role-postfix-01/probe/attempt-02/instance_geom_ids.i32`
- `2f593fa03e6461f1a10030e6736d95b624bc59b1ab2ec29627e53a63a212ad42`  `cache/research/proposal-all-tests-sol62-20261130/live-sol62-role-postfix-01/probe/attempt-02/depth.png`
- `c1efbfd07be6320c50b00bc778dda415ec8a5189a28d463cf135718382d5ba43`  `cache/research/proposal-all-tests-sol62-20261130/live-sol62-role-postfix-01/probe/attempt-02/rgb.png`
- `cb4bac01d122c2987e297c424763ffda1dbab26522341eb731ad1921af9e25dc`  `cache/research/proposal-all-tests-sol62-20261130/live-sol62-role-postfix-01/probe/attempt-02/response.json`
- `c14c037d2df2a2ae8abfce8561f9ea9ccdebfd0e5d4cc295b0aa74643451fa7d`  `cache/research/proposal-all-tests-sol62-20261130/live-sol62-role-postfix-01/probe/attempt-02/attempt.json`
- `92b225e17fa1a966a3ea0243ead8ac1d16284a2bd08f92345a104af8fa21b5db`  `cache/research/proposal-all-tests-sol62-20261130/live-sol62-role-postfix-01/probe/attempt-01/valid_mask.u8`
- `b9a299321226fc0d30f367228cdcf3263abace63f00706c5701e630e98659d21`  `cache/research/proposal-all-tests-sol62-20261130/live-sol62-role-postfix-01/probe/attempt-01/response.raw`
- `3e97004df1d021fdb7d51e67e388c81b5251651acbfb4f31f3d7d7678d73a8a6`  `cache/research/proposal-all-tests-sol62-20261130/live-sol62-role-postfix-01/probe/attempt-01/observation.json`
- `e4ab83c3b87a905a78c563d4e13643850079444bfb56b52f04cb38fa8d966c57`  `cache/research/proposal-all-tests-sol62-20261130/live-sol62-role-postfix-01/probe/attempt-01/depth.f32`
- `e09463f9eacc4ad0bb7ac087427f3cb1352d40ec7d25a00dc261a76d1b2a6c04`  `cache/research/proposal-all-tests-sol62-20261130/live-sol62-role-postfix-01/probe/attempt-01/request.raw`
- `d1de75e0814b57a61bfe6988892b51f008da2dc5b4b68fc9590f39cf63f3f08d`  `cache/research/proposal-all-tests-sol62-20261130/live-sol62-role-postfix-01/probe/attempt-01/request.json`
- `5024f5e1846f12be80f552c8b1419b0cdeac0e319c09d49916b9a727e23a5e4d`  `cache/research/proposal-all-tests-sol62-20261130/live-sol62-role-postfix-01/probe/attempt-01/instance_geom_ids.i32`
- `3fdda46a755a1f718a46244bdf16b298dfcf86d6f4f6295c4fc8929a8a2ee16d`  `cache/research/proposal-all-tests-sol62-20261130/live-sol62-role-postfix-01/probe/attempt-01/depth.png`
- `c1efbfd07be6320c50b00bc778dda415ec8a5189a28d463cf135718382d5ba43`  `cache/research/proposal-all-tests-sol62-20261130/live-sol62-role-postfix-01/probe/attempt-01/rgb.png`
- `f07084dd89c28ef87df37799d934ef227e59d519244989af0abcc13d940e0230`  `cache/research/proposal-all-tests-sol62-20261130/live-sol62-role-postfix-01/probe/attempt-01/response.json`
- `b67ffd9029d9e8b733d1215d21e08547167a201f4ade2c0531dc96a2408c9efb`  `cache/research/proposal-all-tests-sol62-20261130/live-sol62-role-postfix-01/probe/attempt-01/attempt.json`
- `92b225e17fa1a966a3ea0243ead8ac1d16284a2bd08f92345a104af8fa21b5db`  `cache/research/proposal-all-tests-sol62-20261130/live-sol62-role-postfix-01/probe/attempt-00/valid_mask.u8`
- `bdb62b96f49f938feb2f8b1289ae99cb1472c3f7c0746e8d91d477bdc9a95bf8`  `cache/research/proposal-all-tests-sol62-20261130/live-sol62-role-postfix-01/probe/attempt-00/response.raw`
- `f3a28cc2df9c64c7dca8fab483971fac8b3040ec187a29133936f605ace8cc94`  `cache/research/proposal-all-tests-sol62-20261130/live-sol62-role-postfix-01/probe/attempt-00/observation.json`
- `3ee34e372197a9631b42c547a1ce245904e2cca5d4ce5a3d7ca3772336fc6e3d`  `cache/research/proposal-all-tests-sol62-20261130/live-sol62-role-postfix-01/probe/attempt-00/depth.f32`
- `2bba1de94451900a37835a8e3aefc34abc74a47127cf506f4f8c5e2263c0aeb7`  `cache/research/proposal-all-tests-sol62-20261130/live-sol62-role-postfix-01/probe/attempt-00/request.raw`
- `270d92e3a9e5c36334523984b9da24c5c41eb86e015eaea797de343daf55cf72`  `cache/research/proposal-all-tests-sol62-20261130/live-sol62-role-postfix-01/probe/attempt-00/request.json`
- `5024f5e1846f12be80f552c8b1419b0cdeac0e319c09d49916b9a727e23a5e4d`  `cache/research/proposal-all-tests-sol62-20261130/live-sol62-role-postfix-01/probe/attempt-00/instance_geom_ids.i32`
- `e18ef0f30655fe2e9f8474691fe6a8eaff6ede29019e86a2e5f35496f3f82c29`  `cache/research/proposal-all-tests-sol62-20261130/live-sol62-role-postfix-01/probe/attempt-00/depth.png`
- `c1efbfd07be6320c50b00bc778dda415ec8a5189a28d463cf135718382d5ba43`  `cache/research/proposal-all-tests-sol62-20261130/live-sol62-role-postfix-01/probe/attempt-00/rgb.png`
- `e7530010ff863571dcde62c63d1bb6389b8fe8c66d118b7acf1641be3aec3020`  `cache/research/proposal-all-tests-sol62-20261130/live-sol62-role-postfix-01/probe/attempt-00/response.json`
- `b90d639f4022b1054679c6fbb99c67c6fe41ffd8ae89ba9a6e920f218df82565`  `cache/research/proposal-all-tests-sol62-20261130/live-sol62-role-postfix-01/probe/attempt-00/attempt.json`
