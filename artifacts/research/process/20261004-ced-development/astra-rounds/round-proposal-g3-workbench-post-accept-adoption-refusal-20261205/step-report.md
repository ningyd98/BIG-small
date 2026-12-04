# Workbench 已入库计划的采用拒绝

真实请求的两处 10 秒接收均通过，SQLite 第 4 版保存完整十步原草案，`planning_source_usable=true`。实际可见的最后一个计划事件为 `WORKER_BOOTSTRAP_PLAN`。采用、原合同注册、发布、ACK 和原件绑定均无记录，运行报 `WORKER_RUNTIME_SOURCE_INVALID` 并安全停机。原始动作数与停机后积分均为 0，物块仍在区外。

双冷读使用事务保存的原租约和提交时间，原 `bootstrap_contract` 能重建相同十步。首尾均为 `HOME`。同代 `compile_bootstrap_original_plan` 离线确定性拒绝，原因是 `unsupported visual skill has no registered original requirements`。测试使用显式标注的诊断 plan_id，因为真实随机 plan_id 在采用前未记录。它不参与技能成员判定。两次拒网读回逐字一致，确认任何到达该编译点的原合同都不能通过。真实首个异常的细节仍未留证。

重读之前完整复制静止事件库及 WAL/SHM，原件归档留存。两个只读副本复算原几何、独立物理评分与区外落点。原十步计划完整保留，本轮仅诊断，未增加模型请求。

[原件与验证收据](../round-proposal-g3-owned-plan-ten-second-window-20261205/verification.public.json) · [Astra 复核范围](plan.md)
