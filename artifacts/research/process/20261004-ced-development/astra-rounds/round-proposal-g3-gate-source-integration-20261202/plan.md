# G3 已认证来源与双门盲回放接口

GPT-6.2 Astra · 1712cde644cc032e80d712afc1d8c3a38864e565

## 已核实的断点

run_rgbd_gate_replay.py 的非 fixture 路径在 require_formal 后无条件退出。verify_protocol_evidence 会从受限原件和固定规则重算各 label、机会/恢复集合及完整性；load_protocol_opportunities(offline_evaluation) 仅要求 integrity_valid，INCOMPLETE 也可能可读，不能当正式许可。_initial_v2_spec 还要求真实 foundation/selection、完整 budget、相同 pools，固定 opportunity_hash=content_digest(opportunities.json)。load_protocol 及 require_formal 仅验结构/内容自哈希/阶段，没有证明来源，freeze_protocol 的 FINAL 明确不可生成。当前不得通过手填 FINAL 或任何测试替身开通。

## 字段可重建性与见证

T8a 要求 capture.json/rgb.png/depth.npy/instances.npy，扩展上下文可有 observation.json、context、physical-observations、candidate-actions、commands、actuator-provenance。合法 observation 可还原 RGB、深度、帧时钟、calibration；部分旧包可能缺 context。OpportunitySeed.observation_hash 实为 payload 路径与摘要的 content_digest，不是 observation.checksum；不可混用。_candidate 从分配 scene target.position 派生 MOVE_TCP 世界坐标/半径/timeout，只是离线标签所绑定的物理候选，不能把场景真值当成视觉估计或任意变为 MOVE_ABOVE。原归档没有强制从在线端产生的 duration/error/sensor requirements、pre/post ConditionSpec、plan_version、command_seq、context_hash、身份/感知状态、误差/速度界、同源在线 RobotState/visual_facts 以及带时区的真实 replay_at 和当时配置版本。sim_time_s 或 timeout 不唯一确定这些字段。写软件反例：同一份合规原件和 seed 哈希下构造两个不同合法合成契约/时钟，其 method input digest 不同；两者都不提交为正式输入，旧格式明确返回缺失字段，不能用默认值或标签猜测。

## 追加式采集及认证

在 protocol_evidence.py 添加独立版本化软件 envelope 写入与读取接口，以现有带 containment 的原件读取、canonical_json/content_digest 和真实 RGBDObservation 校验。每 assignment 的只写一次 sidecar 含 schema、assignment/group/opportunity ID、pool/schedule hash、原 T8a payload manifest digest、传感帧与采集标识、同次提案之前/当时真在线产生的 action provenance、replay clock 来源与配置版本。原档案、旧 seed 和旧 INITIAL 哈希一律不可改写。候选的完整可执行参数含 target、单位/坐标系和 action ID 必须与 T8a 锁定 action 原件逐字段对应；盲法允许看事先给定候选命令，只能由 RGB-D 推导方法的环境感知事实。如果已知命令本身泄露真值并违反冻结方法边界，记录不可准入，禁止遮掉目标后声称仍是同一候选。禁止将实例mask、渲染状态、物体世界坐标、事后轨迹、碰撞、标签或标签证明放进在线输入。RobotState 等如确为门契约所需，只许有协议明确授权且来源可验的当时机体自身状态，独立于场景感知；若冻结规则仅许 RGB-D 且某条件必需额外信息，则保留缺失/不准入，不从物理 trace 补。生成端分别冻结两个 hash：真实候选全参数 hash 和包含 action contract/来源、完整 observation/online snapshot、时钟的盲输入 hash。sidecar 清单必须进入未来正式批准的追加绑定链，父协议只绑定旧 opportunities.json 时，外加自哈希 sidecar 本身不获正式权限。

## 具体实现与验收

在 edge/evidence/opportunities.py 和 research/runner.py 引入严格无标签的回放输入/记录入口，复用原 validate_b3/validate_evidence 和冻结时钟，保留旧 Opportunity 与 v1 content_hash 兼容；现有 hash 包含 oracle_label，绝不可用它作盲输入 hash。脚本增加互斥的来源审计/开发回放入口，--software-fixture 继续原行为。受信 evaluator 读取 raw/协议，先 verify_protocol_evidence，再检查完整性/版本、按锁定池行顺序绑定 assignment 和机会 ID、原机会 manifest hash、各 pool digest、真实 INITIAL 派生结果与未来 FINAL 初始链、method hashes 与 sidecar 清单。生产分支缺真正 FINAL 验证器时返回明确拒绝（退出3、零正式记录）；开发成功只能给 SOFTWARE_ONLY。方法进程仅获严格 allowlist 的已序列化盲输入，不获 path、trace、oracle label 或 FINAL 凭证；两门均按同一顺序用完全相同的两种 hash 冻结结果。独立 evaluator 在两份结果封存后才用 offline_evaluation 加载重算标签、比对1:1 ID/hash并 join，保留 UNKNOWN，不因缺件、方法拒绝或成功率筛行。固定 formal pool 2400、recovery 200 与最终冻结的分析选择各有来源；开发小集合不改变总池或代选 N。

## 可验收开发闭环

新增定向软件测试和 CLI 端到端：以实际文件、哈希器和两真实 gate 函数写一小份带版本 sidecar 的开发原件，同时保留真实 T8a legacy 缺项见证。两个隔离方法进程读同一盲包，独立冷读两次得相同顺序/两种哈希/判决，封存后 evaluator 计算真实软件样例指标；更换离线标签不改变盲 hash/门结果，只改变离线指标。增加 payload/命令参数替换、时钟错配、额外 oracle 字段和嵌套泄漏、绝对/逃逸/symlink 路径、错误重复 ID/顺序、漏掉 UNKNOWN、同一 action_id 不同坐标、cross-method 混换、随机自签 manifest、伪造 FINAL、缺 INITIAL 和缺完整来源（即使 integrity_valid）、旧 fixture 兼容、输出已存在拒绝。封存两个 gate 原始记录、独立汇总、CLI argv/exit、SHA 清单及拒绝记录，运行 tests/test_fixed_opportunity_replay.py、test_protocol_evidence_generation.py 和 test_ced_initial_freeze.py 及新测试。对正式无原件场景同时核验退出3/零回放；禁止 monkeypatch verifier 构造正式通过。

## 执行限制

本轮只写计划。后续只授权软件与只读原件审计；无需物理、付费或新采集即可交付字段缺失见证、版本化生产接口及真实盲回放开发闭环。正式须另有真实全池、先验批准的采集及 sidecar 来源、真实 INITIAL 和可验 FINAL，不在该软件闭环中升格。

## 输入 SHA256

- d78f38321fff4c5e9a1061ee479188417c2fffd29de2618d9e19d34300e8d27a  scripts/run_rgbd_gate_replay.py
- aba69e8815a9e4873b6cd5b1a8fffe1cdc8c3a5004b9f498559ea6a5cada9154  src/cloud_edge_robot_arm/research/protocol_evidence.py
- bc356e95951705e7a734431f0dfbf2a06a0aa0be310090c4fbcf328446913a99  src/cloud_edge_robot_arm/research/freeze_evidence.py
- eaf4b2936b06f96bfa84b53ac713d7724f468fa3987a7596341cb947e16bfcd7  src/cloud_edge_robot_arm/research/protocol.py
- 871756d2f4a6019ed8fed2ec99e16cbcdc3086207e58e9ac4e73854c5965b8e9  src/cloud_edge_robot_arm/research/runner.py
- 9f1b22719c7ddf6443a75a0fa10dc5c11acf9f85e5c79cc7b103fe3c42272dd4  src/cloud_edge_robot_arm/edge/evidence/opportunities.py
- 25553a2957d78fbf78c55cb57b4dd90da5095dbebcc68705e885933317e73e42  src/cloud_edge_robot_arm/edge/evidence/models.py
- cb46973249c6bc122b45c33bdcf5ba92a3caa84682f174d9f3dff84f47dc3f39  src/cloud_edge_robot_arm/edge/evidence/conditions.py
- 1114e6b2de4107ae516f12f8972fcb3b6f71eae7ae5a45bf93adfeb4aa673bb8  src/cloud_edge_robot_arm/vision/observations.py
- fbe896fe5cbb5746b1abf500c59f3e6b490f65f32d89ecf2c2bdf662c59b8c44  configs/research/recovery_faults.yaml
- 82b304eb02a7c309bac758ad33c6c264553324aada335d158a8be957c418d1c8  tests/test_fixed_opportunity_replay.py
- d824491948c598e90e51f338ad108beccf7a3170ea7f106ffe0e6128ca3f544e  tests/test_protocol_evidence_generation.py
- 3e9529784447d3f04e53185f95f26145510a2b295969de236f65f757febbe51f  tests/test_ced_initial_freeze.py
- 2669fef32d7267d5ce81eda81f3bd87d07aacb039bd51ddfa32379dbee66d846  artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-g3-p7-originals-admission-20261202/verification.public.json
