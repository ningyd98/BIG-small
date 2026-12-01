# G3 同候选双方法开发试验计划

2026-12-01，`gpt-6.2-astra`。开发证据提交 `93779f96023f01edca0bfb6328dff61fa127f544`；复核根树 `921a64ae6b200becf90eb0798deb14464de324b0`；受控采集参考实现固定于 `4dadac8ccb51a09a3236ae146c1c128f137e0057`。

G3要在同一预分配候选上同时取得B3、JOINT的原样盲判和独立来源真值，形成可核验的开发比较分母。

## 历史证据与方案选择

- 根树93779f96的4次固定MOVE_TCP读回2 VALID、2 INVALID，B3/JOINT同机会调用0。旁支另8次MOVE_ABOVE分别8 VALID/8 UNKNOWN，未取得该动作独立标签。两个历史集合仅供回归和输入格式对照。
- GuardedClockEpisode.stage_source要求同一物理步、同一episode；active()先复核实际lease，再以真实UTC检查原帧及binding有效期。过期会在记录dispatch_source_recheck之前抛出ComponentStopped。负例必须在真实判断的入口/返回旁路记录尝试与拒绝，不能虚构一条成功复核事件。
- vision.action_evidence.native_action_contract的普通TTL 5 s、allowed_error_m 0.01、时长由实际step决定。原盲门validate_b3与validate_evidence及其契约构造在两棵树字节一致。JOINT几何/运动证书原为None，可能返回UNKNOWN，照录。T8a 0.25模拟秒、MOVE_TCP半径0.02 m、TTL10云回复有效期均属其他定义。

| 路径 | 实际能力 | 决定 |
|---|---|---|
| 研究专用MOVE_TCP | T8a _candidate、_label固定MOVE_TCP；四份旧轨迹的真值已由根树复算。生产SkillName、SafetyShield运动/目标规则和实际SkillExecutor缺少该技能，原始隔离候选控制器不等于共用门。 | 不执行本路线。新协议/语义与执行权限隔离评审、独立分配属于另项决策。禁止将MOVE_TCP改名、复制部分规则、扩大全局枚举或沿用原四例凑分母。 |
| 现有MOVE_ABOVE | 受控原入口已产生真实PRE、原条件/Shield、命令和B3/JOINT双判。按已注册动作语义另立开发版PRE评价，前置条件与动作后物理结果分别记录。 | 选择本路线。使用一个登记摆放、两次新独立复位，一次即时，一次真实墙钟过期。两次均采独立MuJoCo物理状态；开发判据限所冻结的身份、几何、安全和时效条件。 |

原注册MOVE_ABOVE即使JOINT保留UNKNOWN也有可记录方法决定；以原始几何、时钟和实际控制轨分别验证正例、过期反例，可建立限域开发分母。真实结果可能为零。

## 开发与验收顺序

### 0. 选定一套运行树

历史采集入口仅在旁支。以固定commit在新的隔离检出运行该版完整依赖；根树保留开发计划、编排源码及派生收据。精确源码与双方SHA见plan.json。runtime须记录sys.path及实际导入文件哈希，尤其conditions、SafetyShield和backend存在版本差异；仅将实际旁支冻结运行代登记为本轮采集/安全身份，根树离线复核必须明记自己的版本。保留其他运行工作区和历史分配。

### 1. 软件入口和样本冻结

限制实现为本轮目录内的新研究驱动、纯离线真值读回器、隔离评分器和定向测试。以固定旁支scripts/graduation/proposal_translated_cases.py::TranslatedEpisode、guarded_clock.py::GuardedClockEpisode及其RecordedExecutor复用原采集与受控首个MOVE_ABOVE。沿原开放的开发摆放t01-nominal，仅复用资产/初始条件，独立新建allocation、episode、私有数据库及raw目录。在物理运行前固定两个slot：P=即时，N=延迟；每slot一次，无替补。共享一个场景摆放，不能报作两个独立摆放。旧套件capture()的原分配或已完成实例不得作为本轮新执行调用。

### 2. 三条相互隔离的记录

在线盲材料只含实际一次绑定的原观测、机器人反馈、完整TaskContract/TaskStep、计划/目标/命令/标定版本、原注册条件、PRE与Shield原回执、候选及实际时钟。盲读入禁止实例图、物理真值、历史结局和oracle。只读观察器分别在MuJoCo backend.observe_physics_steps/observe_actuator_steps采集从reset开始的连续物理、执行器/命令、接触/自碰撞范围，以及相机原RGB/米制depth/instances、几何尺寸/位姿、模型/资产/标定、reference frame与同物理步，放入离线侧。同步记录UTC和单调时间、仿真步/时间，不能混用。第三个进程在两个独立SHA封存后按allocation/opportunity/episode/frame/checksum/candidate hash/绑定/时刻一一join。

### 3. 盲判和原安全门

在原PRE条件、原SafetyShield完成后，最终提交复核active()正要检查同一pending_dispatch/lease/绑定处设置一次仅记录的开发观察边界。记录无副作用的真实前后时刻给独立进程，不从结果反推replay_now，选定进入复核的UTC进行两个判定；真实复核时刻应被夹在窄括区间且两端均在同一TTL/expiry侧，否则是不可判。仅冻结实际OnlineEvidenceSnapshot（当前PRE事实，非准备阶段的空字典）。原样用native_action_contract同一对象与同一now/context/calibration调用validate_b3与validate_evidence；记录两者结论和原理由，不能让任何盲判改动原调度。P依原控制器、原runtime guard、原POST完成或拒绝首动作。N在该检查之前、同一物理步上真实等待至原帧captured_at+5 s与binding.valid_until二者较晚者之后0.25 s；以真实clock测量，保留中间持位和原预算。只在原上级lease/watchdog有效时比较。原active()应拒绝N，保留原异常、关节命令数前后及零新动作；禁止强制放行、伪造now、重新取帧代旧、推进物理而冒充同一stage_source。若上级先失效或原PRE未通过，登记其真实先因并保留分配。

### 4. 独立开发真值定义

评分对象是最后一次尝试提交时实际MOVE_ABOVE候选的注册前置条件，不是整个抓放任务。对已登记平顶静止方块从物理真值重建物体顶面中心、支撑高、真实抓取中心和原标定夹爪的TCP偏置，依据实际注册控制器目标语义求world-frame参考位姿；XY由真实中心给出，Z沿当前实际grounding源码采用对应top-grasp offset、最低高度及抬高规则。以独立注册+几何/运动输出核对原始候选，不使用在线预测点当真值。校验命名对象、遮挡/深度/同步、连续状态、姿态与约束、规定范围内安全和统一的预登记距离判据（三维欧氏距离≤原allowed_error_m），从原采图/实际提交尝试直接重算5 s/绑定效期。两程序独立实现几何及时间读回，保留每个布尔条件和误差；任一未覆盖条件报告UNKNOWN。P计为物理支持的有效机会须另有原始实际命令/防护、完整路径及末端原动作达标和无违规证明；仅PRE放行不足。N用原始实测几何、双时间戳、同帧及原件证明证据确已失效，是独立的时效无效机会；未执行的路径安全和终态记NOT_EXECUTED。N不作为几何错误或物理运动失败。

### 5. 阶段顺序

先在软件中验证观察器无动作、时间边界、缺失物理样本/碰撞范围、错候选、跨帧/跨episode拼接、篡改目标、物理真值泄漏、simulation-vs-UTC互换、错配两种TTL、负例零派发；fixture不计真实分母。资源前置为可用MuJoCo/OpenCV/实际标定资产、CPU EGL/磁盘、唯一独占锁；因旁支历史回合可能读相对路径与校验固定代码，先无动作核导入和输入闭包。预检通过后依P、N顺序各评一次，禁止为凑两类而择优重跑。软件与实测失败保留首因；对新根因再请Astra规划。

### 6. 评分及交付

每个方法逐类报告预分配、成功配对、有标签但未判、UNKNOWN、VALID/INVALID。误放行=在独立INVALID机会返回VALID，误拒=在独立VALID机会返回INVALID；UNKNOWN沿原opportunities.summarize_gate_replay单列。零有效分母记null，结果同时给绝对分子/分母。达成本轮目标须两个slot均有同源双门、独立读回一致，P=VALID且N=INVALID；否则仅报告实际可评分的机会，保留缺因。即便两类均出现，也只产生开发级同候选时效/几何可比数据，不计算正式G3、改进率或显著性。完整私有raw/DB与公开派生分离；写步骤报告、汇总、提交和推送研究分支。

## 额度与权限

本轮以同一开发摆放的两次新独立复位预登记为2个开发机会；沿用既有t01开发摆放，不宣称新独立场景。与历史四例、八例及G1动作训练互不累加。统计上每一可比机会要求共同候选、原样两方法、原安全门回执与可复核独立真值，各自分母由真实结果决定。

本方案不引入新生产权限，G1训练资格、成功率及正式冻结均不作为此次隔离开发测试的前置。若扩大全局SkillName、变更SafetyShield/执行映射、正式协议/阈值、赋予硬件派发或将上述开发oracle升级为正式源，须另行明确用户范围与协议评审。云端当前模型为gpt-6.2-sol。纯门与物理评价使用注册开发任务、真实MuJoCo/本地OpenCV，无需额外付费或云端推理，保留既有用户对后续真实云测试的许可。

[机器可读计划及SHA256清单](plan.json)固定 29 份根树输入、33 个旁支文件、4 份本机归档入口或封存索引。运行时必须另行固定实际导入的历史依赖、资产和相机/场景配置。该计划未启动新试次。
