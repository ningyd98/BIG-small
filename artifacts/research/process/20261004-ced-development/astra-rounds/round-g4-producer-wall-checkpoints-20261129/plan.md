# G4 RW2 开发生产器：同步故障括号与检查点

规划模型 gpt-6.2-astra。实核基线 020ecbc44df1beda7457ad5b30990bc961ed6287。

## 问题与原始证据

当前 execute_recovery_once 持租约但丢弃返回对象，_run_physical 未调用 owner，T5 的新可选回调亦未传入。历史首组 START 位于 step120、S=0.500000003999999，FINISH 位于 step360、S=1.500000011999996。二者之间发生积分；END 所需的单条新事件是同步 START，不能等到 FINISH 再取。原始事件无 episode_id，owner 从同一活 backend 的 _episode_id 独立绑定归属；禁止补写事件字段。旧首组无 D 括号，保持原判。

## 首个接线不匹配

真实 backend 在 ACTUATOR_PRE 发出的 physics_step 是待执行 k+1，sim_time_s 却为当前 k 的时间。owner.check 的 step 必须等于 live total_physics_steps=k。直接转传快照会在第一次 PRE 拒绝。原 backend 的 inject_fault 在原地 append 唯一 START，未积分，满足 begin_fault/end_fault_injection 来源条件。先对这两个契约作真实方法 CPU 桥接验证，任何不相容先封存；严禁改 owner 断言、重标原始行或制造模拟成功回执。

## 限定范围及启用

只改 protocol_generation.py、test_protocol_generation_sources.py 和本轮开发报告。让现有 _run_physical 实体可在私有开发调用上使用一个 held lease 所属的 owner；CPU 接缝复用现有 CPU owner/factory，受测核心与将来真实方法共享。禁止从 plan 字段、CLI、回执或先前 owner 获得授权。v1/v2 仍走原 _run_physical 默认路径、原输出和原判据。没有已审 v3 分派，因此不启用正式或实际命令，不迁移账本、不创建新协议。不要把未使用的通用适配层作为交付。若发现必须改变冻结入口或计划范围，停止该改动。

## RED

脚本时钟/临时分配/临时输出。使用真实 _RecoveryWallOwner 与实际 MuJoCoPhysicsBackend.inject_fault、fault_records 及真实方法的最小 CPU backing（不加载模型、无 mj_step、无 renderer）；使用合适的真实对象和 data.time 或仅替换未加载设备依赖。经 producer 将唯一 TARGET_MOTION 请求夹在 BEGIN/END，读到原方法产生的未改事件与前缀。另用明确模拟的 _run_physical 设备验证会话顺序、PRE 的 N+1 与 live N，记录预期 RED 与首败。不可由测试自造 START 作为唯一正控。

## GREEN

在已持有租约和新分配下、会话 apply_scene 后私绑 capture._backend 一次。生产 owner 经真实工厂取得；CPU factory 已私绑，不重复绑定。owner、后端、lease、episode 整程同一；绑定/finish 都应在真实会话退出和释放租约前。BEGIN fsync 成功后仅调用一次真实 inject_fault，同栈无积分即 END，之后才执行故障运动。故障方法抛错绝不补 END；保全原事件和失败回执。回调核对 ACTUATOR_PRE 的 episode、step==live+1、S==live，再以 live k/S 调 owner.check，同时保留原行 k+1；不能从快照推算冒充 live state。PHYSICS 状态在步后先保全再检查，重复 snapshot 的早返回前也检查，保持原步/磁盘/字节预算。T5 四种 kind 用同一 owner 和 live 时步，原 action observer 不变。鉴于 recorder.pending_observation 是首图失败唯一持有者，开发路径按原身份另存实际 pending 观测；已有帧和 unframed 独立保全。terminal 在 backend 活着时 finish，严格检查 wall_pass/status，失败不准 PROVEN；保全第一次异常与后续写入失败，不伪造 terminal。回执仍为开发软件证据。

## CPU验证

断言原命令参数、source_length+1、完整原事件、完全相同 step/S/episode、D 下界≤上界和固定截止。注入错 backend/episode、错序号、源前缀篡改、重复/漏 START、BEGIN 后实际注入失败、END 前发生步进、截止等值。动作前拒绝不调度；动作后拒绝保全；PRE 截止时下一积分数为0；POST 截止时保全刚完成的步；去重、故障运动、T5 首图后拒绝和 terminal 时间超限均不得逃逸。检查终态在 shutdown 之前、old default 不增 wall 文件，临时 scripted 回执 actual_authority=false。先运行新定向 CPU 用例再运行相关 RW1 既有 CPU 及 T5 检查点负控；保存命令、返回码、RED/GREEN、输入及结果摘要，独立读回源事件与回执。预期 RED 之外出现新根因先回 Astra。

## 验收与实际前置

本片只验收同步故障源、真实步骤语义、生产器与教师 CPU 路径/失败保全。1800秒外层 alarm 的安全收紧、RW3、审定 v3、独立回执接受器、全局 renderer 独占及研究评审皆不由本片放行。真正运行另需全部前置、固定 assignment、环境/输入与预算独审及专门放行。本轮实际物理调用、拍摄、正式、硬件、远端和新真实分配均为零；禁止重跑0001或执行0002。

## 逐项复核的输入 SHA256

- `5dd08d0e57660c49044b321820d5ee83d52e6f1c026c494bbaae85eb31fe93db`  `artifacts/research/process/20261004-ced-development/astra-rounds/round57-recovery-wall/plan.md`
- `5b5f47a9f455e3731e58e14092252cadda4f97369aee2a167ccc3d354a9a8450`  `artifacts/research/process/20261004-ced-development/astra-rounds/round57-recovery-wall/plan.json`
- `9c500af1f158b416062826502d7a1113681672bb919671db13aaab6e96ade477`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-g4-teacher-wall-checkpoints-20261129/plan.md`
- `3cba0581d1f0f4530c829f261d51cca62ac4b957992b569e2dfc49ca6eb90162`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-g4-teacher-wall-checkpoints-20261129/green-final.log`
- `9b8084ce68ae2b6126b0a6a93375d583d516a690235ed0ed784e98a2c3d7c5dc`  `artifacts/research/process/20261004-ced-development/astra-repair-execution/R07/producer/raw/recovery-0001/attempt-1/raw-fault-events.json`
- `1f7dd09001b4b288a81ccdf44adb2682ffeecd8276c82ea59dc525c5888cf7f6`  `artifacts/research/process/20261004-ced-development/astra-repair-execution/R07/producer/recovery-wall/implementation/task1/platform-evidence/report.json`
- `8626a76b9aa5ce6f4672343c365618cb76c1fbcb08179ea701f849586510c429`  `src/cloud_edge_robot_arm/research/protocol_generation.py`
- `2b1180c1aac24d89f6df2d9c177bafb4a2560f20963c321c19cc9ef1661227bf`  `tests/test_protocol_generation_sources.py`
- `3244d7d14ccda8654f926abee83dc1ac9559db7aeca4ef7909a4ed131b36d3e9`  `src/cloud_edge_robot_arm/datasets/rgbd/teacher.py`
- `120869db03b009b919c550c01d2b9803e9203523148484d24bb99403edf0e843`  `src/cloud_edge_robot_arm/simulation/mujoco/backend.py`
- `12424f34802d1b08c32624c423e3f113760b26ad6302736df17e968b9216e5a7`  `src/cloud_edge_robot_arm/vision/capture.py`
