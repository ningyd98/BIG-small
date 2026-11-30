# 开题指标、当前云角色实测与全量测试计划

Astra 模型 `gpt-6.2-astra`，2026-11-30。根树 `3f1decfa59374bce276de94528479b3667d0a836`，旁支只读比较对象 `4dadac8ccb51a09a3236ae146c1c128f137e0057`。本文件记录计划，结果由后继运行和独立复核填写。

完成当前有效研发与全软件基线，定位名义Sol、共同能力和正式研究间的实际差距。 用户允许主动使用GPT-6.2 Sol，额度充足，无需重复询问。已授权的云资源按协议分阶段使用。当前探针4次逻辑请求、最多1个在途；费用以实际记录为准。

## 原始证据与待验证原因

- 根树TTL10同次MuJoCo七步成功、4775物理样本、约7.67 mm终端偏移、2.1625 s落稳。一次真实云请求，formal_accepted=false；终端落点偏移不能充当G1独立定位误差。
- 历史pilot-v2（非当前模型）5/120、静态4/40、NO_FEASIBLE_BASELINE；公开研究报告缺本协议的当前合格B0与正式冻结。
- 旁支4dadac8c与根树共同祖先de982ad3d2b11782aac803ecddc33ed776ae6775。旁支最新真实失败后求助为232 tokens、MORE_OBSERVATION_REQUIRED、903状态、0秒落稳在目标区内。旁支的跨版本分母审计和训练资格对G1最有辨识力；根树成功案例对根树具体路径最直接。两个执行器、版本、协议、图像输入、动作和样本身份不同，不能合并成功率。
- 旁支14个训练批有18份评分，其中8批有双槽评分却没有合格完整任务，6批缺双槽评分。9e81ab75仅离线连续参考减速通过；五个记录替身窗均未通过速带与严格下降、代理双指31/34 mm低于各35 mm。保留原门槛及8 s外门。

- 旁支比根树多603个提交、根树另有2个提交。旁支正式角色配置和97b64823记录的四个名义请求使用gpt-6.1-sol；当前根树6.2角色证据须重新取得。旁支已有历史精确wheel（SHA256 326937e93d45afa6a8f8255188bf3c71152b62a3e19a6541fdce93bb4f623b9a）的H1清洁目录、无凭据安装调用证据，复用其限定范围。下一开发轮可直接从固定旁支创建另一个隔离检出继续训练窗工作，随后只适配必要的独立评分/接口回根树。

当前角色模型、持久凭据、参数与软件EGL足以直接执行现有名义探针；需要实测确认定位、命中和逐次wire读回。G1首要可诊断缺口为严格动作资格及离散末端控制，尚无同构建联合成功批。

## 指标、权威校验与缺口

| 范围 | 验收 | 证据和读回 | 本轮起点 |
|---|---|---|---|
| G0 / WP1 | 已发生阶段100%真实，泄露、伪装成功、跨组重复各0；审计每个已分配任务，缺失分母和未执行阶段分别保留。 | verify_role_probe_evidence 以原始双图和请求、响应重做解析、定位与成本；任务另需同episode物理与在线事件。 | 本轮先获取当前根树名义云探针。既有10秒成功是开发单例；名义探针不执行动作。 |
| G1 / H0–H1 | 有效定位P90≤10 mm并报覆盖；独立标称任务成功≥90%，提升≥50 mm保持≥0.5秒，释放后稳定≥1秒。 | 独立顶部中心真值、在线动作与独立真实物理评分双重读回；P6 A→B→C→P7/P8→D，先完整标定组及独立reader、原计划至少九个独立支持组，三处native消费和Memory/SQLite正常链。 | 旁支固定4摆放原装配、双标两臂均0/4；早期定位分别2.676 mm（376/384）、2.765 mm（386/394）。历史不同20位姿独立放置5/20。当前没有可声明90%的独立标称批。 |
| B0 / WP2 / INITIAL | 120个独立组×0.5/1/2/5 s共480个配对组合；静态≥90%、整体≥80%、违规≤1%。合格者按实际请求与平均墙钟排序。 | run_ced_pilot → audit_ced_pilot_stage，同一角色与池；另120基础先导、固定机会、200组离线可恢复性、协议来源和消融登记 → initial_spec_from_evidence / freeze。 | 旧v2先导5/120、静态4/40，NO_FEASIBLE_BASELINE。新selection与foundation配置默认role_probe为空；foundation另缺同池同绑定已审计selection。存在的历史排除原件须逐项验hash、解析和去重。 |
| G2/G2a / B0,B1,B2 / H2 | C1对合格B0：平均云请求降≥30%；成功率差单侧95%下界>−3百分点，安全违规差单侧95%上界≤+1百分点。应用字节降≥25%、惩罚耗时P95降≥15%，分别评价。 | B0周期、B1固定阈值、B2规则AUTO、JOINT同冻结角色/候选/预算/安全层，同场景seed及网络；应用收发/重试/usage与实际账单分别读回，比较真实闭环。 | 基础先导和INITIAL未通过；JOINT和实际风险来源待准入。工作包4先按原方案8个新场景×4方法开发对照。 |
| G3 / B3 / H2 | 相同固定机会相对确定性B3误放行降≥50%且绝对≤2%；有效安全机会误拒≤5%，UNKNOWN独立计。 | run_rgbd_gate_replay、verify_protocol_evidence，离线真值隔离，并联查真实正常放行与拒绝；B3保留身份、版本及SafetyShield。 | 根树formal G3 source verifier明确尚未集成。旁支有真实失败后要求重观测及拒绝运动的单例；不能推算误放行率。 |
| G4 / B4 / H3 | 预注册200正式可恢复故障，恢复≥80%，相对B4惩罚恢复耗时中位数降≥30%，重复提交已完成不可逆动作0。 | 同故障/预算对full_remaining=True，独立物理结局，检查CAS、重启、保护效果、无进展、预算耗尽；离线教师证明、开发恢复、正式200分别登记。 | 开发单例有成功与失败两个不同分支。现行规则provider local_recover_enabled=false、dispatch=false。缺正式故障组、合格真实修复源及正式统计。 |
| G5 / B5（可选） | 定向数据对B5均匀采样，同2000训练组域外成功提高≥5百分点；500/1000/2000曲线、300域外组×3训练seed。 | 独立分组、训练和域外比较；训练轻量模块、固定基础VLM。 | 资源许可并单独登记后评价；不阻塞G0–G4，本轮无此训练预算。 |
| H0–H4 / WP1–6 | H0首场景/契约清单；H1清洁环境可安装且受控正反例；H2反馈/成本可比；H3版本回滚与有界恢复；H4发行、独立复现及论文。 | 逐项核对docs/plan.md第5–6节的安装、运行、比较、复现要求与公开/私有资源边界。 | H均为工程里程碑；本轮测试和开发实际不颁发任何H或正式G门资格。 |

## 范围、依赖与执行顺序

本轮实施只新增本轮测试编排/证据/报告与阶段索引。根树产品、旁支、模型配置、协议、冻结原件与门限不在本轮改动范围。新根因发起新Astra轮。

**S0**　同时核对当前HEAD与 plan.json 全部根树摘要；旁支从固定Git对象读字节。保护当前工作区、历史非跟踪数据、原日志及私有缓存。为本轮输出建立全新目录，私有raw权限0700/umask077。

**S1**　采用仓库根 .venv、PYTHONPATH=src:.、MUJOCO_GL=egl、LIBGL_ALWAYS_SOFTWARE=1；按实际Mesa后端显式采用软件EGL，可设LP_NUM_THREADS=4。记录实际渲染器、空闲磁盘和可见GPU；沙箱 nvidia-smi 无法读驱动，不能据此外推宿主GPU空闲。前轮曾仅余488 MiB。仅使用不占用繁忙GPU的路径。

**S2**　使用下方Python调用。预核启用的实际加密活动profile、官方URL/聊天路径、模型、付费选项，沿用角色配置。默认scene.xml、S01 seed 0、320×240、每次同步渲染；不移植成功演示的640×480 v3或10秒TTL。探针本身不读取历史池或旧nominal。单provider最大在途1，预期冷/首次1+暖3个逻辑规划调用；记录每次实际网络请求及错误/未执行项，保留原始分母，未识别失败不盲目重发。

**S3**　对同一私有目录独立进程执行verify_role_probe_evidence；须4次原始双图+wire+各1已结算账本、均解析/ground/两处命中、SHA与冻结一致、available=true方可记nominal。否则记录FAIL或BLOCKED与原始尝试，下一轮分析单一根因。只发布脱敏ID/摘要、请求/字节/tokens及时间；纯推理时长与无账单金额记null。

**S4**　并行开展不共享端口、DB、缓存及资源的离线工作。根树全量pytest（编排器本次收集5119项）、CI与前端测试按下方清单。保留完整日志、收集、退出码、跳过、超时、CPU/磁盘，既有失败单列；每个独立检查继续完成。已有历史失败须同版本现场重现或可追溯原件支持归类。禁用实际设备、其他模型及凭据自动注入；opt-in运行时逐项说明可用性。

**S5**　工作包1当前证据读回与旁支同口径比对优先于大批运行。nominal通过后，以只读方式调用_ced_pools核对全部已用组、NEW池哈希和重叠，核查额外历史同源数据。selection的代码可直接接受验证过的role_probe和服务，但还有共同动作资格/正常链和资源估算的研究前置；不得从单例或本轮4次外推480组已准入。对每个批次用已测每任务请求、实际存储、时间及失败预算作前置估算；要实现的接口/根因进入下一Astra轮，可达阶段尽快实施。

**S6**　下一轮优先从固定旁支导入所需独立评分、训练准入和五个固定参考窗的只读等价性核验，在新隔离检出工作。离散实际命令窗需满足已定速带/严格减速及双指间隙，各阶段原时限保留；与旁支原输出逐窗比对，再验证同次真实跟踪、接触和物理碰撞约束。沿既有准入先取同构建两槽训练评分且至少一槽完整，再开展登记的独立评价；另按根树训练/标定版本对齐后接入正式主链。此轮不合并旁支、不写其工作区、不重复已否定的控制律扫描。

**S7**　依次做合格B0与新基础先导/INITIAL→WP3/4反馈风险/联合与WP5有限恢复→METHOD→互斥120组功效先导→FINAL。锁定α=0.05、功效0.8，从600/1200/1800/2400选每方法N；条件分层场景聚类配对bootstrap≥10000、95%区间、Holm、失败惩罚Tcap=clip(ceil(2×P99_B0/10)×10,120,600)s，Rcap=60s。根树power、正式G3 verifier与run_rgbd_research正式运行均显式未集成，应先各自按实际证据规划接入；正式研究任务全分母保留。

**S8**　按G/B/H逐项保存达标、未达标、未运行和阻因。验证过的精确文件及步骤报告进入阶段总结并提交研发分支、推送、核本地/上游/实际远端SHA。遇新失败或范围扩大保存原件后先由gpt-6.2-astra拟新轮，独立项继续。

## 首轮云调用与离线读回

从根目录用同一解释器在两个独立进程依次运行下列代码。首个位置参数是全新私有目录的绝对路径。现有 CLI 的 secret-env 路径只读取环境变量；下方使用实际加密仓储。

```python
from pathlib import Path
import sys
from cloud_edge_robot_arm.model_control.secret_store import create_secret_store
from cloud_edge_robot_arm.model_control.service import ModelControlService
from cloud_edge_robot_arm.model_control.sqlite_repository import SQLiteModelProfileRepository
from scripts.probe_rgbd_roles import run_probe
db = Path('data/model_control.db').resolve()
assert db.is_file()
svc = ModelControlService(repository=SQLiteModelProfileRepository(db), secret_store=create_secret_store(db))
profile_id = svc.repository.get_active_profile_id()
p = svc.get_profile(profile_id)
assert p.enabled and p.secret_present and p.model_name == 'gpt-6.2-sol'
assert p.base_url == 'https://api.openai.com' and p.chat_completions_path == '/v1/chat/completions'
report = run_probe(Path('configs/research/ced_roles.yaml'), Path(sys.argv[1]), service=svc, profile_id=profile_id, execute=True, allow_paid=True)
print(report['status'], len(report['attempts']), report['unexecuted_attempt_count'])
raise SystemExit(0 if report['status'] == 'PASS' else 2)
```

```python
from pathlib import Path
import sys
from cloud_edge_robot_arm.research.freeze_evidence import verify_role_probe_evidence
result = verify_role_probe_evidence(Path(sys.argv[1]))
print('available', result['available'])
raise SystemExit(0 if result['available'] else 2)
```

## 软件和集成入口

- 根仓库软件：PATH包含 .venv/bin；.venv/bin/python -m pytest -q --junitxml=<新私有目录>/pytest.xml（无 -x，无默认排除）；保存 --collect-only 与最终分母。
- 项目集成：.venv/bin/python scripts/verify_project.py --profile ci；另按 .github/workflows/ci.yml 的给定顺序和参数补未覆盖的阶段验证、文档/密钥扫描、论文和 Phase 12 smoke。避免重复昂贵运行可使用逐命令精确等价日志；不将中断的封装入口记为通过。会写回仓库的派生文件在隔离运行副本中生成。
- 前端：PATH以绝对 cache/node-v22.23.3-linux-x64/bin 和 .venv/bin 开头、PLAYWRIGHT_BROWSERS_PATH=<root>/cache/playwright；dashboard 已有 node_modules。依次 npm run api:check、format:check、lint、typecheck、test、build（各自完整 npm run）；api:check 使用隔离同提交副本，保留生成差异。
- 浏览器：独占所需本机端口，隔离数据库和输出；cd dashboard 后 npm run e2e，另 npx --no-install playwright test --config=playwright.research.config.ts 与 npx --no-install playwright test --config=playwright.rgbd.config.ts。为硬编码报告路径的配置使用隔离同版本副本。统计不同配置中的重复用例。无远端模型和机器人动作。
- 可选Isaac/ROS2/数据集轮次依据各marker、实际设施和运行时配置清单逐项记录；例如CI硬件相关脚本使用已声明 --skip-runtime / --backend-only / --fake。硬件S3/S4现场准入独立。

## 输入与验收界限

[机器可读计划](plan.json)记录根树 74 份输入及旁支 8 份 Git 对象文件的逐字节 SHA256。根树摘要按文件字节验证，旁支摘要按指定 commit 的 git show 输出验证。运行时数据库、凭据、模型权重及完整 raw 留在本机。每次运行另存实际源树及环境身份、退出码、失败原件、限域报告与后续依赖。当前正式研究验收为 false。
