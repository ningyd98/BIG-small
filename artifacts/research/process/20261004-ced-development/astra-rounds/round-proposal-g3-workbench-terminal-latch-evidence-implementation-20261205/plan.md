# 零步安全停机终态转换实施计划

冻结提交 `f66937194bf08048d746acaa5d14aec987dde043`。

## 原始 RED

0522 图有 120/120 积分、4/4 acquisition、2/2 命令、0 动作。最后积分与终态全字段差异为 {'estop_engaged': [False, True]}。命令记录 [(1, 'hold_current_joints', 'purpose-2'), (2, 'emergency_stop', 'purpose-2')]。旧 validate_raw_episode_v3 真实唯一拒因 terminal_snapshot_mismatch。effective_from_step=121 是生效边界；没有第121个积分。旧副本用新 reader 应得 MISSING，固定原件不能补写。

## 写入接口与停机优先

可选、显式研究采集开关，正常无 recorder 时保留原直接调用。源绑定时预分配唯一 transition_id、定长内存槽及失败标志。在 _safe_stop_with_evidence 复用现有 purpose.__enter__() yield 的 ID；仅当该 ID 的实际 TERMINATION 区间存在且为栈顶时 begin_terminal_latch(id) 捕获同线程真实只读 pre，返回一次性本地 token。原 robot.safe_stop() 恰一次；返回后 finish_terminal_latch(token,outcome) 捕获真实 post，在关闭同一 purpose 前完成。停机抛错保留原异常并记不完整。两端仅源端有限的 current_physics_observation 和时序采样；序列化、摘要、落盘、锁等待、相机、云和重试均不进入停机前路径。若快照不可有界取得即放弃采证立刻停机；若既有停机期限不容额外一次读取，先证命令入口已有等价直接观测，否则本轮该路径只许 GAP。用故障注入确认 begin、finish、分配、关闭、封存任一失败都不能截断、替代或重复 stop，包括证据错误记录本身失败的情况。

## 配套包与提交

新 sibling terminal_transition_v1，由 recorder.flush 在 v3 原图完成后排他发布。声明 schema/version、scope=DEVELOPMENT_SOURCE_ONLY、原身份和源码集、episode/task/job/attempt、clock descriptor、purpose ID、分配/起止序、两端完整 PhysicsStepObservation 原件及 SHA、UTC/单调读取区间、真实 command_seq 范围和 operation_id、实际停止调用返回或异常类别。两端 freeze 深拷贝避免迟序列化可变引用。绑定 v3 原 envelope/records/ledger/consistency/worker-source SHA；无反向依赖。新私有目录暂存，文件齐全验证后原子排他发布 manifest，已存在拒绝覆盖；崩溃、重复、缺件须可区分 GAP 与 INVALID。多次 stop 不复用槽，不将重复记录解释为首次。有界输出仅新 schema 指定文件，封存前后 v3 全体 SHA 不变。

## 独立验真

新 verify_terminal_transition_v1 显式读取并重算 canonical SHA、类型/字段、所有外键和时钟域。pre 与最后积分 post_state_payload 完全相等；post 与 envelope.terminal_state_payload 完全相等。两端及命令属于相同终止区间、同一 episode、step、sim_time，前采样结束≤第一命令开始，post 开始≥最后命令及内部控制完成，post 结束≤父区间结束；按冻结后端检查唯一有序被接受 hold/emergency_stop、无遗漏和插入操作、无额外步。由已证实命令语义生成完整预期 post，只允许 estop_engaged 从 false 变 true，其余字段逐项精确比较。无独立来源证据、时序倒置、拒绝、重复、原先已 latch、未知控制分支均不能 COMPLETE。

## 验证次序

先固定原试次双冷读与版本化 reader RED。软件测试覆盖未注册、正常返回与原异常、每个审计钩子抛错、嵌套父错、双消费、假 accepted、异次源、步/时钟变化、改一字段或两份同改、晚到操作、部分封存、未知版本；验证无附属包旧读者逐字等价。再开唯一新隔离无网 MuJoCo 开发槽，用当前 source/asset/控制器及真实 recorder/source observer，正常复位/积分/真实零步 SAFE_STOP。独占 renderer，沿父计划现有资源、时限与安全门；明确有限终止窗口、单次无重试，0硬件、0模型请求。实测停机前开销和原时限；超过预算留 GAP。两独立进程从终态只读副本重算 v3 与 sidecar、完整 use/call/step 序、实际文件清单及负控。仅新 sidecar COMPLETE 可签该转换；旧 v3 仍输出自己的状态。

## 版本与下游

后续显式 opt-in v4 才可复用同一转换 verifier，加独立 schema 分派，区分积分末态与观测终态，保留 v3 所有其他检查和真实帧的前后归属，禁止按错误列表删一项算通过。此轮不修改 v3 validator、既有 scorer/calibration/collector 的资格认定、训练入口、正式 G3 分母及角色授权。开发包使用独立版本、独立导出/分类；训练或正式输入入口须继续拒绝未知格式或仅接白名单原数据，不能自动把开发转换并入训练数据。无付费试验前置需求。

## 输入 SHA256

- `4a335d801221e4f73e7af7b9a2264c19c5d087ef5ca77c171727bc3abc7fd700`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-g3-workbench-terminal-latch-evidence-design-20261205/plan.json`
- `9cd51d0daa4f48f38655aceab1561813c166e35528cbe9abe93a25ad0300ab5c`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-g3-workbench-terminal-latch-evidence-design-20261205/plan.md`
- `8c3c33d022d8145a92369baf37032c08830e1cf23701c95bbd5383d509696b0c`  `cache/research/proposal-all-tests-sol62-20261130/g3-workbench-live-sol62-capture-2026120522/workbench/paid-once/outcome.json`
- `59939f52026f9ccd6d5916d2a2ae743b66eca4cf8097c395461eccfb38012cbc`  `cache/research/proposal-all-tests-sol62-20261130/g3-workbench-live-sol62-capture-2026120522/workbench/paid-once/capture-only-witness.json`
- `5a6169374b989a53e15fb1eb365ac0ad2f4e834b1922861d7507f0711c4f5c92`  `cache/research/proposal-all-tests-sol62-20261130/g3-workbench-live-sol62-capture-2026120522/workbench/paid-once/simulation/phase11_1/runtime/sim-6852882a1cc7/rgbd-attempts/lease-f07b9b682d1f4031/raw_episode_v3/allocation-ledger.json`
- `98549593cc11e5233e1f0a1847f809419fad4f2dc9d75985dafe98472ed407d8`  `cache/research/proposal-all-tests-sol62-20261130/g3-workbench-live-sol62-capture-2026120522/workbench/paid-once/simulation/phase11_1/runtime/sim-6852882a1cc7/rgbd-attempts/lease-f07b9b682d1f4031/raw_episode_v3/raw-artifacts.json`
- `c7248c7de43c37d59fb4aed36f9cb25c788e04a1abbc9c4fa9cfb2a27d37b092`  `cache/research/proposal-all-tests-sol62-20261130/g3-workbench-live-sol62-capture-2026120522/workbench/paid-once/simulation/phase11_1/runtime/sim-6852882a1cc7/rgbd-attempts/lease-f07b9b682d1f4031/raw_episode_v3/raw-consistency.json`
- `88ef0975bff649c13153f532145b51e66db1f50e97a9cd860ba5ce9d499a5e03`  `cache/research/proposal-all-tests-sol62-20261130/g3-workbench-live-sol62-capture-2026120522/workbench/paid-once/simulation/phase11_1/runtime/sim-6852882a1cc7/rgbd-attempts/lease-f07b9b682d1f4031/raw_episode_v3/raw-envelope.json`
- `51013cd8a90073efd15da64efbfd41d7cd7b9429780c7577f89c694ff0c63e9a`  `cache/research/proposal-all-tests-sol62-20261130/g3-workbench-live-sol62-capture-2026120522/workbench/paid-once/simulation/phase11_1/runtime/sim-6852882a1cc7/rgbd-attempts/lease-f07b9b682d1f4031/raw_episode_v3/raw-records.json`
- `531bf34d87873ae3dfbaee291ee48fb15a6e430206b2e003a9711e2c6319b1da`  `cache/research/proposal-all-tests-sol62-20261130/g3-workbench-live-sol62-capture-2026120522/workbench/paid-once/simulation/phase11_1/runtime/sim-6852882a1cc7/rgbd-attempts/lease-f07b9b682d1f4031/raw_episode_v3/worker-source.json`
- `ec471a0ce78892626b7656f045ea0831cb54fe7cc6c07999857bc8f63320530b`  `f66937194bf08048d746acaa5d14aec987dde043:src/cloud_edge_robot_arm/vision/execution.py`
- `7b49aaab79a9527f22b3e13b82dbb1a484c045263538f89006ee3af9cf0cfe8b`  `f66937194bf08048d746acaa5d14aec987dde043:src/cloud_edge_robot_arm/vision/raw_recorder_v3.py`
- `498efa2b2947d70cce8e311aa57a77fbcb50a978db592f44cba8d0ac2f5aa7e0`  `f66937194bf08048d746acaa5d14aec987dde043:src/cloud_edge_robot_arm/simulation/mujoco/backend.py`
- `e4e33ff48dc4092de56f2ae4b7a79a37b6879a596bda22e71e8451d2d2aab9b4`  `f66937194bf08048d746acaa5d14aec987dde043:src/cloud_edge_robot_arm/simulation/mujoco/skill_robot.py`
- `6aaeb0b482cab54d97468f28be281cb8f13788199d3140d9e0d0ddc0c8802096`  `f66937194bf08048d746acaa5d14aec987dde043:src/cloud_edge_robot_arm/research/raw_episode_v3.py`
- `af2220a08225ed4950e408ed691dd3552e70e2ca72f22a9c0a212c903eb9e69f`  `f66937194bf08048d746acaa5d14aec987dde043:src/cloud_edge_robot_arm/research/native_completion_originals.py`
- `7412d44d0a821b44064302008fec08950c2e8898be44e3a4ac4cd325628374f4`  `f66937194bf08048d746acaa5d14aec987dde043:src/cloud_edge_robot_arm/research/motion_residuals.py`
- `84d287c423c8de6eaafa09987445a59d74f81307cccbd5cb6a0c023b65018843`  `f66937194bf08048d746acaa5d14aec987dde043:src/cloud_edge_robot_arm/research/native_geometry_calibration.py`
