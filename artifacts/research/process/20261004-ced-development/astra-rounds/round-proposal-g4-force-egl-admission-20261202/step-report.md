# G4 软件 EGL 准入复验

首次驱动未提供 `MUJOCO_EGL_DEVICE_ID`，在初始化 EGL 前退出 1，保留原空目录和退出日志。当次无 engine、复位或物理步。[原始退出](initial-egl.stderr)

在原全局 EGL 和 renderer 独占锁下重新枚举，当前唯一软件设备为 ordinal 0。用同一隔离环境检验 1×1 软件上下文，Mesa llvmpipe 和库映射均匹配历史合格环境。四项定向检查通过。恢复进程仅更换排他的输出目录，保持已封存的 seed、控制、时间和步限。累计两次驱动启动，其中只有恢复进程产生一次物理前缀。前缀已有双冷读，未重新启动。[实际试次](../round-proposal-g4-readiness-after-0012-20261202/step-report.md)
