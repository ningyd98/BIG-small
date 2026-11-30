# G3 固定动作开发原件的根树读回

2026-12-01，计划模型 `gpt-6.2-astra`。根树给定基线 `e4ac00c5075e83dc1ffb8131042a5c92860615e0`，成文时 `b0b0b0f20581defc84ddd9ec13087c8e037871ea`，旁支来源固定于 `4dadac8ccb51a09a3236ae146c1c128f137e0057`。并行G1交付未改变本计划固定的输入。

对原始四次固定MOVE_TCP开发机会，用当前根树原生评价器逐次重算独立标签、整份proof与适用分母；保留与正式G3间的来源缺口。

## 原始问题及来源边界

- 旁支2026-11-24四次独立复位在同一开发摆放执行预分配MOVE_TCP。历史独立判定顺序为VALID、INVALID、INVALID、VALID，仿真提交年龄0、0.4、0.4、0秒。原始盲判记录该动作缺少TaskStep枚举和共同运动/目标规则，B3/JOINT各0次。
- 同一旁支八个已提交MOVE_ABOVE事件有B3/JOINT各8次（分别8 VALID和8 UNKNOWN），各自的独立物理标签可用数为0。其分配、候选、动作及episode不同。禁止跨两批拼接。
- 根树旧教师verified-development-assessment机会0、恢复证明1，状态INCOMPLETE、完整性true。真实Sol四次名义探针和TTL10开发单例均无本批候选/盲判绑定。

开发原件存在，根树读取兼容待实测；共同动作注册和同候选盲判缺失使方法分母不可得。

## 入口与实际前置

- protocol_evidence._label 使用capture、原始RGB/depth/instance、校准、执行器/命令和完整物理轨迹重算VALID、INVALID或UNKNOWN。根树与旁支的该文件相同，但backend.py不同，仍须按当前根树实际读回。
- verify_protocol_evidence是已有完整协议审计，需v2全池、历史、完整formal机会及适用性、200个恢复证明才可COMPLETE；load_protocol_opportunities仅查integrity_valid，能读清单不构成正式准入。run_rgbd_gate_replay在FINAL检查后仍明确拒绝未集成的正式来源；software-fixture写MOCK。
- risk_sources.RiskSourceAuditor复核风险训练原始轨迹及动作；risk_replay.RiskArtifactAuditor复核诊断候选与校准。两者均未为本批产生G3盲判或资格。runner.run_gate_replay需要注册的Opportunity契约；替换MOVE_TCP或放宽共同门会改变比较对象。

原始资料位于 `cache/local-verification/round-proposal-exp-20261124.OYKmbQnV/fixed-opportunities`。计划编制时核对了四份封存各自覆盖的RGB、米制深度、实例图、物理轨迹与执行器等十件原件。只读Git对象中的预分配与独立原判提供外部摘要承诺，实际运行的规则为 `artifacts/research/process/20261004-ced-development/t8-real-raw-development/verified-development/evidence-rules.json`。

## 执行及验证

1. 先核对plan.json全部输入SHA。根树给定基线和计划发布时HEAD之间的固定输入无Git差异。并行研发若只改变独立产物，核实来源字节相同并在收据记录运行HEAD；相关输入变化须重拟计划。旁支材料经git show固定对象只读取得。

2. 逐例复核allocation原始ID/顺序、oracle签入的allocation哈希、ID、acquisition-seal对oracle-seal及terminal的绑定，以及oracle-seal中的完整十件文件清单与逐件SHA、原始文件无符号链接。核原source_assignment、候选、冻结规则、四个独立episode。缺件、重复、漂移须保留证据并停止相关例，不能替换样本。

3. 从根仓库运行独立进程A：PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src:. .venv/bin/python。读取冻结allocation与evidence-rules.json，从本地私有根按allocation顺序逐例调用protocol_evidence._label(case_dir/"oracle", allocation["source_assignment"], rules)。保存原始label、完整proof、候选、case/episode/action_id、采图步/提交步/终步及仿真证据年龄；先封存本次输出，再读取历史oracle预期。禁止将预期标签作为输入；不得修补UNKNOWN。

4. 独立进程B将A结果、原始capture/context/candidate-actions与公开冻结oracle按ID、episode及action_id逐一核对。核候选与allocation相同、整份proof及标签一致、采图到提交的仿真年龄按原0.25秒门限复算（墙钟单列），并核旁支oracle中的oracle_source_seal_sha256、prior_gate_seal_sha256与原始盲判先后及同一allocation。逐条记录method_eligible=false、B3/JOINT均null；不可比行保留。预期两类各2、动作共同门可比数0、方法误放行/误拒及相对改进均null。

5. 步骤报告分清4次既有开发复位、1个摆放、零新增物理/方法/正式试次；复核只读输入未变。输出限本轮新脚本/派生结果、原始运行日志及阶段索引，完整原件保持本机。意外失败附原始原因与尝试分母，相关修复进入新Astra计划；其余独立例可继续复核。

## 预算、验收及缺口

本轮授权为读取冻结的真实开发原件与Git对象并运行离线CPU评价。云请求、模型调用/加载、硬件动作、仿真/渲染、新分配及正式评测预算均为0。使用现有.venv，存储只用于新报告。保留当前产品、协议、共用安全层、动作枚举和旁支原件。

本轮成功要求4/4原件与封存一致、跨根树重算的每份proof/候选/标签可追溯且匹配、每个事件对回盲判及空方法分母；任何不匹配单列为失败或未知。完成只建立独立真值来源的开发读回资格。

正式G3还需要同候选同帧独立真值及B3/JOINT两种合法盲判、正式源校验、FINAL及预注册分母。研究专用MOVE_TCP动作语义或另一个已注册候选应在后续新计划中独立核准、安全隔离并重新分配样本。

[机器可读计划](plan.json)列出 23 个根树输入、52 个本机私有输入和 10 个旁支文件的SHA256。计划本身没有执行评分。
