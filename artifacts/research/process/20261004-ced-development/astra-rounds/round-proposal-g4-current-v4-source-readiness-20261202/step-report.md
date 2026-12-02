# G4 当前源码下的 0003 准备登记

旧 v4 的普通入口查询 `recovery-0003 / attempt 1` 退出 3，实际调用数为零。从原谱系与账本重算绑定，只有 `backend.py`、`camera.py`、`skill_robot.py` 三个文件的源码及归档摘要与旧登记不同。原 33 件证据和 2 份分配全部匹配。[旧入口拒绝](old-refusal.public.json) · [逐文件差异](source-binding-diff.public.json)

在原 v3 与原共享账本上，用正常命令生成一份当前源码的私有 v4。独立核对其完整内容摘要、35 个源码成员、39 个归档文件、原六份资料和池中 200 个唯一恢复槽位。新 v4 的普通查询返回 `PREFLIGHT_ONLY`，0003 的 `eligible=true`。随后普通执行命令在分配前返回 `prepare-only generation cannot allocate or execute`，退出 3，指定输出目录也未创建。再次核对原 33 件证据和账本，摘要与登记前一致。0001 保持开发 `PROVEN`，0002 保持 `FAILED`，其余 198 槽未分配，0003 未消费。[新登记](registration.public.json) · [执行拒绝](execution-refusal.public.json) · [原账本复核](ledger.public.json)

冷进程确认 `backend` 和 `camera` 实际导入同一份 `training_slot_meter.py`。该文件缺席于新 v4 的源码和归档清单，已将这份登记标为 `SOURCE_CLOSURE_INCOMPLETE`。G4 普通教师入口构造未附带训练上下文的技能机器人。指定训练上下文的写入点在 G1 的训练装配，CPU 转发对照也未加载 G1 调度模块。[真实冷导入](module-import.public.json) · [普通转发复验](../round-proposal-g4-current-v4-dispatch-probe-import-20261202/step-report.md)

61 项 CPU 回归通过，覆盖后继登记的拒绝边界、调度证据及独立墙钟读回。CPU 结果未提供后端计时，G4 本轮新增云请求、物理步、故障分配和正式样本均为零。原运行回执、Junit 和完整登记留在私有目录。[运行指纹与测试回执](verification.public.json) · [Astra 计划](plan.md)
