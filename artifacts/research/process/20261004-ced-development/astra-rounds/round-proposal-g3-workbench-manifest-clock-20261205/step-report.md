# Workbench 普通入队的 manifest 核验

首次私有拒网演练到达 `QUEUED`，研究启动器因两个 manifest 全对象比较而退出，原作业保留且从未被认领。该作业没有 attempt、租约或 provider 调用。

在独立 seed `2026120503` 的实际普通入队中，独立 `validate` 与 `create_run` 两份结果的唯一差异是顶层 `created_at`。它们分别为 `2026-12-04T16:44:38.224345Z` 与 `2026-12-04T16:44:39.166209Z`，均在自己的调用窗内。其余字段、完整草案、作业绑定和重算的复现摘要一致。六项离线变异各自被拒，覆盖非时钟字段、嵌套配置、草案、缺字段、无时区时间和窗外时间。修改限研究启动器中的比较和收据。

新作业由专属 worker 正常认领。人为丢失唯一的本地 PLAN 请求后记录 `MODEL_REQUEST_FAILED` 并安全停止，普通动作与真实 provider 请求均为 0。

[输入与验收](plan.md) · [启动器与真实试次](../round-proposal-g3-workbench-bound-positive-20261205/step-report.md)
