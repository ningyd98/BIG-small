# 同代真实 Sol 名义复验与单笔 Workbench 只采集

## 准入及限额

发布 5e4f26c7 的实际 15/5/13 个 cloud/edge/device Git 指纹与 d7f5 真实角色探针逐项对照，唯一变化为 device 中 vision/execution.py。旧报告无法授予本发布身份，须普通角色探针 1 first+3 warm（S01_NORMAL_STATIC seed=0，一次真实 reset、四次独立双图），之后只开放一次真实 Workbench 初始 PLAN，合计最多5个供应商 POST，无补发、重试或付费对照。前置不足/任一超时/数据不可用保留真实结果，名义未过不启动 Workbench。预登记 dry seed 2026120521、paid seed 2026120522；启动前与完整已用清单比较，冲突则不分配。固定场景重复，不计几何独立样本。

## 冻结与隔离

从完整 Git 对象导出两棵只读源、校验所有真实 import/实际工人及 recorder 完整 source map。旧 verify_sol_role.py/run_workbench_bound.py/run_stage.sh 的发布哈希、路径、seed、旧 claim 不能直接复用；在全新私有根固定新版本、配置和运行清单，严禁改发布代码或企图沿用旧报告。旧启动器 hard-code 53 项仅属旧 pilot map；核现有配置/工厂真集合并明确分项，不剔除新 capture-only 依赖来凑53。采用历史 bwrap 各阶段白名单、软件 EGL、私有 XDG/SQLite、禁实体。除明确 role/paid 与 workbench/paid-once 以外强制独立 netns。允许付费仅既有 active profile/account 的普通 resolver 与生产保护性 vault 读取（原 vault ro、稳定 lock 可锁、配置路径按报告原位置 ro）；不得打印/复制秘密。paid 网络模式为受控真实出口，需继承 single-host/model/path/body/generation/重定向及底层 send 审计，不把有网进程误称 air-gapped。

## 免费预演及四笔名义

依次各自隔离运行 run_stage.sh role budget <mode> 的八项既有负控、role asset、role vault，验证选择当前实际账号/模型 GPT-6.2 Sol 与 allow_paid、320×240 normalized_1000 双图、原 generation 和30s HTTP 超时、fresh claim 与所有锁；不枚举其他账号。role paid 一次不可重复认领，并发1、四次真实回包须满足原命中/角色来源；role cold a/b 独立核 wire、原资产/帧、真实次数、token 及可得账单。提示只含原允许材料，不将实例输入云端。若当前同版本已另有普通 verifier 可验的完整真实等价 probe，必须先核并记录来源后才可免四笔；目前固定旧件不满足。

## 单笔任务和对照

workbench check 先用同版 SinglePlanBudget、previous.BASE.MAX_REQUESTS=1，模拟正确首 POST 及第二次/错 model、route、缺图、generation、重定向/旁路/超时均拒，0真实供应商。workbench vault、queue-dry-02（新 dry seed、生产丢包+禁网）核正常入队/确认默认 dispatcher 已退出、唯一真 SimulationWorker.poll_once、真实 reset/120 SETTLE、roles/lease 与 0普通动作。既有最终 -03 fresh 无票与 stale CAPTURED、有 TAKEN before camera，作为无新增付费的不同机制对照。paid 覆盖固定红块→绿区，单一初始真实 PLAN，parameter_overrides 明确 initial_frame_refresh_policy=CAPTURE_ONLY_V1、plan_reply_age_policy=ORIGINAL_FRAME_10S_V1、advance_physics_during_wait=false、timeout_seconds=120；实际 UTC_LEGACY_VETO owner、隔离真实 SQLite/renderer、一次 claim。不得并行 probe/worker、调用监督/replan、允许自动 job retry 或放普通发令。

## 延时预登记

真实 HTTP RESPONSE 一到先独立保存真实响应哈希、到达 UTC/单调时标及 original grounded draft；扩展隔离 launcher 的 FrameWindow.plan_wrapper，在 original(request) 返回后、返回 draft 给 owner 之前才可等待，PLAN_AFTER 再核同一 observation 与未变摘要。原 provider latency、归一化坐标/回复不得随等待重写。使用真实 CLOCK_BOOTTIME：在 PLAN_BEFORE（必晚于实际帧采集上界）采样作为保守下界，目标为从该读数起5.10s；若当时已有可信同域原 capture upper，可取 capture_upper+5.10s；若已到目标立即返回，不额外睡。超出10s、硬期限不足或无法留出提交余量则放弃本轮强制陈旧，不扩大窗口。预演以 <9s 的保守外层上限给真实 WORKER_COMPLETE 与 SQL 留余量；等待非忙轮询，按真实 deadline/cancel 立即停止，不手动延长 lease/heartbeat、任务、角色、验证期限或伪造 UTC/boot time；若不能保证同一次当前归属，拒绝发布。常规 owner 会再按真实同域在两位置验证10s、采用后用5s保守下界判陈旧。分栏 natural response age、实际人为添加时间、发布拖延与 stale 判定；本轮若用延时，仅证明预登记延时条件，不能写为自然云延迟导致。

## 收据与验收

使用真实 Workbench 公共 service 入队，冻结参数/manifest/time/seed。在原相机 effect 前用独立只读 SQLite 连接核同票 TAKEN（不连接或改写它的事务），完成须 CAPTURED、唯一 budget decrement、真实 acquisition 原媒体 hash 与新 boottime bracket，登记 original ONLINE / 新 SOURCE、同物理状态、关闭后零普通技能及保护命令，回包不保证可采用。若 10s 被拒、未采用、仍新或漏新帧，分别记录实际首拒/0票，不推断无记录效果。不运行旧响应 fixture、不重用其证物。执行后两独立禁网进程，从各自静止数据库与 WAL/SHM 副本及 raw/wire 读回，验证模型/角色/源/账本、真实 job/lease、两个10秒接受或拒绝、5秒原窗、TAKEN/采集顺序/预算/物理终态，并列传输/金额/时间、完整性及 terminal_snapshot_mismatch 等原拒。阶段B另行以密封新帧读取，禁止识别结论转为动作。正式 G0/G1/G3/B0、校准、放置均不由本次授权。本计划本身不读取秘密或发起请求。

原件、发布源码及角色差异 SHA256 见 plan.json。
