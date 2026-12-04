# 采用后首帧刷新的一次性只采集授权

## 原始证据及决策

a82c0e09 上四个独立软件作业均已采用。帧龄4,999,999,999 ns、5,000,000,000 ns 时 SQLite NEW_COMMIT+REOBSERVE、预算减一并完成软件采集；5,000,000,001 ns、5,100,000,000 ns 在 SQL 之前拒绝，原 publication/预算不变、无 claim。pytest 4 passed。该证据验证时钟及授权状态，不证明物理采集、新帧目标身份或校准。优先只实施阶段A；阶段B需要独立证据和准入。不得搭载父轮 stop 区间变更。

## 阶段A：独立的只采集事务

保持 ordinary route 的5秒和既有 derive_route 原样。仅为明确预登记的受信 Workbench owned 已采用、raw 已真正 BOUND、首步前且从未开始执行的作业增加明确版本的首帧刷新操作。默认/旧任务不启用，初始帧仍满足原 tracker 与原5秒时走旧路径。触发必须区分可证原图已过原5秒与时钟域缺失/源无效/其他 tracker 错误；后者失败关闭。仅允许拍摄一次，不产生 CONTINUE、条件判定或 grounding/技能/监督凭据；不通过制造 UNKNOWN、冒用 REOBSERVE 回执或提前消费 effect 取得授权。

## 持久化与并发

复用 SQLite route_visual_verification_if_current 的 BEGIN IMMEDIATE、原 original/publication/verification budget join、版本/摘要、取消与 CAS 防重复机制，采用独立类型化采集记录及唯一逻辑键（job/run/attempt/lease/episode、adopted original、初始 checkpoint、用途），真实 event/claim/role/相机/源/预算 revision 完整绑定。检查单一当前归属、有效 lease、任务/验证期限、硬停/实时机器人安全、无并发动作/重观测/监督/修复或未消费 capture；原 raw BOUND 证据须由同一 live recorder 来源验证。扣原 remaining_reobservations 一次，与保留 claim 和 owner 状态推进同一事务；严格校验剩余预算/历史初始 checkpoint，普通 route 不能并发花同一预算或在 claim 存续时发布动作。若多库不能原子联接，沿既有 publication guard 锁序、活 lease 复查和阶段前后校验；不声称跨库原子。不可证明独占则停止。

## 一次性物理效果

只有本进程 NEW_COMMIT 对应的实际 owner 能在真实派生 claim 上消费；在调用 recorder.capture 之前持久 CAS 成已领取/不可重放，历史 duplicate 仅可读取。崩溃/超时/租约撤销/结果丢失导致至多一次、可零次，不能自动再拍或退还预算。采前/后核角色、硬停、checkpoint、lease、完整相机 source；只用现有 recorder 和相机路径，默认单次静止采集、无普通命令、无额外物理步、无云。若同一 tick 仅返回缓存或原 capture 无法生成新的真实采集，则以该拒绝结束，不能改 timestamp/ID 或静默推进一步。complete 必须使用新采集真实时钟 bracket、整帧 checksum/相机参数/同 episode 和不同 acquisition，按当时 owner 注册新 capture 自身5秒；不得重标旧图、刷新旧条件 clock 或借10秒建议 ref。原云帧/合同、旧证物和校准保持原样。仅当确实完成并可读回时作源证据，禁止把新采集即视为已授权执行。

## 阶段A验收

先复跑既有四臂作为不变对照，新测过期才允许一次只采集；预算为零、时间不可证、错 role/asset/camera/frame/lease/boot、硬停、取消、其他阶段、已动作或不同 checkpoint 均拒绝。两个并发连接、重复调用、领取前后/拍摄后模拟崩溃、假完成与 historical duplicate 均不重复消费或再拍。确认零普通动作/零新云请求、原 stale route 仍拒。随后独立拒网真实 MuJoCo/default asset 试验核 RGB/depth/mask 的实际采集、相机/操作序列、reset、时标、预算及源账本双冷；软件 fixture 不替代真实效果。若无合法实际 adopted 来源可作该次测试，则仅报告真实相机与真实 SQLite 各自的分项证据，不构造 owner、租约或采用。

## 阶段B：独立身份与动作边界

另行审查新图目标匹配和局部几何。旧目标语义/已冻结意图仅作参照；从新图独立定位唯一红块与绿区，核已选标记或原姿态绑定、相机标定/场景/可见度，复测当前深度、顶面/支撑高度、目标区和局部误差。缺唯一证据、同色干扰/遮挡/场景变化、旧像素落入外物、新深度失效均拒；不把旧 pixel/几何数值移植为新报告。使用 instance 只做事后盲评。没有已验证身份路径前，阶段A只交付一次拍摄与安全停止；禁止初始化可执行 tracker 或发动作。阶段B即使取得视觉身份，仍须单独通过原生5秒行动/条件/监督守卫、几何与未来运动校准、硬限与原合同证据。与 raw graph INVALID、正式 G0/G1/G3、稳定放置各自独立。

## 验证工况与交付

冻结隔离源、protocol/DB schema 兼容与旧资料只读、普通路径哈希；新增 capture-only 状态机的定向 RED/GREEN，并运行 .venv/bin/python -m pytest -q tests/test_visual_bootstrap_repository.py tests/test_operational_windows.py tests/test_visual_raw_recorder_v3.py tests/test_visual_worker_factory.py，追加现有 verification budget/owner 并发、停止与安全测试。旧测试在其原冻结 harness 中运行，禁止覆盖原日志。独立输出汇报实际授权/采集/识别/校准/执行边界。新源若需要真实角色重验或付费工作槽，另行登记。本轮仅方案、零外呼。

原始软件证据与冻结源码 SHA256 见 plan.json。
