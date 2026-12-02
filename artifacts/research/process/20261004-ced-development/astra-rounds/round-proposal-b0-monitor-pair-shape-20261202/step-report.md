# B0 账本与 WAIT 配对的完整等值校验

嵌套复原后的第一次读取已匹配全部 WAIT 和采帧 ID，随后因两个路径分别返回列表和元组而未通过完整配对等值断言。统一为二元组后保持逐字段比较。同一操作 ID 的 END 步号被改动时，配对仍被拒绝。两份独立冷读均退出 0，回执 SHA256 同为 `1dc082fbafe6b5542359433e48610110e57a0c4e69f4f29483e4c01935bef408`。[失败原件](pair-membership.stderr) · [Astra 计划](plan.md) · [复算报告](../round-proposal-b0-native-monitor-floor-20261202/step-report.md)
