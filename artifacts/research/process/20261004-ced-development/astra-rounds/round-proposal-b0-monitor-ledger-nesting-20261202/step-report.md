# B0 复位嵌套与 WAIT 边界

两份账本的首次复位都在 `RESET 1` 内触发 `CAPTURE 2`。冷读器曾按相邻行直接配对，首次断言失败。按原 BEGIN 顺序重建嵌套，允许且只允许最早复位 BEGIN 的回合标识为空。后续按唯一完整步骤模式从 `CONTROL 245` 到 `CAPTURE 261` 对齐两次八步 WAIT。两次第 120 步的前置采帧保持在 WAIT 外。八项畸形序列对照均被拒绝。[失败原件](initial-reader.stderr) · [Astra 计划](plan.md) · [复算报告](../round-proposal-b0-native-monitor-floor-20261202/step-report.md)

前版读取器的指纹由 Astra 独立记录。当前交付保留失败日志和原 SHA，初版源码副本未归档。
