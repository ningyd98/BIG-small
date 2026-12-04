# 阶段 A 单次采集的持久事务与发令隔离

## 准入目标

阶段A仅在显式注册的隔离普通 Workbench compatibility 作业、同一真实 runtime 的首次 adopt+BOUND 之后发出至多一次静止 RGB-D 拍摄许可，收据归档后安全停止。阶段B的身份、几何、校准及任何普通技能执行独立。原四臂软件证据已通过，本次不重跑。超过5秒1ns 的旧 condition 输入在 SQLite 前拒绝，无重观测 claim。诊断只认真实 owner 的 condition/capture 时钟明确报告 original_age_exhausted；unknown、未来时间、域错误、租约/任务硬限、tracker 其他错误不得转为采集许可。若不能区分是 acquisition age 还是其他 obligation，增加只读具名判定，禁止用整条失败作为触发。

## 事务归属

events.sqlite.visual_bootstraps 的 pending/history 是采用前的 reserve/complete；它与 owner publications 同库，但采用后已封存。ordinary route_visual_verification_if_current 以 BEGIN IMMEDIATE 校原合同/当前 checkpoint 和 cancellation，更新 verification_budgets、写 visual_owner_publications、插 visual_verification_routes；容许历史 duplicate 返回且不重放。publish_visual_boundary_if_current 只校 owner CAS、grounding/单调预算并写 checkpoint/publication，不持久发单次相机效果或扣预算。runtime._ordinary_capture_claim 是 route NEW_COMMIT+REOBSERVE 后的内存 handle。禁止复用 bootstrap、伪造一条 verification route 或将上述两个独立事务拼接。

## 最小持久模型

新增独立版本的事件库 capture-only 表（或证明等价的现有专用表；上述三表均不合适），严格 typed 输入/输出和仅此阶段的 SQLite writer。唯一键用稳定 job/run/attempt/lease/episode/adopted_original/首步初始 checkpoint/固定用途；数据库唯一约束还要保证同一 adopted attempt 即使 revision/nonce 变化也不能再次分配。记录源 role/config/asset、原 observation checksum、stale receipt、owner epoch/revision、预算前后 digest、状态和 optional 新采集摘要。CHECK 状态，CAS 转移，不接受来自公开 JSON 的 actor 或 caller VALID。reserve 在单一 event transaction 内重载原 group、无 prior ordinary route/污染、初始步骤且零已完成/已开始效果、无监督/修复/取消、原 budget 可用，基于真实 raw recorder 的 runtime/reset 绑定；原预算减一且仅减一，记录 owner 下一 revision 与不变合同/checkpoint，使用原验证/发布 helper 保持 group 一致。操作不产生 grounding、CONTINUE、phase_receipt、effect completion 或执行命令。已有表迁移 additive，老库正常读取，旧功能不启用。

## 锁序和副作用

jobs.sqlite 是独立归属库。采用与 recorder.bind_worker_source 同一方向：runtime 同一 owner 锁→真实 jobs.publication_guard（同进程可重入、跨进程 flock）→短 event BEGIN IMMEDIATE；同区复读真 RUNNING job/唯一开放 attempt/有效 lease、未取消、角色、硬停，锁内禁止反向 event→job、网络/渲染或长时间物理工作。先确认当前兼容模式的 cancel/lease writers 确与此 guard 串行，并审核反向既有路径；无法证明时暂缓启用。第二事务 RESERVED→TAKEN 与当前归属/checkpoint/budget 校验后只给同一现场 owner 一个一次性、不可复制/序列化内存 handoff，不从 get/read/duplicate 发行。所有中断均零或一次、永不自动重领，不退款。释放库锁再执行一次 recorder.capture，拍摄前复查取消/硬停；取消与物理相机不可能跨库原子，区分领取后已开始的在途拍摄与取消后新发行。拍摄后再次校验，失败归档未采信，不能授权后续行为。完成 CAS 只记录原 frame/episode/相机、不同 acquisition、原 bracket/锁定时钟与 raw hash；尽可能记录 FAILED/ABANDONED，崩溃保留 TAKEN。

## 互斥与最后发令点

将 opt-in 的阶段A明确冻结为整个诊断槽零普通技能；即使旧图仍新也结束或走独立旧模式对照，不允许该诊断槽意外成为可执行槽。reserve 及 checkpoint/route/publish 写操作同库校专用状态，竞争时只有一个合法胜者；已存在任何普通路线、grounding、非初始 checkpoint 或有效发令凭据则拒 capture。已经签发的历史动作令牌不能因新诊断覆盖。兼容模式 begin_effect_source 仅 LOCAL 调用，不能只拦那里。核 execution.execute 中 PRE_SAFETY、PRE_SKILL 的 worker_dispatch_guard 后，实际命令经 raw_recorder.execute_attempt 或 executor.execute_attempt。以启动时不可变的 capture-only policy 在所有普通执行入口、最后调用前守卫并在 capture-only 分支封闭返回/既有 SAFE_STOP，证明没有旁路，保护 hold/estop 保留。旧动作、监督、普通 route 三者年龄仍5秒；不得把同一向外导出的 tracker/grounding 状态当作 capture 权限。

## RED 和最小文件

优先在 repositories/event_autonomy/{sqlite,protocol} 及独立小型 typed capture 模型、vision/{worker_runtime,execution} 和必要的 recorder 只读 BOUND 方法落点；沿用既有 sql/校验 helpers，无变更 stop 父区间或跨入 LOCAL。定向新增 pytest：两真实 SQLite 连接并发同键/不同 nonce；事务内注入故障确认 budget/owner/table 同回滚；reserve 或 TAKEN 后中断、重复历史和进程重启零新增；route/cancel/lease/owner revision 与领取前后交错、合法继续路径不得并发发令；失效前后动作记录/普通命令为零；UTC/boot 域错误、过期 task/camera mismatch、假绑定、缓存旧帧、错 subject/frame/角色 各拒绝。具体命令 .venv/bin/python -m pytest -q <新 capture-only 测试文件> tests/test_visual_bootstrap_repository.py tests/test_visual_worker_factory.py tests/test_visual_raw_recorder_v3.py tests/test_operational_windows.py；在新隔离根先记录 RED，再比较旧默认回归与新 GREEN，不以软件数据冒充相机已运行。

## 实拍门

新开发槽独立来源、实际 BOUND、独占 renderer、相同安全配置与实时上限、零普通动作、无外连，真实 job+event SQLite 禁止 seed/claim 重用。能否在完全拒网工况到达真正已采用现场须实证；若无真实可用现场，不注入 mock adopted/owner，先交付真 SQLite 与相机的分项证据。新采集是否可在零步获得新相机帧/原时标必须冷读 recorder 及操作账本，缓存命中、物理状态不符或缺原帧即拒；保持零控制与安全停止。两副本核同库事务/新旧采集、归属和最终状态，旧图保持不可动作。阶段B及下一次付费均未授权，本轮仅写方案。

测试收据与 df0ef4ad 源码 SHA256 见 plan.json。

## 冻结 opt-in 与首个 RED

采用 parameter_overrides.initial_frame_refresh_policy=CAPTURE_ONLY_V1，严格同时要求 plan_reply_age_policy=ORIGINAL_FRAME_10S_V1 与原 SIMULATION/SINGLE、S01_NORMAL_STATIC/MUJOCO/RGBD/VISION_CLOSED_LOOP 范围；启动 owner 必须真实 UTC_LEGACY_VETO（operational_windows.py:230 检原10秒 policy）。验 draft 与实际入队 persisted job/manifest 两层，缺失不启用，显式错误值、bool/其他类型、LOCAL/不匹配模式、伪改 manifest/角色/来源拒绝。配置通过只准登记，不发相机/动作权限；不得从模型文本和环境推断。首项 RED 只到公开 validate/create_run 与正常启动拒绝，记录零效果。
