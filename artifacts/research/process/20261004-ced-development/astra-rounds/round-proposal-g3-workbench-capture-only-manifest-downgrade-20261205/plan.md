# Workbench 采集策略双侧绑定修复计划

基线 `df0ef4ada96dc8e567a7fc3ec708080064d5b6af`。仅制定计划。

## 原始缺陷与 RED

保留候选和原试次。先在真实 SQLite Workbench 启动 fixture 中登记两个合法参数，保留 manifest、reproducibility_hash、RUNNING lease 及唯一 attempt，只从任务 draft 移除两键，再从仓库重读并走 _prepare_startup。记录两份参数、异常或 owner 标志及待交接状态。候选现按 draft 键计算 plan_reply_10s=False，跳过第237行比对，再按 draft 计算 initial_frame_capture_only=False。此为源码可证的权限降级；真实 RED 由实施者另存 exit/JUnit，计划未运行测试。

## 最小修复

在任何可返回普通路径的分支之前，以键存在性检查传入 job 的 draft 与持久 manifest.normalized_config.parameter_overrides。对于实际 SQLite Workbench 入口，同时核对当前持久 job 的对应两面；任一面声明任一键即启动严格核对，禁止 null、空串、非字典或缺字段被当作有效声明。固定唯一 job/attempt 和原时钟、原角色/入口/模式约束，复用 ExperimentDraft 已注册字面值校验，完整 overrides 及 draft/current/hash 的原比较均须通过。两侧一致后再派生 owner，错误在 _PENDING 写入之前拒绝。保留无声明旧调用者及已有纯十秒 PLAN 模式的接口和语义，不要求旧无声明调用提供新字段或额外角色。

## 正反对照

测试矩阵覆盖 manifest-only 两键、draft-only 两键、一边缺一个、两面同错值/null/空串、refresh 无 PLAN、额外 override 值不符，以及正确双声明、仅合法 PLAN 和双方均不声明。核拒绝后无 pending/owner、无预算写票/采集/普通技能；原成功分支按模式分别核 owner 与 refresh 标志。覆盖早退入口绕开风险及当前库行与传入对象不同的情形。固定原 RED 和新增测试哈希后才改 operational_windows.py 及必要的针对性测试。

## 实施与验收边界

复跑新节点及原启动/十秒 PLAN/采集事务/普通 Workbench 回归，记录精确 argv、源路径、JUnit 和退出码。旧两次相机试次只对应旧候选。新源码若参与真实运行须先完成相应来源重绑定及独立审批门；本轮软件验收限于拒绝策略降级。出现其他根因，保留失败，暂停对应实施。

## 输入 SHA256

- `3204ba036610ed3831a4b56493f6a4566346a7b9342cc366d38f24753f225526`  `/tmp/bigsmall-g3-owned-capture.J5VoIc/runtime/src/cloud_edge_robot_arm/repositories/event_autonomy/sqlite.py`
- `2033d8d00634dc441a5d3bfbe797207d79dbfcbcf754312c84c7dd5028ef09ba`  `/tmp/bigsmall-g3-owned-capture.J5VoIc/runtime/src/cloud_edge_robot_arm/repositories/event_autonomy/visual_capture_only.py`
- `eb4a93099841c6c9b0a91dbd5225a2f3a249d32a52b34eb46a854623eef2acb4`  `/tmp/bigsmall-g3-owned-capture.J5VoIc/runtime/src/cloud_edge_robot_arm/simulation_workbench/models.py`
- `ec471a0ce78892626b7656f045ea0831cb54fe7cc6c07999857bc8f63320530b`  `/tmp/bigsmall-g3-owned-capture.J5VoIc/runtime/src/cloud_edge_robot_arm/vision/execution.py`
- `71f1073c450324f4206c05ea4695089e7c5a349a5334b32a83dc706d7298d453`  `/tmp/bigsmall-g3-owned-capture.J5VoIc/runtime/src/cloud_edge_robot_arm/vision/operational_windows.py`
- `7b49aaab79a9527f22b3e13b82dbb1a484c045263538f89006ee3af9cf0cfe8b`  `/tmp/bigsmall-g3-owned-capture.J5VoIc/runtime/src/cloud_edge_robot_arm/vision/raw_recorder_v3.py`
- `c5a2555670d6ce41348be50f62fcacfaa84ab41c3978236b1548a5d4aa6c5f87`  `/tmp/bigsmall-g3-owned-capture.J5VoIc/runtime/src/cloud_edge_robot_arm/vision/worker_runtime.py`
- `7774279200e6532d643a00c6bbae2542f614c590f6d151dab1734176e0b6061f`  `/tmp/bigsmall-g3-owned-capture.J5VoIc/runtime/tests/test_workbench_initial_frame_refresh.py`
- `e862934df06d3f847da7d2e235a65e4cf0cf51a33cc891e72697cff596ed563d`  `/home/ningyd/文档/ChatGPT/BIGsmall/artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-g3-workbench-capture-only-transaction-20261205/plan.md`
