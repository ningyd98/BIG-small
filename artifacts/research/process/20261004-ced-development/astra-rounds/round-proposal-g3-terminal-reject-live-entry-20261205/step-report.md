# 普通视觉入口与停机账本 ID 复核

三条定向 RED 通过原 run_visual_episode 触发旧入口的错误校验。修复后，带离线诊断请求的具体 recorder 在普通视觉入口直接被拒绝。已绑定、尚未绑定及槽分配失败三种对照均未读物理状态、开相机、调用模型或发控制。普通路径的相关回归一并运行，总计 88 通过。

原 RESET 账本只接收规范且唯一的操作 ID，同数值别名和同串重复均拒绝。对真实 0523 的 22 组负控通过。最新读者两份只读回执一致，仍为第 120 步软件仿真的零步急停转换。未重跑原生或云端环节。[验收回执](../round-proposal-g3-terminal-native-reset-capture-ledger-20261205/verification.public.json)
