# G4 惰性相机回执复验

首次开发 A 启动后，诊断脚本在相机尚未创建时直接访问 renderer，退出 1。当时只有 EGL 设备回执和空的受力记录，没有教师前缀或积分输出。[原始退出](initial-camera.stderr)

将 renderer 核验延至原有 120 步稳定阶段结束。如当时仍未创建，则在原教师首次采集回调核验。三个定向软件对照通过。恢复 A 在第 120 步、动作派发前取得实际 Mesa llvmpipe EGL 回执，随后进入自然轨迹。其终点由 [步数保护报告](../round-proposal-g4-finger-observer-bound-20261202/step-report.md) 记录。
