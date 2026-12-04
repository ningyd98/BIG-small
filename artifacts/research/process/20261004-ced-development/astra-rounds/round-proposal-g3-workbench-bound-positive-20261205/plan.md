# 固定 S01 的 Workbench 正向原件绑定验证

## 首选实际入口

采用独立应用接线启动器，非 HTTP 默认 dispatcher。SimulationWorkbenchService(artifact_root=私有根)，SIMULATION_RUNTIME_DB 指向新空库；service.runtime.start() 完成 recovery 后，任何 create_run 之前调用 service.runtime.dispatcher.stop()，其 join 只有 2s，必须观测线程确已退出、库零 job/attempt/lease，并持独占进程/路径锁。service.validate(draft) 无 blockers；service.create_run(draft) 因 runtime 已 started 不重启 dispatcher，生成真实 manifest、CREATED→QUEUED。重新确认旧线程未活、唯一 QUEUED、零 lease；专属生产 SimulationWorker(planner_factory=真实受信工厂, visual_role_binding=真实绑定, visual_event_repository=SQLiteEventAutonomyRepository(新私有库),visual_robot_id=新身份,repository=service.runtime.repository,backend="MUJOCO",artifact_root=同根,worker_id=新ID).poll_once() 仅一次。不得覆写 dispatcher 私有成员、插入 SQL、直接调用 _execute、伪造时钟或 owner。普通服务仅传 planner_factory，缺三项绑定将不能产生目标 raw。将上述接线落为单独可复现研究 CLI，列 manifest/source、参数和实际 argv；它不属于现有通用 HTTP 功能。

## 冻结与收费前预检

锁定 fe46c892 Git 对象及所有运行 import；与 88e516ba 对 src/configs/scripts/assets 无差异仍须逐一核真实角色 source maps、实际工厂所需+recorder 源并验证。role 984583 的 4 个历史 nominal 回应只作角色身份，普通 verify_role_probe_evidence、make_binding/validate、活动应用 profile、当前真实 role/asset 均须通过。登记 S01_NORMAL_STATIC、默认场景/顶视/标记实际配置、单一新 seed/job/episode/租约，排除曾用 984580、984583；比较记录实际复位物块及区域坐标，如重合，标同初态重复运行。此前 2mm 是不同摆放对照的入选门，本产品接线重复不据此计独立样本或正式机会。

## 作业与时钟

ExperimentDraft single/MUJOCO/RGBD/VISION_CLOSED_LOOP，parameter_overrides.advance_physics_during_wait 使用布尔 false，严格读取生产 job 原草稿，默认 S01 reset 与 120 SETTLE 原样；物理 WAIT 不推进与真实墙钟过期检查并存。先以公开构造默认 UTC_LEGACY_VETO 进行严格 SQLite 兼容链核验，此为有真实 startup owner 的 compatibility 运行。LOCAL_TEMPORAL_PUBLICATION_V1 需要本身 bootstrap、operational session、新鲜度及原授权来源，不做备用方式来延长寿命。如果目标必须实测 LOCAL 本地时钟语义，预先登记该构造模式，并在另一个免费隔离诊断作业证明普通 poll_once 能签发与验证上述来源才运行；禁止中途换钟。明确实证10秒回包上限的真正起点/终点及 issuer（不能把 job 120s、HTTP 30s、常规5s观测 TTL 或 bootstrap 的 min(task,verification) 称为10秒）；若该模式无产品10秒校验，在唯一传输许可层加严按真实观测时标/回包时标拒绝任何超10秒或不可校时的结果，优先读原签发期限，两者取严，额外门需显式记为诊断限定。无法可靠绑定则不付费。原 G0/G1 签发适用于正式槽；此普通开发 ABI 只使用正常产品来源与角色门，若真实入口要求正式签发，止于首拒。

## 零普通技能的前提

worker 有角色时固定 OPENCV、真实 recorder 在 reset 前进入。complete_plan 后 run_worker_online 先 adopt_plan、bind_worker_source，再 tracker/可选 supervision、CLOUD_RETURN 的 require_native_action_evidence，然后才至各技能。当前 native_action_contract 对任意步骤恒产生 geometric_error_bound_m=None 和 motion_bound_m_s=None，validate_evidence 通用缺 bound 返回 UNKNOWN（可能更早 INVALID/UNKNOWN）；即便 worker_route 给 CONTINUE，本地仍要求 verdict==VALID，否则停止。REOBSERVE 只准原预算推进及原重新评估。确认同代最终全控制流及真实拒网测试中没有早期普通 dispatch，也无 replace/patch/注入证据源。保留 STOP/保持及安全边界，任何可能普通派发或硬件入口即不启动。NativeCalibrationSource.from_application 不会自动供给该 gate；不新建或替换目录和证书。

## 单笔许可

实施封存 CLI 的 offline→queue-dry→paid-once→cold-a→cold-b 分阶段，每阶段独立输出。dry 使用不同 job/seed/namespace 且无网不取代正式开发正例，验证真 SQLite、作业归属、STEP/租约/heartbeat 与零普通派发。原 SolRequestBudget 的 _reserve 固定允许 TWO，名义 probe 允许 FOUR，两者不能原样用于正例。复用已验证 endpoint/path/body/SHA、线程绑定 permit、底层 HTTP/send/redirect 与 audit 拒绝；收紧为单一原子 PLAN 图片请求许可，跨重试/监督/重观测/redirect/并发均累计，入场前核回复时间策略。无网自测一次通过第二次拒、错误 token profile/model/path/generation/请求正文摘要被拒、拒绝重定向和外连旁路、晚返回与取消。私有活动 profile 保留原配置、真实批准秘密仅交生产传输，禁泄漏/复制。一次 claim、并发1、单次 poll；仅获准的隔离模型出口开一个 HTTPS 请求，其余默认拒网，禁实体设备。不自动 retry，即使 job.max_attempts=2。真实成功回应也可能被普通编译/TTL/lease/跟踪拒绝。无回复或无符合条件计划记录实况，预算不补发。

## 证据和冷读

归档作业草稿/manifest/源签发及 owner、源绑定 recorder 完整 raw-envelope/raw-records/worker-source、采集与原始账本、请求和回复、门 verdict/reason 和各时域。两份隔离副本只读具体 SQLite 与 WAL，核唯一 RUNNING attempt/有效租约、真正 COMPLETE_PLAN/ADOPT、公有发布及 recorder 实际 BOUND、reset/120 settle/相机、全部 raw 哈希和 V3 validator；按真实结果区分 BOUND 与完整性，未绑定照录。以起终真实样本的物块位置、区域范围、稳定放置时长、抬升和 episode physical-outcome 打分，检查零普通技能、逐项列保护动作，不能据最后位置或 plan 声称任务完成。负控错 role/owner/seed/包 SHA、缺原件、过期回复、有重复请求、默认 dispatcher 抢租均须拒。输出注册及可重跑只读 CLI、实付 token 与金额如可得、端到端时标/自然终态。真实 BOUND 只支持本固定场景接线；正式 B0/G1/G3、独立样本、标记装配或校准均不计。

提交对象及原件 SHA256 见 plan.json。
