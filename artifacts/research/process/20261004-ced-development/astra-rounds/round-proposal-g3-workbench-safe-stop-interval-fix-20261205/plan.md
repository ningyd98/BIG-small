# G3 安全停机的真实命令父区间

## 原始 RED

2026120507 paid-once 的 hold_current_joints、emergency_stop 都位于步120，effective_from_step=121；序号369/372同指不存在的 unbracketed-operations。终态与第120步 post_state 唯一差异为 estop_engaged false→true。两者出现在同一边界，但属于独立不变量。原件双冷读仍须得到 referenced_interval_missing、terminal_snapshot_mismatch 与 INVALID，保留20项哈希、BOUND 和0技能。

## 本轮可实施修复

只在 execution.py 正常视觉失败出口的既有 robot.safe_stop() 周围打开真实 recorder.purpose("TERMINATION")。此字面量在 recorder、RawIntervalV3 与父区间验证中均已登记。成功路径不创建该区间，无 recorder 走原调用。区间双端真实时钟包含两 COMMAND，仍无 action owner，原命令顺序、返回、异常、步数及原 SAFE_STOP 记录不变。purpose._require_open 等可在 yield 前失败，须证明取证失败也执行原 stop 恰一次并记录审计失败，不能简单裸套 with 后任由取证异常阻断停机。明确区分进入失败、stop 自身抛错和退出审计失败；后两者绝不触发再次 stop 或覆盖原始异常。沿既有审计错误机制封存；无法窄改保证即暂停。

## 独立提交及验证

冻结输入，先由旧实现和正常视觉失败出口/真实 recorder 复现两个悬空边 RED。新软件夹具要求两条各自真实 COMMAND 区间归于同一已分配 TERMINATION 且完整嵌套，序号、命令与前后状态一致；测试无 recorder、正常完成、进入/退出审计失败、stop 自身抛错、时间倒序与伪父 ID。覆盖 test_visual_raw_recorder_v3、test_raw_episode_v3 及正常视觉入口。在下轮实施获准且具备独占渲染锁、真实 EGL、固定源/资产及磁盘预算后，以一个独立新开发 fixture 在真实 MuJoCo 走正常保护停机，零云零实机，记录恒定步号和原先两命令、两次冷读。预期在忠实复现同一步锁存时仅消除 referenced_interval_missing；剩余 terminal_snapshot_mismatch 仍使图 INVALID。原图只读。可单独提交这一项。

## 终态另案

v3 对 raw[terminal] 和 envelope.terminal_state_payload 全字段摘要必须相等。command replay 的 stop_latched 只能证明接受/时序，不能把同一步的两个不同真实测量等同。禁止以末物理样本覆盖终态、删除锁存字段、伪造步121、变更停机顺序或放宽旧校验。后续独立版本化设计分别绑定末次积分观测和同一步停机前/后真实状态、episode/step、命令序号及其起止时标、接受结果和无后续积分；独立验证非锁存物理字段不变与锁存因果关系，覆盖拒绝/重复 stop、伪造 latch、其他物理字段变化与缺实测。旧格式走原校验。本轮不实施此项。

## API 边界

本轮仅计划，不试验或推送。未来真实 API 另立新登记，仅在软件与离线真实 MuJoCo 证据通过、当前完整源码及角色/资产绑定、独占资源和请求预算可核且确需云端时再准入。5秒本地、10秒云、原控制器及保护不改。旧槽不重跑亦不改变正式分母。

## 输入 SHA‑256

- `b8049801585c95aabf662b1d260821caee0f17c1a9ed6015e759f9c5395f3a01`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-g3-workbench-bound-stop-raw-consistency-20261205/plan.json`
- `b83bb18e3b41ce7921e56db2db810f6b576e199ad6780b0b9913d2d7f448bb0f`  `cache/research/proposal-all-tests-sol62-20261130/g3-workbench-registered-skills-2026120507/workbench-evidence/paid-once/simulation/phase11_1/runtime/sim-d26eb7ece808/rgbd-attempts/lease-9daebfdaede247cf/raw_episode_v3/raw-envelope.json`
- `192e12142a4d78b14956731e645e44950d764a6d09062bd7fe79aa819a7916b2`  `cache/research/proposal-all-tests-sol62-20261130/g3-workbench-registered-skills-2026120507/workbench-evidence/paid-once/simulation/phase11_1/runtime/sim-d26eb7ece808/rgbd-attempts/lease-9daebfdaede247cf/raw_episode_v3/raw-records.json`
- `e719cedebbb540cd6de3076d39906d6c6e9afb1baa34046498157410e16524fc`  `cache/research/proposal-all-tests-sol62-20261130/g3-workbench-registered-skills-2026120507/workbench-evidence/paid-once/simulation/phase11_1/runtime/sim-d26eb7ece808/rgbd-attempts/lease-9daebfdaede247cf/raw_episode_v3/raw-artifacts.json`
- `a0e92f084b1be87522861eca3acd114aabea6b50f7f7a70f8ca504766b23d9b8`  `cache/research/proposal-all-tests-sol62-20261130/g3-workbench-registered-skills-2026120507/workbench-evidence/paid-once/simulation/phase11_1/runtime/sim-d26eb7ece808/rgbd-attempts/lease-9daebfdaede247cf/raw_episode_v3/raw-consistency.json`
- `45a8907dbba80bb3b80dcbf68a36cedac30a1dba0d0d82200b7850e4a30cb977`  `cache/research/proposal-all-tests-sol62-20261130/g3-workbench-registered-skills-2026120507/workbench-evidence/paid-once/simulation/phase11_1/runtime/sim-d26eb7ece808/rgbd-attempts/lease-9daebfdaede247cf/raw_episode_v3/allocation-ledger.json`
- `cb1aadb245f5eedcf7ca2213b66823886dce7dd47ef6896318c98e355ee13e66`  `cache/research/proposal-all-tests-sol62-20261130/g3-workbench-registered-skills-2026120507/readback/cold-a.json`
- `cb1aadb245f5eedcf7ca2213b66823886dce7dd47ef6896318c98e355ee13e66`  `cache/research/proposal-all-tests-sol62-20261130/g3-workbench-registered-skills-2026120507/readback/cold-b.json`
- `4d263e2253abc520b922e2daa39d0044819dc87d638eee08a52288fa89f8fa65`  `git:a82c0e096ed9e9bfade0c969cf8bb4f596a7e333:src/cloud_edge_robot_arm/vision/execution.py`
- `4d263e2253abc520b922e2daa39d0044819dc87d638eee08a52288fa89f8fa65`  `/tmp/bigsmall-g3-registered-plan.b5IDhp/live/workbench-runtime/src/cloud_edge_robot_arm/vision/execution.py`
- `4eabd3bf9cdf15b3942c4a740781a95c22ea684f410853c853d0336952d7a303`  `git:a82c0e096ed9e9bfade0c969cf8bb4f596a7e333:src/cloud_edge_robot_arm/vision/raw_recorder_v3.py`
- `4eabd3bf9cdf15b3942c4a740781a95c22ea684f410853c853d0336952d7a303`  `/tmp/bigsmall-g3-registered-plan.b5IDhp/live/workbench-runtime/src/cloud_edge_robot_arm/vision/raw_recorder_v3.py`
- `6aaeb0b482cab54d97468f28be281cb8f13788199d3140d9e0d0ddc0c8802096`  `git:a82c0e096ed9e9bfade0c969cf8bb4f596a7e333:src/cloud_edge_robot_arm/research/raw_episode_v3.py`
- `6aaeb0b482cab54d97468f28be281cb8f13788199d3140d9e0d0ddc0c8802096`  `/tmp/bigsmall-g3-registered-plan.b5IDhp/live/workbench-runtime/src/cloud_edge_robot_arm/research/raw_episode_v3.py`
- `e4e33ff48dc4092de56f2ae4b7a79a37b6879a596bda22e71e8451d2d2aab9b4`  `git:a82c0e096ed9e9bfade0c969cf8bb4f596a7e333:src/cloud_edge_robot_arm/simulation/mujoco/skill_robot.py`
- `e4e33ff48dc4092de56f2ae4b7a79a37b6879a596bda22e71e8451d2d2aab9b4`  `/tmp/bigsmall-g3-registered-plan.b5IDhp/live/workbench-runtime/src/cloud_edge_robot_arm/simulation/mujoco/skill_robot.py`
- `498efa2b2947d70cce8e311aa57a77fbcb50a978db592f44cba8d0ac2f5aa7e0`  `git:a82c0e096ed9e9bfade0c969cf8bb4f596a7e333:src/cloud_edge_robot_arm/simulation/mujoco/backend.py`
- `498efa2b2947d70cce8e311aa57a77fbcb50a978db592f44cba8d0ac2f5aa7e0`  `/tmp/bigsmall-g3-registered-plan.b5IDhp/live/workbench-runtime/src/cloud_edge_robot_arm/simulation/mujoco/backend.py`
- `a41af36f4542dbc88302c604f30aaf6233fb05efb6d6829b93042f56d85cfa64`  `git:a82c0e096ed9e9bfade0c969cf8bb4f596a7e333:tests/test_raw_episode_v3.py`
- `a41af36f4542dbc88302c604f30aaf6233fb05efb6d6829b93042f56d85cfa64`  `/tmp/bigsmall-g3-registered-plan.b5IDhp/live/workbench-runtime/tests/test_raw_episode_v3.py`
- `256d314e43fd71dff2d4173fc9692d1debb2dae180391815e3cf2cfa32220a19`  `git:a82c0e096ed9e9bfade0c969cf8bb4f596a7e333:tests/test_visual_raw_recorder_v3.py`
- `256d314e43fd71dff2d4173fc9692d1debb2dae180391815e3cf2cfa32220a19`  `/tmp/bigsmall-g3-registered-plan.b5IDhp/live/workbench-runtime/tests/test_visual_raw_recorder_v3.py`
- `5c197d68afc7524507e40f28ace63ce0d9ef53584b8aecff5c6c34c3c2536a97`  `git:a82c0e096ed9e9bfade0c969cf8bb4f596a7e333:tests/test_visual_raw_recorder_transform.py`
- `5c197d68afc7524507e40f28ace63ce0d9ef53584b8aecff5c6c34c3c2536a97`  `/tmp/bigsmall-g3-registered-plan.b5IDhp/live/workbench-runtime/tests/test_visual_raw_recorder_transform.py`
