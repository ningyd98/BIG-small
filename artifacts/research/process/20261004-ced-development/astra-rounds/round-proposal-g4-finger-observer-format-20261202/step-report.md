# G4 冷读器格式与故障标签复验

首次常规 Ruff 在两个 101 字符的行上退出 1，原输出保留。冷读器草案的故障起始标签随后按原件校订为 `TARGET_MOTION_STARTED`。起止步号仍要求严格按 120、360 匹配。[初次检查](initial-ruff.stdout)

两处换行和一处事件字面值通过差异复核。相同 Ruff 命令退出 0，两个全新隔离的 Python 进程各退出 0，生成同一 [只读回执](../round-proposal-g4-finger-observer-bound-20261202/prefix.public.json)。本轮没有启动仿真或调用模型。
