# G4 物理样本读回形状修复计划

gpt-6.2-astra，2026-12-01。

独立读回器将原始 JSON 的双层数组直接装入 PhysicalSample，物理评分首次对检查对集合去重时报错。

原日志 g4-pair-readback-red.txt 记录 read_pair.py:212 → episode_evaluator.py:245，TypeError: unhashable type: list。预检 pair.json 为 passed=true、live=false、两臂 0 次云调用；LOCAL 窗口 3 步，FULL_REMAINING 7 步，错误绑定、错误像素和已完成抓取重提均按预期拒绝。物理终态在该无派发预检中为 FAILED。

dataclass 构造不转换嵌套 JSON list 为 tuple。contact_pairs 与 self_collision_checked_pairs 都声明为有序的 tuple[tuple[str,str], ...]。仓库 cloud_edge_robot_arm.research.pilot_audit.physical_sample 已实现两字段的无损转换。

## 范围与验证

同一 read_pair.py.read_transport 还访问 RequestCost 不存在的 model_name。当前 planner._post 为已绑定 profile 写 provider_version=model_snapshot.digest()。旧 5 秒与 10 秒真实 ledger 均为 SUPERVISOR，其 provider_version 为 355c20b30a9f703f5b2f4ab3954fb559724ff12a6c5fd0771c248a9822e1c84d，模型字符串来自请求/响应 wire。

只在 read_pair.py 中将 claims 逐条以 RequestCost.model_validate 解析。实跑 join 要求唯一收到的真实 REPLANNER 记录、remote/CLOUD/is_cloud_model、成功状态、实际请求与响应 body 字节及各自 wire SHA 交叉核对；两臂核验同一冻结 snapshot digest，若当前运行有独立绑定则与其 digest 对照。检查请求和响应模型为已准入的 gpt-6.2-sol 官方身份，绝不把 provider_version 当作模型名或从文件名猜测。失败传输仍保留明确不可评分的证据。离线用旧 5 s/10 s 原件验证真实 SUPERVISOR 角色与 digest、长度及模型来源；历史角色不得重标为 REPLANNER，对虚假 role/长度/digest/模型做内存负例，无云请求。

只改本轮配对开发目录的 read_pair.py 解码；复用已有 physical_sample(row)，先验证两键在本次原始格式中实际存在、均为数组，每项恰为两个字符串，以免缺键被默认补空。保持顺序、重复项、字段值；不改共享解码器、评分器、生产器、阈值、原始回放、前轮配置。

复核输入散列，保留原 RED 日志；全部工作在现有本地原件和 .venv 离线执行。上轮 88 项回归由主代理报告，不能代替对本次两臂原件读回。

- [ ] 在真实代表行及畸形的内存副本上核验，合法双层数组转为两个字符串的 tuple，空数组保持空，长度错误、嵌套对象或缺键拒绝。将原件与转换结果再 JSON round-trip 比较，顺序、槽位、取值精确一致。
- [ ] 使用已冻结 preflight-01 的原 raw 路径运行 read_pair.py --raw <preflight-01> --output <新文件>。独立核对同一臂 episode/步号、逐步物理样本、目标位移、相机 RGB/深度同槽、3/7 窗口、两边 0 请求、三负对照和实际未放置结果。不得伪造 SUCCESS。
- [ ] 保留原错误和绿色读回、记录源与原件前后散列，汇入步骤和阶段报告。只有离线读回通过后，方可按主轮原有配额运行已授权的两个付费臂；本修复轮本身不调用 API。

原始同两臂可独立重算并确认配对输入一致；误形成员拒绝。原始完整私有 raw 留本机，正式 G4 新增 0。新根因须另起 Astra 计划。

plan.json 列出全部 63 项原始输入的字节数与 SHA256。

| 关键输入 | SHA256 |
|---|---|
| `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-g4-paired-development-20261201/plan.json` | `7067f8a59ccf92bd1cc7ae84fbc8314b01523b6fd06e2d94f4ccc9a0144a84e6` |
| `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-g4-paired-development-20261201/read_pair.py` | `85ab2cf010c0464b0155185e984ee28a53bada196dad1605c78753ea25391270` |
| `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-g4-paired-development-20261201/run_pair.py` | `579102d46cefb615ba3f557fb38bbc4f3f892e5f48bb9db48c96b508970358ff` |
| `cache/research/proposal-all-tests-sol62-20261130/g4-pair-readback-red.txt` | `28e1708572debbc10c4ac6cefe6d9e17c8f58b3bd2e18c02807803a9e5c2f144` |
| `src/cloud_edge_robot_arm/research/pilot_audit.py` | `3647ab1cb80ad2d410f3de618f30381fe2bd42444e24d6e798a844085d7f0b03` |
| `src/cloud_edge_robot_arm/simulation/mujoco/episode_evaluator.py` | `a0b5891a70752400dcf0dea0cbe837476114148000b9eb345c27fe468860af50` |
| `cache/research/proposal-all-tests-sol62-20261130/g4-pair-preflight-01/pair.json` | `cca9a21a40172d91a81f6b8ff2b4a8d5cb9ee21501fcbf5512e5cf033a7e41ee` |
| `cache/research/proposal-all-tests-sol62-20261130/g4-pair-preflight-01/FULL_REMAINING/physics.json` | `477cfe36cb2d5d818d10ea489d31edf2fbf2b49ba2d0d3614b8c8cdea8c4c8f7` |
| `cache/research/proposal-all-tests-sol62-20261130/g4-pair-preflight-01/LOCAL/physics.json` | `dcf029117c0ebd7da42f99248655322368a3ab42f5f0ce6ed2de1a94018f08f9` |
| `src/cloud_edge_robot_arm/research/cost_ledger.py` | `64a92563c79f0ae04c07eec974213d28676518a062c08ccfde349afba840edd9` |
| `src/cloud_edge_robot_arm/vision/planner.py` | `5053232556f66f4e9f0eb85aa8c26ddfc8638a4cf05b2f104ee568ac55448977` |
| `artifacts/research/process/20261004-ced-development/astra-rounds/round-one-live-cloud-recovery-sol62-reply-20261130/live/wire.json` | `6c709081eaced15826591ed89113cbdcd78c78287a0e30401fa54da823fdd3bf` |
| `artifacts/research/process/20261004-ced-development/astra-rounds/round-one-live-cloud-recovery-sol62-reply-20261130/live/result.json` | `3d6361beeb10e66fe38d1fa8692a6cf47007bc9b1955f0ec874d39f096560d06` |
| `artifacts/research/process/20261004-ced-development/astra-rounds/round-one-live-cloud-recovery-sol62-ttl10-20261130/live/wire.json` | `1246778b2c1e01dcedc7e14d18aa775113790b38e4a7ca6b8a00e8863e584a81` |
| `artifacts/research/process/20261004-ced-development/astra-rounds/round-one-live-cloud-recovery-sol62-ttl10-20261130/live/result.json` | `23c8ad049cdf91bf6402c25f8b7beca8d39190f3368628e64bd3381f69cf0c51` |
