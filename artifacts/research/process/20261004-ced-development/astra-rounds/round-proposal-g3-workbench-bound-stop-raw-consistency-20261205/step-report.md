# 已绑定的零步停机原件一致性复算

真实八步试次的原始记录已绑定。原验证器两次冷读均返回 INVALID，复算 20 个原始 payload 哈希，保留两个原拒绝原因。

| 原拒绝 | 原记录对照 |
| --- | --- |
| `terminal_snapshot_mismatch` | 最后一条物理快照与终态快照均在第 120 步，唯一差异是 `estop_engaged` 从 false 变为 true。停止没有第 121 步 |
| `referenced_interval_missing` | `hold_current_joints` 与 `emergency_stop` 自有操作区间在账本中，两条记录指向的父区间 `unbracketed-operations` 不在 247 个实际区间内 |

原停止成功和物块区外均由实际原件确认。正式验收维持原拒绝，历史原件保持原样。本次没有新模拟或模型请求。

[双冷读指标](../round-proposal-g3-workbench-registered-skill-admission-20261205/verification.public.json) · [Astra 诊断计划](plan.md)
