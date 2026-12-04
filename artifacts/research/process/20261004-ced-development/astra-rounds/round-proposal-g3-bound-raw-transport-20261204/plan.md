# 新开发槽的真实 PLAN 上行丢包与 RawEpisodeV3 绑定准入

2026-12-04 · gpt-6.2-astra · 5b93a70d

## 交付与首拒

本轮无付费可立即实施的交付为新独立开发种子的真实 worker 真实 PLAN 上行丢包采集包，包含新增 SQLite job、attempt、租约、owner 来源、编译场景、实拍原帧、真实上行丢包与清退回执，另给当前 HEAD 与匹配历史源的独立对照。优先只读现存真实 SQLite/采集原件及角色输入，报告能否使用合法独立开发槽获得一对新 raw-envelope.json/raw-records.json；只有全部前置已在同代证明时才开放后半段。当前最近 984576 native/actual-worker-sources.json 的 53 项与根 5b93a70d 有四项不等；G3 和 984576 各自 Sol nominal 的云源 15 项中 observations.py 都不等。必须继续核查其他真实角色候选并由现有 verify_role_probe_evidence、RoleRuntimeBinding.validate 和普通 planner/model snapshot 路径实际确认同代。不能借用匹配文件子集、只比较角色名字或重签过去的 G1/G3 报告。

## 已观察路径

PilotWorkerAttempt 在构造时检 scene/group/seed/role bundle 并用默认 SimulationConfig 编译 scene，进入时先 role.validate(planner)，再从三个角色与 PILOT_WORKER_SOURCE_PATHS 核完整源，生成真实 jobs/events SQLite、claim、租约和唯一活动 attempt。run_pilot_visual_worker 装真实 recorder 后 reset 一次，按原 1/240 s 物理时钟 SETTLE 120 步；run_online 首次 recapture、实际 robot safety、reserve_plan/真实新帧模型/complete_plan，只有 planning_source_usable 为真才到 run_worker_online 中 adopt_plan 与 bind_worker_source。绑定先于 tracker、initialize_supervision 和 CLOUD_RETURN native gate，早于 PRE_SAFETY/PRE_SKILL。绑定须核实际 reset 资产/场景、同一 episode、原 plan、活租约、唯一 open attempt 和 SQLite owner publication。物理/角色/时钟 gates 的现有顺序保持；缺应用校准并不自动证明尚不能绑定 transport。

## 负证与适用资产

诊断种子 984572/984576 在真实 PLAN wait 步 121–128，原完整 8 步 364.621/347.308 ms，目标 33.333333 ms；984576 的 ledger.source_binding=UNBOUND，raw-artifacts.source_consistency=INCOMPLETE，零动作与云调用。按预先登记的诊断边界停止，不能声称真实 planner/采用/绑定已失败或已尝试。相邻 601 帧 GPU 光学运行不是 worker wait。原默认 scene.xml 通过其资产族检查，可作默认装配的 transport 开发（不代表用户标记装配校准）；r593 作为输入时原 pilot 拒绝 asset family，当前默认无标记，严禁代换/改装后当同族。若 envelope 用途限定带标装配则该独立项也必须先过门。

## 立即执行的拒网准入

仅本轮研究读回工具按固定源码做两次互不共享输出的冷读。以当前和已封存冻结环境分别重建 53 文件 worker map、云/边/端角色完整 hash 并列出每个差异，使用真实私有 clean 角色/运行配置、固定冷副本 SQLite 和普通原 verifier/binding/compile_pilot_scene，只读查来源及 raw ledger/动作/捕获/PLAN 时序。按真正注册场景和资产分组；记录原件内的故障与人为诊断停止，区分 release/lease 与 raw 绑定。列出其他已存在的同类型独立真实 capture 及合法 provenance，任何缺 role/worker/current bytes/实时证据均输出 NO_GO 与第一具体原因。这份静态矩阵用于解释当前根适用性；随后执行下面已查明的真实历史源 startup 开发槽，不以矩阵替代。

## 条件性新槽及一笔预算

只有父任务核实相同实际运行代的正常角色准入（包含真实角色 probe 与严格 53 项核验）、合法模型供应商/版本、普通资源与时钟 1:1 整批门、G0/G1 适用范围、独立 SQLite/renderer/锁、无真实设备等全部通过，才可登记单独开发 ID/未用 seed/摆放/角色/资产/原生 120 步。检查历史已用池及注册排除表，禁止 R439 旧 ID/seed、正式第2–9槽与旧 B0 槽复用。付费至多一次 GPT-6.2 Sol 初始双图，事先走拒网实路径到传输边界；原本需要多次请求才能重作角色认证时，一笔预算不能兼任重验与作业，本轮停在 NO_GO。普通模拟场景中限定 0 实体、原 token/超时/作业预算、并发1、无重试，阻止二次重观测请求出网并记录边界；不能把旧响应、合成响应或名义探针塞进 bootstrap。保持实际 plan wait、监督周期、capture cadence、lease、核原始 grounded draft 与 plan adoption。不得主动跳过首个 native gate。若独立槽只授权 transport 不授权运动，在现有正常取消/安全停止入口上落实可审计零意外派发上限，若无法保证，应在启动前另开 Astra，而不是拦截一个生产守卫或 monkeypatch adopt/bind。

## 原件、负控及验收

当真实 reset/lease/plan 绑定成立，由 recorder 自己在退出写 envelope/records、worker-source、frames、allocation-ledger、raw-consistency/原始 hashes，保留首拒、取消、停机和命令归属。两个独立无网进程从封存字节调用 RawEpisodeEnvelopeV3.from_json、RawEpisodeRecordsV3.from_json 与 validate_raw_episode_v3，并交叉核对 job/run/attempt/lease/episode/asset/scene/role/source/clock、原始计划和所有通道。预期 prefix 在未完成动作时可 INCOMPLETE/UNKNOWN，绑定与传输成功以存在真实可复验的一对原件为准。使用独立副本做错代角色、错资产、外来 episode/owner、错 checksum、丢一原件、旧 UNBOUND 重标的拒绝负控，不计新实际槽。from_application 需被当前设备角色锚定的应用 index 与独立 APP_OWNED_RAW_V3_CALIBRATION catalog，当前 src/scripts 未发现实际发布者，action_evidence 原几何/未来运动 bound 仍为空，未见消费该 estimate 的控制接线。运输成功亦不能代表目录已发布、动作已准入或正式 G3。新根因暂停并留原证，写阶段与步骤报告。

## 新原件的产品接线边界

当前 raw recorder 已有 adopt 后具体 binder，不宜为绕过 PLAN 把原始包提前挂接。若要与默认 startup 不同的“带标开发、应用拥有采集来源”，以后须另行登记真正独立开发配方、可验证资产/相机/原控制器/producer 身份和必要时钟，给出独立 catalog 发布与从应用消费的产品设计；这是新的开发采集资格，不是现有注册的延伸。旧 runtime 即使真实 worker startup 来源匹配，过去 347.308 ms 的完整等待和名义 probe 也无法为该树的在线无动作 bound transport 授权。

## 新独立开发槽的实际产物

选定历史 variant-b，53/53 源已对实物核验，先复核与该运行代配对的真实 Sol 名义证据、全部来源/真实角色普通校验。本项是登记的新 development-only request-loss 实际来源包；旧八步由人为计数窗口终止，此次须观察原生传输丢包、本地账本和自然错误路由对工作状态与 raw 完整度的效应。使用原候选树和原配置/默认校准资产，使用原几何排重算法从尚未使用的 seed 顺序选择当前首个 ≥2mm 独立新摆放，原历史 984576 等全部排除；真正新目录与 claim、job 和 episode。在同一槽直接运行正常 _RoleBoundPilotExecutor.__call__ → run_pilot_visual_worker → PilotWorkerAttempt，通过真实 reset、120 SETTLE、首帧、reserve_plan；不额外创建只进 with 的 job，也不人为中止 121–128 步。设置真正 production NetworkSchedule（预注册 rtt_ms=0、jitter_fraction=0、loss_rate=1.0、bandwidth_mbit_s=10、seed 为已分配 seed），由正常 executor 安装 NetworkInjector；全程独立无网 namespace、只读代码/角色、原资源锁、有界原 deadline。planner._post 首先记 REQUEST 与本地 cost ledger，再 NetworkInjector.begin 在 urllib opener 前按登记必抛 TimeoutError；保留原无网络自然错误响应、后续本地尝试/路由与原触发的结束。不得 patch planner/等待/guard、不得返回假 draft、不得改可信角色 setting 或发送过网数据。授权仅一个工作槽，外部网络永远不可用；存在 allow_paid 参数的原 planner 配置仅用于已有匹配角色构造，本槽外部请求/实际付费硬上限均为零。若普通构造因缺受信配置而在此前拒绝，封存真实首拒，不通过修改角色来进入。真实 PLAN 时可能按原循环推进物理等待，逐项记录真实发生的步数；此为隔离网络故障路径测量，不宣称通过正式 B0 实时门、动作准入或原始 BOUND 身份。

## 失联路径产物与验收

冻结实际首帧 RGB/depth/mask 与 capture→PLAN request bytes SHA 映射，用旧源原模型输入打包复核长度、散列及图片顺序，敏感原件只放私有目录。实记 NetworkSchedule 及开始/结束、真实 cost ledger 的本地尝试数与 timeout/error，区分 serialized 的本地 REQUEST、零 socket connect/send 到供应商、零 server response/付费、零有效计划；使用外层网络系统调用审计核实，无网 namespace 为独立保护。可通过原 raw_transport_observer 获取脱敏 wire 回执，保留 reset/120 SETTLE、实际后续 WAIT、fault/commands、raw-artifacts、allocation-ledger、SQLite event/attempt/lease、终态与 lease 释放。核 CLOCK 以及真实 terminal_reason，不预写 FAILED 具体原因。两次独立冷读全链：首帧关联本地发送内容→真正丢包/无远端结果→是否发生 complete_plan/adopt/bind→raw 身份与文件存在性→原安全清退；核零实际动作、若出现保护命令按类型单列。受信工作流未收到计划时 UNBOUND 与无 envelope/records 属该臂实验结果，保留原始现场包，禁止补造。先行只读现场验证须能保证无外发、无普通运动和可观察原 request loss；若不能则不启动。另需真实采用/绑定的独立新槽仍按本计划付费准入条件，不能用此次丢包臂复用身份或声称上行失败产生了绑定。

逐项差异与输入 SHA256 见 [plan.json](plan.json)。
