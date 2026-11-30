# GPT-6.2 Sol 监督回复解析与本地拒绝实跑计划

gpt-6.2-astra，2026-11-30。基线 `de982ad3d2b11782aac803ecddc33ed776ae6775`。

首轮真实云端回包后严格解析抛错，未进入本地复核。需要可追溯的本地拒绝或执行并复验终态。

## 首次实跑与根因

- 原 episode ea3aef88b4804152aa85e8a5d586b038。一次 gpt-6.2-sol 云请求、两张图、43566 B 请求、1473 B 回复、723 tokens，原响应 SHA256 4942f452861293cb1afcf70851592b4a6b506c9543447f568872699d34e15629，ledger SUCCESS。原程序仅保存收据，无法重建原始正文或指认具体错字段。
- 15:20:17.449319Z 到 15:20:22.748447Z 的传输用时 5.299128 s。停止帧为 15:20:17.181252Z，返回时已超 5 s。原结果 UNEXPECTED_ValidationError、local_checked=false、dispatched=false、337 个物理样本、终态 (0.45, 约0, 0.03497) m。原帧超龄与语法解析分开记录。

已确认 build_visual_messages 把 schema 附在系统提示词，而 supervise 随后整体覆写该提示词，生成的 6.2 JSON 请求缺少承诺提供的 schema。其与该次具体无效字段的因果仍待验证。运行器在 supervise 异常之后直接进入 finally，跳过重新取帧及本地判定。

## 范围与前提

- 父代理报告当前相关套件 110 passed，额外 Ruff 发现本轮新增三处 E501。允许仅等价折行 vision/role_models.py:146、tests/test_openai_sol_visual_migration.py:159、tests/test_sol_evidence_reader.py:549，验证这三个文件的 E501 和同一套件，保存原结果。

- 仅改 src/cloud_edge_robot_arm/vision/planner.py 的当前 6.2 监督提示词，及 tests/test_openai_sol_visual_migration.py、tests/test_sol_evidence_reader.py 等直接线束测试。保留数据构造的其余字段及历史 6.1 请求字节。
- 以原 run_recovery.py 为只读输入，在本轮目录创建修订入口与阶段/运行证据，或使用无修改地导入其已验公用逻辑。首轮下所有 live 原件和运行器保留。禁止扩展正式研究、修改 5 秒门槛、额外调用模型或强制执行。
- 复算固定输入或记录主轮并行的已批准版次。确认原传输明确完成。新输出目录和 run/episode ID；现有已保存 6.2 profile、官方路由、EGL/相机、已确认的资产与安全链均像主轮一样准入。
- 先做离线分支和线束检查，新 episode 有独立的单次推理预算、sent/received 计数，遇不确定交付不重发。完整器材仍限 MuJoCo。

## 实施步骤

- [ ] 用录制离线请求做 RED，核实 6.2 supervisor 系统提示缺 SupervisionDecision.model_json_schema()；再仅给当前 6.2 的监督系统提示词追加完整 JSON schema，维持实际正文原有监督说明、身份、图像顺序、现有 json_object 和原生参数。检查 6.1 旧 prompt/wire 可按原样离线重编译。
- [ ] 在新 runner transport observer 写入原字节散列、大小与白名单收据，对服务器返回正文完成凭据/Authorization 检查后存独有私有输出 (0700/0600)。命中则仅保留散列/脱敏字段，不公开文本或原始图片；从本地 Pydantic 错误只保存 loc/type，避免把恶意输入加入报告。
- [ ] 区分传输完成且外层身份和响应有效、但 decision 不符合 schema 的本地解析拒绝，与传输失败或缺真回执。捕获真实解析异常，保持 reply=None，禁止合成 CONTINUE/STOP。无论有效、过期或解析失败均重取同一 episode 的物理现场 RGB-D、OpenCV/本体复核并记录实际结果。将本地复核已执行与检查成功分开。合法回复继续用 decide_supervision 的 5 秒、身份版本和现有规则；过期 DISCARD、无效 INVALID_CLOUD_REPLY、视觉/安全失败均不得派发。
- [ ] 在独立离线控制上走有效 CONTINUE、有效但 >5 s、已收包但不符合模式、失去传输证据/身份不符四类。断言新帧（非停止帧 ID）、真实本地检查、拒绝无运动派发、终态评分存在。以 pytest 运行 tests/test_visual_supervision.py tests/test_openai_sol_visual_migration.py tests/test_sol_evidence_reader.py，复算已有 6.1 历史重构证据。
- [ ] 仅在离线检查通过后重开一次相同 seed/场景、一次明确故障、停稳、一次真实 6.2 请求。对成功传输且严格解析失败的回复可报告“本地拒绝无效云端输出”，前提是实际取帧并有本地检查结果；实际超时/无回执仍属于未完成。有效及时 CONTINUE 仍必须经过本地和 SafetyShield 的全部门禁。
- [ ] 继续同一 backend 单步观察、保存停止/新帧/最终位置、完整包含和默认物理评分，报告首次与本次的付费调用总数，列明各自结果。按步骤/阶段报告及 Git 流程交付。

## 验收

- 开发验证包括 6.2 schema 实际进入最终发送正文、历史 6.1 监督与非监督分支 wire 未改变，以及 malformed/expired 都进入本地复核并零派发。
- 实跑必须同一新 episode 有本地失败、测得停稳、真实确认的 6.2 回复、现场独立复核、明示执行或拒绝、独立终态。无效/过期建议只能计作拒绝；采用原有物理评分判断放置成功。网络失败或程序在本地复核前退出不得计作闭环完成。
- 原始失败及正式研究记录保留；执行阶段出现计划外失败需另订 Astra 计划。

## 输入 SHA256

| 路径 | SHA256 |
|---|---|
| `artifacts/research/process/20261004-ced-development/astra-rounds/round-one-live-cloud-recovery-sol62-20261130/plan.json` | `f33d5d2b9ab5005c6f9edfe51bb79c755b7bf5597e96fc3902a0fa649d966f60` |
| `artifacts/research/process/20261004-ced-development/astra-rounds/round-one-live-cloud-recovery-sol62-20261130/run_recovery.py` | `802044d07e601dcf2d86393e8d27f1f35c9bc7c158b9dfa6a5de4e6a6b40ae09` |
| `artifacts/research/process/20261004-ced-development/astra-rounds/round-one-live-cloud-recovery-sol62-20261130/live/events.json` | `6d5aa2190b4b7628c35054436045aebd0c8665ef6d4ce7d6d1e7d53735baaee1` |
| `artifacts/research/process/20261004-ced-development/astra-rounds/round-one-live-cloud-recovery-sol62-20261130/live/wire.json` | `b7bae062faa6bf639963dbdbf269a6b1ff82bdec6ba42c12cdd932c1723a877c` |
| `artifacts/research/process/20261004-ced-development/astra-rounds/round-one-live-cloud-recovery-sol62-20261130/live/result.json` | `53b6d07c874957ec20db3a4385d0c6c184236cdd886d242b589551a1d70acd77` |
| `artifacts/research/process/20261004-ced-development/astra-rounds/round-one-live-cloud-recovery-sol62-20261130/live/request-context.json` | `7fc8a064ea58693da1699f442a7fc5b5a8f18680f49bb475ab43fa06a9a95d34` |
| `artifacts/research/process/20261004-ced-development/astra-rounds/round-one-live-cloud-recovery-sol62-20261130/live/safety.json` | `c2a508dce47dbe42e2d6ad2b22250c154cd22f9967c1108169ef88e62cdc2911` |
| `AGENTS.md` | `afa2f8c3211c5f294c4e9c117bc8ee76506e10087160627100bc11b2c396beec` |
| `src/cloud_edge_robot_arm/vision/planner.py` | `99657df93c702f003cf6536b0b19880d318f65cde1ece2fb9814e39e6261c34e` |
| `src/cloud_edge_robot_arm/vision/messages.py` | `f60868e4db77ac103d94d2b18b769612ae19b54bed60f79fbfe5a2846c5e30a3` |
| `src/cloud_edge_robot_arm/vision/supervision.py` | `0f2d9343b4e69305af14072b78ce54e3f088212a8de85e2f9ec65998a015de61` |
| `src/cloud_edge_robot_arm/vision/execution.py` | `69f2c1b7dabc0106697eb656bff67da331d4b5386433ae62b9f4f9ff094189f0` |
| `src/cloud_edge_robot_arm/vision/model_resolver.py` | `4b54bef1d2b81b8c912329c5102b2599ad72f0821dcfc4df8fc78873add842e0` |
| `tests/test_openai_sol_visual_migration.py` | `c9139e58833d12fd5ec63af87063adf58d6d0049c722cd74c6e285be2cfbf6c5` |
| `tests/test_sol_evidence_reader.py` | `f63f2c9a681a8a403c860ac20e8ff792b2cea020eefe127c7f3b47c6c9da2f75` |
| `tests/test_visual_supervision.py` | `fd809404fd8d21f96b298c0268af52ce05f4345920bc43c30b0d1d519e0dd70a` |
| `src/cloud_edge_robot_arm/vision/role_models.py` | `3df14f84e0a651b9969e0bd407a658580190749203063ce18441f6e69e8bf5fa` |
