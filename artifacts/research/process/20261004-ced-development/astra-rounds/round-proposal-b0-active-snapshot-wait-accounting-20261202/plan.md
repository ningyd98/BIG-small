# B0 单次可见状态读取与 WAIT 实际推进记账修复

gpt-6.2-astra · 2026-12-02

## 失败依据与限度

唯一 B0 试次及 f92bcaf8 冷读保留。在线源无效、120 s worker 超时、物理374步、wait_sim_s仅1步；原始现场没有逐调用时长。后续冻结的 A/B/C 全部 exit 0：15次有序结果交付控制说明同步 on_wait 可阻止就绪结果交付；部分推进异常漏记已完成步。两个独立 SQLite 软件 attempt 使用53份源码共1,719,212字节，原 check_active 12次中位29.583/29.545ms，三次 bootstrap 读取累计约17.8ms，每步预算4.1667ms。三项硬安全、租约释放与源漂移均真实拒绝。本轮修复针对重复取源及可证的记账不完整，不把29.5ms外推为历史119s病因。

## 子项一：最小安全复用

选择正常 UTC、未完成采纳的 check_active 路径。原代码先取完整 bootstrap 验角色定义，再在 verification_state→is_adopted 及未采纳分支重取两次。bootstrap 定义有不可变摘要，整条 record 的 revision、terminal_reason、预算和采纳状态可变。保留真实 _read_lease、原 operational owner、每调用全量角色和文件校验及原 RobotState 硬安全检查；在这些检查后取一次新的完整、经原仓储校验的 bootstrap，以它同时判断 terminal/adoption/verification_state。和首读比对原 definition 的身份（含原 job/lease/episode、digest），不将跨角色核验的旧 mutable state 作为最终状态。目标是未采纳路径每调用2次完整读，避免将整段缩为1次旧读。两个读取间合法更新按新状态判断；终态/耗尽/删除/定义替换或完整性坏立即拒绝。对于后读是 original_adopted 的情况保证走原 supervision publication 与当前预算，绝不能退回旧 bootstrap 预算。局部时钟/owner 路径保持原样，除非独立证明相同语义；公共 verification_state/episode_id 保留各自实时读取合同。不得新增跨调用缓存、仅查 revision 代替原仓储内容校验、复用旧 lease、延迟文件复核或弱化 CAS。最后完整读是本次可见性的界限，之后并发变化继续由现行操作入口重验/CAS，不能把 check_active 声称为授权事务。

## 子项一 RED/GREEN

修改前，用两套独立临时 SQLite fixture 运行原正常入口，固定相同源清单及原同口径测量（12次/fixture，透传与未包装，记录全部样本及调用次数）。新增 RED：未采纳路径完整 bootstrap 读次数应为2（原为3）；两个连接用屏障在首读之后、最终读取前通过原仓储合法发布 terminal/预算耗尽/采纳，必须读取新终态或从已采纳发布取最新预算，禁止依据首读放行。变更/缺失定义及摘要破坏只在临时私有库作负例，验证原完整性拒绝；用 barrier 而非偶然调度。确认真实业务截止在角色检查期间到达会拒绝、正常更新不误拒、下次调用能检测新释放 lease、同调用保留原 lease 与角色检查次数；保留三个硬安全、角色漂移、原时钟两域与失败原因回归。复测 Memory 合同及既有 owner/local-time 相关测试，不扩大未采纳分支改动。GREEN 必须满足2读、同线程状态可见性和全部负例；实报两套中位及仪器开销。只有两套均实测更低才声称性能改善；不能要求低于dt或宣布解决 B0。

## 子项二：独立 WAIT 记账

仅对能得到可信同一 backend/episode 同一线程实际完成计数的原 WAIT 调用增加可选计数来源；采用公开 total_physics_steps 或等价真实凭证，它在 mj_step 后、AFTER guard 之前自增。先证明 WAIT 源拥有唯一推进，计数窗口内无重入、reset、换 episode、其他线程或非WAIT推进；不得用 wall、回调申请数、样本序号替代。无法证明的分支保留原兼容行为与可见限制；若正常 B0 WAIT 也无法建立该约束，停止该子项，不放宽边界。以同一计数源无副作用取前后数，只在可归属的批次匹配 0≤delta≤requested 时，正常完成或中途抛错均按 delta 更新 _wait_steps 与 _wait_anchor（同一推进只记一次）；保留原异常与拒绝，计数读取失败不能掩盖原硬安全异常或制造已完成步。成功的旧接口没提供实际计数，沿用既有成功返回合同。1:1追赶策略、begin_wait、dt、单次请求步数、守卫顺序、实际推进次数都不可更改。已完成 k 步后余量仍为未完成时间债，不能再次计算 k 步。不要把输入中历史374步追写为WAIT。

## 子项二 RED/GREEN

独立于子项一先将已有“部分完成抛错且旧记录为0”的派生测试改写成目标 RED（冻结原对照本身不改）。合成只计数的推进端按实际 ABI 模拟执行前失败0、执行k<n失败、所有n步后末次 owner 检查失败、成功、正常提前返回k、连续两个批次且首批抛错后仅对剩余累计、dt边界、异常原样传播、源不可信/换episode/回退/增量大于请求时不制造有效记录。以实测单调计数差判定；所有授权和硬安全函数仍按原顺序调用，零物理和HTTP。每项 GREEN 可单独交付。源符号和 ABI 以实际配置/调用者为准，避免扩大 simulator API 或改动原记录格式；当前 source_check 和 WAIT 两子项分开验证和报告。

## 暂缓 ready 顺序变更

保持 bounded_model_call 中 queue.get 之前/之后的同步 on_wait、cancelled、deadline、容量与迟到结果丢弃。现有实验证明阻滞是可能机制，但尚无冻结的“结果一就绪就先于物理推进/业务截止交付”策略，也无历史在线取回区间/可接受新鲜度的证据；改变优先级会改变环境推进及安全资格。只回归当前15个顺序对照，不以修复记账为理由提前提交已陈旧的结果。

## 执行资源与验收

当前 memory UTC 诊断使用独占窗口，本轮计划阶段仅轻量读取。真实软件 RED/GREEN 须等窗口结束并复核负载；零付费、零原生 B0、零动作、零机器人，不运行全历史重放。修改面限 worker_runtime.py、research/clock.py、vision/execution.py 的必要 WAIT 接线和针对性测试；不改数据库 schema、仓储授权政策或任何历史字节。固定原源码/输入生成新路径，留存源码变更、解释器、环境、全部测试与软件 fixture 结果、初始 RED、GREEN、独立冷读和步骤报告。源码变化将使旧角色/worker 哈希不再代表新产品，不刷新旧回执；下次真实运行的重新绑定须单独评估。新失败或范围扩大另立 Astra 轮，未受影响的子项可推进。

## 输入 SHA256

- `afa2f8c3211c5f294c4e9c117bc8ee76506e10087160627100bc11b2c396beec`  `AGENTS.md`
- `5e226fd42b2e4888fb9bffca35f862dd288fa2f14c35e57e8b014580ed01d94b`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-single-native-worker-timeout-readback-20261202/plan.json`
- `d6120062f8d5b45f91e805e69417962f04417b6c4212009840b47de79de6a9bb`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-single-native-worker-timeout-readback-20261202/readback.public.json`
- `65f17650b5bf6fd00e7c905031df856df2c5c16fb4078cf09f8c7e6bce6d1a7b`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-single-native-worker-timeout-readback-20261202/step-report.md`
- `03fef97914663dab1c8f4f759443297da19b73825f66f8eebd9360b81b44b8cb`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-wait-delivery-source-cost-offline-20261202/plan.json`
- `a2c74934ae159b3c07d973909e385330ff5459d9331873a75834dcc81ab0ee30`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-wait-delivery-source-cost-offline-20261202/wait_controls.py`
- `3a5aff444ab6ea24adf70aaf60e61094f7372b9b14a9edc7552344f0be4e3a99`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-wait-delivery-source-cost-offline-20261202/source_cost.py`
- `74a6cd71387f2db4ee1ce54b5c99e3a77feef9759c7174d9670919fa6d07e884`  `cache/research/proposal-all-tests-sol62-20261130/b0-wait-delivery-source-cost-offline-01/wait_controls.json`
- `9a271f2a916b0b6ee6cecb2426f0b3206ef074578be55d9bc94f6f3fe3ab86aa`  `cache/research/proposal-all-tests-sol62-20261130/b0-wait-delivery-source-cost-offline-01/source_cost.exit`
- `7d589372b2d057d8c1b76e0fdb187720ca6033009e1135ad64a6f2fa7f4a7073`  `cache/research/proposal-all-tests-sol62-20261130/b0-wait-delivery-source-cost-offline-01/source_cost.json`
- `9a271f2a916b0b6ee6cecb2426f0b3206ef074578be55d9bc94f6f3fe3ab86aa`  `cache/research/proposal-all-tests-sol62-20261130/b0-wait-delivery-source-cost-offline-01/wait_controls.exit`
- `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855`  `cache/research/proposal-all-tests-sol62-20261130/b0-wait-delivery-source-cost-offline-01/source_cost.txt`
- `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855`  `cache/research/proposal-all-tests-sol62-20261130/b0-wait-delivery-source-cost-offline-01/wait_controls.txt`
- `c6d40cab43faced7fd5796ea0742a52e8988bd5f2b4777269d05237a17b0879c`  `cache/research/proposal-all-tests-sol62-20261130/b0-g1-original-source-recovery-01/single-native-01.independent.json`
- `93e5540aae7158e03bffbb2b607d3a3748a82c43201c6d0550df24183bca4474`  `cache/research/proposal-all-tests-sol62-20261130/b0-g1-original-source-recovery-01/single-native-01/cases/dev-b0-native-984562::B0@5/episode.json`
- `a9cb664aa46f38351c0cd9ce95a410a48233a6b82cf6813087be47ad35c01e80`  `cache/research/proposal-all-tests-sol62-20261130/b0-g1-original-source-recovery-01/single-native-01/cases/dev-b0-native-984562::B0@5/case-result.json`
- `a22face8a429c88b430a2f23deeae0b2a1b28332a65e693d3de0d8d5ac6c8279`  `cache/research/proposal-all-tests-sol62-20261130/b0-g1-original-source-recovery-01/single-native-01/cases/dev-b0-native-984562::B0@5/pilot-worker-source.json`
- `ee61e3c430f26f13c842314114512450b35ade673b77fec07f7987e031a40041`  `cache/research/proposal-all-tests-sol62-20261130/b0-g1-original-source-recovery-01/single-native-01/cases/dev-b0-native-984562::B0@5/raw_episode_v3/allocation-ledger.json`
- `fb281013753bcc2922a8f3a1fb1901ffead37f0351fea62f27510e3cb6d579ad`  `cache/research/proposal-all-tests-sol62-20261130/b0-g1-original-source-recovery-01/single-native-01/worker-runtime/pilot-run-aea8c791a27742ddaec6124894d0afd9/events.sqlite`
- `e0e9803206da248cebcd132b77c2b6e93c388799f33626b25f96809298760751`  `cache/research/proposal-all-tests-sol62-20261130/b0-g1-original-source-recovery-01/single-native-01/worker-runtime/pilot-run-aea8c791a27742ddaec6124894d0afd9/jobs.sqlite`
- `e2c0e9db9aec5426997bd2c615f1838c7625452446e8400319cc266269987de7`  `tests/test_visual_worker_runtime.py`
- `7c1ad5a70c65b5b20be6552dc04fbfbb4ce4aa5ecb39bf965ceb23dab98ccb3c`  `src/cloud_edge_robot_arm/vision/worker_runtime.py`
- `69f2c1b7dabc0106697eb656bff67da331d4b5386433ae62b9f4f9ff094189f0`  `src/cloud_edge_robot_arm/vision/execution.py`
- `8c798d07e91deb051c447458b619fc6cd3377385148efaa451ba524d4133c299`  `src/cloud_edge_robot_arm/vision/request_control.py`
- `9ac9da7134054f9173a410f6ab6f63f0f346e85bb3f6e48ebd31a36d8904c134`  `src/cloud_edge_robot_arm/research/clock.py`
- `498efa2b2947d70cce8e311aa57a77fbcb50a978db592f44cba8d0ac2f5aa7e0`  `src/cloud_edge_robot_arm/simulation/mujoco/backend.py`
- `6285530f111e810c009b2ff2a8000872445c4deaab88a81d01ed82276621845e`  `src/cloud_edge_robot_arm/repositories/event_autonomy/visual_bootstrap.py`
- `e0556227df7643293bf0fd9dc835b0477a3c38a539df7306d55a3ab09078ea0a`  `src/cloud_edge_robot_arm/repositories/event_autonomy/sqlite.py`
- `149950ca17b9e1bac21a05a8f45e9d6f8f8f501ff714ca2ac7c996bb333de927`  `src/cloud_edge_robot_arm/repositories/event_autonomy/memory.py`
- `3e4291d300398dbae41034ae728838eaf38769e65b4f6124c2423041fd3ae306`  `src/cloud_edge_robot_arm/repositories/event_autonomy/protocol.py`
