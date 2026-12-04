# 采集目的栈与执行尝试栈的静态修订

Ruff 首次6项：execute_attempt 的 kind 与测试 pipeline 两个 F821，另4项 E501；保全 lint-initial 原件。green.stdout 的128 passed属于此前测试快照，不足以验证后来的插件调整和真实动作路径。

仅在 execute_attempt 删除附加的 if self._preplan_originals is not None: self._preplan_purposes.append(kind) 和 finally 内对应 pop 的两个条件块。保留原 _purpose_stack、_action_stack、已分配动作跨度、executor 调用/异常传播与清理顺序；purpose(kind) 自身的侧写 push/pop（含 finally）保留配对，不用虚构 kind 代替。动作/adoption 仍使侧件不可 COMPLETE。

在 tests/test_pilot_preplan_originals.py 显式 from tests.test_pilot_visual_worker import pipeline，保留 pytest_plugins 所用 fixtures；helper 实际定义在 line407。仅对日志指明的 pilot_preplan_originals.py:252/267/270 和 raw_recorder_v3.py:875 按原求值顺序折行。不得借机调整 schema、控制行为、阈值或冻结证据。

实施前对照输入 SHA。单独保存修订后 diff、相同范围 Ruff exit0、真实插件环境 focused pytest（确认节点执行）、原128项选择重新全跑的 JUnit/双流。用无机器人/无原生动作的软件执行器验证成功及抛错时原执行调用恰一次、原栈深恢复；嵌套正常 purpose 前后侧写栈一致。动作跨度或真实adoption字段的负控必须仍由独立 reader 拒签。若覆盖不足，仅新增上述定向软件断言。当前回合仅规划，无真实仿真/云/新槽；软件通过不代正式。

## 输入 SHA256

- 0663bf2029b1e2b1959db5b37128f2da8cc9f7944f3023b9a635dd451374f743  artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-preplan-original-physics-20261205/plan.json
- 501f055a66ac2780da07aebd272dbeab38364b27ed5de64cc62af00ddd9ad505  /tmp/bigsmall-b0-preplan-evidence.0dUAtx/lint-initial.stdout
- 4355a46b19d348dc2f57c046f8ef63d4538ebb936000f3c9ee954a27460dd865  /tmp/bigsmall-b0-preplan-evidence.0dUAtx/lint-initial.exit
- 0a44236fe60af50040dfd26e9635d6883138562b3ba537ef8ea14931ca78ca91  /tmp/bigsmall-b0-preplan-evidence.0dUAtx/green.stdout
- c71f75041e5dba47f041dd5a9a29c8b109cf98f8bc8c79cbb5085d0113824701  /tmp/bigsmall-b0-preplan-evidence.0dUAtx/green.xml
- a726b91d17bbb8ea62c438f207955b468c980b21d0255f88f7d2c225077ac0c0  /tmp/bigsmall-b0-preplan-evidence.0dUAtx/isolated/src/cloud_edge_robot_arm/vision/raw_recorder_v3.py
- 06c99a2b5915a8dc3571377c221b6022f16a07972873e149a1049b066497b817  /tmp/bigsmall-b0-preplan-evidence.0dUAtx/isolated/src/cloud_edge_robot_arm/research/pilot_preplan_originals.py
- 21308862b09dfe6be9cac574236b469b384dcb363edc064184275d13bf2e6c22  /tmp/bigsmall-b0-preplan-evidence.0dUAtx/isolated/tests/test_pilot_preplan_originals.py
- 9029d33c4b923e55a4e947947ec7940d8ae8132e744108956e728134fd2003e3  /tmp/bigsmall-b0-preplan-evidence.0dUAtx/isolated/tests/test_pilot_visual_worker.py
