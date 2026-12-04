# G3 同一步安全停机的版本化终态观察

## 版本决策

保留 v3 envelope、records、validator 和所有既有读者。首个可独立交付为显式版本化的附属 terminal-transition/v1 采集与只读验证报告，注册新的 manifest/schema discriminator，继承可核的原件哈希。状态仅为终态转换 COMPLETE/INCOMPLETE/INVALID。它不能让旧 v3 的 terminal_snapshot_mismatch 消失。若需要图级接受，另建显式选择的新版 graph envelope/validator，保留真实 terminal_state_payload 并增加必需的积分末态引用、已验证转换引用和顺序规则；绝不把两个报告的 reason 相减当成图级通过。

## 真实来源与边界

已核 backend.current_physics_observation() 只读当前状态与接触，不推进；现有 recorder.build_envelope() 再读该接口作为终态。MuJoCo skill_robot.safe_stop→stop→emergency_stop 调 backend.emergency_stop，先 hold_current_joints，再被观察的 COMMAND 中设置 latch、记录 accepted emergency_stop、调用 _apply_stop_control。先验固定父轮 TERMINATION 实现/实际 SHA 和其真实原生资格；本设计不预认在途改动。绑定同一生产线程/episode/attempt/源代与完整时钟域，在已打开的同一 TERMINATION 中，调用原 stop 之前及返回之后各直接采一次完整 PhysicsStepObservation，分别留 mono/UTC 双端与采集 hash、最新已观测命令序号；引用被观察的起止 COMMAND 原 ID、序号、接受/拒绝及父 ID。禁止使用从命令推算的 after、渲染或停后 step，禁止另行调用 stop。采集和落盘失败不妨碍原安全停机、不吞原异常；以事先分配的转换 ID 和缺件/异常回执留下 GAP。终态观察不进入在线策略或 G3 决策。

## 取证结构与验证

附属 manifest 采用独立 namespace 与原子排他封存，绑定原 envelope/records/分配账/源哈希而不反向修改旧数据或形成循环。两端载荷分别存完整规范字节与摘要、episode_id、physics_step、sim_time、命令区间、样本顺序和同单位时钟。正常一次转换须验证最后积分后的 pre 等于真实最后 post_state 全量摘要；pre 区间结束≤第一 COMMAND 开始，hold 后才发生唯一接受的 emergency_stop，命令区间全在真实 TERMINATION 内；post 在命令及内部控制结束后、purpose 关闭前。全段 step、sim time、episode 一致，无 mj_step，无未记命令/动作/其他状态写入；post 与最后封存 envelope 全量摘要相同。独立构建预期完整 post：从已验证 pre 及后端该版本明确定义的接受事件推导 false→true，要求逐字段与两份真实 post 相等。任何额外物理差异（包括接触/目标变化）均停止该分类，先实证新分支，不以容差或忽略字段规避。验证真实 next-step 生效标记并不需要存在下一步。重复或早已 latch 需独立记录每个事件及前置状态，首版不认作单次 false→true；拒绝命令不得证明 latch。

## 设计验证与负控

先用同一旧 trial 只读复现 INVALID；旧证据无这对采样，附属结果为证据不足。软件 RED/GREEN 用正常失败出口验证恰一次停机、零步、purpose 包含；无 recorder/到时/审计器故障均不延迟安全命令重试。拒绝前后快照缺一、用 pre 复制 post、字段或时标改一位、跨来源、顺序交换、伪造命令 accepted、重复停机、终态后再推进、命令序号缺口、停机重复按首次处理、旧图无新增鉴别字段。再用同源真实 MuJoCo 新隔离开发槽（无云/实机，独占 renderer，冻结 source/asset/预算）走正常控制、实际 source observer 和零步停机。独立双冷读重算所有边和 payload，分别报告旧图和新增转换。若不能在不影响安全时限的前提下取得 pre/post 或确认内部控制完成，仍保留 GAP，不升级。

## 下游与正式边界

collector 先只增登记的 sidecar 文件白名单、长度/哈希与独立导出版本；传统目录保持字节兼容，旧消费者忽略新附属包或明确拒绝未知图版本。新版图要保全旧版所有非终态检查、同一步允许多个观察时的时序，并对 TERMINAL 帧绑定选取按真实 acquisition 边界的完整状态摘要；不得把停机前帧冒充停机后。逐个审计 native_completion_originals、native_geometry_calibration、motion_residuals 及 G3 scorer 的 schema 分派，未迁移者继续旧规则。G3 BOUND、光学新鲜度、安全停机、连续运动/成功执行及正式分母分别记录；缺 G3 独立标签或正式源与 FINAL 时，无论转换是否完整都不得增计。设计阶段无实现、训练、API、仿真或结果改写。

## 输入 SHA‑256

- `498df36e2b43ab4e491814860784ed0de2f8c70390155da5f6df12791489ef7a`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-g3-workbench-safe-stop-interval-fix-20261205/plan.json`
- `b83bb18e3b41ce7921e56db2db810f6b576e199ad6780b0b9913d2d7f448bb0f`  `cache/research/proposal-all-tests-sol62-20261130/g3-workbench-registered-skills-2026120507/workbench-evidence/paid-once/simulation/phase11_1/runtime/sim-d26eb7ece808/rgbd-attempts/lease-9daebfdaede247cf/raw_episode_v3/raw-envelope.json`
- `192e12142a4d78b14956731e645e44950d764a6d09062bd7fe79aa819a7916b2`  `cache/research/proposal-all-tests-sol62-20261130/g3-workbench-registered-skills-2026120507/workbench-evidence/paid-once/simulation/phase11_1/runtime/sim-d26eb7ece808/rgbd-attempts/lease-9daebfdaede247cf/raw_episode_v3/raw-records.json`
- `e719cedebbb540cd6de3076d39906d6c6e9afb1baa34046498157410e16524fc`  `cache/research/proposal-all-tests-sol62-20261130/g3-workbench-registered-skills-2026120507/workbench-evidence/paid-once/simulation/phase11_1/runtime/sim-d26eb7ece808/rgbd-attempts/lease-9daebfdaede247cf/raw_episode_v3/raw-artifacts.json`
- `a0e92f084b1be87522861eca3acd114aabea6b50f7f7a70f8ca504766b23d9b8`  `cache/research/proposal-all-tests-sol62-20261130/g3-workbench-registered-skills-2026120507/workbench-evidence/paid-once/simulation/phase11_1/runtime/sim-d26eb7ece808/rgbd-attempts/lease-9daebfdaede247cf/raw_episode_v3/raw-consistency.json`
- `45a8907dbba80bb3b80dcbf68a36cedac30a1dba0d0d82200b7850e4a30cb977`  `cache/research/proposal-all-tests-sol62-20261130/g3-workbench-registered-skills-2026120507/workbench-evidence/paid-once/simulation/phase11_1/runtime/sim-d26eb7ece808/rgbd-attempts/lease-9daebfdaede247cf/raw_episode_v3/allocation-ledger.json`
- `498efa2b2947d70cce8e311aa57a77fbcb50a978db592f44cba8d0ac2f5aa7e0`  `git:a82c0e096ed9e9bfade0c969cf8bb4f596a7e333:src/cloud_edge_robot_arm/simulation/mujoco/backend.py`
- `e4e33ff48dc4092de56f2ae4b7a79a37b6879a596bda22e71e8451d2d2aab9b4`  `git:a82c0e096ed9e9bfade0c969cf8bb4f596a7e333:src/cloud_edge_robot_arm/simulation/mujoco/skill_robot.py`
- `4d263e2253abc520b922e2daa39d0044819dc87d638eee08a52288fa89f8fa65`  `git:a82c0e096ed9e9bfade0c969cf8bb4f596a7e333:src/cloud_edge_robot_arm/vision/execution.py`
- `4eabd3bf9cdf15b3942c4a740781a95c22ea684f410853c853d0336952d7a303`  `git:a82c0e096ed9e9bfade0c969cf8bb4f596a7e333:src/cloud_edge_robot_arm/vision/raw_recorder_v3.py`
- `6aaeb0b482cab54d97468f28be281cb8f13788199d3140d9e0d0ddc0c8802096`  `git:a82c0e096ed9e9bfade0c969cf8bb4f596a7e333:src/cloud_edge_robot_arm/research/raw_episode_v3.py`
- `af2220a08225ed4950e408ed691dd3552e70e2ca72f22a9c0a212c903eb9e69f`  `git:a82c0e096ed9e9bfade0c969cf8bb4f596a7e333:src/cloud_edge_robot_arm/research/native_completion_originals.py`
- `7412d44d0a821b44064302008fec08950c2e8898be44e3a4ac4cd325628374f4`  `git:a82c0e096ed9e9bfade0c969cf8bb4f596a7e333:src/cloud_edge_robot_arm/research/motion_residuals.py`
- `84d287c423c8de6eaafa09987445a59d74f81307cccbd5cb6a0c023b65018843`  `git:a82c0e096ed9e9bfade0c969cf8bb4f596a7e333:src/cloud_edge_robot_arm/research/native_geometry_calibration.py`
