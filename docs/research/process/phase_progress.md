# 阶段进度

**2026-12-05 G4 抓持后恢复反序实跑。** 新种子 908809524 的 B4、LOCAL 各真实请求 GPT‑6.2 Sol 一次，停稳求助后经过 10 秒云图和 5 秒本地图复核，两臂均放稳且最终物块中心一致。故障至放稳为 7.209 和 5.895 秒，双冷读一致。正式 G4 新增零。[反序结果与双冷读](../../../artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-g4-held-recovery-counterbalanced-development-pair-20261205/step-report.md)

**2026-12-05 B0 SQLite 初始化候选并发对照。** 正反序 60 次库初始化中，独立写者提交删除索引后，原初始化首返已修复索引，候选首返仍缺索引。下一次原读自动修复会掩盖差异。补充七类边界正反序一致，双冷读通过。候选停止于语义准入，正式 B0 为 0/480。[原始反例与双冷读](../../../artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-sqlite-initialize-exact-schema-fast-path-20261205/step-report.md)

**2026-12-05 B0 原生 WAIT SQLite 热点。** 两对有无探针实际扰动为 0.437 和 0.181 毫秒/步。作业库每臂独占约 11.8 秒，反复初始化约 7.0 秒，10,091 次 Bootstrap 均命中原视图。同签代十一项原生负控、逐步核票及双冷读通过。初始化具备继续验证的成本空间，单项减少仍不足以达到实时。正式 B0 为 0/480。[归因计时、样本和证据](../../../artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-post-serial7-wait-residual-attribution-20261205/step-report-serial8.md)

**2026-12-05 B0 同签代四臂 WAIT。** 按 A1、B1、B2、A2 完成。两对交付各省 6.785 和 6.879 秒，B 的实时速率为 0.245 和 0.246。每个真实 WAIT 步的新鲜令牌均可追踪，首八步物理与控制向量相同。十一项同签代负控均有命令级原件，取消及撤租保留原退出 1，停后零积分。B 批内仍约有 11.6 秒未分类。正式 B0 为 0/480。[四臂计时与控制原件](../../../artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-signed-release-fresh-token-pair-20261205/step-report-serial7-pair.md)

**2026-12-05 B0 签名令牌原生负控。** 同签序号 6 实跑十一例。九例逐命令核验接受保持关节和急停、停后零积分，变更提交到急停接受 8.302 至 17.601 毫秒，正反序冷读一致。取消和撤租已锁存急停、零普通动作并闭合租约，外层 owner 复查自然退出 1，缺命令级原件。四臂计时等待该证据，正式 B0 仍为 0/480。[原生负控和边界](../../../artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-signed-release-fresh-token-pair-20261205/step-report-native-controls.md)

**2026-12-05 B0 四臂对照的令牌预检。** 原生产 SQLite 读入口正反序各通过 11 项真实写者负控，撤销、换票、取消、撤租、两个库换 inode 以及到期等号都在下一次检查拒绝。独立无网沙盒通过实际只读根，并拒绝可写子挂载。首个钥匙权限拒绝和原撤租语义留存。本轮未接入 MuJoCo worker，四臂计时待实跑，正式 B0 为 0/480。[真实提交与只读预检](../../../artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-signed-release-fresh-token-pair-20261205/step-report-preflight.md)

**2026-12-05 B0 私有已签发布原生 WAIT。** 原守卫完成 7 次采集、985 个 WAIT 步，回包交付 19.469 秒，仿真与墙时之比 0.211。保持关节和急停均被接受，零停后积分、零普通动作、零放置、零新云请求。39 个归档安装包核查 54 个精确补件，实际文件加载闭包与原件双冷读通过。全量跟踪超时和影子闭包拒绝保留。四臂对照待实跑，正式 B0 仍为 0/480。[实际采集、保护命令和完整原件](../../../artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-immutable-release-native-wait-20261205/step-report.md)

**2026-12-05 B0 已签私有只读发布预检。** 两个独立无网沙盒在测试签名序号 3 完成。702 个项目文件、55 个角色登记源及预检中的实际模块与平台映射通过校验，复得场景原摘要。双冷独立验签八次真实 SQLite 提交，撤销、旧票据、换代、换库和实际可写子挂载均拒绝。零动作、零积分、零云。原生 WAIT 整段尚未对照，正式 B0 仍为 0/480。[发布树与撤销证据](../../../artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-immutable-role-release-admission-20261205/step-report.md)

**2026-12-05 B0 源核验词法祖先对照。** 18 组文件观察和结果一致，包含 7 组独立写进程，双冷读和 5 项负控通过。直接父列表构造由 56 次降为 2 次，保留实际逐文件检查和读取。两组无探针对照每次中位净省 0.426 和 0.518 毫秒，候选未达原生准入。同一 95 节点复验 89 通过、6 跳过，正式 B0 仍为 0/480。[等价对照与计时](../../../artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-source-inventory-path-cost-20261205/step-report.md)

**2026-12-05 B0 作业库读与源核验诊断。** 真实作业库正常对照从四次初始化、七个连接降到三次、六个，但退役库自动修复和坏表拒绝在两项独立换库对照中发生变化，候选判退。用四个原生案共同登记的 55 个源反序复测，核验约 6.7 毫秒，含 457 次符号链接检查及 56 次路径解析。同长改字节和父目录符号链接均拒绝。46 项定向回归和反序冷读通过。正式 B0 为 0/480。[永久记录](../../../artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-fresh-wait-job-read-20261205/step-report.md)

**2026-12-05 B0 原生 WAIT 耗时归因。** 两对断网 MuJoCo 完整对照、同态前八步和反序冷读通过。角色与源文件检查、租约与作业库各耗时约七秒。10,181 次 Bootstrap 读取均命中已验证的精确行，完整重放零次。两大耗时差低于探针扰动，整段速率仍约 0.20。56 项定向测试通过、6 跳过，四个读回负控拒绝。四次均实测保护停机，无放置和新云请求，正式 B0 仍为 0/480。[实测分类与原件](../../../artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-native-wait-throughput-attribution-20261205/step-report.md)

**2026-12-05 B0 回包交付与登记技能。** 142 项定向回归通过。同一历史 Sol 回包在隔离原生 worker 中，等待推进从 2,299 步降到 987 步，交付从 47.004 降到 20.542 秒。两次均实际保护停机，零普通技能，零稳定放置。SQLite 软件对照采用完整八步草案，拒绝首步 HOME。实际等待速率约 0.20，未达 1:1 或本地 5 秒门，未新发付费请求，正式 B0 仍为 0/480。[原件、回归和准入](../../../artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-live-plan-delivery-admission-20261205/step-report.md)

**2026-12-05 B0 逐案来源与真实 Sol。** 普通结算入口发布版本化案级来源，76 项定向测试通过。新开发案 `984587` 一次真实 GPT‑6.2 Sol 请求，774 tokens，应用输运 3.803 秒，worker 约 51.601 秒才记录返回。原案首步 HOME 的注册约束拒绝经 SQLite 原稿复算。安全停机，零技能，物块区外。58 个案级原件与闭合租约两次复核一致，正式 B0 保持 0/480。[真实结果和后继证据](../../../artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-case-source-contract-20261205/step-report.md)

**2026-12-05 B0 采用前的原生原件。** 新开发试次 `984585` 由普通 MuJoCo worker 运行，本地 PLAN 在发送前丢包。完成 391 个积分步、两条真实保护命令，零普通技能，物块仍在目标区外。两次只读复算一致，八个篡改对照和 131 项定向回归通过。新侧件封存了停机前控制、逐步积分和锁存原件，正式 B0 新增零组。[原件、验收与复现](../../../artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-preplan-original-physics-20261205/step-report.md)

**2026-12-05 B0 v3 原件与正式读取入口对照。** 历史、当前两套真实审核都先因984583开发槽缺逐案分配而拒绝。独立验证亦确认缺 v2 context、v3 未发布逐步物理/执行器向量。真实记录保留386个积分、2条保护命令、停后0步，独立核对的派生结局为物块区外。779份归档和31份原件通过，12项负控拒绝，双冷读一致。旧有回复试次及异协议 Workbench v4 保持各自证据。正式 B0 仍为0/480。[真实审核入口与逐项缺口](../../../artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-v3-original-audit-20261205/step-report.md)

**2026-12-05 B0 同库新连接的所有权与撤销对照。** 真实作业和发布锁下，18 次读取的两组中位数从 34.200/34.302 毫秒降为 19.240/19.330 毫秒，连接由每次七个降为一个。真实协作写者提交后，取消、释放、撤销与结束尝试在下一观察拒绝。未协调提交在当前快照不可见，换走再换回的文件仍被接受。另实测发现迁移行缺失会被原私有候选误接受，修订后删除、追加和改写迁移行均拒绝。生产保持原读法，正式 B0 仍为 0/480。[所有权计量](../../../artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-fresh-owner-release-snapshot-20261205/step-report.md) · [迁移实验](../../../artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-owner-release-migration-binding-20261205/step-report.md)

**2026-12-05 当前 Sol 名义角色。** 运行源 `41628692` 已实发 4 笔 GPT‑6.2 Sol 请求，各一对真实仿真 RGB/深度图。4 笔均命中物块及目标区，3,108 tokens。双无网预览与实发请求完全一致，双断网生产冷读一致。零积分、零命令，正式 B0 仍为 0/480。[实跑收据](../../../artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-current-41628692-sol-role-20261205/step-report.md)

**2026-12-05 B0 私有只读发布。** 原生产来源验证实际使用 54 件，现行配置中新增 `visual_capture_only.py`。在 AB/BA 两次隔离对照中，独立宿主写者使共享只读 bind 的底层原 inode 改字节并触发原拒绝，私有只读复制持续验真。两种顺序中，私有树完整验证耗时中位数 144.637 与 146.815 毫秒，高于整批 33.333 毫秒门槛。角色撤销与八步实际实时仍待验收。[私有发布原件和计量](../../../artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-private-release-source-20261205/step-report.md)

**2026-12-05 r593 标记深度轴向隔离。** 九帧盲读和反序评分逐字一致，8 项检查通过。标记中心深度最大误差从 0.696 降到 0.183 mm，加入法向估计后 100 mm 外推令一倍范围内的顶面区间扩大到 40–45 mm。原必需域内，理想顶面深度辨出 31 条内部遮挡光线，遗漏全部 23 条边缘遮挡光线。三清晰和六遮挡均为 UNKNOWN，正式校准仍为 0/9。[轴向与边缘归因](../../../artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-g3-r593-marker-depth-pose-20261205/step-report.md)

**2026-12-05 r593 同域遮挡可辨识测试。** 复算同祖先的 622 帧误差。随后在固定镜头与姿态下实拍九次，实例确认三张完整与六张真实遮挡。约 19 mm 的一个内部遮挡只在最紧经验范围产生明确前景冲突。连续判据对三个清晰例仍为 UNKNOWN，原安全门保持。独立双盲和双评分一致，正式动作组 0/9。[真实对照、阈值与原件](../../../artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-g3-r593-real-occlusion-controls-20261205/step-report.md)

**2026-12-05 r593 单动作教师入口。** 现有 CLI 已能准备唯一首槽并独立双读。163 项定向回归通过。同配方 MuJoCo 在第 120 步识别 ID7，但旧外轮廓门拒绝。完整目标投影和实例原件各有 202 像素，无前景遮挡，完整栅格轮廓的原凸性比仍为 0.904。首槽未消费，正式校准组为 0/9。[配方、拒因与原件指纹](../../../artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-g3-r593-first-action-calibration-20261205/step-report.md)

**2026-12-05 Workbench r593 顶视登记采集。** 普通队列用已选 ID7/75 mm 资产完成第 0 步原生采帧。同状态 RGB、深度、实例证据和实际 SQLite 尝试均经独立双冷读。实测 404 标记像素，中心误差 0.745 mm，遮盖对照 UNKNOWN。此前保留两个历史试次，其中一次在初始化后失败，一次真采集因尝试号来源错误未验收。定向回归 174 项通过。零积分、零控制命令、零云请求，正式校准组仍为零。[试次、原件及复现入口](../../../artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-g3-r593-first-teacher-entry-20261205/step-report.md)

**2026-12-05 Workbench 在线 v4 的真实 Sol 验证。** 定向回归 246 通过。四笔角色复验与一笔普通 Workbench GPT‑6.2 Sol 请求实际完成。原建议两处 10 秒门通过。实际 TAKEN 后取得新 SOURCE，扣重拍预算一次。第 120 步安全停机，零普通技能和停机后积分，物块还在区外。两独立冷读得到同一在线 v4 COMPLETE，确认了实际作业、计划采用、重拍、终态与租约释放。旧 v3 终态不匹配原样保留，正式 G3 放置无新增。[真实调用、落点与双读](../../../artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-g3-v4-workbench-live-source-20261205/step-report.md)

**2026-12-05 Workbench v4 原始图。** 软件回归 177 通过。独立无网 MuJoCo 0524 在第 120 步锁存急停，停机只用原有两次物理读取，之后零积分。三帧、两命令、120 步都能从 38 件原件重建，双冷读一致。v4 源图 COMPLETE，旧 v3 保持 INVALID。停机后帧与跨界帧的软件对照已验证，正式在线来源、校准与放置仍待实际准入。[原生验真与回归](../../../artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-g3-workbench-versioned-original-graph-20261205/step-report.md)

**2026-12-05 Workbench 零步急停的独立证据。** 定向回归 88 通过。离线原生试次 0523 在第 120 步完成 hold 和 emergency stop，零额外积分。前后采样 0.136 和 0.134 毫秒，仅急停锁存位变化。双冷读复核原 RESET 内唯一采帧和 247 项操作分配，22 组负控均拒绝。新附属证据为 COMPLETE，原 v3 仍因终态不匹配为 INVALID。普通视觉入口拒绝离线诊断模式。零云请求、零技能、零放置与零正式样本。[原生原件、回归与双冷读](../../../artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-g3-terminal-native-reset-capture-ledger-20261205/step-report.md)

**2026-12-05 Workbench 真实 Sol 过期重拍。** 同代四笔双图名义请求全部命中物块和目标区。新入队 2026120522 实发一笔 GPT‑6.2 Sol，八步计划获采用。预登记返回后等待 1.182 秒，两个十秒门通过。拍摄前独立证实 TAKEN，预算扣一次，在第 120 步取得新 SOURCE 并安全急停，零普通技能、未放置。两次独立冷读一致，v3 仅保留原急停终态不一致。新帧盲读得一个红色和一个绿色组件，顶面高出支撑 68.294 毫米，姿态仍为 UNKNOWN。[真实云端与顶视实拍](../../../artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-g3-workbench-live-sol62-capture-only-20261205/step-report.md) · [新帧盲读](../../../artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-g3-workbench-captured-frame-identity-20261205/step-report.md)

**2026-12-05 Workbench 过期首帧的一次性只采集。** 定向回归 235 通过、2 跳过。真实工作台和 MuJoCo 在新种子 2026120510/11 分别采用同一冻结 Sol 回复。首帧有效的对照无重拍票，过期对照扣一次预算，独立 SQLite 连接在相机调用前读到 TAKEN。第 120 步取得第二张 RGB-D 并安全停机，两臂零普通技能、零外呼和零放置。已有 v3 锁存终态不一致仍保留。[工作台入队、冷读与验证](../../../artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-g3-workbench-capture-only-transaction-20261205/step-report.md) · [新帧身份识别计划](../../../artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-g3-workbench-captured-frame-identity-20261205/plan.md)

**2026-12-05 Workbench 停机命令与重拍准入。** 视觉失败出口记录真实停机父区间，136 项定向回归通过。独立真 MuJoCo 诊断在第 120 步停机，两条命令的父引用和原时标均经双冷读验证，未投递技能，物块未放置。v3 只剩同一步急停锁存的终态不一致。SQLite 四个对照显示，云计划 10 秒窗采用后，普通重拍在本地首帧 5 秒时可申领，5 秒加 1 纳秒即在写路由前拒绝。本轮零新增云请求和正式试次。[实际停机与回执](../../../artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-g3-workbench-safe-stop-interval-fix-20261205/step-report.md) · [重拍对照](../../../artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-g3-workbench-capture-only-authorization-20261205/step-report.md)

**2026-12-03 RGB-D 标记登记与扩展回归。** 匹配生产深度校验的开发标记登记和 P5 夹具已建立并通过原 283 项扩展回归，保留此前 45 项来源拒绝。新实拍在 45 毫米标记组识别 ID7，无标记组返回 UNKNOWN。当前去重 692 项定向检查通过，已实际完成的 Sol 名义角色绑定经离线复核有效。[来源、实拍与完整回归](../../../artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-rgbd-vector-mask-marker-registry-20261203/step-report.md)

**2026-12-03 RGB-D 生产优化与 Sol 复验。** 向量化深度掩膜已接入生产，401 项定向回归通过。NVIDIA EGL 新回合完成 600 步与 601 帧，均检出 ID7，2.5 秒模拟用时从 24.868 秒降至 18.413 秒，实时门仍未达。GPT-6.2 Sol 四次真实名义请求全部命中物块和目标区，实发请求逐字匹配出站审查，当前轮无物理命令。Astra 计划、原始失败、出站审查和双冷读已归档。[软件、原生 GPU 与云端证据](../../../artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-rgbd-vector-mask-production-20261203/step-report.md)

**2026-12-03 G3 硬件 EGL 原生实跑。** 在真实 NVIDIA EGL 设备上完成 600 步及 601 帧，全部识别 ID7。物理状态与软件参考逐步一致。2.5 秒模拟用时 24.868 秒，软件参考为 37.545 秒，墙钟实时门仍未达。独立零步计时中，硬件 RGB-D 观测转换与校验中位数仍为 16.879 毫秒。双冷读一致，正式 G3 无新增。[零步对照、原生时序与耗时归因](../../../artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-g3-renderer-realtime-discrimination-20261203/step-report.md)

**2026-12-03 G3 带标记目标运动。** 新开发槽完成 600 步及 601 帧同步 RGB-D，物块施力段沿 +Y 实移 44.523 毫米，601 帧均检出 ID7。施力段标记中心误差中位数 1.626 毫米、P95 2.105 毫米。模拟相邻间隔 4.167 毫秒，实际最大间隔 81.072 毫秒，1:1 实时未达。零外部机器人指令、零云、零硬安全事件，双冷读一致，正式 G3 无新增。[实跑、首槽停步与双冷读](../../../artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-g3-marked-family-target-motion-20261203/step-report.md)

**2026-12-03 B0 密封源码加载。** 两份独立 570 文件源码包逐字节一致。兼容入口密封加载 145 个项目模块，原生只读预检加载 150 个，普通角色和 53 项来源检查均通过。隔离磁盘替换后，封印仍执行原字节，来源守卫仍拒绝磁盘变化。虚拟路径的真实角色拒绝已保留，现行磁盘核验和租约条件尚在，正式 B0 无新增。[实际入口、反证和冷读](../../../artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-sealed-import-runtime-20261203/step-report.md)

**2026-12-03 B0 采帧冻结候选的原生八步。** 当前候选真实 GPT‑6.2 Sol 名义复验四次均命中物块和目标区，双读一致。新种子 984576 在 4,848 项几何中通过排重，经原 worker 实跑八步一次。整批 347.308 毫秒，批末采帧结束通知 8.249 毫秒，整批仍超出 33.333 毫秒门。原生时段零云和零动作，正式 B0 无新增。[实跑、读回与三次预检失败](../../../artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-sensor-frame-freeze-native-20261203/step-report.md)

**2026-12-02 G3 带标记被动积分。** 当前后端逐步完成 1,200 步，模拟 5.000 秒，实际 21.413 秒，未达到 1:1 实时。21 帧均识别 ID7，物块最大偏移 0.109 毫米，零外部命令、零云，逐步无硬安全事件。两个冷读一致，正式 G3 无新增。[原生采集与逐步复算](../../../artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-g3-marked-family-collection-entry-20261202/step-report.md)

**2026-12-02 当前 Python 增量与 SQLite 夹具。** 当前树收集 5,191 项，74 项新增或重新参数化节点首次有三个投影夹具收集错误。修正后正反序各 12 项通过，增量为 68 通过、6 个后端跳过，六项对应 SQLite 均通过。显式数据根的两个真实 RGB-D 节点仍缺完整部署。[测试与数据回执](../../../artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-projection-fixture-root-fix-20261202/step-report.md)

**2026-12-02 G3 带标记资产加载核验。** 当前 MuJoCo 对照原模型及开发覆盖两组，各比较 449 项加载字段，最大差为 0。四份模型局部夹爪几何均通过，开发顶视匹配静态实拍。原 pilot 编译器、校准采集入口和应用校准索引入口均拒绝此开发配方作为正式动作依据。双读一致，0 作业、0 积分、0 云，正式 G3 无新增。[加载对照与三道原准入](../../../artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-g3-marked-family-recipe-bridge-20261202/step-report.md)

**2026-12-02 G3 已选 ID7 标记静态实拍。** 当前 OpenCV 在标记组识别 ID7，在同相机无标记组返回 UNKNOWN。正例标记中心偏差 0.545 毫米、最大平面残差 0.372 毫米。原 K 与外参标定版本匹配，两组均零积分、零动作、零云，双读一致。当前 worker 标记资产族的动态校准仍待验证，正式 G3 无新增。[实拍配对与独立复算](../../../artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-g3-marked-family-static-calibration-20261202/step-report.md)

**2026-12-02 G3 当前角色真实复验与标记准入。** 当前 661 项导出获得 GPT‑6.2 Sol 四次真实名义双图通过，帧到本地几何检查 4.918–5.378 秒，双读一致且零动作。随后原编译器拒绝历史 ID7 标记资产进入当前默认家族；当前默认资产符合抓取校准但没有 ID7。真实动作作业尚未分配，正式 G3 无新增。[名义请求](../../../artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-g3-native-commit-live-role-20261202/step-report.md) · [实际资产准入](../../../artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-g3-marked-pilot-asset-admission-20261202/step-report.md)

**2026-12-02 G3 当前提交留证。** 原视觉门与实际 worker 可选私有采集，保留门所用的同一个 UTC、单调时钟区间及完整验证契约。89 项回归与 23 项相邻 worker 定向检查通过，4.99 秒 UNKNOWN、5.01 秒 INVALID，均零派发。软件回执两次独立复算一致，当前接线待重新认证角色后实跑，正式 G3 无新增。[提交采集与软件回执](../../../artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-g3-native-commit-sink-20261202/step-report.md)

**2026-12-02 G1 两槽当前授权复核。** 五项拒签反证通过。训练代 01f2a8cd 的 fit-a 和 fit-b 源码、配方与资源复核通过，生产批准在独立公钥登记处拒绝。新只读回执 SHA256 为 b002e29e387cdfbdbae89743c11576af3b36a53199876ec9db91e8f130c303ac，原生初始化、训练及硬件仍为零。[原入口与同代回执](../../../artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-g1-worker-authority-receipt-20261201/step-report.md)

**2026-12-02 B0 向量深度候选原生八步。** 新 Sol 名义来源经原 worker、SQLite 调度和租约核验 53 项。排重后种子 984572 完成八步一次，零云调用和零控制指令。批末采帧通知 16.396 毫秒，完整八步 364.621 毫秒，高于 33.333 毫秒实时门。双冷读一致，正式 B0 无新增。[原生测量与归因](../../../artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-vector-depth-worker-admission-20261202/step-report.md)

**2026-12-02 B0 向量深度候选真实 Sol 复验。** 既有凭据和软件 EGL 单帧经过零网络复验。候选用 GPT‑6.2 Sol 实发四次同步双图请求，四次均命中物块与目标区，从帧采集到几何复核为 4.008–4.704 秒。双读一致，零动作。向量候选获得开发名义来源包，本次名义探针完成时八步实时门尚未验证。[真实请求与双读](../../../artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-vector-depth-role-requalification-20261202/step-report.md)

**2026-12-05 Workbench 真实采用八步并由原帧门拒绝。** 新方案定向 198 项通过，旧版基线对账 371 通过、2 跳过。四笔同代角色复验均通过，真实红块 PLAN 单笔 849 token，5.005 秒回包，两处 10 秒检查均通过。原八步完整采用，v3 来源已绑定。OpenCV 在原 5 秒跟踪门明确拒绝，零技能、零 ACK，安全停止，物块区外且稳定放置 0 秒。绑定原件的 v3 一致性为 INVALID，确认零步停机的终态急停状态差异与缺失的操作父区间。两个独立冷读一致，核验 231 个归档文件，正式 G3 零新增。[实际试次与终态](../../../artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-g3-workbench-registered-skill-admission-20261205/step-report.md) · [新帧复核计划](../../../artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-g3-workbench-post-adoption-fresh-capture-20261205/plan.md) · [原始记录复核](../../../artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-g3-workbench-bound-stop-raw-consistency-20261205/step-report.md)

**2026-12-05 Workbench 10 秒建议实跑。** 新策略的定向回归 318 通过、2 跳过。四笔同代 GPT‑6.2 Sol 角色复验通过，真实红块作业单笔 774 token，5.474 秒回包，Worker 与 SQLite 原始帧龄上界分别为 5.644 与 5.982 秒，两门通过，十步原建议进入第 4 版。原计划采用未通过，物块区外，零动作、零停机后步、零稳定放置和零正式样本。双冷读复现首步 `HOME` 未注册的编译阻断，真实首异常尚未留证。复核 230 个归档文件。[真实回包、时钟、动作及落点](../../../artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-g3-owned-plan-ten-second-window-20261205/step-report.md) · [原技能约束的 Astra 计划](../../../artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-g3-workbench-registered-skill-admission-20261205/plan.md)

**2026-12-05 Workbench 的真实 Sol 试次。** 固定 S01 走普通入队、专属 MuJoCo worker 和原安全门。一笔 GPT‑6.2 Sol 请求实耗 747 token，原帧至回包 5.744 秒。开发指令错写蓝块，原相机帧只有红块，Sol 请求重观测。作业保留第 3 版待决 PLAN，随后安全停止，零普通技能、零放置、零正式样本。外层 10 秒已满足，独立的原生 5 秒父窗与拒绝相符，实际完成守卫缺少同域时标。归档冷读复核 134 个文件。已登记 PLAN 专用 10 秒策略的 Astra 计划，尚未实施。[实际试次](../../../artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-g3-workbench-bound-positive-20261205/step-report.md) · [回包与原生时钟证据](../../../artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-g3-workbench-complete-plan-refusal-20261205/step-report.md)

**2026-12-05 Workbench 原 PLAN 时钟基线。** 七项隔离软件对照通过。原始采集后 5.000 秒可写入不可用建议，5.001 秒在 worker 完成前拒绝。前一关 4.999 秒通过后，SQLite 若在 5.001 秒提交也独立拒绝，原待决版本不变。零云、零积分、零正式样本。[边界测试与收据](../../../artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-g3-owned-plan-ten-second-window-20261205/baseline-report.md)

**2026-12-05 B0 等待守卫分项。** 当代发布版只跑守卫约 300 毫秒，来源校验约 118 毫秒，作业读取、租约和取消合计约 140 毫秒。四项均按零耗时估计仍余约 42 毫秒，已超过八步 33.333 毫秒整窗，尚未计入积分与渲染。本次没有新原生试次或正式样本。[计量与分项收据](../../../artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-current-guards-accounting-20261205/step-report.md)

**2026-12-05 GPT‑6.2 Sol 同代角色及真实 PLAN 丢包。** 四笔名义双图请求全部通过，真实用量 3,099 token。独立场景 984583 在本地丢包后 0.384 秒触发保护，内外均结论 MODEL_REQUEST_FAILED，正常导出命令及故障记录。零技能、零停机后积分，物块仍在目标区外。三次冷读一致，正式 B0/G3 零新增。[原生实测与角色回执](../../../artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-plan-wait-live-sol62-role-20261205/step-report.md)

**2026-12-05 原生 PLAN 等待失效。** 候选在既有逐物理步观察器检查已到失败。真实隔离 MuJoCo 对照保留原完整批次、采集步号、原 RGB-D 字节与守卫；注入首步失败时止于 121，零后续积分或批尾采集。发布基线定向回归 198 项、主检出兼容 23 项通过。同代 worker 与正式门仍待单独核验。[本轮实测](../../../artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-plan-wait-native-batch-capture-20261204/step-report.md)

**2026-12-04 G3 原生 PLAN 丢包。** 独立历史同代模拟种子 984580 完成 120 步落稳和首帧。30,325 字节请求在本地 30.536 毫秒结算，零远端调用。归属作业超时后在第 1,416 步保护停止，零技能、零后续积分，物块仍在目标区外。两次拒网冷读核对 705 项原件。原始记录仍未绑定，正式 G3 无新增。[原生与只读回执](../../../artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-g3-bound-raw-transport-20261204/step-report.md)

**2026-12-04 G3 校准原件冷读。** 旧代 423 项源码逐件验真，R468 和 R470 各两次只读回执均与历史逐字一致。首组两次尝试同一 seed，联合界为空。本机八个真实来源包均未绑定，无完整 v3 记录对和应用校准目录。[R439 证据与目录盘点](../../../artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-g3-r439-originals-and-catalog-20261204/step-report.md)

**2026-12-04 G3 单像素无效深度。** 原实拍及同次 Sol 原回复在干净帧上复现抓取几何。只清零目标右邻的一个深度像素及有效位后，原局部抓取深度门请求重观测。两次系统调用审计确认盲读取范围。当前标记资产仍被正式 pilot 场景编译拒绝，B3/JOINT 提交和正式 G3 均无新增。[同帧对照与预检](../../../artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-g3-native-depth-invalid-20261204/step-report.md)

**2026-12-04 GPT‑6.2 Sol 抓持后 LOCAL／B4 开发配对。** 同一已抓持检查点、同一双图及前缀，两臂各实发一次。LOCAL 仅 LIFT 获准修改，B4 为完整四步。两臂各闭爪一次、抓取重提零，并分别在 7.903 和 8.319 墙钟秒核验放稳。付费冷读一致，正式 G4 无新增。[配对与复现](../../../artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-g4-sol62-held-pair-20261204/step-report.md)

**2026-12-04 G4 生产墙钟硬限位开发资格。** 独立候选在真实 BOOTTIME 和教师派发路径第 10 步越限停住，无后续命令、控制或积分。无越限对照推进至第 25 步。双独立冷读确认失败回执和无放置资格，原池13槽复核一致，正式在线零新增。[两案实测](../../../artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-g4-hard-limit-wall-owner-20261204/step-report.md)

**2026-12-04 G4 首次硬限位停止开发验证。** 原 0013 在第 1,625 步首次越限后，仍接受 299 条命令并积分 1,490 步。隔离开发候选在原日志重放保留末次触发样本，在真实 MuJoCo 夹具第 10 步阻断后续动作。无越限对照继续推进至第 25 步。本轮未运行正式墙钟所有者或占用原池新槽。[原始推导与回归](../../../artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-g4-0013-live-joint-limit-stop-20261204/step-report.md)

**2026-12-02 G4 原池 0013 实跑与停批。** 原回归在软件 EGL 下 120 项通过。实跑时教师接近动作执行 1,919 步后超时，末端位置误差 89.052 毫米。右指另有 225 步越限，末态物块距目标区中心 227.720 毫米。独立双读一致，0014、0015 未分配。原池 7 条 PROVEN、6 条 FAILED，187 条未分配，正式在线零。[原入口与实跑](../../../artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-g4-canonical-prefix-0013-20261202/step-report.md)

**2026-12-02 B0 批量深度掩膜校验。** 三帧原件、65,551 个位型及无 NumPy 回退产生相同结果。A→B、B→A 的完整同步采帧结束通知分别复测，六项各净省 12.549–13.167 毫秒并过软件门。原生实时门未复跑，正式 B0 无新增。[隔离候选与双读](../../../artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-recording-critical-path-20261202/step-report.md)

**2026-12-02 G4 原池 0013 只读资格与独立受力。** 原入口预检通过，未分配 0013。新开发故障净移 8.196 毫米，右指首次接触广义力 −0.917 N，开度随后减少。接近在 2,400 步截断，两指无越限。双冷读一致，原池 12 条分配与正式在线零新增。[实际测力与原池回执](../../../artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-g4-readiness-after-0012-20261202/step-report.md)

**2026-12-02 G3 历史原生时钟。** 两份 MOVE_ABOVE 原始快照在守卫区间两端各作两门复核。即时槽仍为 B3 有效、JOINT 未知，过期槽均拒绝，原独立标签分别有效和无效。区间宽 2.677、3.356 毫秒，精确提交时刻仍缺，正式计数维持原样。[真实来源的双读回](../../../artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-g3-native-blind-source-20261202/step-report.md)

**2026-12-02 G3 双门盲回放。** 同一 T8a 软件归档在两个可能的在线契约下分别得到 `VALID` 和 `INVALID`。新软件入口让 B3 与 JOINT 使用同样的候选和盲输入摘要，评分端再合并独立标签。盲回放和标签复核均双读一致，模拟 FINAL 未获准入，正式 G3 零新增。[配对软件回执](../../../artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-g3-gate-source-integration-20261202/step-report.md)

**2026-12-02 Harness 离线 CLI。** 旧 wheel 清洁安装的契约、状态机和游标通过，控制台及模块入口缺失。候选重新装入全新环境，`bigsmall demo` 与 `python -m cloud_edge_robot_arm demo` 从仓库外实测四份 JSON 一致，无凭据或网络。两种帮助和三类错误参数均核验，10 项定向软件测试通过。[安装与 CLI 回执](../../../artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-harness-offline-cli-20261202/step-report.md)

**2026-12-02 G3 标记表面深度。** 五份冻结 RGB-D 两次盲读一致。实际 LIFT POST 两个颜色分量分别有 8 和 9 个像素符合 10 毫米描述阈值，另一个前景像素比预测表面近 202.098 毫米。正确 ID7 旁的投影外干扰块被隔离，深度相容的外物仍然不可辨。原 LIFT 身份保持 `UNKNOWN`，正式 G3 无新增。[逐像素与对照](../../../artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-g3-marker-fragment-stereo-free-20261202/step-report.md)

**2026-12-02 G4 接近段步数中断。** 首次开发 A 因诊断摄影机初始化时序退出，恢复后完成 `MOVE_ABOVE` 并进入 `APPROACH`。第 2401 步积分前触发 2400 步上限。双冷读确认部分接近段左指 220 步超限，右指零超限、零物块接触。B 未启动，历史右指越限原因待证，正式在线无新增。[原始中断与双冷读](../../../artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-g4-finger-observer-bound-20261202/step-report.md)

**2026-12-02 B0 不可变来源与采帧队列。** 两组普通权限对照证实内核封印保护原件字节，普通 Python 导入仍可从替换路径读取新版。SQLite 撤销后的新查验均拒绝，私有接收器与租约仍缺共同提交顺序。48 帧落盘确认均超过 33.333 毫秒，原生仅物理、录制和 RGB-D 已耗时 64.437 毫秒。正式 B0 无新增。[原生分量与对照回执](../../../artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-enforced-generation-feasibility-20261202/step-report.md)

**2026-12-02 GPT‑6.2 Sol 真实过期拒绝。** 实际发出一笔双图请求，回包时云帧年龄 6.865 秒。经停稳状态的受控等待与本地重拍，原门在云帧 10.826 秒、本地帧 0.318 秒时拒绝。两个独立冷读验证零后缀派发，物块仍由夹爪持稳且位于目标区外。首次付费开关缺失的启动无预算消耗，原失败保留。正式在线 G4 无新增。[真实请求与物理终态](../../../artifacts/research/process/20261004-ced-development/astra-rounds/round-one-live-sol62-expired-refusal-20261202/step-report.md)

**2026-12-02 B0 来源校验的实时余量。** 两个新 SQLite 软件作业实测活动检查每次重读并哈希 53 项来源，完整 WAIT 各 212 次。清单核验之外的角色计算只有 0.267–0.277 毫秒，纯内存候选未达试验门。原生 984569 即使按独占分量扣除全部来源开销，其余仍有 208.326 毫秒，原门为 33.333 毫秒。[实测与边界](../../../artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-owner-source-audit-20261202/step-report.md)

**2026-12-02 G4 原池 0012 双判据拒绝。** 原实跑方向净位移 4.617 毫米低于 5 毫米。教师窗口另有右指滑动关节连续十步越界。两个独立冷读结果一致，0012 保留一次失败并按许可停批。原池七组通过、五组失败、188 未分配，正式在线零。[实跑及双判据物理复算](../../../artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-g4-canonical-prefix-0012-20261202/step-report.md)

**2026-12-02 B0 采帧候选原生复测。** 两棵隔离树各 185 项同节点通过。新场景 984569 的八步 WAIT 由原 worker 执行，实际核验 53 项来源。批末采帧结束通知为 27.338 毫秒，整批 394.091 毫秒，超过 33.333 毫秒。当前最大分量为角色来源核验 185.765 毫秒，正式 B0 无新增。[原生时标与双冷读](../../../artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-capture-float-native-20261202/step-report.md)

**2026-12-02 B0 采帧转换的隔离候选。** 两份实拍顶视帧的观测与录制输出逐字节一致。仅对内建浮点值复用原对象后，四组软件对照中的完整采帧结束路径各节省 38.163–39.227 毫秒。候选通过软件门，原生八步实时门仍待验证，正式 B0 无新增。[隔离候选和计时](../../../artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-raw-capture-transform-cost-20261202/step-report.md)

**2026-12-02 G4 原池 0011 安全拒绝。** 正常执行后两次冷读均为 `FAILED`。右指滑动关节在 `APPROACH` 连续十一物理步超限，峰值为 40.469 毫米，允许上界 40.100 毫米。末态物块距目标区中心 4.480 毫米、放稳 2.158 模拟秒。批次停在 0011，原池为七组开发成功、四组失败、189 未分配，正式在线 G4 仍为零。[实跑与复算](../../../artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-g4-canonical-prefix-0011-20261202/step-report.md)

**2026-12-02 B0 采帧记录的实际耗时。** 两次历史八步 WAIT 的批末采帧结束通知分别占 81.303 和 80.407 毫秒，单项即超过 33.333 毫秒预算。两套真实顶视帧、逐步边界和线程时标均经两个独立冷读重建。此次未增加原生运行、云调用或正式 B0 计数。[时标和采帧原件复算](../../../artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-native-monitor-floor-20261202/step-report.md)

**2026-12-02 GPT‑6.2 Sol 抓持后恢复。** LIFT 前的真实场景门拒绝使后端命令保持 258。重拍并实发一次请求，6.211 秒帧龄处下发恢复，四项未完成动作均通过。两次独立冷读确认闭爪一次、抓取重提零，方块放稳 2.163 模拟秒。故障至首次放稳为 8.183 墙钟秒，正式在线 G4 新增零。[实跑与原件指纹](../../../artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-g4-sol62-grasp-prefix-20261202/step-report.md)

**2026-12-02 G4 原池 0008–0010。** 0008 和 0009 放稳，故障至终态墙钟上界分别为 35.918 和 35.769 秒。0010 后续动作完成，但故障窗口内只沿指定方向移动 3.362 毫米，未达登记的 5 毫米门槛，按原规则停止批次。三个结果均经两次独立冷读。原池累计七组开发成功、三组失败、190 未分配，正式在线仍为零。[批次与诊断](../../../artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-g4-canonical-batch-0008-20261202/step-report.md)

**2026-12-02 G3 原 LIFT POST 五帧光学复算。** 两次独立像素读回一致。LIFT PRE 已有两个过面积门的颜色分量。终帧两个各 9 像素的分量均包含同一物块的可见表面，其中一个含 1 个机械臂像素。分量之间 24 个像素的最近表面均属机械臂，遮挡因果未判定。原两项后置条件仍为 UNKNOWN，未新增运行或正式样本。[像素、实例与深度](../../../artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-g3-lift-post-optical-evidence-20261202/step-report.md)

**2026-12-02 G4 原池 0006/0007 续跑。** 原序两组均达到放置和墙钟判据。故障至终态上界分别为 31.906 和 36.051 秒，放稳 2.163 和 2.158 模拟秒；两组各有两次逐字节一致的独立冷读。原五组同期留存文件复核一致，账本现有五组开发成功、两组失败、193 组未分配，正式在线 G4 计数仍为零。[续跑与原件摘要](../../../artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-g4-canonical-offline-resume-20261202/step-report.md)

**2026-12-02 G4 0005 超时原件复算。** 两次冷读一致。0005 的接近目标与登记坐标相符，冻结模型有静态逆运动学解。实际轨迹末尾一秒持续指尖接触，第二关节跟踪残差为 0.158 弧度；接触力和动态 FK 时刻仍未判定。原池五条分配和原件核验一致。[只读对照](../../../artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-g4-approach-timeout-20261202/step-report.md)

**2026-12-02 G4 原池首批离线实跑。** 0004 在负 Y 目标移动故障后 34.282 秒内完成，释放后放稳 2.167 模拟秒。0005 在 `APPROACH` 技能处超时，未完成放置，按批次规则停止。两组各有两次一致的独立读回。原池累计三次开发成功、两次失败、195 槽未分配，正式在线 G4 样本新增零。[首批运行与证据](../../../artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-g4-canonical-offline-batch-20261202/step-report.md)

**2026-12-02 G4 原池 0003 验证最终放置。** v5 在原池运行一次目标移动故障。九个教师动作完成，采集 6,488 个连续物理样本。故障至终态墙钟上界 41.009 秒，释放后在目标区稳定 2.158 模拟秒。两次独立冷读逐字节一致，33 件历史证据与原六份池输入散列一致。离线原池累计两次开发成功、一次失败，剩余 197 槽，正式在线 G4 样本新增零。[运行与核验](../../../artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-g4-canonical-v5-recovery-owner-20261202/step-report.md)

**2026-12-02 G4 独立候选完成全程恢复。** 同场景诊断保留五个显式 RGB-D 边界，故障至 LIFT 后采集从 23.310 秒降至 4.166 秒，3,301 个物理观察、3,300 个执行器样本及 521 条命令一致。限定候选在另一独立场景完成九个动作，故障至终态墙钟上界 34.841 秒，释放后物块在目标区稳定 2.154 模拟秒。两次冷读一致，正式账本仍为 2/200。[诊断与完整实跑](../../../artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-g4-offline-teacher-capture-cadence-20261202/step-report.md)

**2026-12-02 G4 独立开发故障墙钟实跑。** 单次正常原生执行取得 4,358 个连续物理样本。五个动作返回，第六次调度触发 60 秒保护中断，181 条中断命令的归属可独立复算。LIFT 的墙钟跨度上界为 22.012 秒。最终夹爪仍闭合，未取得完整放置证明。独立账本一槽失败，原账本仍两槽已消费，正式 G4 无新增。[实跑与时钟证据](../../../artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-g4-independent-native-wall-trial-20261202/step-report.md)

**2026-12-02 G4 当前源码的 0003 准备登记。** 旧 v4 因三份 MuJoCo 源码换版被实际入口拒绝。从原 v3 重建只读登记后，0003 的预检通过，普通执行入口在写分配前拒绝。33 件原证据一致，仍为两槽已消费、198 槽未分配。61 项 CPU 回归通过。实际冷导入确认训练计量模块缺少源码和归档绑定，本轮正式 G4 新增零。[登记、回归与依赖缺口](../../../artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-g4-current-v4-source-readiness-20261202/step-report.md)

**2026-12-02 B0 来源和 WAIT 复验。** 独立目录恢复对照发现无链接定位后的旧路径回退可以吞掉首次 `ELOOP`，来源候选已封存。WAIT 备用候选两树各 188 项通过、2 项后端不适用，真实 SQLite 中一次整行解析降为零。候选 WAIT 两组中位 64.435 和 63.991 毫秒，活动检查第一组未过计时门。该候选保留于试验树，正式 B0 仍无新增。[两类对照与计时](../../../artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-source-fresh-read-20261202/step-report.md)

**2026-12-02 两个原 UTC 节点完整通过。** 原内存节点 1,886.435 秒退出 0，三个场景、唯一 JUnit 和清理均核对；此前原 SQLite 节点已通过。5,119 个原冻结节点按逐项复验回执对账为 5,111 通过和 8 跳过。六个跳过的适用后端已通过，两个真实 RGB-D 用例仍缺完整外部部署。[原节点和最终对账](../../../artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-runtime-closure-utc-complete-run-admission-20261202/step-report.md)

**2026-12-02 B0 路径对象成本。** 两个真实软件作业完成 AB/BA 对照，活动检查均保留 53 次来源读取和哈希、两次实际租约核验。带探针的词法构造和祖先枚举约 8.3 毫秒，整体探针膨胀约 12 毫秒，候选净收益仍待无探针比较。[路径计时](../../../artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-worker-path-cli-20261202/step-report.md)

**2026-12-02 B0 祖先对象候选未达到双门。** 同次调用复用词法路径对象的候选在 24 次受控读取中维持原实际检查顺序与拒绝结果，两边各 44 项现有回归通过。两组无探针活动检查净省 −1.072 和 4.641 毫秒，未达到两组均节省至少 4.167 毫秒的要求。候选保留在试验树，正式 B0 仍无新增。[双序候选对照](../../../artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-worker-ancestor-reuse-20261202/step-report.md)

**2026-12-02 B0 换名对照与 WAIT 调用点。** 本机 `openat2` 可拒绝叶和祖先链接。文件、真实父目录替换后，旧描述符仍可读到旧字节，原读法重新打开路径并拒绝。未修改的两组 WAIT 软件实测约 66 毫秒，定位四次角色来源和四次租约核验及两次配置读取。[系统调用对照与 WAIT 计时](../../../artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-source-lexical-open-20261202/step-report.md)

**2026-12-02 B0 包含性验证的并发反证。** 在定位与原包含性检查之间，父目录被替换成根外同内容链接。只做定位的候选接受了根外文件，原实现和保留原包含性检查的控制均拒绝。完整产品和物理门未改变。[实际换名时序](../../../artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-source-fresh-read-20261202/step-report.md)

**2026-12-02 SQLite UTC 原节点通过。** 原节点在 1,751.341 秒自然退出，唯一 JUnit 用例通过，两个 UTC 偏移、硬截止和三个 worker 的清理均由原运行证据核对。内存原节点随后启动。原 5,119 节点跨版本回执对账为 5,110 通过、8 跳过和 1 待定。六个跳过的适用后端均通过，另两个用例仍缺完整外部 RGB-D 部署。[SQLite 回执与全量对账](../../../artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-runtime-closure-utc-complete-run-admission-20261202/step-report.md)

**2026-12-02 内存 UTC 原节点进入第二段。** 原 pytest 进程在 960.069 秒首次采样到 `memory1`，已进入向前偏移场景。完整 JUnit 和第三段终态仍待当前进程。[内存第二段采样](../../../artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-runtime-closure-utc-complete-run-admission-20261202/memory-second-stage.public.json)

**2026-12-02 B0 数据库替换与租约否决。** 在 job 与 lease 两条查询间原子换入已撤销租约的 SQLite 文件，现行读取同一次拒绝，而持有单连接的对照仍返回旧租约。原地已提交释放和正规仓储取消仍可见。该证据排除了直接合并读取连接的方案。[受控对照](../../../artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-current-lease-read-cost-20261202/step-report.md)

**2026-12-02 B0 初始化的外部 DDL 边界。** 外部连接在完整目录检查后删除一张表，现行初始化在本次读回前恢复，短路 CREATE 的对照仍缺表。独立测试还确认重复迁移 INSERT 保留触发器副作用。当前初始化行为已建立后续回归所需的基线。[目录与触发器对照](../../../artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-sqlite-lease-connection-replacement-20261202/step-report.md)

**2026-12-02 SQLite UTC 原节点进入第二段。** 同一 pytest 进程在 900.058 秒采样首次出现 `sqlite1`，确认已进入 UTC 向前偏移场景。第三段和完整 JUnit 仍待原进程运行，内存节点暂未启动。[第二段采样](../../../artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-runtime-closure-utc-complete-run-admission-20261202/second-stage.public.json)

**2026-12-02 B0 角色源与租约拆分。** 两次等深源树对照确认，每次活动检查逐份读并哈希 53 个源文件，执行两次真实租约核验。独立 SQL 追踪记录 14 个真实连接，其中 8 个用于初始化。数据库被替换时的可见性尚需与基线逐步对照。原生场景与正式 B0 尚无新增。[角色来源](../../../artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-live-guard-post-projection-20261202/step-report.md) · [租约 SQL](../../../artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-current-lease-read-cost-20261202/step-report.md)

**2026-12-02 UTC 提交后取证及完整试次。** SQLite 修订 4 返回域解码约 2.685 秒，真实公开读约 2.729 秒，两库回执与规范输出一致。独立内存 fixture 的两次初始记录读取均观察到真实内存锁。原 SQLite 节点以原三段和断言启动软件复验，外层窗口 3,600 秒。原内存节点等待 SQLite 完整终态。[局部取证](../../../artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-runtime-closure-utc-boundary-next-20261202/step-report.md) · [完整软件试次](../../../artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-runtime-closure-utc-complete-run-admission-20261202/plan.md)

**2026-12-02 UTC 严格解码字符串对照。** 精确内置字符串移除重复类型检查后，三对真实 SQLite 归档读取的合计 CPU 中位比为 0.847。六个进程各完成四次读取，锁分支、严格重演次数和输出摘要一致。原 SQLite UTC 节点在 900.025 秒外部终止，未生成 JUnit，保持无结论。内存节点复验仍需真实仓库的同源读取证据。[归档对照和节点终态](../../../artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-runtime-closure-exact-string-output-path-20261202/step-report.md) · [内存节点复验条件](../../../artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-runtime-closure-memory-exact-string-admission-20261202/plan.md)

**2026-12-02 B0 软件租约活动检查。** 两份独立的 SQLite 软件夹具均在单次活动检查中完整读取 7 次大记录，解析各耗时约 5.9 毫秒，超过 4.167 毫秒单步预算。投影候选的 426 项源清单及 53 项 worker 来源均已核对。[活动检查](../../../artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-post-cache-wait-guard-components-20261202/step-report.md) · [试验源码](../../../artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-projection-manifest-scope-20261202/step-report.md)

**2026-12-02 B0 已验证行投影与 UTC 超时末点。** 两次 B0 软件对照中的活动整行解析均从 7 次降到 0 次，原 SQLite、租约及来源检查次数一致。240 项广泛回归通过，8 项跳过。SQLite UTC 候选超时前已完成第 14 笔共同提交，进入监督修订 4。历史内存试次提交载荷的纯解码 CPU 中位比为 0.855。两个完整 UTC 节点仍待通过终态。[B0 回执](../../../artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-post-cache-wait-guard-components-20261202/field-projection.public.json) · [SQLite 冷读](../../../artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-runtime-closure-sqlite-exact-string-terminal-20261202/step-report.md) · [内存载荷](../../../artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-runtime-closure-memory-exact-string-admission-20261202/step-report.md)

**2026-12-02 UTC local reader 的复用边界。** 静态复核仍无法证明跨请求保留严格校验结果安全可用。三个归档输入的内置字符串值占比均约 60%，这是数据形状盘点。原 UTC 节点仍未取得通过终态。[源码复核与归档计数](../../../artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-runtime-closure-durable-reader-purity-review-20261202/step-report.md)

**2026-12-02 B0 复用后的剩余校验。** 原试次逐调用重算了角色校验、其他活动检查、租约和记录回调的自身墙钟。两次关闭库软件对照确认，小字段属性读取仍各触发一次完整的约 1.09 MB JSON 解码。本阶段零新增原生步和云调用。[原件端点与对照](../../../artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-post-cache-wait-guard-components-20261202/step-report.md)

**2026-12-02 B0 SQLite 完整行复用与原生复测。** 新增和既有定向回归共 237 通过、8 跳过。两组原生大行软件对照的次读由约 46.5 毫秒降至 0.30 至 0.36 毫秒。原生新场景实际保留 74 次 SQLite 读取，计时区无重复历史回放，八步为 0.494 秒，仍未达到 33.333 毫秒实时门。零云、零动作，正式 B0 计入零组。[软件与原生复测](../../../artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-sqlite-bootstrap-exact-row-replay-20261202/step-report.md)

**2026-12-02 B0 八步原生分量测量。** 新的独立排重场景完成 120 步落稳和单批八步 WAIT。真实同一修订 bootstrap 严格读取 74 次，占 3.845 秒批墙钟的 87.5%，也是八个逐步区间的最大分量。诊断零动作、零故障、零云请求，正式 B0 计入零组。[原生试次与独立复核](../../../artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-native-wait-eight-step-profile-20261202/step-report.md)

**2026-12-02 G3/P7 冻结 v10 整组只读复验。** 55,583 份原文件逐件匹配，完整入口读回 11,109 帧和 6,240 步，输出与三份历史读者一致。首组四个动作返回后在 LIFT POST 停止，资格仍为 UNKNOWN，其他八组未运行。首轮 240 秒外部超时及后续 467.31 秒完整结果分别保留。[完整读回](../../../artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-g3-p7-originals-admission-20261202/step-report.md)

**2026-12-02 原生 WAIT 分段与 SQLite 读回。** 两次冷读均验证 309 项嵌套后端操作。原 1,086,921 字节 bootstrap 的完整读取中位约 45.5 毫秒，合法软件小行约 5.1 毫秒，原批 9.857 秒内的分量占比仍待实测。此轮零新增原生步和云调用。[冷读与计时](../../../artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-native-wait-component-attribution-20261202/step-report.md)

**2026-12-02 UTC 历史调用边界。** 静态核实待处理监督的同修订三处读取路径可达，原内存记录只确认完成方法入口。SQLite 原保存线程栈可定位至 grounding 阶段的 bootstrap 历史回放。两项原节点实际重复次数及终态仍未知。[调用点与原证据](../../../artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-runtime-closure-repeated-decode-readback-20261202/step-report.md)

**2026-12-02 UTC 归档公开读取对照。** 四份 SQLite 局部回执均记录进入完整域解码，bootstrap 约 0.31 秒，supervision 约 1.43 秒。进程末尾的动态导入汇总因路径失配退出 1，分别保留原局部回执与离线复核。[局部回执](../../../artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-runtime-closure-archived-reader-summary-recovery-20261202/step-report.md)

**2026-12-02 UTC 归档公开读取的完整来源复验。** 新进程四次真实 getter 均进入域解码，输入输出、修订和计数与首次局部回执一致。87 项终态项目模块通过历史源码摘要验证，进程正常退出。两项原 UTC 节点仍无通过终态。[完整试次](../../../artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-runtime-closure-archived-reader-provenance-rerun-20261202/step-report.md)

**2026-12-02 当前角色的真实 Sol 探测和 B0 原生等待门。** 现行角色包的四次 GPT‑6.2 Sol 请求均通过目标与目标区核验，共 3,108 tokens，采帧阶段零物理步和零控制指令。独立 B0 新场景的 32 个受保护 WAIT 步耗时 9.857 秒，超过 0.133 秒预算，按门控停止。该诊断零云请求、零动作，正式 B0 计入零组。[角色与原生回执](../../../artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-postfix-native-throughput-admission-20261202/step-report.md)

**2026-12-02 UTC 历史监督记录的编解码成本。** 五组原字节对照完成。约 1.98 MB 的原 S3 纯 JSON 解析为 7.686 毫秒，完整校验为 1.565 秒，预状态摘要篡改按预期拒绝。两项原 UTC 节点仍无通过终态。[计时与对照](../../../artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-runtime-closure-supervision-codec-cost-20261202/step-report.md)

**2026-12-02 UTC 重复复制候选的取舍。** 基线和隔离候选各通过同一批 27 项定向回归，候选公开解码语义与原件一致。S3 三次配对的 CPU 中位比为 0.989，高于 0.950 通过线，候选未合入。[对照回执](../../../artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-runtime-closure-supervision-copy-performance-20261202/step-report.md)

**2026-12-02 B0 两项软件修复和内存 UTC 最后边界。** 未采纳计划的完整来源读取从三次减至两次，两个 SQLite 软件夹具的墙钟中位数均下降约 21%。WAIT 增量通过可信原生计数核算，226 个不同软件节点通过。内存 UTC 的独立观测证明曾进入监督计划收尾调用，900.016 秒外部终止，节点仍无通过终态。[B0 软件验证](../../../artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-active-snapshot-wait-accounting-20261202/step-report.md) · [内存 UTC 最后边界](../../../artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-runtime-closure-memory-final-boundary-20261202/step-report.md)

**2026-12-02 SQLite UTC 冷读归因。** 两次完整冷副本一致，任务库和事件库共同的 13 条操作回执逐条匹配，最后一条为首次监督规划保留。两项 UTC 闭包仍无通过终态，内存节点正在执行唯一低频函数观测。[SQLite 冷读](../../../artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-runtime-closure-sqlite-cold-attribution-20261202/step-report.md) · [内存函数观测](../../../artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-runtime-closure-supervision-observation-20261202/step-report.md)

**2026-12-02 B0 同步等待与闭包 SQLite 终态。** 离线 15 次对照核实同步 WAIT 会阻止已就绪结果交付。两份真实 SQLite 软件夹具的单次来源检查中位耗时约 29.6 毫秒，超过 4.167 毫秒的单步实时预算。SQLite UTC 原节点 900.023 秒外部超时，未取得 JUnit。[B0 离线对照](../../../artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-wait-delivery-source-cost-offline-20261202/step-report.md) · [SQLite UTC 采样](../../../artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-runtime-closure-sqlite-live-metadata-20261202/step-report.md)

**2026-12-02 单节点通过和 B0 回复读回。** 终态发布确认超时原节点通过，原五项无结论已有三个后续通过结果。B0 回复离线重算得到有效抓放模板，实际 SQLite 未登记计划采纳，原帧至云适配器返回为 8.982 秒。内存 UTC 超时前最后一次持久发布为首段首次监督规划保留。[确认节点](../../../artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-runtime-closure-remaining-20261202/step-report.md) · [B0 只读诊断](../../../artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-single-native-worker-timeout-readback-20261202/step-report.md) · [内存 UTC 只读定位](../../../artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-runtime-closure-utc-memory-cpu-20261202/step-report.md)

**2026-12-02 B0 单次 MuJoCo 开发实跑。** 落稳后零指令复核通过，原 worker 向 GPT‑6.2 Sol 发出一条请求并收到响应。Worker 到达 120 秒上限后安全停机，未派发技能。独立复核 375 个物理样本，方块留在原位。七组离线请求限额对照通过，正式 B0 本次计入零组。[单次实跑](../../../artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-single-native-admission-20261202/step-report.md)

**2026-12-02 内存 UTC 闭包复验。** 按固定方案复验在 900.015 秒达到外部上限，进程全部退出，节点仍为无结论。原 SIGSEGV、外部超时与两个已通过的 writer 节点分别保留。[逐项回执](../../../artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-runtime-closure-remaining-20261202/step-report.md) · [Astra 诊断计划](../../../artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-runtime-closure-utc-memory-cpu-20261202/plan.md)

**2026-12-02 冻结失败逐项复验对账。** 原 16 个失败节点均有后续通过的 JUnit，原五个无结论节点已有两个 writer 复验通过。原 5,119 项队列终态保留，另三个闭包节点继续验证。[逐项回执](../../../artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-runtime-closure-remaining-20261202/step-report.md)

**2026-12-02 中文公共 API 文档与审计覆盖。** 47 处文档补充、中文审计模块 38 项和十项独立目录对照通过。Dashboard 的 103 个接口路径结构一致，42 项常规浏览器检查通过，原可选项跳过。规范全仓中文说明扫描仍有 2,714 项缺少说明。[中文审计](../../../artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-chinese-audit-nonrepo-discovery-20261202/step-report.md) · [生成与浏览器](../../../artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-docstrings-openapi-description-20261202/step-report.md)

**2026-12-02 原闭包 SIGSEGV 节点复验通过。** 在关闭 pytest 定时全线程转储、保留外部监督和原业务断言的条件下，原 memory writer 单节点 140.347 秒退出 0，未超限且无遗留进程。历史无结论及其余四节点分开记录。[步骤报告](../../../artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-runtime-closure-native-watchdog-20261202/step-report.md)

**2026-12-02 F20 SQLite 恢复探针交付。** Phase 12 完整模块 52 项通过，Phase 11 原 42 项及新增 7 项通过。根工作区八项定向复验通过，独立重算完整验证入口的 18 份 SQLite 回执摘要。原相机阻断和正式资格按既有判据记录。[步骤报告](../../../artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-pytest-f20-runtime-mode-20261201/step-report.md)

**2026-12-02 B0 静态候选排重。** 种子 984561 因可比最大轴差 1.988 mm 未达到 2 mm 判据而拒绝。种子 984562 的 4,824 个静态对比全部通过，最近参考差 2.439 mm。实际复位与付费限额仍待核验。[步骤报告](../../../artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-single-native-admission-20261202/step-report.md)

**2026-12-02 B0 旧 G3 与名义场景来源核验。** 核对八份 MOVE_ABOVE 和四份 MOVE_TCP 初始物理记录。按实际角色绑定重建 S01 初始场景，四帧原件属于同一回合和物理状态。新候选尚未运行，零新增请求。[来源读回](../../../artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-nominal-role-reset-provenance-20261202/step-report.md)

**2026-12-02 B0 历史摆放与测试宿主崩溃。** 找回五份 G1 原件并精确匹配历史摘要，两组 G1、四条 G3 和两条 G4 的实际初始摆放已独立读回。另定位到一项冻结闭包的崩溃线程在 CPython 原生转储路径，五项历史无结论保留。[摆放证据](../../../artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-single-native-admission-20261202/step-report.md) · [宿主读回](../../../artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-runtime-closure-native-watchdog-20261202/step-report.md)

**2026-12-02 B0 冻结分配与 Sol 绑定。** 活动 GPT‑6.2 Sol 角色包绑定通过。六池重建一致，120 个筛选组在 12 层生成 480 个未执行分配，云请求为零，无胜出周期。近期物理场景隔离和正式来源准入仍待证明。[步骤报告](../../../artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-sol62-selection-admission-20261201/step-report.md)

**2026-12-02 Phase 8 同种子事件复现。** 实验模式切换身份已稳定，两项原失败和相邻回归共 53 项通过。两组并发复验分别得到 34、38 条一致的完整事件，四份 SQLite 事务、审计和双摘要读回通过。原冻结结果独立保留。[步骤报告](../../../artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-pytest-phase8-transition-id-fix-20261201/step-report.md)

**2026-12-01 Python 冻结队列终态与两份测试交付。** 5,119 个节点全部有调度历史，汇总为 5,090 通过、16 失败、8 跳过、5 个无结论。后继分配与租约交接的测试修订在根工作区 8 项定向复验通过，原冻结结果单独保留。[步骤报告](../../../artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-pytest-successor-allocation-20261201/step-report.md)

**2026-12-01 G3 平移机位开发配对。** t01-translated 的即时试次完成 MOVE_ABOVE，终点误差 3.148 mm，原门拒绝过期试次并保持零派发。两个独立读回器确认 1 个有效和 1 个无效机会。B3 决定为 VALID、INVALID，JOINT 为 UNKNOWN、INVALID。58 项软件验证通过；新旧开发分母分开记录。[步骤报告](../../../artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-g3-translated-marker-pair-20261201/step-report.md)

**2026-12-01 G3 同候选双门实跑。** t01-nominal 两次独立复位均取得 B3 与 JOINT 判定。即时动作由视觉伺服停机，过期试次在帧龄 5.250 秒处零派发。两次独立真值均为 UNKNOWN，开发可评分分母为零。过期试次确认 RGB-D 参考逐字节一致，深度残差 3.383 mm 超过实跑前固定的 2 mm 判据。[步骤报告](../../../artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-g3-common-method-development-20261201/step-report.md)

**2026-12-01 Python 定向复验。** 后继协议完整模块在隔离源码中通过 155 项，历史首次实跑的 18 个证据摘要重新匹配。租约交接及相邻模块在一次隔离复跑中通过 68 项，原五个失败节点另有三轮全过。T2 用新命令独立完成一次 CPU 软件轮询，281 个资源全部观察到清理。冻结基线的失败与未结节点保留。[后继协议](../../../artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-pytest-successor-allocation-20261201/step-report.md) · [租约交接](../../../artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-pytest-lease-handoff-20261201/step-report.md) · [T2 构造器](../../../artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-pytest-t2-resources-20261201/step-report.md)

**2026-12-01 F20 SQLite 恢复探针。** 隔离候选通过 50 项定向测试。两次同运行 ID 实际软件重跑使用独立 SQLite，分别复核 69 个原生工件、4 次租约释放和 1 次竞争获胜执行。默认相机门保留，完整模块尚待续跑。[独立读回](../../../artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-pytest-f20-readback-default-20261201/step-report.md)

**2026-12-01 G3 同候选运行预检。** 冻结旁支运行清单、实际导入、注册摆放、相机配置与 MuJoCo 资产校验完成。即时与过期的两次开发采集尚未运行。[预检报告](../../../artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-g3-common-method-development-20261201/step-report-preflight.md)

**2026-12-01 G4 同故障成对开发实跑。** 两臂均真实触发约 19.51 mm 目标移动，各获一次 GPT‑6.2 Sol 修复意图。局部 3 步窗口与完整 7 步窗口均通过本地复核，各完成七项技能，物块稳定放置。独立读回确认两臂 5,379 样本、无物理安全违规，正式计数为零。见 [配对报告](../../../artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-g4-paired-development-20261201/step-report.md)。

**2026-12-01 Python 全量测试分片续跑。** 原调度失去宿主进程后，逐节点确认 259 个优先项通过，保留未完成的长耗时阶段标识。从其余 3,406 个优先节点继续分片，另保留故障模块和文档复验。见 [续跑记录](../../../artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-pytest-interrupted-host-20261201/step-report.md)。

**2026-12-01 G1 训练 worker 制动发令回归。** 两份独立构建使用正常训练入口和记录后端复验五种条件。发令及应用目标均逐步匹配独立计算，保留七类拒绝及原终止持位。两个未签槽位的源与资源检查通过，生产授权拒绝，现场训练与硬件均为零。见 [步骤报告](../../../artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-g1-worker-brake-activation-20261201/step-report.md)。

**2026-12-01 G3 四次固定动作开发读回。** 当前根树重算了四个独立复位机会及完整判据，与冻结结果一致，有效和无效各两次。两种方法的可比分母仍为零。见 [开发证据](../../../artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-g3-source-readback-20261201/step-report.md)。

**2026-12-01 G1 MuJoCo 制动对照。** 两处登记摆放各做一条有、无制动的原生开发积分，共 6,808 个干预步。两条制动轨迹和跨摆放比较都通过，两个对照均未满足严格减速，无禁碰。正式训练与硬件仍为零次。见 [四条对照](../../../artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-g1-continuous-cpu-branches-20261201/step-report.md)。

**2026-12-01 G1 原生复算首步误差定位。** 直接恢复在两代 MuJoCo 后端的相同首步重现误差，重力前馈差量逐轴解释控制偏差。从原场景连续执行原命令时，两代与两处摆放均复现至交接后八步。当前为原轨迹诊断，候选对照与正式 G1 计数仍为零。见 [步骤报告](../../../artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-g1-checkpoint-exact-replay-20261201/step-report.md)。

**2026-12-01 Dashboard 浏览器分组复验。** 43 个唯一用例身份均与原清单一致。常规 E2E 通过 42 项，单独开启的 MuJoCo E2E‑06 也通过。20 个研究输入字节校验一致；静态检查、54 项前端单测和 6 项入口契约通过。证据见 [分组报告](../../../artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-browser-routing-20261201/step-report.md) 与 [最终复验](../../../artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-browser-routing-lint-20261201/step-report.md)。

**2026-12-01 G1 离散制动筛查与测试环境复验。** 两处摆放的 5 条原发令均未满足预测减速条件。预注册离散制动的 5 条预测窗及两组摆放配对均通过，两次独立复算字节一致，继续核对原生训练门与配方签发。前端 OpenAPI 从现有模型重生成并通过一致性校验。加密存储/R223 分别复验 56/9 项通过，R413 无渲染仿真诊断 1 项通过，原基线错误证据保留。[G1 筛查](../../../artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-g1-discrete-motion-cwd-20261201/step-report.md) · [Python 环境复验](../../../artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-pytest-environment-20261130/step-report.md) · [OpenAPI 复验](../../../artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-dashboard-openapi-20261130/step-report.md)

**2026-11-30 开题指标核对与 GPT‑6.2 Sol 名义角色实测。** 当前角色配置实发四次双图请求，四次均解析、尺度落地并命中物块及放置区，原始请求和帧独立读回通过。B0 四周期干运行保留 480 条，基础先导保留 120 条，功效先导保留 120 个组，均未执行。前端格式检查已修复，54 项单测通过。Python 全量已收集 5,119 个节点，仍在运行，正式研究验收保留 `false`。[角色实测与指标矩阵](../../../artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-all-tests-sol62-entry-20261130/step-report.md)

**2026-11-30 10 秒云回复窗口复验。** GPT‑6.2 Sol 在同一 MuJoCo 开发回合给出 `CONTINUE`，首次动作准入时回复年龄为 5.824 秒。本地新帧复核后，原 SafetyShield 放行七项抓放技能。4,775 个物理样本经独立复算，确认方块完整处于目标区并稳定 2.163 模拟秒。此次云窗口为 10 秒，本地 RGB‑D 新帧窗口为 5 秒，`formal_accepted=false`。[实跑与独立复核](../../../artifacts/research/process/20261004-ced-development/astra-rounds/round-one-live-cloud-recovery-sol62-ttl10-20261130/step-report.md)

**2026-11-30 GPT-6.2 Sol 单次云端恢复实跑。** 云端活跃配置已持久切换为 GPT‑6.2 Sol。MuJoCo 同一开发回合中，缺失场景观测触发停稳，真实云端建议 `CONTINUE`，本地新帧识别物块及目标，但回复关联观测年龄达到 5.368 秒，超出原 5 秒门槛。本地拒绝派发。独立复算 337 个物理样本，确认方块仍在起点，放置未成功。首次实跑的回复解析失败与复验均保留，分别各一次真实请求。`formal_accepted=false`。[实跑报告](../../../artifacts/research/process/20261004-ced-development/astra-rounds/round-one-live-cloud-recovery-sol62-reply-20261130/step-report.md)

**2026-11-09 已保存 Sol 密钥真实 RGB-D 复测通过（R498）：** 太初实验释放资源后，按Astra新计划在GPU锁内重新准入。原后端一次SIGTERM约26.88秒正常退出，仅启动一个新后端；相同加密Key自动恢复，三个配置及激活版本2不变，原前端保留。唯一一次真实RGB-D规划POST返回HTTP200，耗时3.418661秒，49/49项场景、标定、视觉决策和任务契约校验通过，结果PLANNED_INTEGRATION；识别red cube并生成完整取放技能序列。GPU锁已释放，正常UI后端保持paid=true/EGL，模型页面验收HTTP200。无额外模型探测/重试/回退、无物理步进/下发/硬件动作；token/费用等不可观测量保留null，R469仍NOT_RUN。产品源码不变，既有软件测试记录与本次真实证据分别保留。见[本轮报告](../../../artifacts/research/process/20261004-ced-development/astra-rounds/round498-persisted-sol-real-rgbd-resume-20261109/step-report.md)。 差异证据按[R499](../../../artifacts/research/process/20261004-ced-development/astra-rounds/round499-r498-diff-evidence-delivery-20261109/step-report.md)无损归档，最终交付以该轮清单为准。

**2026-11-09 云端 RGB-D 真实复测资源准入（R495–R497）：** Key已加密固化且完成跨进程恢复，现有三个配置与激活版本2仍与R494完全一致。修正两处运行前证据检查后，真实复测在GPU互斥锁准入处停止：锁由独立太初实验PID1583468持有。未抢占/终止其他实验；本轮规划POST=0、后端重启=0、付费门仍false，无渲染/物理/硬件动作。六项字节路径检查通过，产品源码及此前108项软件验证状态不变；R469仍NOT_RUN，真实RGB-D结果待资源释放后的新准入。见[本轮记录](../../../artifacts/research/process/20261004-ced-development/astra-rounds/round495-persisted-sol-real-rgbd-retest-20261108/step-report.md)。

**2026-11-08 真实密钥跨进程恢复（R493–R494）：** 用户在现有配置保存密钥后，已确认加密存储实际存在。一次受控SIGTERM的30秒退出观察超时，原失败完整保留；旧进程随后正常退出。按Astra R494在确认端口空闲后仅启动一个新后端，实际Key自动恢复，三个配置、激活项及版本2完整保留，原前端不变。user_key_persisted=true、persisted_key_survives_restart=true，无需重录；未读取或导出密钥值。源码不变，前108项软件验证沿用；付费门仍false，尚未进行provider/规划/渲染/硬件调用，R469仍NOT_RUN。见[恢复与验证报告](../../../artifacts/research/process/20261004-ced-development/astra-rounds/round494-key-restart-shutdown-timeout-20261108/step-report.md)。

**2026-11-08 密钥持久化（R489–R493）：** 已实现本机私有目录的 Fernet 加密保存、数据库路径独立命名空间和现有配置的仅密钥更新入口；重启后按实际存储显示状态。最终56项密钥后端、39项相邻回归及13项前端测试通过，类型、Ruff和密钥扫描通过，两轮独审无确认问题；原失败及日志字节完整归档。后端已受控切换，三个配置、当前Sol激活项与原前端保留，ENCRYPTED_FILE能力上线。当前为 ready_for_one_time_key_entry：旧内存Key未迁移，需用户在现有配置保存一次后再重启验证真实Key恢复；user_key_persisted=false，付费调用仍关闭，未进行模型/渲染/硬件调用，R469仍NOT_RUN。见[本轮部署报告](../../../artifacts/research/process/20261004-ced-development/astra-rounds/round493-persistent-key-live-transition-20261108/step-report.md)及[最终软件证据](../../../artifacts/research/process/20261004-ced-development/astra-rounds/round492-persistent-key-service-transition-20261108/software-report.json)。

**2026-11-08 云端配置接续（R486–R488）：** 页面新密钥配置已激活；唯一真实 RGB-D dry-run 因服务付费开关未启用而返回 PLANNER_FAILED，无合同或派发，未重试。已修复保存配置的归一化坐标及 v2 抓取校准接入，并按独审将自动校准限定于经过实际默认场景资产哈希检查的内部采集路径；通用输入观测仍拒绝未经证明的校准。最终新增18项、相邻74项CPU测试通过，静态检查通过；保留所有旧RED及原字节输出。运行中的服务仍是旧代码且密钥仅在内存，部署后须通过页面重录密钥并启用付费门，再另行冻结真实测试。旧R469未运行、输入已随service修改过期；nominal/native/物理/正式研究验收不升级。见[本轮步骤与阶段报告](../../../artifacts/research/process/20261004-ced-development/astra-rounds/round486-sol-saved-session-continuation-20261108/step-report.md)。

第62步：OC2首轮完整CPU GREEN为57通过/4失败/61项；reset/capture失败原件序列化与缺文件、export/catalog环境终态断言需Astra67计划。RW1首轮GREEN为81通过/1失败/82项，畸形来源负例后的fixture别名污染待Astra68。两者源码/原日志/全失败分母已冻结，未修、未重跑、未静态/旧回归/独审；两份Astra计划已请求，此快照尚未交付。OC2原77仅批准差异、RW1其余35静止；真实prefix/source-positive与恢复0002仍0。第60步保存帧全时域观察结果保持，native/九组/G1/INITIAL/METHOD/FINAL未验收；主线T12/18、T13并行、边缘后置，本地公开载荷仍待批准。 [第62步报告](../../../artifacts/research/process/20261004-ced-development/report-step62.md)。

第61步：第60步文档EOF问题经Astra64单字节修正、一次六文档检查通过，原STOP与367链接历史证据保持。OC2后续77预检匹配；子线程容量失败经Astra65在原线程内联恢复，17输入保持，现继续Task2/3软件，实际prefix仍0。RW1两文件/14输入冻结；原事件无episode字段的计划接口差异经Astra66明确活backend与原event分源绑定，37输入静止，已授权命名CPU开发，尚无新GREEN或实际故障证明。teacher仍是OC2保护pin、RW2/3后置；两次平台计数读取仅语义/API证据。第60步4807全OBSERVED结果保持，连续/native/九组/G1/INITIAL/METHOD/FINAL未验收；主线T12/18、T13并行，边缘后置。本地be1c10cd公开载荷仍待批准。 [第61步报告](../../../artifacts/research/process/20261004-ced-development/report-step61.md)。

第60步：唯一完整采集和严格读出均退出0，4807/4807帧OBSERVED、raw验真完整；旧4618观察保留、189 UNKNOWN恢复，最大间隔0.004167模拟秒，9822原输入未变。Astra62登记默认字段补验全4807匹配，最终独审仅保存帧全时域开发可观测性通过，连续运动/未来界/native/formal仍未成立。OC2 Task1最终40软件测试通过，独审21 CPU场景通过；AST工具误报经Astra63一次限定复核后终审PASS，原失败与计划前临时材料保留。root另授权Task2/3软件及worker小分支，真实prefix尚未执行；teacher/backend/OC1不在该修改范围。当前主线T12/18、T13并行，不表示已完成12项；九组/G1/INITIAL/METHOD/FINAL未验收，边缘型号后置。本地be1c10cd具体公开载荷仍待批准。 [第60步报告](../../../artifacts/research/process/20261004-ced-development/report-step60.md)。

第59步：Astra元数据计划两项完成，首次完整协议freeze一次退出0；48源/34来源、206输入无漂移。冻结版本独审软件准备PASS，131项一次及两个入口闭包通过，23冻结文件保持。root唯一4807帧采集已启动（session88431，RUNNING），尚无actual终态/严格full读出或可见性验收，不重试。OC2三任务计划定稿，Task1仅新文件CPU实施；marker actual+readout终态前共享worker/teacher不改。T12/18、T13并行，九组/G1/INITIAL/METHOD/FINAL未验收，边缘型号后置。本地be1c10cd公开推送仍待具体载荷批准。 [第59步报告](../../../artifacts/research/process/20261004-ced-development/report-step59.md).

第58步：每轮新问题先Astra已落实。标记完整采样软件131项通过，新进程闭包48源/34导入来源通过；人工freeze前置把44复用源误当48总源而退出1，原失败保留、四源静止，下一Astra计划生成中，生产freeze/actual/decoder仍0。OC1最终60项通过，独审19场景一次通过、无开放P1/P2，仅限定软件计时逻辑；worker/lease/capture、实际暂停恢复与UTC/SI未验收。R06当前已知配置无enabled兼容Max，历史35调用保持。OC2规划及恢复共享源码修改排队；T12/18、T13并行，九组/G1/INITIAL/METHOD/FINAL仍未验收，边缘型号后置。本地be1c10cd公开推送仍待具体载荷批准。 [第58步报告](../../../artifacts/research/process/20261004-ced-development/report-step58.md).

第57步：用户要求已写入根AGENTS，每轮新问题先由Astra制定限定修改计划，再实施/验证/汇总。第56步383文件已本地提交`be1c10cd`，公开推送被自动审批两次拒绝，正在等待具体载荷的用户批准，远端最后仍为`24ddf131`。Astra新增完整4807帧与恢复wall-Rcap计划；标记软件实施已启动，恢复共享教师接口改动排在其后。新full actual/计时域/九组/Max/G1与INITIAL/METHOD/FINAL未验收，T12/18、T13并行，边缘型号后置。 [第57步报告](../../../artifacts/research/process/20261004-ced-development/report-step57.md)。

第56步：Astra补充计时依赖审计及四项新域任务；原10任务/48检查项保持历史编号。新75mm/X160mm标记唯一稀疏试验201帧全OBSERVED，旧189个UNKNOWN时刻全部恢复，12健康对照保留；稀疏最大间隔2.1167模拟秒，连续可见性仍未证明。R03真实RESET/120SETTLE及2缓存帧、488clock pair前缀VERIFIED；A收到包缺NONC被冻结协议拒绝，B跳过，UTC/current-time仍UNAVAILABLE。R07首组原件独审PROVEN、1/200；duration补修及共享原ledger的successor软件独审PASS，正式wall-Rcap守卫尚未实现。主线T12/18、T13并行，Max配置/九独立校准组/三消费者/G1和INITIAL/METHOD/FINAL未验收，边缘型号后置。 [第56步报告](../../../artifacts/research/process/20261004-ced-development/report-step56.md)；限定Git交付准备中，批量raw仍本地。

**当前持续实施：** 按[云、边、端总计划](../../superpowers/plans/2026-10-04-cloud-edge-device-research-roadmap.md)执行，边缘模型T12b后置。角色、OpenCV三值证据、动作硬停止、共同基线/模式CAS、规则判断、局部修复候选、持久恢复消费者、统计、只读结果页和复现已取得各自软件审查证据；T8/资源修复129项及184项下游、INITIAL来源审计160项、色边标记77项范围内回归/静态独审PASS，各套件有重叠。标记新640×480静态实帧单帧OBSERVED；一次9动作开发搬运经raw重建物理评分成功，但全部动作后边界标记UNKNOWN。完整目标关联、连续/校准证书、独立计费、实际风险来源和owner/方法接入按[阶段总结](continuation_20261004.md)继续记录。真实Max、native几何/运动与连续效果、完整机会/200故障、合格B0及INITIAL仍缺，不能将P2—P6整阶段标DONE。

**本轮最新（2026-10-04）：** T17a `DONE`（后端8、前端30、真实E2E3项通过）；T8 `IN_PROGRESS`，诊断120批次及五项审查修复完成，另120互斥场景v2已结束，5成功、静态4/40，独立复算一致。当前2秒周期候选质量门未过，初次冻结拒绝；机会/恢复证据仍未完成。原始负结果不改写。后续步骤按[本轮阶段总结](continuation_20261004.md)逐项更新；下文早期 T8/T17a READY 是历史快照。

截至 2026-10-04，P1 的 T1/T2 与 P2 的 T6a/T3/T4/T5 已完成各自限定范围的验收。T5 新协议20例离线教师为7成功、12失败、1安全违规；T3 的 Qwen3-VL 4B 经协议和 RGB-D 几何优化后，固定 S01 双图探针 4/4 通过、冻结包只读复核为 `VERIFIED`，见[本轮验收](../../../artifacts/research/process/20261003-t3-small-model-optimization/acceptance.md)。T3 不含物理执行或任意场景泛化验收；T7 已实施并为 `DONE`，最终454项回归及30个源文件Ruff/mypy已通过；T8/T17a为`READY`。六阶段是实际工作分组，依赖满足时允许跨组穿插，不能把表格顺序视为日程或完成声明。详细依赖和验收见[执行计划 §2—3](../../superpowers/plans/2026-10-03-rgbd-evidence-research-roadmap.md)。

| 阶段 | 覆盖任务 | 出口证据 | 当前状态 |
|---|---|---|---|
| P1 来源与观测 | T1、T2 | 来源契约、历史边界、同步 RGB/depth/mask、标定与采集会话；分别记录 SOFTWARE 和 REAL_CAPTURE | T1 `DONE`；T2 `DONE` |
| P2 基础真实闭环 | T6a、T3/T3b、T4、T5、T7/T7b、T8a/T8b | 新Max角色探测/端侧证据，共同基础B0筛选；机会与离线故障证明、新120先导/初冻 | 历史限定 `DONE` 保留；新子项 `IN_PROGRESS`，软件与真实验收分列 |
| P3 方法与公平基线 | T6b、T9、T10、T11、T12a/T12b | 校准风险、提交复核、公平基线和规则/成本provider；边缘模型选型后置 | `IN_PROGRESS`，多项软件PASS，真实校准/方法准入未成立；T12b和10000组后置 |
| P4 恢复与正式协议准备 | T13、T15a、T16a、T17a、T15b | 验证后解决/预算持久化、候选/ACK/启动协调、局部修复/B4、统计工具与界面；独立120先导和最终hash | T17a `DONE`；其余 `IN_PROGRESS`，实际恢复与功效/FINAL未成立 |
| P5 正式评测与结果 | T15c、T16b、T17b | 冻结后 N 场景主比较与消融、固定机会回放、200 故障、区间判定和结果界面 | 实际正式运行 `TODO`；只读结果页软件/浏览器检查已通过 |
| P6 复现与可选扩展 | T18；T14（可选） | 原始记录重建、独立审查和交付；G5 扩展单独冻结，未做时记 `NOT_RUN` | 复现软件 `IN_PROGRESS`，4200条诊断重建一致，真实复现未运行；扩展后置 |

跨组依赖：T6a 先定义 `SceneSpec`，T5 消费；T8 先接成本账本，T12 复用；T15a 在 T8/T10 后即可与 T11—T13 并行，T16a 随后可做；T17a 在 T6a/T7 后即可做。T15b 必须等待 T13/T15a/T16a；T15c→T16b 严格串行。T17b 的真实结果验收等待 T16b。T14、Isaac 和缓存扩展不阻塞核心 MuJoCo 结论。

闭环修订（2026-10-03）：T7 先定义在线条件、基础事件和有界验证路由，不等待 T12/T13；T11 复用事件，T12 先实现规则/成本 provider，T13 再接入完整恢复。Jev/其他判断模型在 T12/T13 后按独立配置做可选影子/配对实验，不阻塞主方法冻结。该次只修订路线和验收，未改变当时任务状态；后续 T6a 实施另行登记。

阶段状态仅用 `TODO / READY / IN_PROGRESS / BLOCKED / DONE`。`DONE` 必须同时具备所要求的软件验证和对应真实运行证据；模型或渲染不可用时，相关真实验收保持 `BLOCKED`。下一次更新应填写每个已处理任务的实际改动、命令与结果、原始产物、阻塞原因和下一就绪任务，参见[执行日志](execution_log.md)。

P1 验收：来源审计 15 个反例/行为测试、阶段合并 88 项回归、定向 Ruff/mypy 均通过；实际采集 320×240，同一状态三 pass，100 桌面点最大高度误差 2.728 mm，正常及异常退出释放资源。见[机器可读报告](../../../artifacts/research/process/20261003-phase1/phase1-report.json)和[独立审查](../../../artifacts/research/process/20261003-phase1/task-2-review.md)。

T6a 验收：124 项数据测试、123 项既有路径回归、定向 Ruff/mypy（18 文件）及[独立代码审查](../../../artifacts/research/process/20261003-t6a/final-review.md)通过。100/1000个独立组分别为35正/65负、301正/699负，划分为80/5/5/10、800/50/50/100；两批validate/export/replay均通过，见[最终验收](../../../artifacts/research/process/20261003-t6a/acceptance.json)。1000组CLI墙钟1332.669秒，显存采样观测峰值155MiB。T4/T5后续已验收，见[控制器v2](../../../artifacts/research/process/20261003-t4-physical-skills-v2/README.md)与[教师20例](../../../artifacts/research/process/20261003-t5-teacher-accepted/acceptance.md)。T6b的10000组仍为TODO且未运行，等待T8资源预算；T3固定S01门槛现已通过，T7为DONE且已完成开发smoke复算，T8已READY，尚未实施。

T3独立开发扩展另列：两批合计29/32符合各自判据，23/24有目标定位、6/8目标缺失明确拒绝；两条缺失幻觉被几何校验阻断，一条有目标误拒绝，三条均0步契约。32个唯一scene/RGB且无error/missing/duplicate，`all_cases_pass=false`；不调阈值、不算物理成功，失败仍需在T7处理。详见[本轮验收](../../../artifacts/research/process/20261003-t3-small-model-optimization/acceptance.md)。


## 2026-10-04 T7 收尾进展

T7 当前为 `DONE`：共享 backend/episode、新帧、统一三值条件、SafetyShield 前后检查、预算 2/0/3/120、默认 RGBD/VISUAL_PLANNING、真实 VISION_CLOSED_LOOP 与独立 DATASET_GENERATION 已实现。v2 同20 assignments全部保留，2正常成功/18失败/0blocked/0falsecompletion，正常2/12、全分配10%；[独立复算](../../../artifacts/research/process/20261003-t7-visual-closed-loop/smoke-20-v2-validation.json)覆盖34,353样本、154帧、52动作并返回valid/accepted=true。v1全失败、34份源码快照及22,147样本/105帧/33动作保留；diagnostic-03另有在线与物理成功。

模型在[T7新目录](../../../artifacts/research/process/20261003-t7-visual-closed-loop/model-probe/)重探4/4后冻结；历史T3/T5来源不作现行source freeze，T5其余11份源码和物理判据未变、12份历史来源已归档。95 runtime/277 prerequisite是阶段回归数，最终合并为454 passed；最终454项回归、真实worker复查和独立审查均已通过。T8/T17a为READY，T6b保持TODO，10000组和真实硬件未运行，无commit/push。这是当前MuJoCo直立有色方块的开发smoke，不是正式G1。


**T7 最终验收（2026-10-04）：DONE。** 最终 EGL 回归454 passed、1项已有依赖警告，30个源文件Ruff/mypy通过；独立runtime审查无开放P1/P2。真实worker复查1次模型调用、4动作后因抬升保持不足如实FAILED，归档无错误且终态一致。20场景仍为2成功/18失败，未扩大分母；非正式G1。T8/T17a为READY（未实施），T6b为TODO。详见[完整验收](../../../artifacts/research/process/20261003-t7-visual-closed-loop/acceptance.md)。
