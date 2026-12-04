# 固定 S01 的 Workbench 真实云端试次

在发布版 `fe46c8925a94808d13d1fe02d6b3f09fca366053` 上，开发启动器通过 `SimulationWorkbenchService.validate` 和 `create_run` 普通入口入队。默认 dispatcher 已退出，专属 MuJoCo worker 从新建的 SQLite 库认领唯一作业，使用真实角色、事件库、采集与原始记录器。S01 固定场景使用 seed `2026120502`，采用默认 `UTC_LEGACY_VETO` 启动及真实本地守卫，等待期间暂停物理推进。

| 核验 | 结果 |
| --- | --- |
| 拒网演练 | 不同 seed 和数据库，正常认领，一次本地 PLAN 丢包，`MODEL_REQUEST_FAILED` 并安全停止，无真实请求 |
| 单笔预算 | 离线验证错误路由、模型、代别、图像数量、未登记请求、第二笔、重定向及 10.001 秒回包均被拒 |
| 真实云端 | 一笔 GPT-6.2 Sol 双图 PLAN，747 token，从原帧至回包 5.744085 秒，至本地草案 5.751042 秒 |
| 普通本地结果 | `REQUEST_MORE_OBSERVATION`，作业 `FAILED / WORKER_RUNTIME_SOURCE_INVALID`，仍是第 3 版待决 PLAN |
| 末态 | `SAFE_STOP`，120 步初始停稳，0 普通技能，物块未进目标区，稳定放置 0 秒，原始记录 `UNBOUND / INCOMPLETE` |

本轮启动器沿用了蓝块指令。原始相机帧与 XML 均显示物块为红色，Sol 正确报告指令目标不可见。真实试次完成了采集、求助、保护停机与末态核验，未取得计划采用、原件绑定或放置。固定 S01 开发接线实验增加 0 个正式 B0/G3 样本。

[入口与预注册](plan.md) · [提交前准入负控](check_workbench_admission.py) · [开发工作台入口](run_workbench_bound.py) · [双冷读与时钟证据](../round-proposal-g3-workbench-complete-plan-refusal-20261205/step-report.md)
